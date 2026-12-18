"""Paged storage binding. Point and window reads assume a pinned, validated publication."""
import argparse
from collections import defaultdict
from pathlib import Path
import shutil
import tempfile

from build_index import digest, encoded, metadata
from catalogs import projection_result, render_catalogs
from dataset_rows import _verified_part, dataset_rows, read_window
from domains import check_domains
from page_tree import Store, ref_count, verified
from storage import PARTS, check_layout, object_path
from validate import check, load, validate, within

FEATURE = 'brain:paging-v1'
RETRY = ('pending', 'failed')


def catalog_records(catalog):
    groups = defaultdict(list)
    stale = set(catalog['stale_ids'])
    for group in catalog.get('groups', []):
        for ident in group['ids']:
            groups[ident].append({k: v for k, v in group.items() if k != 'ids'})
    for row in catalog['items']:
        yield dict(row=row, stale=row['id'] in stale, groups=groups[row['id']])


def catalog_header(catalog):
    return {k: v for k, v in catalog.items() if k not in ('items', 'stale_ids', 'groups')}


def checked_window(offset, limit):
    if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 10000:
        raise ValueError('invalid window')
    return offset, offset + limit


def partition(item):
    return 'retry' if item['status'] in RETRY else 'settled'


class Snapshot:
    def __init__(self, root, manifest=None):
        self.root = Path(root).resolve()
        self.store = Store(self.root)
        m = dict(load(within(self.root, 'brain.json')) if manifest is None else manifest)
        check('manifest', m)
        self.manifest = dict(m)
        self.pages = m.pop('pages')
        m['required_features'] = [x for x in m['required_features'] if x != FEATURE]
        if not m['required_features']:
            del m['required_features']
        for field in ('maintenance', 'ingestion'):
            if m.get(field, '').split('/')[0] == '_pages':
                raise ValueError('reserved page namespace')
        self.base = m
        check_layout(dict(m, objects=[]))

    def member(self, ident):
        item = self.store.get('members', self.pages['members'], ident)
        if item is not None:
            check('member', item)
        return item

    def directory(self):
        members, tombstones, roots = {}, [], {}
        for _, item in self.store.scan('members', self.pages['members']):
            check('member', item)
            ident = item['id']
            if 'retired' in item:
                tombstones.append(ident)
            else:
                members[ident] = item
                if 'root' in item:
                    roots[ident] = item['root']
        m = dict(self.base, objects=sorted(members))
        if tombstones:
            m['tombstones'] = sorted(tombstones)
        if roots:
            m['object_roots'] = roots
        check('manifest', m)
        check_layout(m)
        return m, members

    def header(self, ident, item=None):
        obj, path = self.stored_header(ident, item)
        check_domains(obj, self.base)
        return obj, path

    def stored_header(self, ident, item=None):
        """Verify storage and identity before interpreting the draft's domain declarations."""
        if item is None:
            item = self.member(ident)
        if not item or 'retired' in item:
            raise ValueError('not a live member')
        m = dict(self.base, objects=[ident])
        if 'root' in item:
            m['object_roots'] = {ident: item['root']}
        check_layout(m)
        path = object_path(m, ident)
        obj = verified(self.root, path, item)
        if obj['type'] == 'dataset':
            if 'parts' in obj['data']:
                raise ValueError('paged datasets require a part tree for multipart content')
            if 'part_tree' in obj['data'] and PARTS not in m.get('required_features', []):
                raise ValueError('partitioned dataset requires ' + PARTS)
        if obj['id'] != ident:
            raise ValueError('object ID mismatch')
        return obj, path

    def object(self, ident, item=None):
        obj, _ = self.header(ident, item)
        if obj['type'] == 'dataset' and 'part_tree' in obj['data']:
            data = obj['data']
            if not isinstance(obj.get('content'), list):
                raise ValueError('mixed part bindings')
            parts = self.store.all('parts', data.pop('part_tree'))
            content = [None] * (len(obj['content']) + len(parts))
            for part in parts:
                pos = part.pop('position')
                if type(pos) is not int or not 0 <= pos < len(content) or content[pos] is not None:
                    raise ValueError('invalid part position')
                content[pos] = dict(path=part['path'], role='primary', media_type='text/csv')
            rest = iter(obj['content'])
            obj['content'] = [next(rest) if x is None else x for x in content]
            data['parts'] = parts
        return obj

    def all_objects(self):
        m, members = self.directory()
        return m, {i: self.object(i, item) for i, item in members.items()}

    def sources(self):
        state = load(within(self.root, self.base['ingestion']))
        check('paged-ingestion', state)
        return state

    def receipts(self):
        state = self.sources()
        for source in state['sources']:
            items = []
            for kind in ('retry', 'settled'):
                for _, item in self.store.scan(kind, source.pop(kind)):
                    if partition(item) != kind:
                        raise ValueError('wrong receipt partition')
                    items.append(item)
            source['items'] = items
        return state

    def receipt(self, source, key, sha256):
        for s in self.sources()['sources']:
            if s['id'] == source:
                for kind in ('retry', 'settled'):
                    found = self.store.get(kind, s[kind], key + sha256)
                    if found and (found['key'], found['digest']) == (key, sha256):
                        return found
        return None

    def verify_catalogs(self, objects, members):
        entries = {i: dict(metadata=metadata(o, self.base), size=members[i]['size'], sha256=members[i]['sha256'])
                   for i, o in objects.items()}
        actual = {(c['collection'], c['projection']): c
                  for c in self.store.all('catalogs', self.pages['catalogs'])}
        for catalog in render_catalogs(entries):
            header = actual.pop((catalog['collection'], catalog['projection']), None)
            if header is None:
                raise ValueError('missing catalog')
            rows = self.store.all('rows', header.pop('rows'))
            if (encoded(header) != encoded(catalog_header(catalog))
                    or encoded(rows) != encoded(list(catalog_records(catalog)))):
                raise ValueError('stale paged catalog')
        if actual:
            raise ValueError('unexpected catalog')

    def projection(self, collection, projection, *, offset=0, limit=None):
        header = self.store.get('catalogs', self.pages['catalogs'], collection + '/' + projection)
        if header is None:
            # Only canonical IDs have catalog keys. A missing key may be an old entry point.
            member = self.member(collection)
            if not member or 'retired' in member:
                return None
            obj, _ = self.header(collection, member)
            if obj['type'] != 'redirect':
                return None
            collection = obj['target']
            header = self.store.get('catalogs', self.pages['catalogs'], collection + '/' + projection)
            if header is None:
                return None
        if (header['collection'], header['projection']) != (collection, projection):
            raise ValueError('invalid catalog key')
        ref = header.pop('rows')
        total = ref_count(ref)
        if limit is None and offset != 0:
            raise ValueError('window requires limit')
        window = None if limit is None else checked_window(offset, limit)
        groups = defaultdict(list)
        catalog = dict(header, items=[], stale_ids=[])
        for _, entry in self.store.scan('rows', ref, window):
            row = entry['row']
            check_domains(row, self.base)
            catalog['items'].append(row)
            if entry['stale']:
                catalog['stale_ids'].append(row['id'])
            for group in entry['groups']:
                groups[group['key']].append(row['id'])
        if 'group_by' in header:
            catalog['groups'] = [dict(key=k, ids=groups[k]) for k in sorted(groups, key=lambda k: (k is None, k))]
        result = projection_result(catalog)
        if window:
            result.update(offset=offset, total=total, next_offset=window[1] if window[1] < total else None)
        return result

    def view(self, collection, view_id, *, table_only=False, offset=0, limit=100):
        from view_resolver import resolve_table, resolve_view
        if table_only:
            return resolve_table(self.root, collection, view_id, offset=offset, limit=limit, manifest=self.manifest)
        return resolve_view(self.root, collection, view_id, manifest=self.manifest, offset=offset, limit=limit)

    def _local_manifest(self, ident, path):
        m = dict(self.base, objects=[ident])
        if not path.startswith('objects/'):
            m['object_roots'] = {ident: path.split('/')[0]}
        return m

    def rows(self, obj, path):
        """Read the selected dataset once, including any empty parts."""
        data = obj['data']
        if 'part_tree' not in data:
            yield from dataset_rows(self.root, self._local_manifest(obj['id'], path), obj)
            return
        for _, part in self.store.scan('parts', data['part_tree']):
            yield from _verified_part((self.root / path).parent, part, data['columns'])

    def table(self, ident, offset=0, limit=100):
        return self._table(*self.header(ident), offset, limit)

    def _table(self, obj, path, offset, limit):
        ident = obj['id']
        window = checked_window(offset, limit)
        if obj['type'] != 'dataset':
            raise ValueError('not a dataset')
        data = obj['data']
        if 'part_tree' not in data:
            return read_window(self.root, self._local_manifest(ident, path), obj, offset, limit)
        ref, columns = data['part_tree'], data['columns']
        total = ref_count(ref)
        result = []
        for start, part in self.store.scan('parts', ref, window):
            for pos, row in enumerate(_verified_part((self.root / path).parent, part, columns), start):
                if offset <= pos < window[1]:
                    result.append({k: v or None for k, v in row.items()})
        return dict(kind='table', source=dict(object=ident, revision=obj['revision']), columns=columns,
                    offset=offset, total=total, items=result, next_offset=window[1] if window[1] < total else None)


def compact_parts(store, obj):
    parts = obj['data'].pop('parts')
    positions = {f['path']: i for i, f in enumerate(obj['content'])}
    paths = {p['path'] for p in parts}
    obj['content'] = [f for f in obj['content'] if f['path'] not in paths]
    obj['data']['part_tree'] = store.sequence('parts', (dict(p, position=positions[p['path']]) for p in parts))


def _pack(root, m):
    store = Store(root)
    store.check_namespace()
    index = m.pop('index', {})
    for descriptor in index.get('shards', []) + index.get('catalogs', []):
        within(root, descriptor['path']).unlink()
    members, entries = [], {}
    for ident in m['objects']:
        file = within(root, object_path(m, ident))
        obj = load(file)
        if obj['type'] == 'dataset' and 'parts' in obj['data']:
            compact_parts(store, obj)
            file.write_bytes(encoded(obj))
        blob = file.read_bytes()
        item = dict(id=ident, size=len(blob), sha256=digest(blob))
        if ident in m.get('object_roots', {}):
            item['root'] = m['object_roots'][ident]
        members.append(item)
        entries[ident] = dict(size=len(blob), sha256=item['sha256'], metadata=metadata(obj, m))
    members.extend(dict(id=i, retired=True) for i in m.pop('tombstones', []))
    del m['objects']
    m.pop('object_roots', None)
    catalogs = [dict(catalog_header(c), rows=store.sequence('rows', catalog_records(c)))
                for c in render_catalogs(entries)]
    if 'ingestion' in m:
        path = within(root, m['ingestion'])
        state = load(path)
        for s in state['sources']:
            items = s.pop('items')
            for kind in ('retry', 'settled'):
                s[kind] = store.mapping(kind, [x for x in items if partition(x) == kind])
        path.write_bytes(encoded(state))
    m.setdefault('required_features', []).append(FEATURE)
    m['pages'] = dict(members=store.mapping('members', members), catalogs=store.mapping('catalogs', catalogs))
    (root / 'brain.json').write_bytes(encoded(m))


def _unpack_from(src, root, m):
    snap = Snapshot(src, m)
    manifest, members = snap.directory()
    for ident, item in members.items():
        obj, path = snap.header(ident, item)
        if obj['type'] == 'dataset' and 'part_tree' in obj['data']:
            (root / path).write_bytes(encoded(snap.object(ident, item)))
    if 'ingestion' in manifest:
        within(root, manifest['ingestion']).write_bytes(encoded(snap.receipts()))
    (root / 'brain.json').write_bytes(encoded(manifest))


def convert(source, destination, *, unpack=False):
    """Stage a new directory. Never mutate a published snapshot."""
    src, dst = Path(source).resolve(), Path(destination).absolute()
    if dst.exists() or dst.is_symlink() or dst.resolve().is_relative_to(src):
        raise ValueError('use a new destination outside the source')
    pages = set()
    validate(src, page_paths=pages)
    m = load(within(src, 'brain.json'))
    if ('pages' in m) != unpack:
        raise ValueError('wrong source binding')
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        root = Path(tmp) / 'snapshot'
        def ignore(folder, names):
            if Path(folder) == src:
                return {'.git'}
            relative = Path(folder).relative_to(src)
            if unpack and relative.parts[0] == '_pages':
                return {name for name in names if (relative / name).as_posix() in pages}
            return set()

        shutil.copytree(src, root, symlinks=True, ignore=ignore)
        if unpack:
            _unpack_from(src, root, m)
            # Keep unrelated files, including unreferenced pages from older snapshots.
            for directory in (root / '_pages').iterdir():
                if not directory.is_symlink() and directory.is_dir() and not any(directory.iterdir()):
                    directory.rmdir()
            if not any((root / '_pages').iterdir()):
                (root / '_pages').rmdir()
        else:
            _pack(root, m)
        validate(root)
        root.rename(dst)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['pack', 'unpack'])
    parser.add_argument('source')
    parser.add_argument('destination')
    args = parser.parse_args()
    convert(args.source, args.destination, unpack=args.operation == 'unpack')

"""Build and read a bounded, exact bookshelf result for a single snapshot."""
from hashlib import sha256
from pathlib import Path

from projections import find_projection, object_projection
from storage import check_layout, object_path
from view_resolver import dependency_check

MAX_SHELF_BYTES = 512 * 1024


def render_shelves(entries):
    """Only run after canonical references, views and dependencies have been validated."""
    objects = {key: value['metadata'] for key, value in entries.items()}
    raw = objects.__getitem__
    current = dependency_check(raw)

    def get(ident):
        item = raw(ident)
        return raw(item['target']) if item['type'] == 'redirect' else item

    for key in sorted(objects):
        coll = objects[key]
        if coll['type'] != 'collection' or coll['status'] != 'active' or not current(coll):
            continue
        for view in coll['data']['views']:
            if view['kind'] != 'bookshelf' or 'id' not in view:
                continue
            projection = (find_projection(coll['data'], view['projection'])
                          if 'projection' in view else {})
            result = object_projection(coll, projection, get, raw, current, objects)
            rows = []
            for item in result['items']:
                entry = entries[item['id']]
                work = entry['metadata']
                if work['type'] != 'work':
                    continue
                row = {k: work[k] for k in ('id', 'title', 'revision', 'status', 'tags') if k in work}
                if 'shelf' in work['data']:
                    row['shelf'] = work['data']['shelf']
                rows.append(dict(row, size=entry['size'], sha256=entry['sha256']))
            ids = {r['id'] for r in rows}
            shelf = dict(version=1, collection=key, view=view['id'], items=rows,
                         limited=result['matched'] > result['returned'],
                         stale_ids=[i for i in result['stale_ids'] if i in ids])
            if 'groups' in result:
                shelf['groups'] = []
                for group in result['groups']:
                    members = [i for i in group['ids'] if i in ids]
                    if members:
                        shelf['groups'].append(dict(key=group['key'], ids=members))
            yield shelf


def check_descriptors(manifest):
    from validate import unique
    index = manifest.get('index', {})
    shelves = index.get('shelves', [])
    unique([(d['collection'], d['view']) for d in shelves], 'shelf view')
    unique([d['path'] for d in shelves + index.get('shards', [])], 'index shard or shelf')
    ids = set(manifest['objects'])
    if ids & set(manifest.get('tombstones', [])):
        raise ValueError('live/tombstone overlap')
    if any(d['collection'] not in ids for d in shelves):
        raise ValueError('unlisted shelf collection')
    return shelves


def _read_exact(path, descriptor, cap):
    from validate import decode
    size = descriptor['size']
    if size > cap or path.stat().st_size != size:
        raise ValueError('declared size mismatch or read budget exceeded')
    data = path.read_bytes()
    if len(data) != size or sha256(data).hexdigest() != descriptor['sha256']:
        raise ValueError('digest mismatch')
    return decode(data)


def _read_shelf(root, manifest, d):
    from validate import check, within, unique
    shelf = _read_exact(within(root, d['path']), d, MAX_SHELF_BYTES)
    check('shelf', shelf)
    if any(shelf[k] != d[k] for k in ('collection', 'view')) or len(shelf['items']) != d['count']:
        raise ValueError('shelf descriptor mismatch')
    ids = [item['id'] for item in shelf['items']]
    unique(ids, 'shelf member')
    members = set(ids)
    if not members.issubset(manifest['objects']) or not members.issuperset(shelf['stale_ids']):
        raise ValueError('invalid shelf membership')
    unique([g['key'] for g in shelf.get('groups', [])], 'shelf group')
    for group in shelf.get('groups', []):
        if not members.issuperset(group['ids']):
            raise ValueError('invalid shelf group')
    return shelf


def read_shelf(root, manifest, collection, view):
    """Given the pinned manifest, read only the selected shelf. None means unavailable."""
    from validate import check
    check('manifest', manifest)
    check_layout(manifest)
    for d in check_descriptors(manifest):
        if (d['collection'], d['view']) == (collection, view):
            return _read_shelf(Path(root), manifest, d)
    return None


def read_work(root, manifest, shelf, ident, max_bytes=512*1024):
    """Open one current work from a verified shelf of this same authorized snapshot."""
    from validate import check, within
    item = next((item for item in shelf['items'] if item['id'] == ident), None)
    if item is None or ident in shelf['stale_ids']:
        raise ValueError('missing or stale work')
    path = within(Path(root), object_path(manifest, ident))
    work = _read_exact(path, item, max_bytes)
    check('object', work)
    fields = ('id', 'title', 'status', 'revision', 'tags')
    if (work['type'] != 'work' or any(work.get(k) != item.get(k) for k in fields)
            or work['data'].get('shelf') != item.get('shelf')):
        raise ValueError('work does not match shelf')
    return work


def verify_shelves(root, manifest, entries):
    declared = {(d['collection'], d['view']): d for d in check_descriptors(manifest)}
    if not declared:
        return
    for expected in render_shelves(entries):
        d = declared.pop((expected['collection'], expected['view']), None)
        if d and _read_shelf(root, manifest, d) != expected:
            raise ValueError('stale or inconsistent shelf')
    if declared:
        raise ValueError('unknown or unavailable shelf view')

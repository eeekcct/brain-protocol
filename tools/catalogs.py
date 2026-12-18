"""Optional, snapshot-scoped materialization of a named objects projection."""
from hashlib import sha256
from pathlib import Path
from unicodedata import normalize

from projections import object_projection, DEFAULT_SELECT
from storage import check_layout, object_path
from view_resolver import dependency_check

MAX_CATALOG_BYTES = 512 * 1024


def row_fields(obj, select):
    fields = {'id', 'type', 'title', 'revision', 'status', 'tags', 'aliases', 'summary'}
    fields.update(set(select) - {'classifications', 'shelf'})
    row = {k: obj[k] for k in fields if k in obj}
    if obj['type'] == 'work' and 'shelf' in obj['data']:
        row['shelf'] = obj['data']['shelf']
    covers = [dict(path=f['path'], media_type=f['media_type']) for f in obj.get('content', [])
              if f['role'] == 'cover' and f['media_type'].startswith('image/')]
    if covers:
        row['covers'] = covers
    return row


def projection_result(catalog):
    """Restore the exact named result from a verified, unfiltered catalog."""
    items = [dict(id=row['id'], **{k: row.get(k) for k in catalog['select']})
             for row in catalog['items']]
    result = dict(kind='objects', source=dict(object=catalog['collection'], revision=catalog['revision']),
                  matched=catalog['matched'], returned=len(items), items=items,
                  stale_ids=catalog['stale_ids'])
    if 'groups' in catalog:
        result['groups'] = [dict(key=g['key'], ids=g['ids']) for g in catalog['groups']]
    return result


def filter_catalog(catalog, query='', *, tags_all=(), types=(), entity_kinds=(), entries=None):
    """Example local search. Preserve original coverage and return a separate subset."""
    words = normalize('NFKC', query).lower().split()
    tags = set(tags_all)
    allowed = set(types)
    kinds = set(entity_kinds)
    if kinds:
        from entity_graph import ENTITY, profile
        if entries is None:
            raise ValueError('entity kind filtering requires the verified index for this snapshot')

    def matches(row):
        if kinds:
            # Catalog rows omit profiles. Join only to the caller's verified
            # index, never to tags or objects fetched from a later snapshot.
            entry = entries.get(row['id'])
            if (entry is None or entry['sha256'] != row['sha256'] or entry['size'] != row['size']
                    or entry['metadata']['id'] != row['id'] or entry['metadata']['revision'] != row['revision']):
                raise ValueError('catalog and entity index disagree')
            if profile(entry['metadata'], ENTITY).get('kind') not in kinds:
                return False
        labels = row.get('tags', [])
        fields = [row['title'], row['id'], row['type'], row.get('summary', ''),
                  *labels, *row.get('aliases', [])]
        text = normalize('NFKC', ' '.join(fields)).lower()
        return ((not allowed or row['type'] in allowed) and tags.issubset(labels)
                and all(word in text for word in words))

    items = [row for row in catalog['items'] if matches(row)]
    ids = {row['id'] for row in items}
    result = dict(items=items, limited=catalog['limited'],
                  stale_ids=[i for i in catalog['stale_ids'] if i in ids])
    if 'groups' in catalog:
        result['group_by'] = catalog['group_by']
        result['groups'] = [dict(g, ids=members) for g in catalog['groups']
                            if (members := [i for i in g['ids'] if i in ids])]
    return result


def render_catalogs(entries, requested=None):
    """Generate from validated metadata. No view lookup or presentation defaults."""
    objects = {key: value['metadata'] for key, value in entries.items()}
    raw = objects.__getitem__
    current = dependency_check(raw)

    def get(ident):
        obj = raw(ident)
        return raw(obj['target']) if obj['type'] == 'redirect' else obj

    from taxonomy import Taxonomy
    taxonomy = None
    for key in sorted(objects):
        coll = objects[key]
        if coll['type'] != 'collection' or coll['status'] != 'active' or not current(coll):
            continue
        for p in coll['data'].get('projections', []):
            if p['kind'] != 'objects' or (requested is not None and (key, p['id']) not in requested):
                continue
            if taxonomy is None:
                taxonomy = Taxonomy(objects, get)
            result = object_projection(coll, p, get, raw, current, objects, taxonomy=taxonomy)
            select = p.get('select', DEFAULT_SELECT)
            rows = []
            for item in result['items']:
                entry = entries[item['id']]
                row = row_fields(entry['metadata'], select)
                if 'classifications' in item:
                    row['classifications'] = item['classifications']
                rows.append(dict(row, size=entry['size'], sha256=entry['sha256']))
            catalog = dict(version=1, collection=key, revision=coll['revision'], projection=p['id'],
                           select=select, items=rows, matched=result['matched'],
                           limited=result['matched'] > result['returned'], stale_ids=result['stale_ids'])
            if 'groups' in result:
                catalog.update(group_by=p['group_by'], groups=result['groups'])
                if p['group_by'] == 'category':
                    for group in catalog['groups']:
                        if group['key'] is not None:
                            category = objects[group['key']]
                            group.update(title=category['title'], status=category['status'])
            yield catalog


def check_descriptors(manifest):
    from validate import unique
    index = manifest.get('index', {})
    catalogs = index.get('catalogs', [])
    unique([(d['collection'], d['projection']) for d in catalogs], 'catalog identity')
    unique([d['path'] for d in catalogs + index.get('shards', [])], 'index path')
    ids = set(manifest['objects'])
    if ids & set(manifest.get('tombstones', [])):
        raise ValueError('live/tombstone overlap')
    if any(d['collection'] not in ids for d in catalogs):
        raise ValueError('unlisted catalog collection')
    return catalogs


def _read_exact(path, descriptor, cap):
    from validate import decode
    size = descriptor['size']
    if size > cap or path.stat().st_size != size:
        raise ValueError('declared size mismatch or read budget exceeded')
    data = path.read_bytes()
    if len(data) != size or sha256(data).hexdigest() != descriptor['sha256']:
        raise ValueError('digest mismatch')
    return decode(data)


def _read_catalog(root, manifest, d):
    from validate import check, within, unique
    catalog = _read_exact(within(root, d['path']), d, MAX_CATALOG_BYTES)
    check('catalog', catalog)
    if any(catalog[k] != d[k] for k in ('collection', 'projection')) or len(catalog['items']) != d['count']:
        raise ValueError('catalog descriptor mismatch')
    ids = [item['id'] for item in catalog['items']]
    unique(ids, 'catalog member')
    members = set(ids)
    listed = set(manifest['objects'])
    stale = set(catalog['stale_ids'])
    if (not members <= listed or catalog['collection'] in members
            or not len(ids) <= catalog['matched'] < len(listed)
            or catalog['limited'] != (catalog['matched'] > len(ids))
            or [i for i in ids if i in stale] != catalog['stale_ids']):
        raise ValueError('invalid catalog coverage')
    rows = {r['id']: r for r in catalog['items']}
    for row in rows.values():
        if ('classifications' in catalog['select']) != ('classifications' in row):
            raise ValueError('missing or extra classifications')
        categories = row.get('classifications', [])
        if not set(categories) <= listed or categories != sorted(categories):
            raise ValueError('invalid classifications')
        if row['type'] != 'work' and 'shelf' in row:
            raise ValueError('shelf requires work')
        for field in ('scope', 'temporal'):
            if field in row and field not in catalog['select']:
                raise ValueError('unexpected catalog field')
        for field in ('created_at', 'updated_at'):
            if (field in row) != (field in catalog['select']):
                raise ValueError('missing or extra timestamp')
    groups = catalog.get('groups', [])
    keys = [g['key'] for g in groups]
    unique(keys, 'catalog group')
    if keys != sorted(keys, key=lambda k: (k is None, k or '')):
        raise ValueError('unordered catalog groups')
    order = {key: pos for pos, key in enumerate(ids)}
    grouped = set()
    by = catalog.get('group_by')
    for group in groups:
        key = group['key']
        if by == 'category' and key is not None:
            if key not in listed or 'title' not in group or 'status' not in group:
                raise ValueError('missing catalog category')
        elif 'title' in group or 'status' in group:
            raise ValueError('unexpected category metadata')
        group_ids = group['ids']
        if (not members.issuperset(group_ids) or group_ids != sorted(group_ids, key=order.get)
                or ((by != 'category' or key is None) and grouped.intersection(group_ids))
                or (by != 'category' and any(rows[i].get(by) != key for i in group_ids))):
            raise ValueError('invalid catalog group')
        grouped.update(group_ids)
    if 'groups' in catalog and grouped != members:
        raise ValueError('incomplete catalog groups')
    if by == 'category' and 'classifications' in catalog['select']:
        expected = {}
        for row in rows.values():
            for key in row['classifications'] or [None]:
                expected.setdefault(key, []).append(row['id'])
        if expected != {g['key']: g['ids'] for g in groups}:
            raise ValueError('inconsistent catalog classifications')
    return catalog


def read_catalog(root, manifest, collection, projection):
    """Given the pinned manifest, read only the selected catalog. None means absent."""
    from validate import check
    check('manifest', manifest)
    check_layout(manifest)
    for d in check_descriptors(manifest):
        if (d['collection'], d['projection']) == (collection, projection):
            return _read_catalog(Path(root), manifest, d)
    return None


def read_object(root, manifest, catalog, ident, max_bytes=512*1024):
    """Open a current object in the same pinned, authorized snapshot."""
    from validate import check, within
    item = next((row for row in catalog['items'] if row['id'] == ident), None)
    if item is None or ident in catalog['stale_ids']:
        raise ValueError('missing or stale object')
    obj = _read_exact(within(Path(root), object_path(manifest, ident)), item, max_bytes)
    check('object', obj)
    # Resolved classifications can depend on redirects outside this catalog.
    if obj['type'] != item['type'] or row_fields(obj, catalog['select']) != {
            k: v for k, v in item.items() if k not in ('sha256', 'size', 'classifications')}:
        raise ValueError('object does not match catalog')
    return obj


def verify_catalogs(root, manifest, entries):
    declared = {(d['collection'], d['projection']): d for d in check_descriptors(manifest)}
    if not declared:
        return
    for expected in render_catalogs(entries, declared):
        d = declared.pop((expected['collection'], expected['projection']))
        if _read_catalog(root, manifest, d) != expected:
            raise ValueError('stale or inconsistent catalog')
    if declared:
        raise ValueError('unknown or unavailable catalog projection')

"""Build and read a bounded, exact bookshelf result for a single snapshot."""
from hashlib import sha256
from pathlib import Path
from unicodedata import normalize

from projections import find_projection, object_projection
from storage import check_layout, object_path
from view_resolver import dependency_check

MAX_SHELF_BYTES = 512 * 1024


def display_fields(work):
    fields = ('id', 'title', 'revision', 'status', 'tags', 'aliases', 'summary')
    row = {k: work[k] for k in fields if k in work}
    if 'shelf' in work['data']:
        row['shelf'] = work['data']['shelf']
    covers = [dict(path=f['path'], media_type=f['media_type']) for f in work.get('content', [])
              if f['role'] == 'cover' and f['media_type'].startswith('image/')]
    if covers:
        row['covers'] = covers
    return row


def filter_shelf(shelf, query='', *, tags_all=()):
    """Narrow this view only. Keep the global order, groups and coverage."""
    words = normalize('NFKC', query).lower().split()
    tags = set(tags_all)

    def matches(row):
        labels = row.get('tags', [])
        fields = [row['title'], row['id'], 'work', row.get('summary', ''),
                  *labels, *row.get('aliases', [])]
        text = normalize('NFKC', ' '.join(fields)).lower()
        return tags.issubset(labels) and all(word in text for word in words)

    items = [row for row in shelf['items'] if matches(row)]
    ids = {row['id'] for row in items}
    result = dict(shelf, items=items, stale_ids=[i for i in shelf['stale_ids'] if i in ids])
    if 'groups' in shelf:
        result['groups'] = [dict(g, ids=members) for g in shelf['groups']
                            if (members := [i for i in g['ids'] if i in ids])]
    return result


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
                row = display_fields(work)
                rows.append(dict(row, size=entry['size'], sha256=entry['sha256']))
            ids = {r['id'] for r in rows}
            shelf = dict(version=1, collection=key, view=view['id'], items=rows,
                         limited=result['matched'] > result['returned'],
                         stale_ids=[i for i in result['stale_ids'] if i in ids])
            if 'groups' in result:
                shelf['group_by'] = projection['group_by']
                shelf['groups'] = []
                for group in result['groups']:
                    members = [i for i in group['ids'] if i in ids]
                    if members:
                        record = dict(key=group['key'], ids=members)
                        if shelf['group_by'] == 'category' and group['key'] is not None:
                            category = objects[group['key']]
                            record.update(title=category['title'], status=category['status'])
                        shelf['groups'].append(record)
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
    groups = shelf.get('groups', [])
    unique([g['key'] for g in groups], 'shelf group')
    order = {key: pos for pos, key in enumerate(ids)}
    grouped = set()
    category = shelf.get('group_by') == 'category'
    listed = set(manifest['objects'])
    for group in groups:
        key = group['key']
        if category and key is not None:
            if key not in listed or 'title' not in group or 'status' not in group:
                raise ValueError('missing shelf category')
        elif 'title' in group or 'status' in group:
            raise ValueError('unexpected category metadata')
        group_ids = group['ids']
        if (not members.issuperset(group_ids) or group_ids != sorted(group_ids, key=order.get)
                or (not category and grouped.intersection(group_ids))):
            raise ValueError('invalid shelf group')
        grouped.update(group_ids)
    if 'groups' in shelf and grouped != members:
        raise ValueError('incomplete shelf groups')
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
    if work['type'] != 'work' or display_fields(work) != {
            k: v for k, v in item.items() if k not in ('sha256', 'size')}:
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

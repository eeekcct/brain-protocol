"""Immutable radix maps and counted sequences for one pinned Brain snapshot."""
from collections import defaultdict
from pathlib import Path
import re

from build_index import digest, encoded
from validate import check, decode, within

MAX_BYTES = 512 * 1024
TARGET = 32 * 1024
MAPS = {'adjacency', 'members', 'catalogs', 'retry', 'settled'}


def key(kind, item):
    if kind in ('members', 'adjacency'):
        return item['id']
    if kind == 'catalogs':
        return item['collection'] + '/' + item['projection']
    return item['key'] + item['digest']


def route(value):
    return digest(value.encode('utf-8'))


def weight(kind, item):
    count = item['rows'] if kind == 'parts' else 1
    if type(count) is not int or count < 0:
        raise ValueError('invalid record weight')
    return count


def ref_count(ref):
    if (not isinstance(ref, dict) or set(ref) != {'size', 'sha256', 'count'}
            or type(ref['size']) is not int or not 0 < ref['size'] <= MAX_BYTES
            or type(ref['count']) is not int or not 0 <= ref['count'] < 2**53
            or not isinstance(ref['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', ref['sha256'])):
        raise ValueError('invalid page reference')
    return ref['count']


def page_path(sha):
    return f'_pages/{sha[:2]}/{sha}.json'


def verified(root, path, ref):
    file = within(root, path)
    if file.stat().st_size != ref['size']:
        raise ValueError('size mismatch: ' + path)
    data = file.read_bytes()
    if digest(data) != ref['sha256']:
        raise ValueError('digest mismatch: ' + path)
    return decode(data)


class Store:
    def __init__(self, root):
        self.root = Path(root)
        self.visited = set()

    def check_namespace(self):
        # Unpacking preserves older unreachable pages. Accept only intact page storage.
        base = self.root / '_pages'
        if not base.exists() and not base.is_symlink():
            return
        if base.is_symlink() or not base.is_dir() or not any(base.iterdir()):
            raise ValueError('occupied page namespace')
        for folder in base.iterdir():
            if (folder.is_symlink() or not folder.is_dir() or not re.fullmatch('[0-9a-f]{2}', folder.name)
                    or not any(folder.iterdir())):
                raise ValueError('occupied page namespace')
            for file in folder.iterdir():
                if (file.is_symlink() or not file.is_file() or file.stat().st_size > MAX_BYTES
                        or not re.fullmatch('[0-9a-f]{64}[.]json', file.name)):
                    raise ValueError('occupied page namespace')
                blob = file.read_bytes()
                if page_path(digest(blob)) != file.relative_to(self.root).as_posix():
                    raise ValueError('existing page digest mismatch')
                check('page', decode(blob))

    def _put(self, kind, count, **body):
        data = encoded(dict(kind=kind, **body))
        sha = digest(data)
        ref = dict(sha256=sha, size=len(data), count=count)
        ref_count(ref)
        path = self.root / page_path(sha)
        path.parent.mkdir(exist_ok=True, parents=True)
        if path.exists():
            existing = within(self.root, page_path(sha))
            if existing.stat().st_size != len(data) or existing.read_bytes() != data:
                raise ValueError('existing page bytes differ: ' + page_path(sha))
        else:
            with path.open('xb') as file:
                file.write(data)
        return ref

    def mapping(self, kind, items, depth=0):
        """Split only the overflowing SHA-256 prefix. No ordinal keys."""
        if len(items) <= 128:
            items.sort(key=lambda x: key(kind, x))
            size = len(encoded(dict(kind=kind, items=items)))
            if size <= TARGET or len(items) <= 1:
                return self._put(kind, len(items), items=items)
        if depth == 64:
            raise ValueError('unsplittable map')
        buckets = defaultdict(list)
        for item in items:
            buckets[route(key(kind, item))[depth]].append(item)
        children = {k: self.mapping(kind, group, depth + 1) for k, group in buckets.items()}
        return self._put(kind, len(items), children=children)

    def update(self, kind, ref, changes):
        """Copy on write in a staged store. None deletes a key. Keep the prior root intact."""
        if kind not in MAPS or any(v is not None and key(kind, v) != k for k, v in changes.items()):
            raise ValueError('invalid map edit')

        def apply(ref, edits, prefix):
            node = self._read(kind, ref, prefix) if ref else {'items': []}
            if 'items' in node:
                items = {key(kind, x): x for x in node['items']}
                items.update(edits)
                return self.mapping(kind, [x for x in items.values() if x is not None], len(prefix))
            buckets = defaultdict(dict)
            for k, v in edits.items():
                if len(prefix) == 64:
                    raise ValueError('radix depth exceeded')
                buckets[route(k)[len(prefix)]][k] = v
            children = node['children']
            for digit, bucket in buckets.items():
                child = apply(children.get(digit), bucket, prefix + digit)
                if child['count']:
                    children[digit] = child
                else:
                    children.pop(digit, None)
            if not children:
                return self.mapping(kind, [])
            return self._put(kind, sum(map(ref_count, children.values())), children=children)

        return apply(ref, changes, '')

    def sequence(self, kind, items):
        """Stable cut points limit churn when an earlier row is inserted."""
        leaves = []
        batch, size = [], 0

        def flush():
            leaves.append(self._put(kind, sum(weight(kind, i) for i in batch), items=batch))

        for item in items:
            length = len(encoded(item))
            if batch and (size + length > TARGET or len(batch) == 128):
                flush()
                batch, size = [], 0
            batch.append(item)
            size += length
            anchor = (item['id'] if kind == 'edges' else
                      item['path'] if kind == 'parts' else item['row']['id'])
            if len(batch) >= 16 and int(route(anchor)[:2], 16) < 4:
                flush()
                batch, size = [], 0
        if batch or not leaves:
            flush()
        while len(leaves) > 1:
            groups = (leaves[i:i+64] for i in range(0, len(leaves), 64))
            leaves = [self._put(kind, sum(map(ref_count, g)), children=g) for g in groups]
        return leaves[0]

    def _read(self, kind, ref, prefix):
        count = ref_count(ref)
        if len(prefix) > 64:
            raise ValueError('page depth exceeded')
        path = page_path(ref['sha256'])
        node = verified(self.root, path, ref)
        self.visited.add(path)
        check('page', node)
        if node['kind'] != kind:
            raise ValueError('wrong page kind')
        if 'items' in node:
            items = node['items']
            if kind in MAPS:
                keys = [key(kind, item) for item in items]
                if keys != sorted(set(keys)) or any(not route(k).startswith(prefix) for k in keys):
                    raise ValueError('duplicate, unsorted or misrouted key')
            actual = sum(weight(kind, item) for item in items)
        else:
            children = node['children']
            if kind in MAPS:
                children = children.values()
            actual = sum(map(ref_count, children))
        if count != actual:
            raise ValueError('page count mismatch')
        return node

    def get(self, kind, ref, ident):
        path, prefix = route(ident), ''
        while ref is not None:
            node = self._read(kind, ref, prefix)
            if 'items' in node:
                return next((x for x in node['items'] if key(kind, x) == ident), None)
            if len(prefix) == len(path):
                raise ValueError('radix depth exceeded')
            digit = path[len(prefix)]
            prefix += digit
            ref = node['children'].get(digit)
        return None

    def scan(self, kind, ref, window=None):
        """Full scans include zero-row parts. Windows return absolute starts."""
        def intersects(start, count):
            return window is None or (count and start < window[1] and start + count > window[0])

        def visit(ref, prefix, pos):
            node = self._read(kind, ref, prefix)
            if 'items' in node:
                for item in node['items']:
                    count = weight(kind, item)
                    if intersects(pos, count):
                        yield pos, item
                    pos += count
            else:
                children = node['children']
                pairs = children.items() if kind in MAPS else (('-', r) for r in children)
                for digit, child in pairs:
                    count = ref_count(child)
                    if intersects(pos, count):
                        yield from visit(child, prefix + digit, pos)
                    pos += count
        yield from visit(ref, '', 0)

    def all(self, kind, ref):
        return [item for _, item in self.scan(kind, ref)]

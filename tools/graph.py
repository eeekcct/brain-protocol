"""Bounded traversal and a disposable, scope-specific adjacency index."""
import argparse
from collections import deque
from pathlib import Path

from build_index import digest, encoded
from entity_graph import require
from exact import dumps
from neighborhood import Neighborhood
from page_tree import Store, ref_count
from validate import decode, within, check


class Memory:
    """Reference ordering for a fully authorized Neighborhood."""
    def __init__(self, graph):
        self.graph = graph

    def resolve(self, ident):
        obj = self.graph.resolve(ident)
        require(obj['status'] == 'active' and self.graph.current(obj), 'unavailable graph target')
        return obj['id']

    def rows(self, ident, side):
        g = self.graph
        for _, labels, obj in sorted(g.neighbors(ident, side, (), ()), key=lambda r: r[2]['id']):
            row = dict(id=obj['id'], roles=sorted(labels))
            qualified = g.qualified_roles(ident, side, obj['id'], labels)
            if qualified:
                row['qualified_roles'] = qualified
            yield row

    def records(self):
        for ident, obj in self.graph.objects.items():
            canonical = self.graph.resolve(ident)
            if canonical['status'] != 'active' or not self.graph.current(canonical):
                continue
            if obj['type'] == 'redirect':
                yield dict(id=ident, target=canonical['id'])
            else:
                yield {'id': ident, **{side: list(self.rows(ident, side)) for side in ('out', 'in')}}


def build_graph(root, destination, *, scope):
    """Publish the descriptor last. The input is a pinned, validated publication."""
    root, dest = Path(root).resolve(), Path(destination).resolve()
    require(root != dest and root not in dest.parents, 'keep the graph index outside the Brain')
    blob = within(root, 'brain.json').read_bytes()
    manifest = decode(blob)
    require('pages' in manifest or 'index' in manifest, 'a digest-bound directory is required')
    memory = Memory(Neighborhood(root, scope=scope))
    dest.mkdir(parents=True, exist_ok=False)
    store = Store(dest)
    items = []
    for entry in memory.records():
        if 'target' not in entry:
            for side in ('out', 'in'):
                rows = entry[side]
                if len(rows) > 16 or len(encoded(rows)) > 4096:
                    entry[side] = store.sequence('edges', rows)
        items.append(entry)
    descriptor = dict(version=1, brain=manifest['id'], scope=scope, manifest_sha256=digest(blob),
                      root=store.mapping('adjacency', items))
    check('graph-index', descriptor)
    require(blob == within(root, 'brain.json').read_bytes(), 'snapshot changed')
    data = encoded(descriptor)
    require(len(data) <= 524288, 'oversized graph descriptor')
    with (dest / 'graph-index.json').open('xb') as f:
        f.write(data)
    return digest(data)


class GraphIndex:
    """A trusted descriptor hash is supplied by the caller, never by the bundle."""
    def __init__(self, root, directory, *, scope, sha256):
        file = within(Path(directory), 'graph-index.json')
        require(file.stat().st_size <= 524288, 'oversized graph descriptor')
        data = file.read_bytes()
        require(digest(data) == sha256, 'untrusted graph descriptor')
        d = decode(data)
        check('graph-index', d)
        blob = within(Path(root), 'brain.json').read_bytes()
        require(d['manifest_sha256'] == digest(blob) and d['scope'] == scope
                and d['brain'] == decode(blob)['id'], 'graph snapshot or scope mismatch')
        self.store, self.root = Store(directory), d['root']
        self.graph_root = Path(root)
        self.scope = scope

    def entry(self, ident):
        entry = self.store.get('adjacency', self.root, ident)
        require(entry is not None, 'unavailable graph target')
        return entry

    def resolve(self, ident):
        entry = self.entry(ident)
        if 'target' in entry:
            entry = self.entry(entry['target'])
        require('target' not in entry, 'redirect chain')
        return entry['id']

    def _rows(self, entry, side, start=0, stop=None):
        rows = entry[side]
        if isinstance(rows, list):
            require(len(rows) <= 16, 'oversized inline adjacency')
            yield from rows[start:stop]
        else:
            window = None if stop is None else (start, stop)
            for _, item in self.store.scan('edges', rows, window):
                yield item

    def rows(self, ident, side):
        return self._rows(self.entry(ident), side)

    def window(self, ident, side, offset=0, limit=20):
        require(side in ('in', 'out') and type(offset) is int and offset >= 0
                and type(limit) is int and 1 <= limit <= 100, 'invalid adjacency window')
        entry = self.entry(self.resolve(ident))
        group = entry[side]
        total = len(group) if isinstance(group, list) else ref_count(group)
        end = offset + limit
        return dict(id=entry['id'], direction=side, total=total,
                    items=list(self._rows(entry, side, offset, end)),
                    next_offset=end if end < total else None)

    def verify(self):
        """Full publication check independent of page partition choices."""
        expected = Memory(Neighborhood(self.graph_root, scope=self.scope))
        actual = {row['id']: row for row in self.store.all('adjacency', self.root)}
        for record in expected.records():
            entry = actual.pop(record['id'], None)
            require(entry is not None, 'missing graph member')
            if 'target' not in entry:
                for side in ('in', 'out'):
                    entry[side] = list(self._rows(entry, side))
            require(entry == record, 'inconsistent adjacency')
        require(not actual, 'extra graph members')


def traverse(graph, start, *, goal=None, depth=2, direction='both', roles=(),
             max_nodes=1000, max_edges=10000):
    """Breadth first. Only caller-selected directions and roles can extend a path."""
    require(type(depth) is int and 0 <= depth <= 32, 'invalid depth')
    require(direction in ('in', 'out', 'both'), 'invalid direction')
    require(type(max_nodes) is int and 1 <= max_nodes <= 100000 and
            type(max_edges) is int and 1 <= max_edges <= 1000000, 'invalid budget')
    start = graph.resolve(start)
    goal = graph.resolve(goal) if goal is not None else None
    roles = set(roles)
    sides = ('out', 'in') if direction == 'both' else (direction,)
    queue = deque([(start, 0)])
    seen = {start: None}
    scanned = 0

    def finish(complete):
        result = dict(start=start, coverage='complete' if complete else 'partial', scanned=scanned)
        if goal is None:
            result['items'] = [item for item in seen.values() if item]
        elif goal in seen:
            path, ident = [], goal
            while ident != start:
                step = seen[ident]
                path.append(step)
                ident = step['via']
            result['path'] = path[::-1]
        elif complete:
            result['path'] = None
        return result

    if start == goal:
        return finish(True)
    while queue:
        focus, distance = queue.popleft()
        if distance == depth:
            continue
        for side in sides:
            for row in graph.rows(focus, side):
                if scanned >= max_edges:
                    return finish(False)
                scanned += 1
                other = row['id']
                if other in seen or (roles and roles.isdisjoint(row['roles'])):
                    continue
                if len(seen) >= max_nodes:
                    return finish(False)
                seen[other] = dict(row, via=focus, direction=side, depth=distance + 1)
                if other == goal:
                    return finish(True)
                queue.append((other, distance + 1))
    return finish(True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='cmd', required=True)
    for cmd in ('build', 'verify', 'window', 'search'):
        p = commands.add_parser(cmd)
        p.add_argument('root')
        p.add_argument('--scope', default='local')
        p.add_argument('--index', required=cmd != 'search')
        if cmd != 'build':
            p.add_argument('--digest', required=cmd != 'search')
        if cmd in ('search', 'window'):
            p.add_argument('start')
            p.add_argument('--direction', choices=['out', 'in', 'both'] if cmd == 'search'
                           else ['out', 'in'], default='both' if cmd == 'search' else 'in')
        if cmd == 'search':
            p.add_argument('--goal')
            p.add_argument('--depth', type=int, default=2)
            p.add_argument('--role', action='append', default=[])
            p.add_argument('--max-nodes', type=int, default=1000)
            p.add_argument('--max-edges', type=int, default=10000)
        if cmd == 'window':
            p.add_argument('--offset', type=int, default=0)
            p.add_argument('--limit', type=int, default=20)
    args = vars(parser.parse_args())
    cmd, root, directory, scope = (args.pop(k) for k in ('cmd', 'root', 'index', 'scope'))
    if cmd == 'build':
        print(build_graph(root, directory, scope=scope))
        return
    pin = args.pop('digest')
    if bool(directory) != bool(pin):
        parser.error('--index and --digest must be used together')
    graph = (GraphIndex(root, directory, scope=scope, sha256=pin) if directory
             else Memory(Neighborhood(root, scope=scope)))
    if cmd == 'verify':
        graph.verify()
        print('PASS')
    elif cmd == 'window':
        print(dumps(graph.window(args['start'], args['direction'], args['offset'], args['limit'])))
    else:
        args['roles'] = args.pop('role')
        print(dumps(traverse(graph, **args)))


if __name__ == '__main__':
    main()

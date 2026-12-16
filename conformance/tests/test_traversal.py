import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_index import build, digest, encoded
from graph import GraphIndex, Memory, build_graph, traverse
from neighborhood import Neighborhood
from page_tree import page_path
from paged import convert
from validate import load


class Traversal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'source'
        self.dest = self.base / 'index'
        shutil.copytree(ROOT / 'examples/linked-graph', self.root)

    def indexed(self):
        build(self.root)
        self.pin = build_graph(self.root, self.dest, scope='owner')
        return GraphIndex(self.root, self.dest, scope='owner', sha256=self.pin)

    def test_paths_and_windows_across_bindings(self):
        mem = Memory(Neighborhood(self.root))
        packed = self.base / 'packed'
        convert(self.root, packed)
        flat = self.indexed()
        pin = build_graph(packed, self.base / 'other', scope='reader')
        paged = GraphIndex(packed, self.base / 'other', scope='reader', sha256=pin)
        expected = traverse(mem, 'studio', goal='lin')
        self.assertEqual([r['id'] for r in expected['path']], ['tide', 'lin'])
        for graph in (flat, paged):
            graph.verify()
            self.assertEqual(traverse(graph, 'studio', goal='lin'), expected)
            self.assertIsNone(traverse(graph, 'studio', goal='lin', direction='out')['path'])
            self.assertIsNone(traverse(graph, 'studio', goal='lin', depth=1)['path'])
            self.assertEqual(traverse(graph, 'lin', goal='lin')['path'], [])
            self.assertEqual(traverse(graph, 'language', roles=['brain:uses'])['items'],
                [dict(id='editor', via='language', roles=['brain:uses'], depth=1,
                      direction='in', qualified_roles=['brain:uses'])])
            self.assertEqual(graph.window('tide', 'in', 1, 1)['items'][0]['id'], 'story')
            self.assertEqual(graph.window('tide', 'in', 2, 1)['next_offset'], None)
            self.assertEqual(traverse(graph, 'tide', depth=10), traverse(mem, 'tide', depth=10))

    def test_budget_and_cycles(self):
        graph = self.indexed()
        self.assertEqual(len(traverse(graph, 'story', depth=32)['items']), 3)
        for kwargs in [dict(max_nodes=1), dict(max_edges=1)]:
            res = traverse(graph, 'studio', goal='lin', **kwargs)
            self.assertEqual(res['coverage'], 'partial')
            self.assertNotIn('path', res)
        for kwargs in [dict(depth=33), dict(depth=True), dict(direction='sideways'), dict(max_nodes=0)]:
            with self.assertRaises(ValueError):
                traverse(graph, 'studio', **kwargs)
        with self.assertRaises(ValueError):
            traverse(graph, 'missing')

    def test_scope_snapshot_and_corrupt_page(self):
        graph = self.indexed()
        for scope, pin in [('reader', self.pin), ('owner', '0'*64)]:
            with self.assertRaises(ValueError):
                GraphIndex(self.root, self.dest, scope=scope, sha256=pin)
        page = self.dest / page_path(graph.root['sha256'])
        page.write_bytes(b'{}')
        with self.assertRaises(ValueError):
            graph.window('editor', 'out')
        with (self.root / 'brain.json').open('ab') as f:
            f.write(b' ')
        with self.assertRaises(ValueError):
            GraphIndex(self.root, self.dest, scope='owner', sha256=self.pin)

    def test_reverse_window_skips_unrelated_pages_and_handles_redirects(self):
        manifest = load(self.root / 'brain.json')
        def add(obj):
            p = self.root / 'objects' / obj['id'] / 'object.json'
            p.parent.mkdir()
            p.write_bytes(encoded(obj))
            manifest['objects'].append(obj['id'])
        add(dict(type='redirect', id='alias', target='language', revision=1))
        template = load(self.root / 'objects/manual/object.json')
        for i in range(320):
            add(dict(template, id=f'book-{i:03}', relations=[dict(type='brain:about', target='alias')]))
        add(dict(template, id='old', status='archived'))
        (self.root / 'brain.json').write_bytes(encoded(manifest))
        graph = self.indexed()
        with patch('graph.Neighborhood', side_effect=AssertionError('eager read')):
            result = graph.window('alias', 'in', 310, 5)
        self.assertEqual(result['total'], 322)
        self.assertEqual(result['items'][0]['id'], 'book-310')
        partial = len(graph.store.visited)
        graph.verify()
        self.assertGreater(len(graph.store.visited), partial)
        with self.assertRaises(ValueError):
            graph.resolve('old')

    def test_full_check_rejects_well_hashed_but_incomplete_index(self):
        graph = self.indexed()
        descriptor = load(self.dest / 'graph-index.json')
        descriptor['root'] = graph.store.mapping('adjacency', [])
        blob = encoded(descriptor)
        (self.dest / 'graph-index.json').write_bytes(blob)
        with self.assertRaisesRegex(ValueError, 'missing graph member'):
            GraphIndex(self.root, self.dest, scope='owner', sha256=digest(blob)).verify()

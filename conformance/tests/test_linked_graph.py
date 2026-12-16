import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))

from build_index import build
from entity_graph import TYPED
from neighborhood import Neighborhood
from validate import compare, load, validate


class LinkedGraph(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'source'
        shutil.copytree(ROOT / 'examples/linked-graph', self.root)

    def edit(self, ident, change):
        p = self.root / ('objects/' + ident + '/object.json' if ident else 'brain.json')
        obj = load(p)
        change(obj)
        p.write_text(json.dumps(obj), encoding='utf-8')

    def test_semantic_roles(self):
        validate(self.root)
        build(self.root)
        graph = Neighborhood(self.root)
        rows = graph.query('tide')['items']
        self.assertEqual({x['id']: x['roles'] for x in rows}, {
            'lin': ['brain:character-of'], 'story': ['brain:based-on'], 'studio': ['brain:lists']})
        self.assertEqual(graph.query('language', roles=['brain:uses'])['items'][0]['id'], 'editor')
        self.edit('story', lambda o: o['relations'][0].update(target='studio'))
        with self.assertRaisesRegex(ValueError, 'brain:lead'):
            validate(self.root)

    def test_no_implicit_reinterpretation(self):
        self.edit(None, lambda m: m['required_features'].remove(TYPED))
        validate(self.root)
        old = self.base / 'old'
        shutil.copytree(self.root, old)
        self.edit(None, lambda m: m['required_features'].append(TYPED))
        with self.assertRaisesRegex(ValueError, 'opaque relation'):
            compare(old, self.root)
        self.edit(None, lambda m: m['required_features'].remove('brain:entity-graph-v1'))
        with self.assertRaises((ValidationError, ValueError)):
            validate(self.root)

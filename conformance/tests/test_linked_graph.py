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
from running import running_usage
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
        self.edit(None, lambda m: m['required_features'].remove('brain:creative-works-v1'))
        self.edit(None, lambda m: m['required_features'].remove(TYPED))
        validate(self.root)
        old = self.base / 'old'
        shutil.copytree(self.root, old)
        self.edit(None, lambda m: m['required_features'].extend([TYPED, 'brain:creative-works-v1']))
        with self.assertRaisesRegex(ValueError, 'opaque relation'):
            compare(old, self.root)
        self.edit(None, lambda m: m['required_features'].remove('brain:entity-graph-v1'))
        with self.assertRaises((ValidationError, ValueError)):
            validate(self.root)

    def test_opaque_edge_preserves_its_evidence(self):
        self.edit(None, lambda m: m['required_features'].remove('brain:creative-works-v1'))
        self.edit(None, lambda m: m['required_features'].remove(TYPED))
        old = self.base / 'old'
        shutil.copytree(self.root, old)
        self.edit('editor', lambda o: o['relations'][0].pop('evidence'))
        self.edit('editor', lambda o: o.update(revision=2))
        with self.assertRaisesRegex(ValueError, 'opaque relation'):
            compare(old, self.root)

    def test_qualified_lookups_and_redaction(self):
        from paged import convert
        packed = self.base / 'paged'
        convert(self.root, packed)
        flat = Neighborhood(self.root)
        build(self.root)
        indexed = Neighborhood(self.root)
        self.assertEqual(indexed.objects['editor']['relations'][0], {
            'type': 'brain:uses', 'target': 'language', 'qualified': True})
        for graph in (flat, indexed, Neighborhood(packed)):
            row = graph.query('language', roles=['brain:uses'])['items'][0]
            self.assertEqual(row['qualified_roles'], ['brain:uses'])
            self.assertNotIn('compiler', str(row))
            fetch = lambda at: graph.edge('editor', 'brain:uses', 'language', at=at)
            self.assertTrue(fetch('2025-01-01T09:00:00+09:00')['in_interval'])
            self.assertFalse(fetch('2026-01-01T00:00:00Z')['in_interval'])
            self.assertEqual(fetch('2025-01-01T00:00:00Z')['evidence']['confidence'], 'high')
            with self.assertRaises(ValueError):
                graph.edge('language', 'brain:uses', 'editor')

    def test_interval_requires_an_exact_rfc3339_instant(self):
        graph = Neighborhood(self.root)
        for invalid in ('2025-06-01?00:00:00Z', '2025-06-01T00:00:00+00:99',
                        '2025-06-01T00:00:00', '2025-02-29T12:00:00Z'):
            with self.subTest(at=invalid), self.assertRaises(ValueError):
                graph.edge('editor', 'brain:uses', 'language', at=invalid)
        for instant, expected in [('2025-01-01t00:00:00z', True),
                                  ('2025-01-01T00:00:00.999999999+00:01', False),
                                  ('2025-12-31T23:59:59.999999999Z', True)]:
            row = graph.edge('editor', 'brain:uses', 'language', at=instant)
            self.assertEqual(row['in_interval'], expected)

    def test_invalid_evidence(self):
        p = self.root / 'objects/editor/object.json'
        data = p.read_bytes()
        for change in (
            lambda e: e.update(valid_from=e['valid_until']),
            lambda e: (e.pop('valid_until'), e.update(valid_from='2025-06-01T00:00:00+00:99')),
            lambda e: (e.pop('valid_from'), e.update(valid_until='2025-06-01?00:00:00Z')),
            lambda e: e.update(confidence=2),
            lambda e: e.update(condition=' '),
            lambda e: e['provenance'].update(sources=[]),
            lambda e: e['provenance'].update(sources=[dict(object='lin', revision=99)]),
            lambda e: e['provenance'].update(sources=[dict(object='absent')]),
        ):
            self.edit('editor', lambda o: change(o['relations'][0]['evidence']))
            with self.assertRaises((ValueError, ValidationError)):
                validate(self.root)
            p.write_bytes(data)
        self.edit('editor', lambda o: o['relations'].append(dict(type='brain:uses', target='language')))
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            validate(self.root)
        p.write_bytes(data)
        self.edit(None, lambda m: m['required_features'].remove('brain:edge-evidence-v1'))
        with self.assertRaisesRegex(ValueError, 'undeclared'):
            validate(self.root)

    def test_disputed_instrument_cannot_inherit_confirmation(self):
        self.root = self.base / 'equipment'
        shutil.copytree(ROOT / 'examples/entity-graph', self.root)
        self.edit(None, lambda m: m['required_features'].append('brain:edge-evidence-v1'))
        def dispute(o):
            edge = next(r for r in o['relations'] if r['type'] == 'brain:instrument')
            edge['evidence'] = dict(provenance=dict(o['provenance'], review='disputed'))
        self.edit('run-1', dispute)
        build(self.root)
        totals = running_usage(Neighborhood(self.root), 'watch-1')
        self.assertEqual(totals['unconfirmed'], 1)
        self.assertEqual(totals['meters'], '4000')  # The second run remains confirmed.

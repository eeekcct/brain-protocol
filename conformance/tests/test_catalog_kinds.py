"""Local kind filters use the graph index without changing catalog coverage."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from catalogs import filter_catalog, render_catalogs
from build_index import encoded, entry_for


class CatalogKinds(unittest.TestCase):
    def setUp(self):
        manifest = {'required_features': ['brain:entity-graph-v1']}
        self.entries = {}

        def add(uid, **attrs):
            obj = dict(id=uid, revision=1, status='active', **attrs)
            self.entries[uid] = entry_for(obj, encoded(obj), manifest)

        for key, kind in [('a', 'item'), ('b', 'lab:probe'), ('c', None), ('d', 'item')]:
            profiles = {'brain:entity': dict(version=1, data=dict(kind=kind))} if kind else {}
            add(key, title='Meter', aliases=['Gauge'], type='concept',
                tags=['entity:item'], profiles=profiles)
        add('directory', type='collection', title='Directory', data=dict(
            query=dict(type=['concept']), projections=[dict(
                id='list', kind='objects', group_by='type', limit=3)]))
        self.catalog = next(render_catalogs(self.entries))

    def test_intersection_uses_profiles_even_with_identical_titles_aliases_and_tags(self):
        result = filter_catalog(self.catalog, 'Ｇａｕｇｅ', types=['concept'], tags_all=['entity:item'],
                                entity_kinds=['lab:probe', 'item'], entries=self.entries)
        self.assertEqual([r['id'] for r in result['items']], ['a', 'b'])
        self.assertEqual(result['groups'][0]['ids'], ['a', 'b'])
        self.assertTrue(result['limited'])
        self.assertEqual(filter_catalog(self.catalog, entity_kinds=['item'],
                                        entries=self.entries)['groups'][0]['ids'], ['a'])
        self.assertEqual(len(filter_catalog(self.catalog)['items']), 3)

    def test_missing_and_mismatched_entries_are_not_empty_results(self):
        for entries in [None, {}, {**self.entries, 'a': self.entries['b']},
                        {**self.entries, 'b': dict(self.entries['b'], sha256='0' * 64)}]:
            with self.assertRaises(ValueError):
                filter_catalog(self.catalog, 'unmatched', entity_kinds=['item'], entries=entries)

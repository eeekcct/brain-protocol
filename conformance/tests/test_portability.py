"""Cross-check the same logical results across independent access paths."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_index import build, encoded
from recipes.local_search import filter_catalog
from catalogs import read_catalog, read_object
from projections import resolve_projection
from validate import compare, load, validate
from view_resolver import resolve_view


class Portability(unittest.TestCase):
    def example(self, name):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return shutil.copytree(ROOT / 'examples' / name, Path(tmp.name) / name)

    def test_known_results_across_access_paths(self):
        for case in load(ROOT / 'conformance/catalog-cases.json'):
            root = self.example(case['fixture'])
            expected = load(ROOT / 'conformance' / case['expected_file'])[case['expected_case']]['expected']
            coll, name = case['collection'], case['projection']
            self.assertEqual(resolve_projection(root, coll, name), expected)
            index = build(root, include_catalogs=False)
            self.assertNotIn('catalogs', index)
            self.assertEqual(resolve_projection(root, coll, name), expected)
            index = build(root)
            self.assertEqual(len(index['catalogs']), 1)
            for view in case['consumers']:
                self.assertEqual(resolve_view(root, coll, view), expected)
            for d in index['shards']:
                (root / d['path']).unlink()
            m = load(root / 'brain.json')
            result = read_catalog(root, m, coll, name)
            item = expected['items'][0]
            self.assertEqual(read_object(root, m, result, item['id'])['title'], item['title'])
            shutil.rmtree(root / 'objects')
            self.assertEqual(resolve_projection(root, coll, name), expected)

    def test_standalone_projection_all_fields_and_mixed_types(self):
        root = self.example('taxonomy')
        path = root / 'objects/library/object.json'
        obj = load(path)
        p = obj['data']['projections'][0]
        p['select'] = ['title','type','status','summary','tags','aliases','created_at','updated_at',
                       'scope','temporal','shelf','revision','classifications']
        obj['data'].update(query={}, views=[dict(kind='list', id='grouped')])
        path.write_bytes(encoded(obj))
        args = (root, 'library', 'by-category')
        expected = resolve_projection(*args)
        build(root)
        self.assertEqual(resolve_projection(*args), expected)
        result = read_catalog(root, load(root / 'brain.json'), 'library', 'by-category')
        records = filter_catalog(result, types=['record'])
        self.assertEqual([r['id'] for r in records['items']],
                         [r['id'] for r in expected['items'] if r['type']=='record'])
        self.assertGreater(len(result['items']), len(records['items']))
        self.assertIsNone(read_catalog(root, load(root / 'brain.json'), 'library', 'grouped'))

    def test_default_fields_and_catalog_absence(self):
        root = self.example('demo')
        path = root / 'objects/learning/object.json'
        obj = load(path)
        obj['data']['projections'] = [dict(kind='objects', id='notes')]
        path.write_bytes(encoded(obj))
        args = (root, 'learning', 'notes')
        expected = resolve_projection(*args)
        index = build(root)
        self.assertEqual(resolve_projection(*args), expected)
        self.assertEqual(len(index['catalogs']), 2)
        build(root, include_catalogs=False)
        self.assertEqual(resolve_projection(*args), expected)
        for d in index['catalogs']:
            self.assertFalse((root / d['path']).exists())

    def test_unindexed_unrelated_capability(self):
        root = self.example('views')
        with patch('view_resolver.calendar_zone', side_effect=ValueError('missing rules')):
            self.assertEqual(resolve_view(root, 'activity', 'total')['value'], 15)
            with self.assertRaisesRegex(ValueError, 'missing rules'):
                validate(root)

    def test_metadata_excluded_from_content(self):
        root = self.example('bookshelf')
        p = root / 'objects/postcard/object.json'
        obj = load(p)
        obj['content'][0]['path'] = 'object.json'
        p.write_bytes(encoded(obj))
        with self.assertRaisesRegex(ValueError, 'metadata cannot be content'):
            validate(root)

    def test_metadata_paths_cannot_alias(self):
        root = self.example('demo')
        path = root / 'brain.json'
        m = load(path)
        for value in ('brain.json', 'objects/storage/foo.json', 'maintenance.json'):
            path.write_bytes(encoded(dict(m, ingestion=value)))
            with self.assertRaisesRegex(ValueError, 'overlaps ingestion'):
                validate(root)

    def test_unlisted_files_are_not_owned_by_index_writer(self):
        root = self.example('demo')
        index = root / 'index'
        index.mkdir()
        path = index / 'all.json'
        path.write_bytes(b'preexisting')
        original = (root / 'brain.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'conflicts'):
            build(root)
        self.assertEqual(path.read_bytes(), b'preexisting')
        self.assertEqual((root / 'brain.json').read_bytes(), original)

    def test_redirect_cannot_be_recycled(self):
        before = self.example('demo')
        m = load(before / 'brain.json')
        m['objects'].append('alias')
        (before / 'brain.json').write_bytes(encoded(m))
        path = Path('objects/alias/object.json')
        (before / path).parent.mkdir()
        (before / path).write_bytes(encoded(dict(id='alias', type='redirect', revision=1, target='novel')))
        after = shutil.copytree(before, before.parent / 'after')
        (after / path).write_bytes(encoded(dict(load(before / 'objects/library/object.json'),
                                                id='alias', revision=2)))
        with self.assertRaisesRegex(ValueError, 'redirect identity'):
            compare(before, after)

    def test_edition_order_is_stable(self):
        before = self.example('bookshelf')
        path = Path('works/harbor/object.json')
        work = load(before / path)
        editions = work['data']['editions']
        editions.append(dict(editions[0], id='second'))
        (before / path).write_bytes(encoded(work))
        after = shutil.copytree(before, before.parent / 'after')
        editions.reverse()
        (after / path).write_bytes(encoded(dict(work, revision=2)))
        with self.assertRaisesRegex(ValueError, 'reordered'):
            compare(before, after)

    def test_unresolved_receipts_survive_cursor_change(self):
        before = self.example('demo')
        after = shutil.copytree(before, before.parent / 'after')
        path = after / 'ingestion.json'
        state = load(path)
        source = state['sources'][0]
        source['cursor'] = 'next'
        retry = source['items'].pop()
        source['items'].append(dict(retry, digest='2'*64, status='handled'))
        path.write_bytes(encoded(state))
        with self.assertRaisesRegex(ValueError, 'outstanding ingestion'):
            compare(before, after)
        source['items'].append(dict(retry, status='handled'))
        path.write_bytes(encoded(state))
        self.assertEqual(compare(before, after), 10)

    def test_pending_receipt_survives_removal_of_state_file(self):
        before = self.example('demo')
        state = load(before / 'ingestion.json')
        state['sources'][0]['items'][1]['status'] = 'pending'
        (before / 'ingestion.json').write_bytes(encoded(state))
        after = shutil.copytree(before, before.parent / 'after')
        manifest = load(after / 'brain.json')
        del manifest['ingestion']
        (after / 'brain.json').write_bytes(encoded(manifest))
        with self.assertRaisesRegex(ValueError, 'outstanding ingestion'):
            compare(before, after)

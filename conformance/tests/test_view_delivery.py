"""Synthetic reader regressions: no UI or network required."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_index import build, digest, encoded, read_index
from projections import resolve_projection
from recipes.local_search import filter_catalog
from catalogs import read_catalog, read_object
from validate import load, validate
from view_resolver import resolve_view


def update(path, edit):
    obj = load(path)
    edit(obj)
    path.write_bytes(encoded(obj))


class Delivery(unittest.TestCase):
    def example(self, name):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return shutil.copytree(ROOT / 'examples' / name, Path(tmp.name) / name)

    def setUp(self):
        self.root = self.example('views')
        self.activity = self.root / 'objects/activity/object.json'
        self.dataset = self.root / 'objects/measurements/object.json'
        self.csv = self.dataset.with_name('data.csv')

    def view(self, name):
        return resolve_view(self.root, 'activity', name)

    def test_zone_before_calendar_bucket(self):
        result = self.view('monthly')
        self.assertEqual(result['timezone'], 'Asia/Tokyo')
        self.assertEqual(result['missing_time'], 1)
        self.assertEqual(result['buckets'], [
            dict(bucket='2026-01', value=1, unit='km', count=1, rows=1),
            dict(bucket='2026-02', value=9, unit='km', count=3, rows=6)])
        build(self.root)
        self.assertEqual(result, self.view('shared-monthly'))
        self.assertEqual(dict(result, kind='rollup'),
                         resolve_projection(self.root, 'activity', 'monthly-distance'))

    def test_zone_observes_summer_offset(self):
        update(self.activity, lambda o: o['data']['projections'][0]['aggregate'].update(
            timezone='America/New_York', interval='day'))
        self.csv.write_text('time,value,lat,lon,session\n2026-07-01T04:15:00Z,1,,,a\n'
                            '2026-01-01T04:15:00Z,2,,,a\n')
        self.assertEqual([b['bucket'] for b in self.view('shared-monthly')['buckets']],
                         ['2025-12-31', '2026-07-01'])

    def test_unknown_projection_zone_rejected(self):
        update(self.activity, lambda o: o['data']['projections'][0]['aggregate'].update(
            timezone='Nowhere/Imaginary'))
        with self.assertRaisesRegex(ValueError, 'unsupported timezone'):
            validate(self.root)

    def test_unrelated_views_do_not_require_zone_rules(self):
        from unittest.mock import patch
        build(self.root)
        with patch('view_resolver.calendar_zone', side_effect=ValueError('zone unavailable')):
            self.assertEqual(self.view('total')['value'], 15)
            self.assertEqual(len(self.view('route')['segments']), 5)
            with self.assertRaisesRegex(ValueError, 'zone unavailable'):
                self.view('monthly')

    def test_route_breaks_on_change_missing_or_blank(self):
        build(self.root)
        result = self.view('route')
        self.assertEqual((result['rows'], result['missing_time'], result['missing_coordinates']),
                         (8, 1, 1))
        self.assertEqual([[p['row'] for p in line] for line in result['segments']],
                         [[1], [0, 2], [4], [5], [6]])
        self.assertEqual(result['segments'][0], [dict(row=1, lat=0, lon=0)])
        points = self.view('map')
        self.assertEqual(points['missing_time'], 0)
        self.assertEqual([len(g) for g in points['segments']], [1] * 7)

    def test_outside_wgs84_is_a_gap(self):
        self.csv.write_text(self.csv.read_text().replace('3,2,3,b', '3,91,3,b'))
        self.assertEqual(self.view('route')['missing_coordinates'], 2)

    def test_geographic_columns(self):
        original = self.activity.read_bytes()
        for edit, error in [(dict(longitude='lat'), 'duplicate geographic'),
                            (dict(segment_by='value'), 'invalid column')]:
            self.activity.write_bytes(original)
            update(self.activity, lambda o: o['data']['views'][1].update(edit))
            with self.assertRaisesRegex(ValueError, error):
                validate(self.root)
        self.activity.write_bytes(original)
        update(self.dataset, lambda o: o['profiles']['brain:geo-spatial']['data'].update(
            latitude='lon'))
        with self.assertRaisesRegex(ValueError, 'duplicate geographic'):
            validate(self.root)

    def test_index_reads_selected_dataset_only(self):
        build(self.root)
        self.activity.unlink()
        self.assertEqual(self.view('total')['value'], 15)
        original = self.dataset.read_bytes()
        for changed in (original + b' ', original.replace(b'km', b'cm')):
            self.dataset.write_bytes(changed)
            with self.assertRaisesRegex(ValueError, 'metadata does not match index'):
                self.view('total')

    def test_numeric_grammar_on_writer_and_reader(self):
        build(self.root)
        original = self.csv.read_text()
        for value in ('1_000', ' 1', '1e999', 'NaN'):
            self.csv.write_text(original.replace(',2,1,2,b', f',{value},1,2,b'))
            with self.assertRaisesRegex(ValueError, 'invalid CSV number'):
                self.view('total')
            with self.assertRaisesRegex(ValueError, 'invalid CSV number'):
                validate(self.root)

    def test_projection_without_canonical_bodies_and_bad_index(self):
        root = self.example('bookshelf')
        expected = resolve_projection(root, 'library', 'by-shelf')
        index = build(root)
        shutil.rmtree(root / 'works')
        shutil.rmtree(root / 'objects')
        self.assertEqual(expected, resolve_view(root, 'library', 'list'))
        with self.assertRaises(ValueError):
            validate(root)
        (root / index['shards'][0]['path']).write_text('{}')
        with self.assertRaises(ValueError):
            resolve_view(root, 'library', 'list')

    def test_indexed_scope_and_derivation_graph(self):
        index = build(self.root)
        descriptor = index['shards'][0]
        path = self.root / descriptor['path']
        shard = load(path)
        coll = next(e['metadata'] for e in shard['entries'] if e['metadata']['id']=='activity')
        coll['data']['query'] = {'ids': ['activity']}
        def publish():
            body = encoded(shard)
            path.write_bytes(body)
            descriptor.update(size=len(body), sha256=digest(body))
            update(self.root / 'brain.json', lambda m: m.update(index=index))
        publish()
        with self.assertRaisesRegex(ValueError, 'dataset outside collection'):
            self.view('total')
        coll['derivation'] = dict(sources=[dict(object='activity', revision=1)],
                                  method='aggregate', recipe='synthetic', reproducible=False)
        publish()
        with self.assertRaisesRegex(ValueError, 'derivation cycle'):
            read_index(self.root, load(self.root / 'brain.json'))

    def test_standalone_category_shelf_and_search(self):
        root = self.example('bookshelf')
        for key in ('technology', 'science'):
            folder = root / 'objects' / key
            shutil.copytree(ROOT / 'examples/taxonomy/objects/technology', folder)
            update(folder / 'object.json', lambda o: o.update(id=key, title=key.title()))
        def categories(m):
            m['objects'].extend(['technology', 'science'])
            m['required_features'].append('brain:taxonomy-v1')
        update(root / 'brain.json', categories)
        update(root / 'objects/library/object.json',
               lambda o: o['data']['projections'][0].update(group_by='category'))
        work = root / 'works/harbor/object.json'
        def describe(o):
            o.update(summary='渡し場の短編', aliases=['Ｆｅｒｒｙ'],
                     classifications=['technology', 'science'])
            o['content'].append(dict(role='cover', path='cover.png', media_type='image/png'))
        update(work, describe)
        (work.parent / 'cover.png').write_bytes(b'synthetic placeholder')
        index = build(root)
        manifest = load(root / 'brain.json')
        for d in index['shards']:
            (root / d['path']).unlink()
        shutil.rmtree(root / 'objects')
        shelf = read_catalog(root, manifest, 'library', 'by-shelf')
        self.assertEqual(shelf['group_by'], 'category')
        self.assertEqual([g['title'] for g in shelf['groups']], ['Science', 'Technology'])
        self.assertEqual(shelf['items'][0]['covers'], [dict(path='cover.png', media_type='image/png')])
        read_object(root, manifest, shelf, 'harbor')
        shelf.update(limited=True, matched=2, stale_ids=['harbor'])
        original = filter_catalog(shelf)
        self.assertEqual(filter_catalog(shelf, 'FERRY 渡し場', tags_all=['lead:灯']), original)
        self.assertEqual(filter_catalog(shelf, '霧の港', tags_all=['lead:凪']), original)
        empty = filter_catalog(shelf, '渡し場', tags_all=['lead:不明'])
        self.assertTrue(empty['limited'])
        for key in ('groups', 'stale_ids', 'items'):
            self.assertEqual(empty[key], [])
        d = manifest['index']['catalogs'][0]
        del shelf['groups'][0]['title']
        data = encoded(shelf)
        (root / d['path']).write_bytes(data)
        d.update(size=len(data), sha256=digest(data))
        with self.assertRaisesRegex(ValueError, 'missing catalog category'):
            read_catalog(root, manifest, 'library', 'by-shelf')

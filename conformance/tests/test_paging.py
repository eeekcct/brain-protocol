import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'conformance'))
from build_index import build, encoded
from page_tree import Store, page_path
from paged import convert, Snapshot
from paging_scale import records, parts
from projections import resolve_projection
from validate import compare, load, validate, when
from view_resolver import geography, resolve_table, resolve_view


class Paging(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / 'input'
        self.dst = self.root / 'published'

    def test_precision(self):
        shutil.copytree(ROOT/'examples/demo', self.src)
        path = self.src/'brain.json'
        value = b'0.123456789012345678901'
        path.write_bytes(path.read_bytes().replace(b'{', b'{"extensions":{"org.example:opaque":[' + value + b']},', 1))
        build(self.src)
        self.assertIn(value, path.read_bytes())
        convert(self.src, self.dst)
        compare(self.src, self.dst)
        new = self.dst/'brain.json'
        new.write_bytes(new.read_bytes().replace(value, value[:-1]+b'2'))
        with self.assertRaisesRegex(ValueError, 'opaque'):
            compare(self.src, self.dst)

    def test_fractional_seconds(self):
        early = '2026-01-01T00:00:00.12345610000000001Z'
        late = '2026-01-01T09:00:00.12345610000000002+09:00'
        self.assertLess(when(early), when(late))
        self.assertEqual(when(early), when('2026-01-01T09:00:00.123456100000000010+09:00'))
        route = dict(kind='route', latitude='lat', longitude='lon', order_by='time')
        rows = [dict(time=t, lat='1', lon='1') for t in [late, early, early]]
        self.assertEqual([x['row'] for x in geography(route, rows)['segments'][0]], [1, 2, 0])

    def test_round_trip(self):
        for path in (ROOT/'examples').glob('*/brain.json'):
            src = path.parent
            dst, out = self.dst/src.name, self.root/('flat-'+src.name)
            dst.parent.mkdir(exist_ok=True)
            convert(src, dst)
            self.assertEqual(compare(src, dst), validate(src))
            convert(dst, out, unpack=True)
            self.assertEqual(compare(dst, out), compare(out, src))
            self.assertFalse((out/'_pages').exists())
        snap = Snapshot(self.dst/'demo')
        self.assertTrue(snap.member('old-temp')['retired'])
        self.assertIsNone(snap.member('unknown'))
        self.assertEqual(snap.receipt('example-source', 'sample-2', '1'*64)['status'], 'failed')
        self.assertEqual(Snapshot(self.dst/'bookshelf').member('harbor')['root'], 'works')
        for fixture, view, projection in [('bookshelf','shelf','by-shelf'), ('taxonomy','grouped','by-category')]:
            expected = resolve_view(ROOT/'examples'/fixture, 'library', view)
            self.assertEqual(resolve_view(self.dst/fixture, 'library', view), expected)
            self.assertEqual(resolve_projection(self.dst/fixture, 'library', projection), expected)
        self.assertEqual(resolve_view(self.dst/'measurements', 'activity', 'total'),
                         resolve_view(ROOT/'examples/measurements', 'activity', 'total'))

    def test_direct_table_and_full_validation(self):
        parts(self.src, 300)
        convert(self.src, self.dst)
        first = self.dst/'objects/measurements/day-00000.csv'
        first.unlink()
        self.assertEqual(resolve_table(self.dst, 'activity', 'table', offset=299, limit=1)['items'][0]['value'], '3')
        with self.assertRaises(ValueError):
            resolve_table(self.dst, 'activity', 'table', offset=0, limit=1)
        with self.assertRaises(ValueError):
            validate(self.dst)

    def test_corrupt_page_and_wrong_count(self):
        convert(ROOT/'examples/demo', self.dst)
        manifest = load(self.dst/'brain.json')
        ref = manifest['pages']['members']
        ref['count'] += 1
        with self.assertRaisesRegex(ValueError, 'count mismatch'):
            Snapshot(self.dst, manifest).member('library')
        page = self.dst/page_path(ref['sha256'])
        page.write_bytes(page.read_bytes().replace(b'library', b'libraxy'))
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            validate(self.dst)

    def test_receipt_history_and_retry_protection(self):
        shutil.copytree(ROOT/'examples/demo', self.src)
        state = load(self.src/'ingestion.json')
        source = state['sources'][0]
        source['items'].extend(dict(key='同じ入力', digest=f'{i:064x}', status='handled') for i in range(10001))
        (self.src/'ingestion.json').write_bytes(encoded(state))
        convert(self.src, self.dst)
        snap = Snapshot(self.dst)
        self.assertEqual(snap.receipt('example-source', '同じ入力', f'{10000:064x}')['status'], 'handled')
        self.assertLess(len(snap.store.visited), 8)
        state = snap.sources()
        state['sources'][0]['retry'] = snap.store.mapping('retry', [])
        (self.dst/'ingestion.json').write_bytes(encoded(state))
        with self.assertRaisesRegex(ValueError, 'outstanding ingestion'):
            compare(self.src, self.dst)

    def test_stale_catalog_with_valid_hashes(self):
        convert(ROOT/'examples/bookshelf', self.dst)
        snap = Snapshot(self.dst)
        m = load(self.dst/'brain.json')
        headers = snap.store.all('catalogs', m['pages']['catalogs'])
        rows = snap.store.all('rows', headers[0]['rows'])
        rows[0]['row']['title'] = 'Stale title'
        headers[0]['rows'] = snap.store.sequence('rows', rows)
        m['pages']['catalogs'] = snap.store.mapping('catalogs', headers)
        (self.dst/'brain.json').write_bytes(encoded(m))
        with self.assertRaisesRegex(ValueError, 'stale paged catalog'):
            validate(self.dst)

    def test_unlisted_and_conflicting_files(self):
        shutil.copytree(ROOT/'examples/demo', self.src)
        (self.src/'_pages').mkdir()
        with self.assertRaisesRegex(ValueError, 'occupied'):
            convert(self.src, self.dst)
        self.assertFalse(self.dst.exists())
        (self.src/'_pages').rmdir()
        convert(self.src, self.dst)
        (self.dst/'_pages/legacy').write_bytes(b'keep')
        convert(self.dst, self.root/'restored', unpack=True)
        self.assertEqual((self.root/'restored/_pages/legacy').read_bytes(), b'keep')

    def test_zero_row_part_and_reversed_declarations(self):
        shutil.copytree(ROOT/'examples/measurements', self.src)
        folder = self.src/'objects/measurements'
        obj = load(folder/'object.json')
        obj['content'].reverse()
        (folder/'object.json').write_bytes(encoded(obj))
        convert(self.src, self.dst)
        self.assertEqual(Snapshot(self.dst).object('measurements'), obj)
        store = Store(self.dst)
        parts = [dict(path=str(i), rows=0 if i < 200 else 1) for i in range(201)]
        ref = store.sequence('parts', parts)
        self.assertEqual(store.all('parts', ref), parts)
        self.assertEqual(list(store.scan('parts', ref, (0, 1))), [(0, parts[-1])])

    def test_window_through_redirect_preserves_overlapping_groups(self):
        shutil.copytree(ROOT/'examples/taxonomy', self.src)
        path = self.src/'brain.json'
        m = load(path)
        alias = 'previous-library'
        m['objects'].append(alias)
        m['entry_points'] = [dict(id='reading', label='Read', target=alias, projection='by-category')]
        path.write_bytes(encoded(m))
        folder = self.src/'objects'/alias
        folder.mkdir()
        (folder/'object.json').write_bytes(encoded(dict(id=alias, type='redirect', target='library', revision=2)))
        full = resolve_projection(self.src, alias, 'by-category')
        convert(self.src, self.dst)
        snap = Snapshot(self.dst)
        self.assertEqual(full, snap.projection(alias, 'by-category'))
        for index, expected in enumerate(full['items']):
            result = snap.projection(alias, 'by-category', offset=index, limit=1)
            self.assertEqual(result['items'], [expected])
            self.assertEqual(result['source'], full['source'])
            self.assertEqual(result['groups'], [dict(key=g['key'], ids=[expected['id']])
                                                for g in full['groups'] if expected['id'] in g['ids']])
        end = snap.projection(alias, 'by-category', offset=full['returned'], limit=1)
        self.assertEqual((end['items'], end['groups'], end['next_offset']), ([], [], None))

    def test_aggregates_and_routes_ignore_unrelated_bodies(self):
        for name in ('demo', 'measurements', 'views'):
            src, dst = ROOT/'examples'/name, self.root/name
            convert(src, dst)
            if name == 'demo':
                # A partial checkout can serve a selected result, never a full validation.
                (dst/'ingestion.json').unlink()
                (dst/'objects/library/object.json').unlink()
                with self.assertRaises(ValueError):
                    validate(dst)
            activity = load(src/'objects/activity/object.json')['data']
            for view in activity['views']:
                if view['kind'] in ('map', 'metric', 'rollup-chart', 'route', 'table'):
                    self.assertEqual(resolve_view(dst, 'activity', view['id']),
                                     resolve_view(src, 'activity', view['id']))
            for proj in activity.get('projections', []):
                self.assertEqual(resolve_projection(dst, 'activity', proj['id']),
                                 resolve_projection(src, 'activity', proj['id']))
            if name == 'measurements':
                (dst/'objects/measurements/part-2.csv').unlink()
                with self.assertRaises(ValueError):
                    resolve_view(dst, 'activity', 'total')

    def test_repack_after_staged_update(self):
        convert(ROOT/'examples/demo', self.dst)
        snap = Snapshot(self.dst)
        m = load(self.dst/'brain.json')
        old = m['pages']['members']
        edit = {'former': dict(id='former', retired=True)}
        m['pages']['members'] = snap.store.update('members', old, edit)
        (self.dst/'brain.json').write_bytes(encoded(m))
        previous = page_path(old['sha256'])
        flat, again = self.root/'flat', self.root/'again'
        convert(self.dst, flat, unpack=True)
        convert(flat, again)
        self.assertEqual(compare(self.dst, again), validate(self.dst))
        self.assertTrue(Snapshot(again).member('former')['retired'])
        self.assertEqual((again/previous).read_bytes(), (self.dst/previous).read_bytes())

    def test_corrupt_existing_page_cannot_be_reused(self):
        store = Store(self.root)
        base = store.mapping('members', [])
        change = dict(id='retired-id', retired=True)
        new = store.update('members', base, {change['id']: change})
        path = self.root/page_path(base['sha256'])
        data = path.read_bytes().replace(b'members', b'invalid')
        path.write_bytes(data)
        with self.assertRaisesRegex(ValueError, 'existing page bytes differ'):
            store.update('members', new, {change['id']: None})
        self.assertEqual(path.read_bytes(), data)

    def test_copy_on_write(self):
        store = Store(self.root)
        old = store.mapping('members', [dict(id=f'id-{i}', retired=True) for i in range(5000)])
        item = dict(id='extra', retired=True)
        new = store.update('members', old, {'extra': item})
        self.assertLessEqual(len(store.visited), 4)
        self.assertIsNone(store.get('members', old, 'extra'))
        self.assertEqual(store.get('members', new, 'extra'), item)
        self.assertEqual(store.update('members', new, {'extra': None}), old)

    def test_node_interop_and_window(self):
        records(self.src, 400)
        convert(self.src, self.dst)
        result = Snapshot(self.dst).projection('log', 'set-1485', offset=245, limit=1)
        self.assertEqual(result['total'], 400)
        self.assertEqual(result['next_offset'], 246)
        self.assertEqual(result['items'], [dict(id='entry-00245', title='記録 00245')])
        output = subprocess.check_output(['node', ROOT/'conformance/paging_reader.mjs', self.dst,
                                         'entry-00399', 'log', 'set-1485', '245'])
        self.assertEqual(json.loads(output), ['entry-00399', '記録 00399', 400, 'entry-00245'])


if __name__ == '__main__':
    unittest.main()

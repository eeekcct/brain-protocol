import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from build_index import build, encoded
from dataset_rows import describe_part
from validate import compare, load, validate
from view_resolver import resolve_table, resolve_view


class Parts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.before = ROOT/'examples/measurements'
        self.root = shutil.copytree(self.before, Path(tmp.name)/'stage')
        self.folder = self.root/'objects/measurements'
        self.path = self.folder/'object.json'
        self.obj = load(self.path)
        self.data = self.obj['data']
        self.parts = self.data['parts']

    def write(self):
        self.path.write_bytes(encoded(self.obj))

    def page(self, **kw):
        return resolve_table(self.root, 'activity', 'table', **kw)

    def append(self, name, content):
        path = self.folder/name
        path.write_bytes(content)
        self.obj['content'].append(dict(role='primary', path=name, media_type='text/csv'))
        self.parts.append(describe_part(path, name, self.data['columns']))
        self.obj['revision'] += 1
        self.write()

    def test_results_independent_of_partitioning(self):
        for indexed in (False, True):
            if indexed:
                build(self.root)
            for view in ('table', 'total', 'monthly', 'route'):
                self.assertEqual(resolve_view(self.root, 'activity', view),
                                 resolve_view(ROOT/'examples/demo', 'activity', view))
        self.assertEqual(self.page(limit=1)['next_offset'], 1)
        self.assertEqual(self.page(offset=2)['items'], [])
        self.assertIsNone(self.page(offset=2)['next_offset'])

    def test_one_part_without_other_files(self):
        build(self.root)
        (self.folder/'part-1.csv').unlink()
        second = self.page(offset=1, limit=1)
        self.assertEqual(second['total'], 2)
        self.assertEqual(second['items'][0]['value'], '4')
        with self.assertRaisesRegex(ValueError, 'missing file'):
            self.page()
        with self.assertRaisesRegex(ValueError, 'missing file'):
            resolve_view(self.root, 'activity', 'total')

    def test_window_limits(self):
        build(self.root)
        for params in (dict(offset=-1), dict(offset=True), dict(limit=0), dict(limit=10001)):
            with self.assertRaisesRegex(ValueError, 'invalid table window'):
                self.page(**params)

    def test_append_only_new_part(self):
        self.append('next.csv', b'time,value,lat,lon\r\n,5,,\r\n')
        self.assertEqual(compare(self.before, self.root), 2)
        self.assertEqual(resolve_view(self.root, 'activity', 'total')['value'], 12)
        self.assertEqual(self.page(offset=1)['items'][1]['time'], None)
        self.assertEqual(self.page(offset=1)['total'], 3)
        self.obj['revision'] -= 1
        self.write()
        with self.assertRaisesRegex(ValueError, 'revision increase'):
            compare(self.before, self.root)

    def test_old_file_can_be_first_part_without_reencoding(self):
        base = shutil.copytree(ROOT/'examples/demo', self.root.parent/'base')
        dest = shutil.copytree(base, self.root.parent/'adopt')
        p = dest/'objects/measurements/object.json'
        o = load(p)
        d = o['data']
        name = d.pop('path')
        d['parts'] = [describe_part(p.parent/name, name, d['columns'])]
        o['revision'] += 1
        p.write_bytes(encoded(o))
        m = load(dest/'brain.json')
        m['required_features'].append('brain:dataset-parts-v1')
        (dest/'brain.json').write_bytes(encoded(m))
        self.assertEqual(compare(base, dest), 10)
        self.assertEqual(resolve_view(dest, 'activity', 'total')['value'], 7)

    def test_quoted_newline_is_one_record(self):
        path = self.root/'sample.csv'
        path.write_bytes(b'title\r\n"first\r\nsecond"\r\n')
        self.assertEqual(describe_part(path, path.name, [dict(name='title', type='string')])['rows'], 1)

    def test_edit_even_with_new_digest_is_not_append(self):
        p = self.folder/'part-1.csv'
        p.write_bytes(p.read_bytes().replace(b',3,', b',9,'))
        self.parts[0] = describe_part(p, p.name, self.data['columns'])
        self.obj['revision'] += 1
        self.write()
        with self.assertRaisesRegex(ValueError, 'existing dataset parts'):
            compare(self.before, self.root)

    def test_order_and_columns_are_stable(self):
        self.obj['revision'] += 1
        self.parts.reverse()
        self.write()
        with self.assertRaisesRegex(ValueError, 'existing dataset parts'):
            compare(self.before, self.root)
        self.parts.reverse()
        self.data['columns'][1]['unit'] = 'm'
        self.write()
        with self.assertRaisesRegex(ValueError, 'column definition'):
            compare(self.before, self.root)

    def test_corrupt_part_never_partial_success(self):
        build(self.root)
        path = self.folder/'part-2.csv'
        path.write_bytes(path.read_bytes().replace(b',4,', b',3,'))
        with self.assertRaisesRegex(ValueError, 'byte identity'):
            self.page(offset=1)
        with self.assertRaisesRegex(ValueError, 'byte identity'):
            validate(self.root)

    def test_descriptor_integrity(self):
        original = self.parts[0].copy()
        for change in (dict(rows=2),dict(rows=0),dict(size=1),dict(path='absent.csv')):
            self.parts[0] = dict(original, **change)
            self.write()
            with self.assertRaises(ValueError):
                validate(self.root)
        self.parts[0] = self.parts[1]
        self.write()
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            validate(self.root)

    def test_exactly_one_binding_and_feature_gate(self):
        self.data['path'] = 'part-1.csv'
        self.write()
        with self.assertRaises(ValidationError):
            validate(self.root)
        del self.data['path']
        self.write()
        m = load(self.root/'brain.json')
        del m['required_features']
        (self.root/'brain.json').write_bytes(encoded(m))
        with self.assertRaisesRegex(ValueError, 'dataset-parts'):
            validate(self.root)

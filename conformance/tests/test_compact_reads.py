import shutil
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from build_index import build, encoded
from chapters import ChapterReader, MAX_BYTES, pack_chapters
from catalogs import read_catalog, read_object
from validate import load, validate


class CompactReads(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)/'bookshelf'
        shutil.copytree(ROOT/'examples/bookshelf', self.root)
        self.manifest = self.root/'brain.json'
        self.work = self.root/'works/harbor/object.json'
        self.library = self.root/'objects/library/object.json'

    def install(self, rows, target):
        work = load(self.work)
        chapters, work['content'], files = pack_chapters(rows, target)
        work['data']['editions'][0]['chapters'] = chapters
        self.work.write_bytes(encoded(work))
        for relative, body in files.items():
            (self.work.parent/relative).write_bytes(body)
        return files

    def test_exact_bytes_and_one_block_cache(self):
        bodies = ['舟\r\n'.encode(), '灯🌊'.encode(), b'\xef\xbb\xbfNew\n', b'last!!']
        rows = [(str(i), str(i), body) for i,body in enumerate(bodies)]
        files = self.install(rows, 12)
        self.assertEqual(len(files), 3)
        build(self.root)
        m = load(self.manifest)
        shelf = read_catalog(self.root, m, 'library', 'by-shelf')
        work = read_object(self.root, m, shelf, 'harbor')
        reader = ChapterReader(self.root, m, work)
        from chapters import verified_block
        with patch('chapters.verified_block', wraps=verified_block) as fetch:
            self.assertEqual([reader.read('first', str(i)) for i in range(4)], bodies)
            self.assertEqual(fetch.call_count, 3)
        with self.assertRaises(ValueError):
            reader.read('missing', '0')

    def test_repeated_bytes_with_different_boundaries(self):
        bodies = [b'a', b'bc', b'ab', b'c', b'a', b'bc']
        files = self.install([(str(i), 'Part', body) for i, body in enumerate(bodies)], 3)
        self.assertEqual(len(files), 2)
        self.assertEqual(validate(self.root), 3)
        reader = ChapterReader(self.root, load(self.manifest), load(self.work))
        self.assertEqual([reader.read('first', str(i)) for i in range(len(bodies))], bodies)

    def test_bulk_ingestion_preserves_all_chapter_bytes(self):
        rows = [(str(i), f'Chapter {i}', str(i).encode().ljust(4096,b' ')) for i in range(44)]
        files = self.install(rows, 128*1024)
        self.assertEqual(len(files), 2)
        build(self.root)
        m = load(self.manifest)
        shelf = read_catalog(self.root,m,'library','by-shelf')
        work = read_object(self.root,m,shelf,'harbor')
        reader = ChapterReader(self.root,m,work)
        self.assertEqual([reader.read('first',i) for i,_,_ in rows], [b for _,_,b in rows])
        self.assertEqual(len(m['objects']), 3)

    def test_no_rewrites_for_unchanged_index(self):
        build(self.root)
        with patch('build_index.replace_file') as write:
            build(self.root)
            write.assert_not_called()

    def test_oversize_no_truncation(self):
        with self.assertRaises(ValueError):
            pack_chapters([('one','Test',b'x'*(MAX_BYTES+1))])
        with self.assertRaises(UnicodeError):
            pack_chapters([('one','Test',b'\xff')])
        with self.assertRaises(ValueError):
            pack_chapters([('one','Test',b'1'),('one','Test',b'2')])
        self.install([('one','Long',b'x'*1024)], 4)
        self.assertEqual(validate(self.root), 3)

    def test_ranges(self):
        obj = load(self.work)
        for offset, length in [(60,44),(62,42),(61,42),(61,44),(61,-1)]:
            with self.subTest(offset=offset, length=length):
                obj['data']['editions'][0]['chapters'][1].update(offset=offset,length=length)
                self.work.write_bytes(encoded(obj))
                with self.assertRaises((ValueError,ValidationError)):
                    validate(self.root)
        rows = obj['data']['editions'][0]['chapters']
        rows[0]['length'] = 1
        rows[1].update(offset=1,length=103)
        self.work.write_bytes(encoded(obj))
        with self.assertRaises(UnicodeError):
            validate(self.root)

    def test_duplicate_exact_range_shared_without_double_counting(self):
        obj = load(self.work)
        chapters = obj['data']['editions'][0]['chapters']
        chapters.append(dict(chapters[0], id='reprise'))
        self.work.write_bytes(encoded(obj))
        self.assertEqual(validate(self.root), 3)

    def test_block_integrity(self):
        m, obj = load(self.manifest), load(self.work)
        path = self.work.parent/obj['content'][0]['path']
        path.write_bytes(b'x'*path.stat().st_size)
        with self.assertRaisesRegex(ValueError,'digest'):
            validate(self.root)
        with self.assertRaisesRegex(ValueError,'digest'):
            ChapterReader(self.root,m,obj).read('first','one')

    def test_only_selected_shelf_is_read(self):
        build(self.root,split_inactive=True)
        m = load(self.manifest)
        for d in m['index']['shards']:
            (self.root/d['path']).unlink()
        self.library.unlink()
        self.work.unlink()
        shelf = read_catalog(self.root,m,'library','by-shelf')
        self.assertEqual([r['id'] for r in shelf['items']], ['harbor'])
        self.assertIn('lead:灯',shelf['items'][0]['tags'])
        self.assertEqual(shelf['groups'],[dict(key='fiction',ids=['harbor'])])
        self.assertFalse(shelf['limited'])
        self.assertIsNone(read_catalog(self.root,m,'library','missing'))

    def test_edited_shelf_rejected_even_with_updated_hash(self):
        build(self.root)
        m = load(self.manifest)
        d = m['index']['catalogs'][0]
        file = self.root/d['path']
        shelf = load(file)
        shelf['items'][0]['tags'] = ['lead:X']
        data = encoded(shelf)
        file.write_bytes(data)
        with self.assertRaises(ValueError):
            read_catalog(self.root,m,'library','by-shelf')
        d.update(size=len(data),sha256=sha256(data).hexdigest())
        self.manifest.write_bytes(encoded(m))
        with self.assertRaisesRegex(ValueError,'inconsistent catalog'):
            validate(self.root)

    def test_work_digest_and_removal(self):
        build(self.root)
        m = load(self.manifest)
        shelf = read_catalog(self.root,m,'library','by-shelf')
        self.work.write_bytes(self.work.read_bytes()+b' ')
        with self.assertRaises(ValueError):
            read_object(self.root,m,shelf,'harbor')
        lib = load(self.library)
        lib['data']['views'][0]['kind'] = 'list'
        self.library.write_bytes(encoded(lib))
        self.assertEqual(len(build(self.root)['catalogs']), 1)
        self.assertNotIn('catalogs', build(self.root, include_catalogs=False))
        self.assertFalse((self.root/m['index']['catalogs'][0]['path']).exists())

    def test_limit_filter_groups_and_unchanged_rebuild(self):
        lib = load(self.library)
        lib['data']['projections'][0]['limit'] = 1
        self.library.write_bytes(encoded(lib))
        m, obj = load(self.manifest), load(self.work)
        obj.update(id='second',title='AAA')
        m['objects'].append('second')
        m['object_roots']['second'] = 'works'
        self.manifest.write_bytes(encoded(m))
        other = self.root/'works/second'
        shutil.copytree(self.work.parent,other)
        (other/'object.json').write_bytes(encoded(obj))
        index = build(self.root)
        shelf = read_catalog(self.root,load(self.manifest),'library','by-shelf')
        self.assertTrue(shelf['limited'])
        self.assertEqual([row['id'] for row in shelf['items']],['second'])
        self.assertEqual(shelf['groups'],[dict(key='fiction',ids=['second'])])
        self.assertEqual(build(self.root),index)
        lib['data']['query']['tags_all'] = ['unknown']
        self.library.write_bytes(encoded(lib))
        build(self.root)
        self.assertEqual(read_catalog(self.root,load(self.manifest),'library','by-shelf')['items'],[])

    def test_oversized_shelf_falls_back(self):
        with patch('build_index.MAX_CATALOG_BYTES', 1):
            self.assertNotIn('catalogs', build(self.root))
        self.assertIsNone(read_catalog(self.root,load(self.manifest),'library','by-shelf'))
        self.assertEqual(validate(self.root),3)

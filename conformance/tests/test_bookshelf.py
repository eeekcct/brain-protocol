import json
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from jsonschema.exceptions import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_index import build, read_index, read_preview
from projections import resolve_projection
from recipes.local_search import work_labels
from validate import validate, compare, load, check_plan
from view_resolver import resolve_view


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')


class Bookshelf(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'bundle'
        shutil.copytree(ROOT / 'examples/bookshelf', self.root)
        self.manifest = self.root / 'brain.json'
        self.work = self.root / 'works/harbor/object.json'

    def test_mixed_chapters_and_tags(self):
        self.assertEqual(validate(self.root), 3)
        build(self.root)
        row = read_index(self.root, load(self.manifest))['harbor']['metadata']
        self.assertEqual(row['content'], [])
        self.assertEqual(row['data'], {'shelf': 'fiction'})
        self.assertEqual(work_labels(row), {
            'source_works': ['霧の港', '時計塔の町'], 'leads': ['灯', '凪'], 'other': ['短編']})
        library = self.root / 'objects/library/object.json'
        obj = load(library)
        for lead, expected in [('灯', 1), ('通行人', 0)]:
            obj['data']['query']['tags_all'] = ['source-work:霧の港', 'lead:' + lead]
            write(library, obj)
            build(self.root)
            result = resolve_projection(self.root, 'library', 'by-shelf')
            self.assertEqual(result['matched'], expected)
            if expected:
                self.assertEqual(result['items'][0]['tags'], row['tags'])
        work = load(self.work)
        work['tags'].append('別冊')
        write(self.work, work)
        with self.assertRaisesRegex(ValueError, 'stale'):
            validate(self.root)

    def test_literal_labels(self):
        tags = ['lead:', 'lead: ', 'lead: A', 'Lead:A', 'character:B', 'source-work:A:B']
        self.assertEqual(work_labels({'type': 'work', 'tags': tags}),
                         {'source_works': ['A:B'], 'leads': [], 'other': tags[:-1]})
        self.assertEqual(work_labels({'type': 'work'})['leads'], [])

    def test_required_features(self):
        manifest = load(self.manifest)
        for feature in manifest['required_features']:
            with self.subTest(feature=feature):
                write(self.manifest, {**manifest, 'required_features': [feature]})
                with self.assertRaisesRegex(ValueError, 'requires'):
                    validate(self.root)

    def test_roots(self):
        manifest = load(self.manifest)
        for mapping in [{'absent': 'books'}, {'harbor': 'index'}, {'harbor': 'objects'},
                        {'harbor': '../works'}, {'harbor': 'a/b'}, {'harbor': 'unknown'}]:
            with self.subTest(mapping=mapping):
                write(self.manifest, {**manifest, 'object_roots': mapping})
                with self.assertRaises((ValueError, ValidationError)):
                    validate(self.root)
        write(self.manifest, manifest)
        (self.root / 'works').rename(self.root / 'moved')
        (self.root / 'works').symlink_to('moved', target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            validate(self.root)

    def test_chapter_targets(self):
        for change in [{'object': 'postcard'}, {'path': '../file'}, {'path': 'missing.md'}, {}]:
            with self.subTest(change=change):
                obj = load(ROOT / 'examples/bookshelf/works/harbor/object.json')
                c = obj['data']['editions'][0]['chapters'][0]
                if not change:
                    del c['path']
                c.update(change)
                write(self.work, obj)
                with self.assertRaises((ValueError, ValidationError)):
                    validate(self.root)

    def test_bad_content(self):
        for change in [{'role': 'cover'}, {'media_type': 'image/png'}, {'path': 'object.json'}]:
            obj = load(ROOT / 'examples/bookshelf/works/harbor/object.json')
            obj['content'][0].update(change)
            if 'role' in change:
                del obj['content'][0]['size'], obj['content'][0]['sha256']
            obj['data']['editions'][0]['chapters'][0]['path'] = obj['content'][0]['path']
            write(self.work, obj)
            with self.assertRaisesRegex(ValueError, 'chapter'):
                validate(self.root)

    def test_non_work_chapter(self):
        path = self.root / 'objects/postcard/object.json'
        obj = load(path)
        obj['content'].append({'role':'chapter','media_type':'text/plain','path':'extra.txt','size':5,'sha256':sha256(b'extra').hexdigest()})
        (path.parent / 'extra.txt').write_text('extra')
        write(path, obj)
        with self.assertRaisesRegex(ValueError, 'requires a work'):
            validate(self.root)

    def test_unused_chapter_and_edition_rewrite(self):
        work = load(self.work)
        work['revision'] += 1
        chapters = work['data']['editions'][0]['chapters']
        chapters.reverse()
        write(self.work, work)
        with self.assertRaisesRegex(ValueError, 'existing edition changed'):
            compare(ROOT / 'examples/bookshelf', self.root)
        del chapters[1:]
        write(self.work, work)
        with self.assertRaisesRegex(ValueError, 'unreferenced chapter'):
            validate(self.root)

    def test_roots_do_not_override_policy(self):
        m = load(self.manifest)
        m['maintenance'] = 'works/harbor/policy.json'
        write(self.manifest, m)
        with self.assertRaisesRegex(ValueError, 'overlaps maintenance'):
            validate(self.root)

    def test_edition_protection(self):
        old = ROOT / 'examples/bookshelf'
        work = load(self.work)
        work['revision'] += 1
        work['content'].append({'role':'chapter','media_type':'text/plain','path':'new.txt','size':8,'sha256':sha256(b'New text').hexdigest()})
        (self.work.parent / 'new.txt').write_text('New text')
        work['data']['editions'].append({'id':'new','title':'New edition','chapters':[
            {'id':'three','title':'New chapter','path':'new.txt','offset':0,'length':8},
            work['data']['editions'][0]['chapters'][0]]})
        write(self.work, work)
        self.assertEqual(compare(old, self.root), 3)
        body = self.work.parent / 'chapters/dawn.md'
        body.write_bytes(body.read_bytes().replace('灯'.encode(), '海'.encode()))
        work['content'][0]['sha256'] = sha256(body.read_bytes()).hexdigest()
        write(self.work, work)
        with self.assertRaisesRegex(ValueError, 'exact object'):
            compare(old, self.root)

    def test_relocation_and_protected_files(self):
        old = ROOT / 'examples/demo'
        new = self.root.parent / 'relocated'
        shutil.copytree(old, new)
        manifest = load(new / 'brain.json')
        manifest.update(required_features=manifest['required_features'] + ['brain:object-roots-v1'],
                        object_roots={'measurements':'tables', 'storage':'notes'})
        for ident, folder in manifest['object_roots'].items():
            (new / folder).mkdir()
            (new / 'objects' / ident).rename(new / folder / ident)
        write(new / 'brain.json', manifest)
        build(new)
        self.assertEqual(compare(old, new), 10)
        self.assertEqual(resolve_view(new,'activity','monthly'), resolve_view(old,'activity','monthly'))
        plan = {'id':'verify','base':'fixture','review_scope':['storage'],'pending':[],'created_at':'2026-01-01T00:00:00Z',
                'changes':[{'operation':'revise','reason':'test','risk':'fixture only',
                            'targets':[{'id':'storage','expected_revision':load(new/'notes/storage/object.json')['revision']}]}]}
        check_plan(plan, new)

    def test_preview_no_deferred_read_or_false_completeness(self):
        descriptors = build(self.root, split_inactive=True)['shards']
        self.assertEqual([d['count'] for d in descriptors], [2, 1])
        m = load(self.manifest)
        (self.root / descriptors[1]['path']).write_bytes(b'corrupt')
        preview = read_preview(self.root, m)
        self.assertTrue(preview['partial'])
        self.assertEqual({item['id'] for item in preview['items']}, {'library','harbor'})
        with self.assertRaisesRegex(ValueError, 'size mismatch'):
            read_index(self.root, m)
        (self.root / descriptors[0]['path']).write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'size mismatch'):
            read_preview(self.root, m)

    def test_stable_binary_splits(self):
        first = build(self.root, split_inactive=True)
        budget = first['shards'][0]['size'] - 1
        split = build(self.root, max_shard_bytes=budget, split_inactive=True)
        self.assertEqual(len(split['shards']), 3)
        self.assertEqual(build(self.root, split_inactive=True), split)
        self.assertEqual(validate(self.root), 3)

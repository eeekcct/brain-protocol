import json, shutil, sys, tempfile, unittest
from pathlib import Path
from jsonschema.exceptions import ValidationError
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from validate import validate,load,compare
from projections import resolve_projection
from build_index import build,read_index,plan_shards
from taxonomy import Taxonomy

class TaxonomyCases(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)/'brain'
        shutil.copytree(ROOT/'examples/taxonomy',self.root)
    def tearDown(self):self.tmp.cleanup()
    def edit(self,path,fn,root=None):
        p=(root or self.root)/path;d=load(p);fn(d);p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8')
    def object(self,i,fn,root=None):self.edit('objects/'+i+'/object.json',fn,root)
    def query(self,q):self.object('library',lambda o:o['data'].update(query=q))
    def test_projection_cases(self):
        for case in load(ROOT/'conformance/taxonomy-cases.json'):
            with self.subTest(case=case['id']):
                self.query(case['query'])
                self.assertEqual(resolve_projection(self.root,'library','by-category'),case['expected'])
    def test_feature_required(self):
        self.edit('brain.json',lambda m:m.pop('required_features'))
        with self.assertRaisesRegex(ValueError,'taxonomy requires'):validate(self.root)
    def test_unknown_feature_rejected(self):
        self.edit('brain.json',lambda m:m['required_features'].append('future:feature'))
        with self.assertRaisesRegex(ValueError,'unsupported required_features'):validate(self.root)
    def test_invalid_target(self):
        for target in ['note-b','absent']:
            with self.subTest(target=target):
                self.object('note-a',lambda o:o.update(classifications=[target]))
                with self.assertRaises(ValueError):validate(self.root)
    def test_hierarchy_cycle(self):
        self.object('technology',lambda o:o.update(relations=[{'type':'part_of','target':'storage-category'}]))
        with self.assertRaisesRegex(ValueError,'classification hierarchy cycle'):validate(self.root)
    def test_category_parent_must_be_category(self):
        self.object('technology',lambda o:o.update(relations=[{'type':'part_of','target':'note-b'}]))
        with self.assertRaisesRegex(ValueError,'not a category'):validate(self.root)
    def test_category_membership_is_separate(self):
        self.object('storage-category',lambda o:o.update(classifications=['technology']))
        with self.assertRaisesRegex(ValueError,'hierarchy uses part_of'):validate(self.root)
    def test_descendants_requires_predicate(self):
        self.query({'include_descendants':True})
        with self.assertRaisesRegex(ValueError,'requires category predicates'):validate(self.root)
    def test_index_only_classification(self):
        build(self.root)
        entries=read_index(self.root,load(self.root/'brain.json'))
        objs={i:e['metadata'] for i,e in entries.items()}
        def resolve(i):
            o=objs[i]
            return objs[o['target']] if o['type']=='redirect' else o
        t=Taxonomy(objs,resolve)
        q=t.query({'categories_all':['technology','operations'],'include_descendants':True})
        self.assertEqual([i for i in sorted(objs) if t.matches(objs[i],q)],['note-a','note-e'])
        self.assertEqual(objs['storage-category']['profiles']['brain:taxonomy']['data']['kind'],'category')
        self.assertNotIn('provenance',objs['storage-category'])
        self.assertEqual(validate(self.root),11)
    def test_rename_preserves_memberships_and_shard_reuse(self):
        build(self.root,1);before=load(self.root/'brain.json')
        original=resolve_projection(self.root,'library','by-category')
        self.object('storage-category',lambda o:o.update(title='Renamed category',revision=2))
        build(self.root,1);after=load(self.root/'brain.json')
        self.assertEqual(resolve_projection(self.root,'library','by-category'),original)
        self.assertEqual(len(plan_shards(before,after,same_repository=True)['fetch']),1)
    def test_category_redirect_preserves_identity(self):
        after=Path(self.tmp.name)/'after';shutil.copytree(self.root,after)
        self.object('database-category',lambda o:(o.clear(),o.update(id='database-category',type='redirect',target='storage-category',revision=2)),after)
        self.assertEqual(compare(self.root,after),11)
        result=resolve_projection(after,'library','by-category')
        self.assertEqual(result['items'][0]['classifications'],['storage-category'])
    def test_category_cannot_become_ordinary_concept(self):
        after=Path(self.tmp.name)/'after';shutil.copytree(self.root,after)
        # Remove all references to the category so only the identity guard can reject.
        self.object('note-a',lambda o:o.update(classifications=['storage-category'],revision=2),after)
        self.object('note-b',lambda o:(o.pop('classifications'),o.update(revision=2)),after)
        self.object('database-category',lambda o:(o.pop('profiles'),o.update(revision=2)),after)
        validate(after)
        with self.assertRaisesRegex(ValueError,'category identity'):compare(self.root,after)
    def test_legacy_marker_remains_valid_without_feature(self):
        old=Path(self.tmp.name)/'legacy';shutil.copytree(ROOT/'examples/demo',old)
        self.object('learning',lambda o:o.update(profiles={'brain:taxonomy':{'version':1,'data':{}}}),old)
        build(old)
        entry=read_index(old,load(old/'brain.json'))['learning']
        self.assertNotIn('profiles',entry['metadata'])
        self.assertEqual(validate(old),10)

    def test_old_category_alias_cannot_be_retired_or_repurposed(self):
        # Remove the final live use of the alias; external bookmarks may still
        # refer to it and must retain their meaning.
        self.object('note-a',lambda o:o.update(classifications=['storage-category','database-category'],revision=2))
        after=Path(self.tmp.name)/'after';shutil.copytree(self.root,after)
        self.object('legacy-storage',lambda o:o.update(target='note-a',revision=3),after)
        validate(after)
        with self.assertRaisesRegex(ValueError,'category identity'):compare(self.root,after)
        self.object('legacy-storage',lambda o:o.update(target='storage-category',revision=3),after)
        self.edit('brain.json',lambda m:(m['objects'].remove('legacy-storage'),m.update(tombstones=['legacy-storage'])),after)
        validate(after)
        with self.assertRaisesRegex(ValueError,'category identity'):compare(self.root,after)
    def test_category_alias_not_reused_as_category(self):
        after=Path(self.tmp.name)/'after';shutil.copytree(self.root,after)
        replacement=load(self.root/'objects/storage-category/object.json')
        replacement.update(id='legacy-storage',revision=3)
        self.object('legacy-storage',lambda o:(o.clear(),o.update(replacement)),after)
        validate(after)
        with self.assertRaisesRegex(ValueError,'category redirect identity'):compare(self.root,after)
    def test_flatten_category_alias_after_second_merge(self):
        after=Path(self.tmp.name)/'after';shutil.copytree(self.root,after)
        self.object('storage-category',lambda o:(o.clear(),o.update(id='storage-category',type='redirect',target='database-category',revision=2)),after)
        self.object('legacy-storage',lambda o:o.update(target='database-category',revision=3),after)
        self.assertEqual(compare(self.root,after),11)
        result=resolve_projection(after,'library','by-category')
        self.assertEqual(result['items'][0]['classifications'],['database-category'])

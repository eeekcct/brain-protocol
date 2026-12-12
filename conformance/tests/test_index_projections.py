import hashlib,json,shutil,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from validate import load,validate
from build_index import build,read_index,plan_shards
from projections import resolve_projection
from view_resolver import resolve_view

class IndexedBundle(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)/'demo'
        shutil.copytree(ROOT/'examples/demo',self.root)
    def tearDown(self):self.temp.cleanup()
    def edit(self,path,fn):
        p=self.root/path;d=load(p);fn(d);p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8')
    def manifest(self):return load(self.root/'brain.json')
    def test_single_shard_exact(self):
        build(self.root)
        m=self.manifest();entries=read_index(self.root,m)
        self.assertEqual(validate(self.root),10)
        self.assertEqual(set(entries),set(m['objects']))
        self.assertEqual(entries['pv-note']['metadata']['type'],'redirect')
        self.assertIn('projections',entries['library']['metadata']['data'])
        self.assertNotIn('editions',entries['novel']['metadata']['data'])
        self.assertNotIn('provenance',entries['storage']['metadata'])
    def test_incremental_reuse_and_stale(self):
        build(self.root,1);old=self.manifest()
        self.edit('objects/storage/object.json',lambda o:o.update(title='Updated synthetic title',revision=o['revision']+1))
        with self.assertRaisesRegex(ValueError,'stale or inconsistent index'):validate(self.root)
        build(self.root,1);new=self.manifest();plan=plan_shards(old,new)
        self.assertEqual(len(plan['fetch']),1)
        self.assertEqual(len(plan['reuse']),len(new['index']['shards'])-1)
        self.assertEqual(validate(self.root),10)
        self.assertEqual(plan_shards(new,new)['fetch'],[])
    def test_corruption(self):
        build(self.root);m=self.manifest();p=self.root/m['index']['shards'][0]['path']
        p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'checksum mismatch'):validate(self.root)
    def test_missing_coverage_even_with_correct_hash(self):
        build(self.root);m=self.manifest();d=m['index']['shards'][0];p=self.root/d['path'];s=load(p);s['entries'].pop()
        data=json.dumps(s).encode();p.write_bytes(data);d.update(count=len(s['entries']),sha256=hashlib.sha256(data).hexdigest())
        (self.root/'brain.json').write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError,'coverage mismatch'):validate(self.root)
    def test_repartition_removes_obsolete_declared_shard(self):
        build(self.root);self.assertTrue((self.root/'index/all.json').exists())
        build(self.root,1);self.assertFalse((self.root/'index/all.json').exists())
        self.assertEqual(validate(self.root),10)
    def test_object_projection(self):
        result=resolve_projection(self.root,'library','by-shelf')
        self.assertEqual(result['matched'],1);self.assertEqual(result['returned'],1)
        self.assertEqual(result['items'][0]['id'],'novel')
        self.assertEqual(result['groups'][0]['ids'],['novel'])
        self.assertEqual(resolve_view(self.root,'library','shelf'),result)
    def test_reusable_aggregates(self):
        self.assertEqual(resolve_view(self.root,'activity','shared-total'),resolve_view(self.root,'activity','total'))
        self.assertEqual(resolve_view(self.root,'activity','shared-monthly'),resolve_view(self.root,'activity','monthly'))
        r=resolve_projection(self.root,'activity','monthly-distance')
        self.assertEqual(r['kind'],'rollup');self.assertEqual(r['buckets'][0]['value'],7)
    def test_projection_sort_limit_and_missing(self):
        def change(o):
            o['data']['query']={'type':['concept','record']}
            o['data']['projections']=[{'id':'by-shelf','kind':'objects','select':['title','shelf'],'group_by':'shelf','sort':{'field':'title','direction':'desc'},'limit':1}]
        self.edit('objects/library/object.json',change)
        result=resolve_projection(self.root,'library','by-shelf')
        self.assertGreater(result['matched'],1);self.assertEqual(result['returned'],1)
        self.assertIsNone(result['items'][0]['shelf']);self.assertIsNone(result['groups'][0]['key'])

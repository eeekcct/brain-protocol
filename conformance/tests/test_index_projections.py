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
        build(self.root,1);new=self.manifest();plan=plan_shards(old,new,same_repository=True)
        self.assertEqual(len(plan['fetch']),1)
        self.assertEqual(len(plan['reuse']),len(new['index']['shards'])-1)
        self.assertEqual(validate(self.root),10)
        self.assertEqual(plan_shards(new,new,same_repository=True)['fetch'],[])
    def test_corruption(self):
        build(self.root);m=self.manifest();p=self.root/m['index']['shards'][0]['path']
        data=p.read_bytes();p.write_bytes(b' '+data[1:])
        with self.assertRaisesRegex(ValueError,'checksum mismatch'):validate(self.root)
    def test_missing_coverage_even_with_correct_hash(self):
        build(self.root);m=self.manifest();d=m['index']['shards'][0];p=self.root/d['path'];s=load(p);s['entries'].pop()
        data=json.dumps(s).encode();p.write_bytes(data);d.update(count=len(s['entries']),sha256=hashlib.sha256(data).hexdigest(),size=len(data))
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

    def test_projection_cases(self):
        for case in load(ROOT/'conformance/projection-cases.json'):
            with self.subTest(case=case['projection']):
                self.assertEqual(resolve_projection(self.root,case['collection'],case['projection']),case['expected'])
    def test_scope_blocks_reuse(self):
        build(self.root);m=self.manifest()
        self.assertEqual(plan_shards(m,m)['reuse'],[])
        changed={**m,'id':'another-brain'}
        self.assertEqual(plan_shards(m,changed,same_repository=True)['reuse'],[])
    def test_index_namespace_reserved(self):
        self.edit('brain.json',lambda m:m.update(maintenance='index/all.json'))
        with self.assertRaisesRegex(ValueError,'reserved index namespace'):validate(self.root)
    def test_metadata_mismatch_even_with_correct_shard_hash(self):
        build(self.root);m=self.manifest();d=m['index']['shards'][0];p=self.root/d['path'];s=load(p)
        entry=next(e for e in s['entries'] if e['metadata']['id']=='storage')
        entry['metadata']['title']='Misleading title'
        data=json.dumps(s).encode();p.write_bytes(data);d.update(sha256=hashlib.sha256(data).hexdigest(),size=len(data))
        (self.root/'brain.json').write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError,'stale or inconsistent index'):validate(self.root)
    def test_index_empty_brain(self):
        m={'protocol':'brain','version':'0.1.0-draft','id':'empty','title':'Empty','objects':[]}
        (self.root/'brain.json').write_text(json.dumps(m))
        self.assertEqual(build(self.root)['shards'],[])
        self.assertEqual(read_index(self.root,self.manifest()),{})
        self.assertEqual(validate(self.root),0)

    def test_byte_sizes_and_split(self):
        build(self.root);m=self.manifest();d=m['index']['shards'][0]
        self.assertEqual(d['size'],(self.root/d['path']).stat().st_size)
        entries=read_index(self.root,m)
        for i,e in entries.items():
            self.assertEqual(e['size'],(self.root/'objects'/i/'object.json').stat().st_size)
        # Select a limit large enough for the biggest entry but below the full shard.
        from build_index import encoded
        limit=max(len(encoded({'version':1,'entries':[e]})) for e in entries.values())
        self.assertLess(limit,d['size'])
        build(self.root,max_shard_bytes=limit)
        new=self.manifest();self.assertGreater(len(new['index']['shards']),1)
        self.assertTrue(all(x['size']<=limit for x in new['index']['shards']))
        self.assertEqual(validate(self.root),10)
        build(self.root,max_shard_bytes=d['size'])
        self.assertEqual(self.manifest()['index'],new['index'])
    def test_wrong_byte_size(self):
        build(self.root)
        self.edit('brain.json',lambda m:m['index']['shards'][0].update(size=1))
        with self.assertRaisesRegex(ValueError,'byte size mismatch'):validate(self.root)
    def test_oversize_entry_fails_before_publication(self):
        before=(self.root/'brain.json').read_bytes()
        with self.assertRaisesRegex(ValueError,'single index entry exceeds'):build(self.root,max_shard_bytes=1)
        self.assertEqual((self.root/'brain.json').read_bytes(),before)
        self.assertFalse((self.root/'index').exists())

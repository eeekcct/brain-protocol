import json, sys, unittest, shutil, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from view_resolver import resolve_view, metric

class Views(unittest.TestCase):
    def test_shared_outputs(self):
        cases=json.loads((ROOT/'conformance/view-cases.json').read_text())
        for case in cases:
            with self.subTest(view=case['view']):
                self.assertEqual(resolve_view(ROOT/'examples/demo',case['collection'],case['view']),case['expected'])
    def test_empty(self):
        self.assertEqual(metric([{'x':''}],'x','sum',{'type':'number','unit':'km'}),{'value':None,'unit':'km','count':0,'rows':1})
        self.assertEqual(metric([{'x':''}],'x','count',{'type':'number'})['value'],0)
    def test_overflow(self):
        with self.assertRaises(ValueError): metric([{'x':'1e308'},{'x':'1e308'}],'x','sum',{'type':'number'})
    def test_large_integer(self):
        with self.assertRaises(ValueError): metric([{'x':'9007199254740992'}],'x','sum',{'type':'integer'})

    def test_unlisted_collection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'demo';shutil.copytree(ROOT/'examples/demo',root)
            shutil.copytree(root/'objects/activity',root/'objects/unlisted')
            with self.assertRaisesRegex(ValueError,'not in manifest'):
                resolve_view(root,'unlisted','total')
    def test_stale_derivation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'demo';shutil.copytree(ROOT/'examples/demo',root)
            p=root/'objects/measurements/object.json';o=json.loads(p.read_text())
            o['derivation']={'sources':[{'object':'storage','revision':1}],'method':'aggregate','recipe':'synthetic','reproducible':False}
            p.write_text(json.dumps(o))
            with self.assertRaisesRegex(ValueError,'stale derived dataset'):
                resolve_view(root,'activity','total')

    def test_utc_rollup_boundary_and_nulls(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'demo';shutil.copytree(ROOT/'examples/demo',root)
            (root/'objects/measurements/data.csv').write_text(
                'time,value,lat,lon\n2026-02-01T00:10:00+09:00,3,,\n'
                '2026-02-01t00:00:00z,4,,\n2026-02-02T00:00:00Z,,,\n,5,,\n')
            result=resolve_view(root,'activity','monthly')
            self.assertEqual(result['rows'],4)
            self.assertEqual(result['missing_time'],1)
            self.assertEqual(result['buckets'],[
                {'bucket':'2026-01','value':3,'unit':'km','count':1,'rows':1},
                {'bucket':'2026-02','value':4,'unit':'km','count':1,'rows':2}])
    def test_transitive_stale_derivation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'demo';shutil.copytree(ROOT/'examples/demo',root)
            for i,source,revision in [('measurements','storage',2),('storage','source-01',1)]:
                p=root/'objects'/i/'object.json';o=json.loads(p.read_text())
                o['derivation']={'sources':[{'object':source,'revision':revision}],'method':'aggregate','recipe':'synthetic','reproducible':False}
                p.write_text(json.dumps(o))
            self.assertEqual(resolve_view(root,'activity','total')['value'],7)
            p=root/'objects/source-01/object.json';o=json.loads(p.read_text());o['revision']=2;p.write_text(json.dumps(o))
            with self.assertRaisesRegex(ValueError,'stale derived dataset'):
                resolve_view(root,'activity','total')

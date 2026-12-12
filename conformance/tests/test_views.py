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

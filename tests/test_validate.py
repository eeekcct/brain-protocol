import json, shutil, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from validate import validate,check,load
class Validation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'demo';shutil.copytree(ROOT/'examples/demo',self.root)
    def tearDown(self):self.tmp.cleanup()
    def edit(self,i,fn):
        p=self.root/'objects'/i/'object.json';d=load(p);fn(d);p.write_text(json.dumps(d))
    def test_valid(self):self.assertEqual(validate(self.root),9)
    def test_plan(self):check('changeset',load(ROOT/'examples/changeset.json'))
    def test_redirect_cycle(self):
        self.edit('pv-note',lambda o:o.update(target='pv-note'))
        with self.assertRaises(ValueError):validate(self.root)
    def test_missing_source(self):
        self.edit('storage',lambda o:o['provenance']['sources'][0].update(object='missing'))
        with self.assertRaises(ValueError):validate(self.root)
    def test_bad_chapter(self):
        self.edit('novel',lambda o:o['data']['editions'][0]['chapters'][0].update(object='measurements-no'))
        with self.assertRaises(ValueError):validate(self.root)
    def test_path_escape(self):
        self.edit('storage',lambda o:o['content'][0].update(path='../source-01/body.md'))
        with self.assertRaises(ValueError):validate(self.root)
    def test_bad_chart(self):
        self.edit('activity',lambda o:o['data']['views'][1].update(y='time'))
        with self.assertRaises(ValueError):validate(self.root)
    def test_duplicate_json(self):
        p=self.root/'brain.json';p.write_text('{"id":"a","id":"b"}')
        with self.assertRaises(ValueError):validate(self.root)
    def test_part_of_cycle(self):
        self.edit('storage',lambda o:o.update(relations=[{'type':'part_of','target':'source-01'}]))
        self.edit('source-01',lambda o:o.update(relations=[{'type':'part_of','target':'storage'}]))
        with self.assertRaises(ValueError):validate(self.root)
    def test_csv_header(self):
        (self.root/'objects/measurements/data.csv').write_text('wrong,value,lat,lon\n')
        with self.assertRaises(ValueError):validate(self.root)
if __name__=='__main__':unittest.main()

import json, shutil, sys, tempfile, unittest
from jsonschema.exceptions import ValidationError
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from validate import validate,check,load,compare,check_plan
class Validation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'demo';shutil.copytree(ROOT/'examples/demo',self.root)
    def tearDown(self):self.tmp.cleanup()
    def edit(self,i,fn):
        p=self.root/'objects'/i/'object.json';d=load(p);fn(d);p.write_text(json.dumps(d))
    def test_valid(self):self.assertEqual(validate(self.root),10)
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
    def test_compare_same(self):self.assertEqual(compare(self.root,self.root),10)
    def test_compare_protected(self):
        after=Path(self.tmp.name)/'after';shutil.copytree(self.root,after)
        p=after/'objects/storage/object.json';d=load(p);d['revision']+=1;d['provenance']['agent']='changed';p.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError,'protected unit'):compare(self.root,after)
    def test_compare_revision(self):
        after=Path(self.tmp.name)/'after';shutil.copytree(self.root,after)
        p=after/'objects/storage/body.md';p.write_text('changed')
        with self.assertRaisesRegex(ValueError,'revision increase'):compare(self.root,after)
    def test_exact_chapter(self):
        after=Path(self.tmp.name)/'after';shutil.copytree(self.root,after)
        p=after/'objects/chapter-01/object.json';d=load(p);d['revision']+=1;p.write_text(json.dumps(d))
        (after/'objects/chapter-01/body.md').write_text('changed')
        with self.assertRaisesRegex(ValueError,'exact object'):compare(self.root,after)
    def test_shared_cases(self):
        for case in load(ROOT/'conformance/cases.json'):
            with self.subTest(case=case['id']):
                target=Path(self.tmp.name)/case['id'];shutil.copytree(ROOT/'examples/demo',target)
                for edit in case['edits']:
                    p=target/edit['file'];d=load(p);parts=edit['pointer'][1:].split('/');v=d
                    for part in parts[:-1]:v=v[int(part)] if isinstance(v,list) else v[part]
                    key=int(parts[-1]) if isinstance(v,list) else parts[-1];v[key]=edit['value'];p.write_text(json.dumps(d))
                if case['valid']:validate(target)
                else:
                    with self.assertRaises((ValueError,ValidationError)):validate(target)
    def test_unknown_compaction(self):
        plan=load(ROOT/'examples/changeset.json');c=plan['changes'][0];c.update(operation='compact',targets=[{'id':'storage','expected_revision':2}],units=[{'object':'storage','unit':{'kind':'file','selector':'body.md'},'disposition':'unknown','reason':'uncertain'}]);check_plan(plan)
        with self.assertRaisesRegex(ValueError,'unknown loss'):check_plan(plan,self.root)
if __name__=='__main__':unittest.main()

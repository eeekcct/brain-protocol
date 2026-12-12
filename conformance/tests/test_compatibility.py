import json, shutil, sys, tempfile, unittest
from pathlib import Path
from jsonschema.exceptions import ValidationError
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from validate import validate,load,compare

class Compatibility(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.base=Path(self.tmp.name)/'base'
        self.after=Path(self.tmp.name)/'after'
        shutil.copytree(ROOT/'examples/demo',self.base)
    def tearDown(self):self.tmp.cleanup()
    def edit(self,root,path,fn):
        p=root/path;d=load(p);fn(d);p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8')
    def copy(self):shutil.copytree(self.base,self.after)
    def test_opaque_original_and_unlisted(self):
        raw=b'\x00\xff\x01opaque'
        p=self.base/'objects/source-01/raw.bin';p.write_bytes(raw)
        self.edit(self.base,'objects/source-01/object.json',lambda o:o['content'].append({'role':'attachment','path':'raw.bin','media_type':'application/octet-stream'}))
        (self.base/'legacy.bin').write_bytes(raw)
        self.assertEqual(validate(self.base),10)
        self.copy()
        (self.after/'objects/source-01/raw.bin').write_bytes(b'changed')
        self.edit(self.after,'objects/source-01/object.json',lambda o:o.update(revision=2))
        with self.assertRaisesRegex(ValueError,'exact object'):compare(self.base,self.after)
    def test_manifest_extension_preserved(self):
        self.edit(self.base,'brain.json',lambda m:m.update(extensions={'example.org:future':{'v':False}}))
        self.copy()
        self.edit(self.after,'brain.json',lambda m:m['extensions']['example.org:future'].update(v=0))
        with self.assertRaisesRegex(ValueError,'opaque manifest extension'):compare(self.base,self.after)
    def test_opaque_values_preserved_and_additions_allowed(self):
        path='objects/storage/object.json'
        self.edit(self.base,path,lambda o:o.update(extensions={'example.org:opaque':{'a':[0,False,None]}},profiles={**o['profiles'],'example.org:future':{'version':3,'data':{'x':None}}},relations=[{'type':'example.org:link','target':'source-01'}]))
        self.copy()
        self.edit(self.after,path,lambda o:(o.update(revision=3),o['extensions'].update({'example.org:new':1})))
        self.assertEqual(compare(self.base,self.after),10)
        self.edit(self.after,path,lambda o:o['profiles'].pop('example.org:future'))
        with self.assertRaisesRegex(ValueError,'opaque profile'):compare(self.base,self.after)
    def test_opaque_relation_preserved(self):
        path='objects/storage/object.json'
        self.edit(self.base,path,lambda o:o.update(relations=[{'type':'example.org:link','target':'source-01'}]))
        self.copy()
        self.edit(self.after,path,lambda o:o.update(revision=3,relations=[]))
        with self.assertRaisesRegex(ValueError,'opaque relation'):compare(self.base,self.after)
    def test_opaque_object_cannot_be_redirected(self):
        path='objects/learning/object.json'
        self.edit(self.base,path,lambda o:o.update(extensions={'example.org:opaque':{'source':'unknown'}}))
        self.copy()
        # A redirect to a compatible collection keeps all ordinary references resolvable.
        self.edit(self.after,path,lambda o:(o.clear(),o.update(id='learning',type='redirect',target='library',revision=2)))
        validate(self.after)
        with self.assertRaisesRegex(ValueError,'opaque object extension'):compare(self.base,self.after)
    def test_unknown_version_or_required_feature_rejected(self):
        for field,value in [('version','9.0'),('required_features',['example.org:required'])]:
            with self.subTest(field=field):
                manifest=self.base/'brain.json';original=manifest.read_bytes()
                self.edit(self.base,'brain.json',lambda m:m.update({field:value}))
                with self.assertRaises((ValueError,ValidationError)):validate(self.base)
                manifest.write_bytes(original)

"""Portable design entry points, scoped references and model edition checks."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from blueprint import BLUEPRINT
from build_index import build, encoded, metadata
from paged import convert
from scene import MODEL
from validate import compare, load, validate


class BlueprintTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = shutil.copytree(ROOT/'examples/blueprint', self.base/'service')
        self.design = self.root/'objects/delivery/object.json'

    def edit(self, path, change):
        obj = load(path)
        change(obj)
        path.write_bytes(encoded(obj))

    def reject(self, change, message=None, *, path=None):
        path = path or self.design
        original = path.read_bytes()
        try:
            self.edit(path, lambda obj: change(obj['profiles'][BLUEPRINT]['data']))
            with self.assertRaisesRegex(ValueError if message else ValidationError, message or '.'):
                validate(path.parents[2])
        finally:
            path.write_bytes(original)

    def test_without_geometry_or_related_objects(self):
        # A single spec can describe a design without components or independent resources.
        obj = load(self.design)
        obj.pop('relations')
        obj['profiles'][BLUEPRINT]['data'] = dict(intent='Preserve order', specifications=[
            dict(id='fifo', label='FIFO', basis='requirement', value=True)])
        self.design.write_bytes(encoded(obj))
        validate(self.root)
        self.reject(lambda d: d.pop('specifications'))
        self.reject(lambda d: d['specifications'][0].update(unit='items'))
        self.reject(lambda d: d.update(intent='  '))
        self.reject(lambda d: d.update(command='inert'))

    def test_profile_contract(self):
        original = self.design.read_bytes()
        for change in (lambda o: o.update(type='asset'),
                       lambda o: o['profiles'][BLUEPRINT].update(version=2)):
            self.edit(self.design, change)
            with self.assertRaises(ValidationError):
                validate(self.root)
            self.design.write_bytes(original)

    def test_local_names_and_topology(self):
        validate(self.root)  # feedback in connections is legal
        for key in ('components', 'connections', 'specifications', 'resources'):
            self.reject(lambda d: d[key].append(d[key][0]), 'duplicate id')
        self.reject(lambda d: d['components'][1].update(parent='worker'), 'hierarchy cycle')
        self.reject(lambda d: d['components'][0].update(parent='none'), 'unknown blueprint parent')
        self.reject(lambda d: d['connections'][0].update(to='none'), 'unknown connection')
        self.reject(lambda d: d['components'][0].update(resources=['none']), 'component resource')
        self.reject(lambda d: d['specifications'][0].update(component='none'), 'specification component')
        self.reject(lambda d: d['specifications'][1].update(evidence=['none']), 'specification evidence')
        self.reject(lambda d: d['specifications'][1].update(basis='guess'))
        for key in ('none', 'sizing'):
            self.reject(lambda d: d.update(primary=key), 'primary representation')

    def test_roles_edges_and_pins(self):
        self.reject(lambda d: d.update(subject='unknown'), 'unresolved')
        self.reject(lambda d: d['resources'][1].update(object='channel'), 'resource type')
        self.reject(lambda d: d['resources'][1].update(role='recipe'), 'resource profile')
        self.reject(lambda d: d['resources'][0].update(revision=2), 'future')
        self.reject(lambda d: d['resources'][0].pop('path'))
        self.reject(lambda d: d['resources'][0].pop('sha256'))
        self.reject(lambda d: d['resources'][0].update(role='model'))
        self.reject(lambda d: d['resources'][0].update(path='../flow.svg'), 'path')
        self.reject(lambda d: d['resources'][0].update(path='missing.svg'), 'content')
        self.reject(lambda d: d['resources'][0].update(sha256='0'*64), 'digest')
        self.edit(self.design, lambda o: o['relations'][1].update(type='related_to'))
        with self.assertRaisesRegex(ValueError, 'missing relation'):
            validate(self.root)

    def test_redirect_and_past_file_do_not_bind_to_current_bytes(self):
        self.edit(self.root/'objects/layout/object.json', lambda o: o.update(revision=2))
        self.edit(self.design, lambda o: o['profiles'][BLUEPRINT]['data']['resources'][0].update(
            sha256='0'*64))
        validate(self.root)
        self.reject(lambda d: d['resources'][0].update(path='../old'), 'path')
        self.reject(lambda d: d['resources'][0].update(revision=2), 'digest')
        (self.root/'objects/layout/object.json').write_bytes(encoded(
            dict(id='layout', type='redirect', target='channel', revision=2)))
        self.edit(self.design, lambda o: o['relations'].pop(1))
        validate(self.root)
        self.reject(lambda d: d['resources'][0].update(revision=3), 'future')
        self.edit(self.design, lambda o: o['relations'].append(dict(type='references', target='delivery')))
        self.reject(lambda d: d.update(subject='delivery'), 'self-referencing')

    def test_model_part_bindings_follow_the_pinned_edition(self):
        root = shutil.copytree(ROOT/'examples/scene', self.base/'tiles')
        tile = root/'objects/tile/object.json'
        def wrong_part(d):
            d['resources'][0]['parts'][0]['part'] = 'missing'
        self.reject(wrong_part, 'unknown blueprint model part', path=tile)
        self.reject(lambda d: d['resources'][0]['parts'][0].update(component='none'),
                    'unknown mapped component', path=tile)
        self.reject(lambda d: d['resources'][0].update(role='scene'), path=tile)
        self.reject(lambda d: d['resources'][1].update(role='model'), 'resource profile', path=tile)
        def retain(obj):
            obj['revision'] = 2
            data = obj['profiles'][MODEL]['data']
            data['previous'] = [dict(revision=1, binding=data.copy())]
        self.edit(root/'objects/sample/object.json', retain)
        validate(root)
        self.reject(wrong_part, 'unknown blueprint model part', path=tile)

    def test_retained_model_is_not_an_unavailable_revision(self):
        root = shutil.copytree(ROOT/'examples/scene', self.base/'history')
        tile = root/'objects/tile/object.json'
        def retain(obj):
            obj['revision'] = 3
            data = obj['profiles'][MODEL]['data']
            data['previous'] = [dict(revision=1, binding=data.copy())]
        self.edit(root/'objects/sample/object.json', retain)

        def select(data, role, revision):
            data.pop('primary', None)
            resource = data['resources'][0]
            resource.pop('parts', None)
            resource.update(role=role, revision=revision)

        # No binding for revision 2. Never infer its role from revisions 1 or 3.
        self.edit(tile, lambda o: select(o['profiles'][BLUEPRINT]['data'], 'scene', 2))
        validate(root)
        for role in ('scene', 'recipe', 'record', 'decision', 'blueprint'):
            with self.subTest(role=role):
                self.reject(lambda d: select(d, role, 1), 'retained model', path=tile)

    def test_recipe_and_record_are_separate_resources(self):
        root = shutil.copytree(ROOT/'examples/recipe', self.base/'plan')
        self.edit(root/'brain.json', lambda m: m['objects'].append('design'))
        design = load(self.design)
        design.update(id='design', title='Line filter', relations=[
            dict(type='references', target=i) for i in ('deduplicate', 'trial')])
        design.pop('summary')
        design['profiles'][BLUEPRINT]['data'] = dict(
            intent='Keep the first occurrence of each line.',
            components=[dict(id='filter', label='Filter', resources=['plan', 'run'])],
            resources=[dict(id='plan', role='recipe', label='Procedure', object='deduplicate', revision=1),
                       dict(id='run', role='record', label='Trial', object='trial', revision=1)])
        path = root/'objects/design/object.json'
        path.parent.mkdir()
        path.write_bytes(encoded(design))
        validate(root)
        self.reject(lambda d: d['resources'][0].update(object='trial'), 'resource profile', path=path)

    def test_entry_point_index_and_paged_roundtrip(self):
        manifest = load(self.root/'brain.json')
        obj = load(self.design)
        self.assertEqual(manifest['entry_points'][0]['target'], obj['id'])
        self.assertNotIn('profiles', metadata(obj, manifest))
        build(self.root)
        self.assertEqual(validate(self.root), 4)
        packed = self.base/'packed'
        convert(self.root, packed)
        self.assertEqual(compare(self.root, packed), 4)

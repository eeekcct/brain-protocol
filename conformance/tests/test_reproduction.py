"""Synthetic recipe and GLB checks, including historical pins and partial attempts."""
import json
import shutil
import struct
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_index import build, encoded
from inspect_migration import inspect
from paged import convert
from reproduction import RECIPE, RUN
from scene import MODEL, SCENE, VARIANTS, select_part
from validate import compare, load, validate, validator


class Reproduction(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.recipe = shutil.copytree(ROOT/'examples/recipe', self.base/'recipe')
        self.scene = shutil.copytree(ROOT/'examples/scene', self.base/'scene')
        self.plan = self.recipe/'objects/deduplicate/object.json'
        self.run = self.recipe/'objects/trial/object.json'
        self.asset = self.scene/'objects/sample/object.json'
        self.pair = self.scene/'objects/pair/object.json'
        self.display = self.scene/'objects/display/object.json'
        self.parts = self.asset.with_name('parts.json')
        self.glb = self.asset.with_name('tile.glb')

    def invalid(self, path, change, message=None):
        original = path.read_bytes()
        data = load(path)
        change(data)
        path.write_bytes(encoded(data))
        try:
            error = ValidationError if message is None else ValueError
            with self.assertRaisesRegex(error, message or '.'):
                validate(path.parents[2])
        finally:
            path.write_bytes(original)

    def test_flat_index_paged(self):
        for kind in ('object', 'model-parts'):
            v = validator(kind)
            v.check_schema(v.schema)
        for root in (self.recipe, self.scene):
            size = validate(root)
            build(root)
            self.assertEqual(validate(root), size)
            packed = self.base/(root.name + '-paged')
            convert(root, packed)
            self.assertEqual(validate(packed), size)
            self.assertEqual(compare(root, packed), size)

    def test_profile_contracts(self):
        self.invalid(self.plan, lambda o: o['profiles'].pop('brain:procedure'))
        self.invalid(self.plan, lambda o: o['profiles'][RECIPE].update(version=2))
        self.invalid(self.run, lambda o: o.update(type='asset'))
        self.invalid(self.asset, lambda o: o.update(type='record'))
        self.invalid(self.asset, lambda o: o['profiles'][MODEL].update(version=1))
        self.invalid(self.plan, lambda o: o['profiles'][RECIPE]['data'].update(command='untrusted'))

    def test_plan_dependencies_and_evidence(self):
        def plan(o):
            return o['profiles'][RECIPE]['data']
        self.invalid(self.plan, lambda o: plan(o)['steps'].reverse(), 'procedure step')
        self.invalid(self.plan, lambda o: plan(o)['steps'][0].update(after=['inspect']), 'dependency')
        self.invalid(self.plan, lambda o: plan(o)['steps'][0].update(inputs=['x']), 'input coverage')
        self.invalid(self.plan, lambda o: plan(o)['steps'][1].update(outputs=['unique']), 'producer')
        self.invalid(self.plan, lambda o: plan(o)['steps'][1].pop('checks'), 'check coverage')
        self.invalid(self.plan, lambda o: plan(o)['checks'][0].update(output='x'), 'before output')
        self.invalid(self.plan, lambda o: o.pop('relations'), 'missing relation')
        self.invalid(self.plan, lambda o: plan(o)['inputs'][0]['file'].update(path='../x'), 'path')
        self.invalid(self.plan, lambda o: plan(o)['inputs'][0]['file'].update(sha256='0'*64), 'digest')
        self.invalid(self.plan, lambda o: plan(o)['steps'][0].update(decisions=['draft']), 'relation')

    def test_run_coverage_and_substitutions(self):
        def run(o):
            return o['profiles'][RUN]['data']
        self.invalid(self.run, lambda o: run(o)['recipe'].update(revision=2), 'future')
        self.invalid(self.run, lambda o: run(o).update(inputs=[]), 'required input')
        self.invalid(self.run, lambda o: run(o).update(outputs=[]), 'produced output')
        self.invalid(self.run, lambda o: run(o)['outputs'][0].update(id='missing'), 'unknown run')
        self.invalid(self.run, lambda o: run(o)['inputs'][0].update(file=run(o)['outputs'][0]['file']),
                     'substitution')
        self.invalid(self.run, lambda o: run(o)['results'][0].update(unit='bytes'), 'unit')
        self.invalid(self.run, lambda o: run(o)['results'][0].pop('value'), 'observation')
        self.invalid(self.run, lambda o: run(o)['steps'][0].update(log='missing.txt'), 'content')
        self.invalid(self.run, lambda o: run(o)['results'][0].update(check='other'), 'run check')
        self.invalid(self.run, lambda o: run(o)['results'][0].update(status='not-run'), 'missing check')

    def test_manual_recipe_and_blocked_run(self):
        plan, run = load(self.plan), load(self.run)
        a, b = plan['profiles'][RECIPE]['data'], run['profiles'][RUN]['data']
        for obj in (a, b):
            for key in ('inputs', 'outputs'):
                item = obj[key][0]
                item.pop('file', None)
                item.pop('media_type', None)
                item['description'] = 'On paper'
        plan.pop('relations')
        run['relations'] = run['relations'][:1]
        self.plan.write_bytes(encoded(plan))
        self.run.write_bytes(encoded(run))
        validate(self.recipe)
        b.update(inputs=[], outputs=[], results=[dict(check='count', status='not-run')])
        b['steps'][0]['status'] = 'blocked'
        b['steps'][1]['status'] = 'not-run'
        self.run.write_bytes(encoded(run))
        validate(self.recipe)

    def test_past_plan_is_not_reinterpreted(self):
        plan = load(self.plan)
        plan['revision'] += 1
        data = plan['profiles'][RECIPE]['data']
        data['checks'][0]['id'] = 'other'
        data['steps'][1]['checks'] = ['other']
        self.plan.write_bytes(encoded(plan))
        validate(self.recipe)
        self.invalid(self.run, lambda o: o['profiles'][RUN]['data']['recipe'].update(revision=2),
                     'run check')
        trial = load(self.run)
        trial['revision'] += 1
        trial['profiles'][RUN]['data']['results'][0]['value'] = 3
        self.run.write_bytes(encoded(trial))
        with self.assertRaisesRegex(ValueError, 'existing recipe run'):
            compare(ROOT/'examples/recipe', self.recipe)

    def test_parent_selection_and_link_origin(self):
        validate(self.scene)
        mapping = load(self.parts)
        self.assertEqual(select_part(mapping, 'square')['nodes'], ['a', 'b'])
        selected = select_part(mapping, 'upper')
        self.assertEqual(selected['nodes'], ['b'])
        self.assertEqual(selected['links'][0]['part'], 'square')
        self.assertEqual(selected['links'][0]['link']['target'], 'tile')
        with self.assertRaisesRegex(ValueError, 'unknown part'):
            select_part(mapping, 'removed')

    def test_scene_structure(self):
        self.invalid(self.asset, lambda o: o.pop('relations'), 'missing relation')
        self.invalid(self.asset, lambda o: o['content'][0].update(role='attachment'), 'content')
        self.invalid(self.parts, lambda m: m.update(modelSha256='0'*64), 'stale')
        self.invalid(self.parts, lambda m: m['parts'][1].update(parent='unknown'), 'parent')
        self.invalid(self.parts, lambda m: m['parts'][0].update(parent='upper'), 'cycle')
        self.invalid(self.parts, lambda m: m['parts'][2].update(nodes=['a']), 'assigned')
        self.invalid(self.parts, lambda m: m['parts'][1].update(nodes=['z']), 'unknown')
        self.invalid(self.parts, lambda m: m['parts'][1].update(nodes=[]), 'empty leaf')
        self.invalid(self.parts, lambda m: m['parts'][1].update(id='upper'), 'duplicate')
        self.invalid(self.parts, lambda m: m['parts'][0]['links'][0].update(type='part_of'), 'relation')
        self.invalid(self.parts, lambda m: m['parts'][0]['links'][0].update(quote='missing'), 'quote')
        self.invalid(self.parts, lambda m: m['parts'][0]['links'][0].pop('revision'))
        self.glb.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'digest'):
            validate(self.scene)

    def test_glb_bindings(self):
        def mapping(gltf):
            return gltf['meshes'][0]['primitives'][0]['extensions'][VARIANTS]['mappings'][0]

        source = self.glb.read_bytes()
        size = struct.unpack_from('<I', source, 12)[0]
        for change, message in [
            (lambda g: g['nodes'][2]['extras'].update(brainNodeId='a'), 'duplicate'),
            (lambda g: g['nodes'][0].update(children=[0]), 'repeated'),
            (lambda g: g['buffers'][0].update(uri='remote.bin'), 'URI'),
            (lambda g: mapping(g).update(material=12), 'invalid mapped material'),
            (lambda g: mapping(g).update(variants=[0, 0]), 'invalid variant mapping'),
            (lambda g: g.update(scene=3), 'default scene'),
            (lambda g: g['nodes'][0].update(children=[1]), 'unknown or already'),
        ]:
            with self.subTest(message=message):
                gltf = json.loads(source[20:20+size])
                change(gltf)
                raw = encoded(gltf)
                raw += b' ' * (-len(raw) % 4)
                total = len(source) - size + len(raw)
                data = struct.pack('<4sIII4s', b'glTF', 2, total, len(raw), b'JSON') + raw + source[20+size:]
                self.glb.write_bytes(data)
                asset, parts = load(self.asset), load(self.parts)
                asset['profiles'][MODEL]['data']['sha256'] = parts['modelSha256'] = sha256(data).hexdigest()
                self.asset.write_bytes(encoded(asset))
                self.parts.write_bytes(encoded(parts))
                with self.assertRaisesRegex(ValueError, message):
                    validate(self.scene)

    def test_model_versions_and_scene_identity(self):
        self.assertEqual(inspect(self.scene)['retired_profiles'], {})
        asset = load(self.asset)
        asset['profiles'][MODEL]['version'] = 1
        self.asset.write_bytes(encoded(asset))
        self.assertEqual(inspect(self.scene)['retired_profiles'], {MODEL: 1})
        with self.assertRaises(ValidationError):
            validate(self.scene)

    def test_material_bindings(self):
        def model(o):
            return o['profiles'][MODEL]['data']
        self.invalid(self.asset, lambda o: model(o)['materials'][0].update(index=100), 'materials index')
        self.invalid(self.asset, lambda o: model(o)['materials'][1].update(index=0), 'duplicate index')
        self.invalid(self.asset, lambda o: model(o)['materials'][1].update(id='ivory'), 'duplicate id')
        self.invalid(self.asset, lambda o: model(o)['variants'][0].update(index=1), 'unmapped variant')
        self.invalid(self.asset, lambda o: model(o)['animations'][0].update(index=99), 'animations index')
        self.invalid(self.asset, lambda o: o['relations'].pop(), 'missing relation')
        self.invalid(self.asset, lambda o: o['profiles'].update(load(self.pair)['profiles']))

    def test_instance_selectors_and_pin(self):
        def second(o):
            return o['profiles'][SCENE]['data']['instances'][1]
        self.invalid(self.pair, lambda o: second(o).update(id='plain'), 'duplicate id')
        self.invalid(self.pair, lambda o: second(o).update(variant='ivory'), 'unknown material variant')
        self.invalid(self.pair, lambda o: second(o)['pose'].update(animation='x'), 'unknown animation')
        self.invalid(self.pair, lambda o: second(o)['pose'].update(seconds=-1))
        self.invalid(self.pair, lambda o: second(o).update(revision=2), 'future pinned')
        self.invalid(self.pair, lambda o: o.pop('relations'), 'missing relation')
        self.invalid(self.display, lambda o: second(o).update(variant='glazed'), 'nested scene')
        # A revised palette cannot silently rebind a historical selection.
        asset = load(self.asset)
        asset['revision'] = 2
        asset['profiles'][MODEL]['data'].pop('variants')
        self.asset.write_bytes(encoded(asset))
        validate(self.scene)
        self.invalid(self.pair, lambda o: second(o).update(revision=2), 'unknown material variant')

    def test_scene_graph(self):
        def redirect(o, target):
            o['relations'][0]['target'] = target
            o['profiles'][SCENE]['data']['instances'] = [dict(id='one', object=target, revision=1)]
        self.invalid(self.pair, lambda o: redirect(o, 'tile'), 'expected a model or scene')
        self.invalid(self.pair, lambda o: redirect(o, 'pair'), 'scene composition cycle')
        self.invalid(self.pair, lambda o: redirect(o, 'display'), 'scene composition cycle')

    def test_spatial_parameters(self):
        def scene(o):
            return o['profiles'][SCENE]['data']
        self.invalid(self.display, lambda o: scene(o)['camera'].update(yfov=4))
        self.invalid(self.display, lambda o: scene(o)['lights'][0].update(lux=-1))
        self.invalid(self.display, lambda o: scene(o)['lights'][0].update(color=[1, 0, 2]))
        self.invalid(self.display, lambda o: scene(o)['camera'].update(rotation=[0, 0, 0, 0]), 'unit')
        self.invalid(self.display, lambda o: scene(o)['instances'][0].update(rotation=[1, 1, 0, 0]), 'unit')
        self.invalid(self.display, lambda o: scene(o)['instances'][0].update(scale=[1, 1, 0]))
        self.invalid(self.display, lambda o: scene(o)['instances'][0].update(translation=[1, 1]))

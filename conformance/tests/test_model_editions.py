"""Exercise model editions, selector continuity and independent placement state."""
import copy
import shutil
import struct
import sys
import tempfile
import unittest
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))

from build_index import encoded
from model_controls import control_samples, hidden_nodes
from model_history import MODEL, model_at
from paged import convert
from scene import SCENE, rebind_parts, select_part
from validate import compare, decode, load, validate

SOURCE = ROOT/'examples/scene'


def rewrite(original, destination, change):
    raw = original.read_bytes()
    size = struct.unpack_from('<I', raw, 12)[0]
    gltf = decode(raw[20:20 + size])
    change(gltf)
    data = encoded(gltf)
    data += b' ' * (-len(data) % 4)
    header = struct.pack('<4sIII4s', b'glTF', 2, len(raw) - size + len(data), len(data), b'JSON')
    destination.write_bytes(header + data + raw[20 + size:])


class Editions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = shutil.copytree(SOURCE, self.base/'flat')
        self.folder = self.root/'objects/sample'
        self.meta = self.folder/'object.json'
        self.asset = load(self.meta)
        self.data = self.asset['profiles'][MODEL]['data']
        self.original = self.folder/'tile.glb'
        self.new = self.folder/'tile-2.glb'
        self.parts = self.folder/'parts.json'
        self.pair = self.root/'objects/pair/object.json'

    def update(self, path, mutate):
        value = load(path)
        mutate(value)
        path.write_bytes(encoded(value))

    def reject(self, path, mutate, message=None):
        raw = path.read_bytes()
        try:
            self.update(path, mutate)
            with self.assertRaisesRegex(ValueError if message else ValidationError, message or '.'):
                validate(self.root)
        finally:
            path.write_bytes(raw)

    def publish(self):
        # Reorder nodes, including their indices in animation channels.
        def reorder(gltf):
            gltf['nodes'][1:3] = reversed(gltf['nodes'][1:3])
            gltf['animations'][1]['channels'][0]['target']['node'] = 2
        rewrite(self.original, self.new, reorder)
        new_map = rebind_parts(load(self.parts), self.original, self.new, decode)
        (self.folder/'parts-2.json').write_bytes(encoded(new_map))
        self.asset['content'].extend([
            dict(role='primary', path=self.new.name, media_type='model/gltf-binary'),
            dict(role='attachment', path='parts-2.json', media_type='application/json')])
        self.asset['revision'] = 2
        old = copy.deepcopy(self.data)
        self.data.update(previous=[dict(revision=1, binding=old)], model=self.new.name,
                         parts='parts-2.json', sha256=new_map['modelSha256'])
        self.meta.write_bytes(encoded(self.asset))

    def test_exact_history_and_round_trip(self):
        self.publish()
        self.assertEqual(compare(SOURCE, self.root), 5)
        self.assertIsNone(model_at(self.asset, 3))
        for revision, filename in [(1, 'tile.glb'), (2, 'tile-2.glb')]:
            binding = model_at(self.asset, revision)
            self.assertEqual(binding['model'], filename)
            self.assertEqual(binding['sha256'], sha256((self.folder/filename).read_bytes()).hexdigest())
            part = select_part(load(self.folder/binding['parts']), 'upper')
            self.assertEqual(part['nodes'], ['b'])
            self.assertEqual(part['links'][0]['link']['target'], 'tile')
        convert(self.root, self.base/'packed')
        self.assertEqual(compare(SOURCE, self.base/'packed'), 5)

    def test_multiple_publications_and_protected_paths(self):
        self.publish()
        middle = shutil.copytree(self.root, self.base/'middle')
        history = self.data.pop('previous')
        history.append(dict(revision=2, binding=copy.deepcopy(self.data)))
        self.asset['revision'] = 3
        self.data['previous'] = history
        self.data['parts'] = 'parts-3.json'
        self.asset['content'].append(dict(role='attachment', path='parts-3.json',
                                          media_type='application/json'))
        mapping = load(self.folder/'parts-2.json')
        mapping['parts'][0]['label'] = 'New label'
        (self.folder/'parts-3.json').write_bytes(encoded(mapping))
        self.meta.write_bytes(encoded(self.asset))
        compare(SOURCE, self.root)
        compare(middle, self.root)
        # Explicit retention selectors still take priority over the append rule.
        protection = dict(fidelity='exact', history='full', protect=[dict(kind='pointer',
                          selector='/profiles/brain:model-3d/data/parts')])
        for path in (middle/'objects/sample/object.json', self.meta):
            self.update(path, lambda o: o.update(retention=protection))
        with self.assertRaisesRegex(ValueError, 'protected unit changed'):
            compare(middle, self.root)

    def test_previous_binding_is_immutable(self):
        self.publish()
        for mutation in [lambda: self.data['previous'][0]['binding'].pop('subject'),
                         lambda: self.data.pop('previous')]:
            mutation()
            with self.assertRaisesRegex(ValueError, 'previous model binding'):
                self.meta.write_bytes(encoded(self.asset))
                compare(SOURCE, self.root)

    def test_exact_protection_is_not_relaxed(self):
        self.publish()
        self.update(self.parts, lambda m: m['parts'][0].update(label='Rewritten'))
        with self.assertRaisesRegex(ValueError, 'exact object content'):
            compare(SOURCE, self.root)
        shutil.copyfile(SOURCE/'objects/sample/parts.json', self.parts)
        (self.folder/'other.bin').write_bytes(b'unrelated')
        self.asset['content'].append(dict(role='attachment', path='other.bin',
                                          media_type='application/octet-stream'))
        self.meta.write_bytes(encoded(self.asset))
        with self.assertRaisesRegex(ValueError, 'exact object content'):
            compare(SOURCE, self.root)
        self.original.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'digest'):
            validate(self.root)

    def test_historical_selectors_use_their_own_bindings(self):
        self.publish()
        self.data.pop('variants')
        self.meta.write_bytes(encoded(self.asset))
        compare(SOURCE, self.root)
        self.reject(self.pair, lambda o: o['profiles'][SCENE]['data']['instances'][1].update(revision=2),
                    'unknown material variant')
        self.reject(self.meta, lambda o: o['profiles'][MODEL]['data']['previous'][0].update(revision=2),
                    'revision order')

    def test_identity_loss_or_reassignment(self):
        for name, change in [
            ('absent', lambda g: g['nodes'][1].pop('extras')),
            ('duplicate', lambda g: g['nodes'][1]['extras'].update(brainNodeId='b')),
        ]:
            with self.subTest(case=name):
                rewrite(self.original, self.new, change)
                with self.assertRaisesRegex(ValueError, 'node ID changes|duplicate'):
                    rebind_parts(load(self.parts), self.original, self.new, decode)
        self.publish()

        def swap(mapping):
            mapping['parts'][1]['nodes'], mapping['parts'][2]['nodes'] = ['b'], ['a']
        self.reject(self.folder/'parts-2.json', swap, 'reassigned stable node')

    def test_retirement_and_no_recycling(self):
        self.publish()
        self.data.pop('parts')
        self.data['model'] = 'tile-3.glb'
        third = self.folder/'tile-3.glb'
        def remove_ids(gltf):
            for node in gltf['nodes']:
                node.pop('extras', None)
        rewrite(self.new, third, remove_ids)
        self.data['sha256'] = sha256(third.read_bytes()).hexdigest()
        self.asset['content'].append(dict(role='primary', path=third.name, media_type='model/gltf-binary'))
        self.meta.write_bytes(encoded(self.asset))
        with self.assertRaisesRegex(ValueError, 'retired'):
            validate(self.root)
        self.data['retired'] = dict(nodes=['a','b'], parts=['square','upper','lower'])
        self.meta.write_bytes(encoded(self.asset))
        validate(self.root)
        history = self.data.pop('previous')
        history.append(dict(revision=2, binding=copy.deepcopy(self.data)))
        self.asset['revision'] = 3
        self.asset['profiles'][MODEL]['data'] = dict(history[0]['binding'], previous=history)
        self.meta.write_bytes(encoded(self.asset))
        with self.assertRaisesRegex(ValueError, 'reused retired'):
            validate(self.root)

    def test_controls_and_groups(self):
        controls = {c['id']: c for c in self.data['controls']}
        first = load(self.pair)['profiles'][SCENE]['data']['instances'][0]
        self.assertEqual(control_samples(controls, first['controls']),
                         {'lift': Decimal('0.2'), 'offset': Decimal('0.75')})
        self.assertEqual(control_samples(controls, {'separation': 100}), {'lift': 0, 'offset': 1})
        mapping = load(self.parts)
        self.assertEqual(hidden_nodes(mapping, {}), set())
        self.assertEqual(hidden_nodes(mapping, {'surface': False, 'detail': True}), {'a','b'})
        self.assertEqual(hidden_nodes(mapping, {'detail': False}), {'a'})
        mapping['groups'][0].update(parts=['square'], visible=False)
        self.assertEqual(hidden_nodes(mapping, {}), {'a','b'})

    def test_invalid_control_channels_and_groups(self):
        def control(o):
            return o['profiles'][MODEL]['data']['controls'][0]
        self.reject(self.meta, lambda o: control(o).update(animation='offset'), 'conflicting')
        self.reject(self.meta, lambda o: control(o).update(default=-1), 'range')
        self.reject(self.meta, lambda o: control(o).update(end=0), 'interval')
        self.reject(self.meta, lambda o: control(o).update(animation='gone'), 'unknown control animation')
        self.reject(self.parts, lambda m: m['groups'][0].update(parts=['x']), 'group part')
        self.reject(self.parts, lambda m: m['groups'][0].update(id='detail'), 'duplicate')
        def first(o):
            return o['profiles'][SCENE]['data']['instances'][0]
        self.reject(self.pair, lambda o: first(o).update(controls={'height': 1}), 'range')
        self.reject(self.pair, lambda o: first(o).update(controls={'x': 0}), 'unknown control')
        self.reject(self.pair, lambda o: first(o).update(visibility={'x': True}), 'visibility group')
        self.reject(self.pair, lambda o: first(o).update(pose={'animation':'lift','seconds':0}), 'conflicts')

    def test_only_nondefault_scene_uses_variant(self):
        def move(gltf):
            gltf['meshes'].append(copy.deepcopy(gltf['meshes'][0]))
            gltf['meshes'][0]['primitives'][0].pop('extensions')
            gltf['nodes'].append({'mesh': 1})
            gltf['scenes'].append({'nodes': [len(gltf['nodes'])-1]})
        rewrite(self.original, self.original, move)
        digest = sha256(self.original.read_bytes()).hexdigest()
        self.data['sha256'] = digest
        self.meta.write_bytes(encoded(self.asset))
        self.update(self.parts, lambda m: m.update(modelSha256=digest))
        with self.assertRaisesRegex(ValueError, 'unreachable material'):
            validate(self.root)
        self.data.pop('materials')
        self.meta.write_bytes(encoded(self.asset))
        with self.assertRaisesRegex(ValueError, 'unmapped variant'):
            validate(self.root)

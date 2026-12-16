import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_index import build, digest, encoded
from entity_graph import EXTERNAL_PROFILE, external_links
from external_links import resolve_links
from neighborhood import Neighborhood
from paged import convert
from validate import validate, load


class External(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root, self.other = self.base / 'a', self.base / 'b'
        shutil.copytree(ROOT / 'examples/linked-graph', self.root)
        shutil.copytree(ROOT / 'examples/linked-catalog', self.other)
        self.source = self.root / 'objects/manual/object.json'
        self.target = self.other / 'objects/language/object.json'
        self.mounts = {'linked-catalog': self.other}

    def edit(self, **fields):
        obj = load(self.source)
        external_links(obj)[0].update(fields)
        self.source.write_bytes(encoded(obj))

    def test_no_local_fallback_or_automatic_discovery(self):
        result = resolve_links(self.root, 'manual', {})
        self.assertEqual(result['coverage'], 'partial')
        self.assertEqual(result['items'][0]['status'], 'unavailable')
        self.assertNotIn('title', result['items'][0])
        wrong = resolve_links(self.root, 'manual', {'linked-catalog': self.root})
        self.assertEqual(wrong, result)
        self.assertEqual(resolve_links(self.root, 'manual', self.mounts)['items'][0]['title'],
                         'Reed language reference')
        build(self.root)
        graph = Neighborhood(self.root)
        self.assertNotIn(EXTERNAL_PROFILE, graph.objects['manual']['profiles'])
        self.assertEqual(graph.query('manual')['items'][0]['roles'], ['brain:about'])
        self.assertEqual(len(graph.query('manual')['items']), 1)

    def test_wrong_hash_wrong_revision_and_unavailable_target(self):
        link = external_links(load(self.source))[0]
        for changes in [dict(sha256='0'*64), dict(revision=33), dict(target='absent')]:
            self.edit(**{**link, **changes})
            row = resolve_links(self.root, 'manual', self.mounts)['items'][0]
            self.assertNotIn('title', row)
        self.target.write_bytes(encoded(dict(load(self.target), status='archived')))
        self.edit(**{**link, 'sha256': digest(self.target.read_bytes())})
        self.assertEqual(resolve_links(self.root, 'manual', self.mounts)['coverage'], 'partial')

    def test_local_shape_and_feature_guards(self):
        original = self.source.read_bytes()
        for changes in [dict(brain='linked-graph'), dict(type='brain:lead'), dict(target='../path'), dict(type='brain:actor'),
                        dict(sha256='invalid'), dict(url='example:ignored'),
                        dict(evidence={'provenance': dict(assertion='statement', review='confirmed',
                                                          sources=[dict(object='absent')])})]:
            self.edit(**changes)
            with self.assertRaises((ValidationError, ValueError)):
                validate(self.root)
            self.source.write_bytes(original)
        m = load(self.root / 'brain.json')
        m['required_features'].remove('brain:external-links-v1')
        (self.root / 'brain.json').write_bytes(encoded(m))
        with self.assertRaisesRegex(ValueError, 'undeclared external'):
            validate(self.root)

    def test_paged_and_typed(self):
        self.edit(type='brain:about')
        b = self.base / 'pb'
        convert(self.other, b)
        # Packing may reserialize the remote object. Pin the actual representation.
        self.edit(sha256=digest((b / 'objects/language/object.json').read_bytes()))
        a = self.base / 'updated'
        convert(self.root, a)
        self.assertEqual(resolve_links(a, 'manual', {'linked-catalog': b})['coverage'], 'complete')
        story = self.root / 'objects/story/object.json'
        obj = load(story)
        link = dict(external_links(load(self.source))[0], type='brain:lead',
                    sha256=digest(self.target.read_bytes()))
        obj['profiles'] = {EXTERNAL_PROFILE: dict(version=1, data=dict(links=[link]))}
        story.write_bytes(encoded(obj))
        self.assertEqual(resolve_links(self.root, 'story', self.mounts)['coverage'], 'partial')

import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_index import build, encoded, read_index
from entity_graph import (ENTITY, FEATURE, PROPERTIES, PROPERTY_EVIDENCE, PROPERTY_PROFILE,
                          WEB_LINKS, WEB_PROFILE, profile, property_evidence, web_links)
from neighborhood import Neighborhood
from running import running_usage
from paged import convert
from validate import compare, load, validate

EXAMPLE = ROOT / 'examples/reference-details'
MASS = 'demo:mass-nylon'


class ReferenceDetails(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'brain'
        shutil.copytree(EXAMPLE, self.root)
        self.source = self.root / 'objects/clock/object.json'
        self.manifest = self.root / 'brain.json'

    def reject(self, edit, path=None):
        path = path or self.source
        original = path.read_bytes()
        obj = load(path)
        edit(obj)
        path.write_bytes(encoded(obj))
        try:
            with self.assertRaises((ValueError, ValidationError)):
                validate(self.root)
        finally:
            path.write_bytes(original)

    def test_opt_in_and_standalone_web_links(self):
        for feature in (WEB_LINKS, PROPERTY_EVIDENCE, FEATURE):
            with self.subTest(feature=feature):
                self.reject(lambda m: m['required_features'].remove(feature), self.manifest)
        obj = load(self.source)
        obj['profiles'] = {WEB_PROFILE: obj['profiles'][WEB_PROFILE]}
        web_links(obj).append(dict(rel='docs:guide', url='https://example.org:8443/a%20b?q=1#s'))
        self.source.write_bytes(encoded(obj))
        self.manifest.write_bytes(encoded(dict(load(self.manifest), required_features=[WEB_LINKS])))
        self.assertEqual(validate(self.root), 2)
        with self.assertRaisesRegex(ValueError, 'removing reference details'):
            compare(EXAMPLE, self.root)

    def test_url_and_link_identity(self):
        for url in ('file:///a', 'javascript:void(0)', '//example.org', 'https:///a',
                    'https://u:p@example.org', 'https://@example.org', 'https://example.org:0',
                    'https://example.org:65536', 'https://exa%40mple.org', 'https://example.org:',
                    'https://example.org/%xx', 'https://example.org/a b', 'https://a\\b', 'https://a\nb',
                    'https://example.org/specs\n'):
            with self.subTest(url=url):
                self.reject(lambda o: web_links(o)[0].update(url=url))
        self.reject(lambda o: web_links(o).append(dict(web_links(o)[0], label='Duplicate')))
        self.reject(lambda o: web_links(o)[0].update(rel='arbitrary'))
        self.reject(lambda o: web_links(o)[0].update(label='  '))
        self.reject(lambda o: web_links(o)[0].update(target='handbook'))
        self.reject(lambda o: o['profiles'][WEB_PROFILE].update(version=2))

    def test_property_binding_and_source_integrity(self):
        self.reject(lambda o: o['profiles'].pop(PROPERTIES))
        self.reject(lambda o: profile(o, PROPERTIES)['values'].pop(MASS))
        self.reject(lambda o: property_evidence(o)[MASS].pop('provenance'))
        self.reject(lambda o: property_evidence(o)[MASS].update(value='35'))
        self.reject(lambda o: property_evidence(o)[MASS].update(condition=''))
        for src in [dict(object='missing'), dict(object='handbook', revision=2),
                    dict(locator='external', revision=1), dict(object='clock', locator='both')]:
            with self.subTest(source=src):
                self.reject(lambda o: property_evidence(o)[MASS]['provenance'].update(sources=[src]))

    def test_exact_verification_instants(self):
        for get in (lambda o: web_links(o)[0], lambda o: property_evidence(o)[MASS]):
            for stamp in ['2026-02-30T00:00:00Z', '2026-03-02', '2026-03-02T09:00:00.0000001+09:00']:
                self.reject(lambda o: get(o).update(verified_at=stamp))
            obj = load(self.source)
            get(obj).update(verified_at='2026-03-02T09:00:00+09:00')
            self.source.write_bytes(encoded(obj))
            validate(self.root)

    def test_change_requires_fresh_or_absent_check_time(self):
        for edit in [lambda o: profile(o, PROPERTIES)['values'][MASS].update(number='36'),
                     lambda o: property_evidence(o)[MASS].update(condition='With metal band')]:
            obj = load(EXAMPLE / 'objects/clock/object.json')
            obj['revision'] += 1
            edit(obj)
            proof = property_evidence(obj)[MASS]
            proof['verified_at'] = '2026-02-25T18:00:00+09:00'
            self.source.write_bytes(encoded(obj))
            with self.assertRaisesRegex(ValueError, 'stale verification'):
                compare(EXAMPLE, self.root)
            proof.pop('verified_at')
            self.source.write_bytes(encoded(obj))
            compare(EXAMPLE, self.root)
            proof['verified_at'] = '2026-03-01T00:00:00Z'
            self.source.write_bytes(encoded(obj))
            compare(EXAMPLE, self.root)

    def test_details_are_lazy_and_round_trip(self):
        with patch('socket.getaddrinfo', side_effect=AssertionError('network access')):
            self.assertEqual(validate(self.root), 2)
            graph = Neighborhood(self.root)
            expected = graph.details('clock')
            self.assertEqual(expected['properties'][MASS]['value'], dict(number='35.0', unit='g'))
            self.assertNotIn('evidence', expected['properties']['demo:touch'])
            self.assertNotIn('verified_at', expected['properties']['demo:display']['evidence'])
            self.assertEqual(expected['web_links'][2]['rel'], 'manual')
            self.assertEqual(expected['primary'][0]['path'], 'body.md')
            graph.details('clock')['properties'][MASS]['value'].clear()
            self.assertEqual(graph.details('clock'), expected)
            build(self.root)
            entries = read_index(self.root, load(self.manifest))
            self.assertEqual(set(entries['clock']['metadata']['profiles']), {ENTITY})
            with patch('neighborhood.verified', side_effect=AssertionError('eager fetch')):
                indexed = Neighborhood(self.root)
                self.assertEqual(indexed.query('clock'), graph.query('clock'))
            self.assertEqual(indexed.details('clock'), expected)
            packed = self.base / 'packed'
            convert(self.root, packed)
            self.assertEqual(Neighborhood(packed).details('clock'), expected)
            self.source.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                indexed.details('clock')

    def test_paged_dataset_details_restore_primary_declarations(self):
        root = self.base / 'measurements'
        shutil.copytree(ROOT / 'examples/measurements', root)
        manifest = load(root / 'brain.json')
        manifest['required_features'].extend([FEATURE, WEB_LINKS])
        (root / 'brain.json').write_bytes(encoded(manifest))
        path = root / 'objects/measurements/object.json'
        obj = load(path)
        link = dict(rel='documentation', url='https://example.org/measurements')
        obj['profiles'][WEB_PROFILE] = dict(version=1, data=dict(links=[link]))
        path.write_bytes(encoded(obj))
        expected = Neighborhood(root).details('measurements')
        self.assertEqual([f['path'] for f in expected['primary']], ['part-1.csv', 'part-2.csv'])
        packed = self.base / 'packed'
        convert(root, packed)
        self.assertEqual(Neighborhood(packed).details('measurements'), expected)

    def test_disputed_distance_does_not_invalidate_the_run(self):
        root = self.base / 'events'
        shutil.copytree(ROOT / 'examples/entity-graph', root)
        manifest = load(root / 'brain.json')
        manifest['required_features'].append(PROPERTY_EVIDENCE)
        (root / 'brain.json').write_bytes(encoded(manifest))
        path = root / 'objects/run-1/object.json'
        obj = load(path)
        proof = dict(provenance=dict(obj['provenance'], review='disputed'))
        obj['profiles'][PROPERTY_PROFILE] = dict(version=1, data=dict(by_key={'brain:distance': proof}))
        path.write_bytes(encoded(obj))
        validate(root)
        build(root)
        self.assertEqual(running_usage(Neighborhood(root), 'watch-1'),
                         dict(uses=2, runs=2, measured_runs=1, meters='4000', unconfirmed=0))

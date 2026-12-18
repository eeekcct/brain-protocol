"""Exercise extension boundaries on actual flat, indexed and paged publications."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))

from build_index import build, encoded, read_index, read_preview
from domains import CREATIVE, PRODUCTS, PUBLISHING, RUNNING, TRANSACTIONS, required_domains
from entity_graph import FEATURE, TYPED
from inspect_migration import RETIRED, inspect
from neighborhood import Neighborhood
from paged import Snapshot, convert
from projections import resolve_projection
from running import running_usage
from validate import check, compare, load, validate


class DomainTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def test_missing_domain_across_bindings(self):
        for fixture, domain in [('demo', PUBLISHING), ('entity-context', TRANSACTIONS),
                                ('entity-context', PRODUCTS), ('linked-graph', CREATIVE),
                                ('entity-graph', RUNNING)]:
            with self.subTest(domain=domain):
                root = shutil.copytree(ROOT/'examples'/fixture, self.base/domain)
                packed = self.base/(domain + '-packed')
                convert(root, packed)
                build(root)
                for folder in (root, packed):
                    path = folder/'brain.json'
                    m = load(path)
                    m['required_features'].remove(domain)
                    path.write_bytes(encoded(m))
                    self.assertEqual(inspect(folder)['add_features'], [domain])
                    with self.assertRaisesRegex(ValueError, domain):
                        validate(folder)
                    if folder == root:
                        with self.assertRaisesRegex(ValueError, domain):
                            read_index(folder, m)

    def test_partial_reads_reject_visible_undeclared_domains(self):
        root = shutil.copytree(ROOT/'examples/bookshelf', self.base/'flat')
        packed = self.base/'packed'
        convert(root, packed)
        build(root)
        for folder in (root, packed):
            with self.subTest(binding=folder.name):
                path = folder/'brain.json'
                manifest = load(path)
                manifest['required_features'].remove(PUBLISHING)
                path.write_bytes(encoded(manifest))
                self.assertEqual(inspect(folder)['add_features'], [PUBLISHING])
                with self.assertRaisesRegex(ValueError, PUBLISHING):
                    resolve_projection(folder, 'library', 'by-shelf')
                if folder == root:
                    with self.assertRaisesRegex(ValueError, PUBLISHING):
                        read_preview(root, manifest)
                else:
                    snapshot = Snapshot(packed)
                    with self.assertRaisesRegex(ValueError, PUBLISHING):
                        snapshot.header('harbor')
                    with self.assertRaisesRegex(ValueError, PUBLISHING):
                        snapshot.projection('library', 'by-shelf', limit=1)

    def test_walk_without_running(self):
        root = self.base/'walk'
        directory = root/'objects/walk'
        directory.mkdir(parents=True)
        shutil.copyfile(ROOT/'examples/walking.json', directory/'object.json')
        manifest = dict(protocol='brain', version='0.1.0-draft', id='sample', title='Example',
                        objects=['walk'], required_features=[FEATURE])
        (root/'brain.json').write_bytes(encoded(manifest))
        self.assertEqual(validate(root), 1)
        convert(root, self.base/'packed')
        build(root)
        for folder in [root, self.base/'packed']:
            graph = Neighborhood(folder)
            self.assertEqual(graph.details('walk')['properties']['brain:distance']['value']['number'],
                             '1234.50')
            with self.assertRaisesRegex(ValueError, 'running feature'):
                running_usage(graph, 'walk')

    def test_walk_cannot_inflate_run_totals(self):
        root = shutil.copytree(ROOT/'examples/entity-graph', self.base/'mixed')
        path = root/'objects/run-1/object.json'
        obj = load(path)
        obj['profiles']['brain:event']['data']['kind'] = 'example:walk'
        path.write_bytes(encoded(obj))
        validate(root)
        self.assertEqual(running_usage(Neighborhood(root), 'watch-1'),
                         dict(uses=1, runs=1, measured_runs=1, meters='4000', unconfirmed=0))

    def test_dependencies_and_opaque_roles(self):
        manifest = load(ROOT/'examples/linked-graph/brain.json')
        for features in ([RUNNING], [PRODUCTS], [TRANSACTIONS], [FEATURE, CREATIVE]):
            with self.assertRaises(ValidationError):
                check('manifest', dict(manifest, required_features=features))
        obj = dict(type='concept', relations=[dict(type='brain:lead', target='lead')])
        self.assertEqual(required_domains(obj, {FEATURE}), set())
        self.assertEqual(required_domains(obj, {FEATURE, TYPED}), {CREATIVE})
        obj = dict(type='concept', profiles={'brain:external-links': dict(
            data=dict(links=[dict(type='brain:character-of')]))})
        self.assertEqual(required_domains(obj, {FEATURE, TYPED}), {CREATIVE})

    def test_declared_domain_removal_requires_migration(self):
        source = ROOT/'examples/entity-graph'
        base = shutil.copytree(source, self.base/'declared')
        m = load(base/'brain.json')
        m['required_features'].append(PUBLISHING)
        (base/'brain.json').write_bytes(encoded(m))
        with self.assertRaisesRegex(ValueError, 'domain features'):
            compare(base, source)

    def test_old_policy_and_profiles_are_reported_without_rewriting(self):
        root = shutil.copytree(ROOT/'examples/demo', self.base/'old')
        path = root/'objects/storage/object.json'
        obj = load(path)
        for profile in RETIRED:
            obj['profiles'] = {profile: dict(version=1, data={})}
            with self.assertRaises(ValidationError):
                check('object', obj)
        obj['profiles'] = {key: dict(version=1, data={}) for key in RETIRED}
        path.write_bytes(encoded(obj))
        policy = root/'maintenance.json'
        policy.write_bytes(encoded(dict(load(policy), review_budget=3)))
        with self.assertRaises(ValidationError):
            check('maintenance', load(policy))
        before = {p: p.read_bytes() for p in root.rglob('*') if p.is_file()}
        self.assertEqual(inspect(root), dict(add_features=[], move_review_budget=True,
                                             retired_profiles={key: 1 for key in RETIRED}))
        self.assertEqual(before, {p: p.read_bytes() for p in root.rglob('*') if p.is_file()})

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))

from build_index import build, digest, metadata, read_index
from entity_graph import ENTITY, EVENT, FEATURE, MENTIONS, PROPERTIES, locate, resolve_mentions
from neighborhood import Neighborhood
from running import running_usage
from paged import convert
from validate import compare, load, validate

EXAMPLE = ROOT / 'examples/entity-graph'


class EntityGraphTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'brain'
        shutil.copytree(EXAMPLE, self.root)

    def path(self, ident):
        return self.root / 'objects' / ident / 'object.json'

    def change(self, ident, edit):
        path = self.path(ident) if ident else self.root / 'brain.json'
        obj = load(path)
        edit(obj)
        path.write_text(json.dumps(obj), encoding='utf-8')

    def test_feature_and_legacy(self):
        self.change(None, lambda m: m.pop('required_features'))
        with self.assertRaisesRegex(ValueError, FEATURE):
            validate(self.root)
        with self.assertRaisesRegex(ValueError, 'not enabled'):
            Neighborhood(self.root)
        self.assertNotIn('profiles', metadata(load(self.path('watch-1'))))

    def test_profile_shape_and_roles(self):
        cases = [
            ('run-1', lambda o: o.pop('provenance')),
            ('run-1', lambda o: o['profiles'][EVENT]['data'].update(on='2026-02-30')),
            ('run-1', lambda o: o['profiles'][EVENT]['data'].update(at=o['created_at'])),
            ('run-1', lambda o: o['profiles'][EVENT].update(version=2)),
            ('run-1', lambda o: o['profiles'][PROPERTIES]['data']['values']['brain:distance'].update(unit='km')),
            ('run-1', lambda o: o['profiles'][PROPERTIES]['data']['values']['brain:distance'].update(number='-1')),
            ('run-1', lambda o: o['profiles'][PROPERTIES]['data']['values']['brain:distance'].update(number='1e5')),
            ('buy-1', lambda o: o['profiles'][PROPERTIES]['data']['values']['brain:price'].update(currency='yen')),
            ('buy-1', lambda o: o['relations'].append(dict(type='brain:from', target='me'))),
            ('buy-1', lambda o: o['relations'].append(dict(type='brain:item', target='watch-2'))),
            ('buy-1', lambda o: o['relations'][1].update(target='model-a')),
            ('buy-1', lambda o: o['relations'][0].update(target='model-a')),
            ('model-a', lambda o: o['relations'][0].update(target='me')),
            ('watch-1', lambda o: o['relations'][0].update(target='watch-1')),
            ('watch-1', lambda o: o['relations'][0].update(target='maker')),
            ('sell-1', lambda o: o.update(relations=[])),
            ('sell-1', lambda o: o['profiles'][EVENT]['data'].update(kind='use')),
            ('sell-1', lambda o: o['relations'].append(dict(type='brain:place', target='me'))),
        ]
        for ident, edit in cases:
            with self.subTest(ident=ident, edit=edit):
                self.change(ident, edit)
                with self.assertRaises((ValueError, ValidationError)):
                    validate(self.root)
                shutil.copyfile(EXAMPLE / 'objects' / ident / 'object.json', self.path(ident))

    def test_exact_anchors_and_fallback(self):
        self.assertEqual(validate(self.root), 10)
        obj = load(self.path('buy-1'))
        data = (self.path('buy-1').parent / 'body.md').read_bytes()
        anchor = obj['profiles'][MENTIONS]['data']['anchors'][0]
        resolve = Neighborhood(self.root).resolve
        self.assertEqual(resolve_mentions(obj, lambda _: data, resolve)[0]['target'], 'watch-1')
        self.assertEqual(resolve_mentions(obj, lambda _: data + b' ', resolve), [])
        def missing(_):
            raise PermissionError()
        self.assertEqual(resolve_mentions(obj, missing, resolve), [])
        self.assertEqual(resolve_mentions(obj, lambda _: data, missing), [])
        self.assertIsNone(locate('ababa', {'quote': 'aba'}))
        self.assertEqual(locate('ababa', {'quote': 'aba', 'prefix': 'ab'}), (2, 5))
        for extra in [dict(target='model-a'), dict(path='absent'), dict(quote='absent'),
                      dict(sha256=digest(b'changed'))]:
            self.change('buy-1', lambda o: o['profiles'][MENTIONS]['data'].update(anchors=[dict(anchor, **extra)]))
            with self.assertRaisesRegex(ValueError, 'mention'):
                validate(self.root)
        self.change('buy-1', lambda o: o['profiles'][MENTIONS]['data'].update(
            anchors=[anchor, dict(anchor, quote='時計')]))
        with self.assertRaisesRegex(ValueError, 'mention'):
            validate(self.root)

    def test_storage_parity_and_lazy_index(self):
        graph = Neighborhood(self.root)
        expected = graph.query('watch-1')
        self.assertEqual([r['id'] for r in expected['items']],
                         ['sell-1', 'run-2', 'run-1', 'buy-1', 'model-a'])
        usage = dict(uses=2, runs=2, measured_runs=2, meters='10000', unconfirmed=0)
        self.assertEqual(running_usage(graph, 'watch-1'), usage)
        self.assertIsNone(running_usage(graph, 'watch-2')['meters'])
        self.assertEqual(len(graph.query('model-a', direction='in')['items']), 2)
        build(self.root)
        validate(self.root)
        entries = read_index(self.root, load(self.root / 'brain.json'))
        self.assertEqual(set(entries['buy-1']['metadata']['profiles']), {EVENT})
        self.assertEqual(set(entries['watch-1']['metadata']['profiles']), {ENTITY})
        self.assertNotIn('provenance', entries['buy-1']['metadata'])
        with patch('neighborhood.verified', side_effect=AssertionError('eager object fetch')):
            indexed = Neighborhood(self.root)
            self.assertEqual(indexed.query('watch-1'), expected)
        self.assertEqual(running_usage(indexed, 'watch-1'), usage)
        packed = self.base / 'packed'
        convert(self.root, packed)
        paged = Neighborhood(packed)
        self.assertEqual(paged.query('watch-1'), expected)
        self.assertEqual(running_usage(paged, 'watch-1'), usage)
        self.path('run-1').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            running_usage(indexed, 'watch-1')

    def test_caller_edits_do_not_rewrite_the_snapshot(self):
        packed = self.base / 'packed'
        convert(self.root, packed)
        flat = self.base / 'unindexed'
        shutil.copytree(self.root, flat)
        build(self.root)
        for root in (flat, packed, self.root):
            with self.subTest(root=root.name):
                graph = Neighborhood(root)
                page = graph.query('watch-1', event_kinds=['run'], limit=1)
                page['target']['entity']['kind'] = 'display label'
                page['items'][0]['event']['kind'] = 'display label'
                again = graph.query('watch-1', event_kinds=['run'], limit=1)
                self.assertEqual(again['target']['entity']['kind'], 'item')
                self.assertEqual(again['items'][0]['id'], 'run-2')
                self.assertEqual(again['next_cursor'], page['next_cursor'])
                self.assertEqual(running_usage(graph, 'watch-1')['meters'], '10000')

    def test_usage_rejects_invalid_quantities_even_without_publication_check(self):
        for change in [dict(unit='km'), dict(number='-1')]:
            with self.subTest(change=change):
                self.change('run-1', lambda o: o['profiles'][PROPERTIES]['data']['values'].update(
                    {'brain:distance': {'unit': 'm', 'number': '6', **change}}))
                with self.assertRaisesRegex(ValueError, 'invalid event distance'):
                    running_usage(Neighborhood(self.root), 'watch-1')

    def test_group_before_page_and_filter(self):
        graph = Neighborhood(self.root)
        parties = graph.query('buy-1', roles=['brain:to'])
        self.assertEqual(parties['items'][0]['roles'], ['brain:actor', 'brain:to'])
        first = graph.query('watch-1', limit=1, event_kinds=['run'])
        cursor = first['next_cursor']
        second = graph.query('watch-1', limit=1, event_kinds=['run'], cursor=cursor)
        self.assertEqual([page['items'][0]['id'] for page in (first, second)], ['run-2', 'run-1'])
        self.assertIsNone(second['next_cursor'])
        for options in [{}, {'zone': 'Asia/Tokyo', 'event_kinds': ['run']}, {'direction': 'in'}]:
            with self.assertRaisesRegex(ValueError, 'cursor'):
                graph.query('watch-1', cursor=cursor, **options)
        for other in [Neighborhood(self.root, scope='other'), Neighborhood(self.root, snapshot_id='new')]:
            with self.assertRaisesRegex(ValueError, 'cursor'):
                other.query('watch-1', event_kinds=['run'], cursor=cursor)
        for size in [0, True, 101]:
            with self.assertRaisesRegex(ValueError, 'limit'):
                graph.query('watch-1', limit=size)

    def test_time_zone_precision_and_unknown_date(self):
        for ident, digit in [('run-1', '2'), ('run-2', '1')]:
            at = '2026-01-07T20:00:00.' + '0' * 32 + digit + 'Z'
            self.change(ident, lambda o: o['profiles'][EVENT].update(data=dict(kind='run', at=at)))
        self.change('buy-1', lambda o: o['profiles'][EVENT]['data'].pop('on'))
        validate(self.root)
        graph = Neighborhood(self.root)
        def ids(zone):
            return [x['id'] for x in graph.query('watch-1', zone=zone, direction='in')['items']]
        self.assertEqual(ids('UTC'), ['sell-1', 'run-1', 'run-2', 'buy-1'])
        self.assertEqual(ids('Asia/Tokyo'), ['run-1', 'run-2', 'sell-1', 'buy-1'])

    def test_correction_recomputes_without_touching_item(self):
        before = self.path('watch-1').read_bytes()
        old = Neighborhood(self.root).query('watch-1', limit=1)['next_cursor']
        def change_distance(o):
            o['revision'] += 1
            o['profiles'][PROPERTIES]['data']['values']['brain:distance']['number'] = '5000'
        self.change('run-2', change_distance)
        compare(EXAMPLE, self.root)
        graph = Neighborhood(self.root)
        self.assertEqual(running_usage(graph, 'watch-1')['meters'], '11000')
        self.assertEqual(self.path('watch-1').read_bytes(), before)
        with self.assertRaisesRegex(ValueError, 'cursor'):
            graph.query('watch-1', cursor=old)

    def test_references_are_not_uses_and_missing_is_not_zero(self):
        self.change('run-1', lambda o: o['relations'][1].update(type='references'))
        self.change('run-2', lambda o: o['profiles'].pop(PROPERTIES))
        graph = Neighborhood(self.root)
        self.assertEqual(running_usage(graph, 'watch-1'),
                         dict(uses=1, runs=1, meters=None, measured_runs=0, unconfirmed=0))
        self.change('run-2', lambda o: o['provenance'].update(review='disputed'))
        self.assertEqual(running_usage(Neighborhood(self.root), 'watch-1')['unconfirmed'], 1)
        self.change('run-2', lambda o: o.update(status='archived'))
        self.assertEqual(running_usage(Neighborhood(self.root), 'watch-1')['unconfirmed'], 0)

    def test_redirect_dedup_and_instance_identity(self):
        self.change(None, lambda m: m['objects'].append('alias'))
        self.path('alias').parent.mkdir()
        self.path('alias').write_text(json.dumps(dict(id='alias', type='redirect', target='watch-1', revision=1)))
        self.change('run-1', lambda o: o['relations'].append(dict(type='brain:instrument', target='alias')))
        validate(self.root)
        self.assertEqual(running_usage(Neighborhood(self.root), 'alias')['uses'], 2)
        self.path('watch-1').write_text(json.dumps(dict(id='watch-1', type='redirect', target='model-a', revision=2)))
        self.path('alias').write_text(json.dumps(dict(id='alias', type='redirect', target='model-a', revision=2)))
        with self.assertRaisesRegex(ValueError, 'transfer'):
            validate(self.root)

    def test_comparator_protects_entity_kind(self):
        self.change('watch-2', lambda o: o.update(revision=2, relations=[],
                    profiles={ENTITY: dict(version=1, data=dict(kind='person'))}))
        self.change('buy-2', lambda o: o.update(revision=2, relations=o['relations'][:2]))
        validate(self.root)
        with self.assertRaisesRegex(ValueError, 'entity kind'):
            compare(EXAMPLE, self.root)

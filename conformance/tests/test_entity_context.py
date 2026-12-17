import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))

from build_index import build, digest, encoded, read_index
from entity_graph import CONTEXT, EVENT, FEATURE
from neighborhood import Neighborhood
from paged import convert
from validate import compare, load, validate


EXAMPLE = ROOT / 'examples/entity-context'


class EntityContext(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'brain'
        shutil.copytree(EXAMPLE, self.root)

    def path(self, ident):
        return self.root / (f'objects/{ident}/object.json' if ident else 'brain.json')

    def edit(self, ident, change):
        path = self.path(ident)
        obj = load(path)
        change(obj)
        path.write_bytes(encoded(obj))

    def reject(self, ident, change):
        path = self.path(ident)
        before = path.read_bytes()
        try:
            self.edit(ident, change)
            with self.assertRaises((ValueError, ValidationError)):
                validate(self.root)
        finally:
            path.write_bytes(before)

    def test_distinct_read_contexts(self):
        self.assertEqual(validate(self.root), 19)
        g = Neighborhood(self.root)
        self.assertEqual(g.query('board')['target']['section'], 'subject')
        self.assertEqual(g.query('station')['target']['section'], 'individual')
        self.assertEqual(g.query('guide')['target']['section'], 'other')
        self.assertEqual(g.query('tide')['target']['entity']['kind'], 'ocean:phenomenon')
        self.assertEqual(g.query('tool', section='subject')['items'][0]['id'], 'language')
        self.assertEqual(g.query('service', actor='jo')['items'][0]['id'], 'upload')
        self.assertEqual(g.query('service', actor='pat')['items'], [])
        self.assertEqual(g.query('port', actor='jo')['items'][0]['roles'], ['brain:place'])
        self.assertEqual(g.query('market', section='subject')['items'][0]['id'], 'port')
        self.assertEqual(g.query('studio', section='event')['items'][0]['roles'], ['brain:seller'])
        self.assertEqual(g.query('board', section='other')['items'][0]['id'], 'choice')
        board = g.details('board')
        self.assertNotIn('brain:price', board['properties'])
        self.assertEqual(board['properties']['demo:voltage']['value'], dict(number='5', unit='V'))
        self.assertEqual(board['web_links'][0]['rel'], 'specifications')
        self.assertEqual(g.details('tool')['web_links'][0]['rel'], 'documentation')
        self.assertEqual(g.details('receipt')['properties']['brain:price']['value']['amount'], '100')
        self.assertEqual(g.details('project')['properties']['demo:format']['evidence']['label'], 'Export format')

    def test_counts_round_trip_and_evidence_is_lazy(self):
        plain = Neighborhood(self.root)
        build(self.root)
        packed = self.base / 'packed'
        convert(self.root, packed)
        with patch('neighborhood.verified', side_effect=AssertionError('eager canonical read')):
            indexed = Neighborhood(self.root)
            self.assertEqual(indexed.query('board'), plain.query('board'))
            r = indexed.objects['setup']['relations'][1]
            self.assertEqual(r, dict(type='brain:component', target='board', quantity=3, qualified=True))
        for graph in (plain, indexed, Neighborhood(packed)):
            self.assertEqual(graph.query('board'), plain.query('board'))
            purchases = graph.query('board', direction='in', event_kinds=['purchase'])['items']
            self.assertEqual(purchases[0]['quantities'], {'brain:item': 2})
            self.assertNotIn('quantities', purchases[1])
            self.assertEqual(graph.query('board', actor='jo')['items'], purchases[:1])
            self.assertEqual(graph.query('board', actor='pat')['items'], purchases[1:])
            parts = graph.query('setup', roles=['brain:component'])['items']
            self.assertEqual([r.get('quantities') for r in parts],
                             [{'brain:component': 3}, {'brain:component': 6}, None])
            row, = graph.query('board', section='configuration')['items']
            self.assertEqual(row['quantities'], {'brain:component': 3})
            self.assertEqual(row['qualified_roles'], ['brain:component'])
            self.assertNotIn('evidence', row)
            edge = graph.edge('setup', 'brain:component', 'board')
            self.assertEqual(edge['quantity'], 3)
            self.assertEqual(edge['evidence']['confidence'], 'high')

    def test_filter_binding_and_actor_evidence(self):
        self.edit('receipt', lambda o: o['relations'][0].update(evidence=dict(
            provenance=dict(o['provenance'], review='disputed'))))
        build(self.root)
        g = Neighborhood(self.root)
        self.assertTrue(g.query('board', actor='jo')['items'][0]['actor_qualified'])
        token = g.query('board', section='event', limit=1)['next_cursor']
        self.assertEqual(g.query('board', section='event', cursor=token)['items'][0]['id'], 'another')
        for kwargs in ({}, {'section': 'event', 'actor': 'jo'}, {'actor': 'board'}, {'section': 'private'}):
            with self.assertRaises(ValueError):
                g.query('board', cursor=token, **kwargs)
        self.edit('jo', lambda o: o.update(status='archived'))
        build(self.root)
        with self.assertRaisesRegex(ValueError, 'invalid actor'):
            Neighborhood(self.root).query('board', actor='jo')

    def test_invalid_counts_and_roles(self):
        for count in (False, True, 0, -1, '2', 1.5, None, 9007199254740992):
            with self.subTest(count=count):
                self.reject('receipt', lambda o: o['relations'][3].update(quantity=count))
        for ident, index in [('receipt', 0), ('receipt', 1), ('setup', 0), ('upload', 1),
                             ('service', 0), ('guide', 0), ('choice', 0)]:
            with self.subTest(ident=ident):
                self.reject(ident, lambda o: o['relations'][index].update(quantity=1))
        self.reject('another', lambda o: o['relations'][1].update(target='station', quantity=3))
        self.reject('receipt', lambda o: o['profiles'][EVENT]['data'].update(kind='failure'))
        self.reject('another', lambda o: o['relations'].append(dict(type='brain:item', target='board', quantity=1)))
        self.edit('another', lambda o: o['relations'][1].update(target='station', quantity=1))
        validate(self.root)

    def test_transaction_counts_do_not_imply_ownership(self):
        def change(obj, kind):
            obj['profiles'][EVENT]['data']['kind'] = kind
            obj['relations'][1]['quantity'] = 9007199254740991

        self.reject('another', lambda o: change(o, 'failure'))
        for kind in ('purchase', 'sale', 'transfer'):
            self.edit('another', lambda o: change(o, kind))
            validate(self.root)
            self.reject('another', lambda o: o['relations'].append(dict(type='brain:to', target='jo')))
            self.assertEqual(Neighborhood(self.root).edge('another', 'brain:item', 'board')['quantity'],
                             9007199254740991)

    def test_subject_and_record_rules(self):
        for ident, target in [('service', 'board'), ('tool', 'studio'), ('market', 'studio'),
                              ('market', 'market'), ('studio', 'board')]:
            self.reject(ident, lambda o: o['relations'][0].update(target=target))
        self.reject('board', lambda o: o.update(relations=[dict(type='brain:provider', target='jo')]))
        self.reject('receipt', lambda o: o['relations'][1].update(target='market'))
        self.reject('receipt', lambda o: o['relations'].append(dict(type='brain:seller', target='pat')))
        self.reject('upload', lambda o: o['relations'].append(dict(type='brain:seller', target='studio')))
        self.reject('another', lambda o: o['profiles'].update(load(self.path('jo'))['profiles']))
        self.reject('setup', lambda o: o.pop('provenance'))
        self.reject('setup', lambda o: o.update(profiles=load(self.path('upload'))['profiles']))
        self.reject('setup', lambda o: o['relations'].pop(0))
        self.reject('setup', lambda o: o.update(relations=o['relations'][:1]))
        self.reject('setup', lambda o: o['relations'].append(dict(type='brain:configuration-of', target='tool')))
        self.reject('setup', lambda o: o['relations'][2].update(target='station'))
        self.reject('setup', lambda o: o['relations'][2].update(target='upload'))

    def test_redirects_and_repeated_counts(self):
        alias = self.path('alias')
        alias.parent.mkdir()
        alias.write_bytes(encoded(dict(id='alias', revision=1, type='redirect', target='board')))
        self.edit(None, lambda m: m['objects'].append('alias'))
        self.reject('receipt', lambda o: o['relations'][4].update(target='alias'))
        self.reject('setup', lambda o: o['relations'][2].update(target='alias'))
        self.edit('receipt', lambda o: o['relations'][3].update(target='alias'))
        build(self.root)
        g = Neighborhood(self.root)
        self.assertEqual(g.edge('receipt', 'brain:item', 'board')['quantity'], 2)
        self.assertEqual(g.query('alias', actor='jo')['items'][0]['quantities'], {'brain:item': 2})

    def test_opt_in_and_migration(self):
        self.reject(None, lambda m: m['required_features'].remove(FEATURE))
        self.reject(None, lambda m: m['required_features'].remove(CONTEXT))
        self.edit(None, lambda m: m['required_features'].remove(CONTEXT))
        for ident in ('receipt', 'setup'):
            self.edit(ident, lambda o: [r.pop('quantity', None) for r in o['relations']])
        with self.assertRaisesRegex(ValueError, 'properties require'):
            validate(self.root)
        self.edit('project', lambda o: o.pop('profiles'))
        validate(self.root)
        g = Neighborhood(self.root)
        self.assertNotIn('section', g.query('board')['target'])
        with self.assertRaisesRegex(ValueError, 'not enabled'):
            g.query('board', section='event')
        with self.assertRaisesRegex(ValueError, 'removing entity context'):
            compare(EXAMPLE, self.root)
        with self.assertRaisesRegex(ValueError, 'opaque relation'):
            compare(self.root, EXAMPLE)

    def test_quantities_need_opt_in_even_without_graph(self):
        self.edit(None, lambda m: m.update(objects=['guide', 'project'], required_features=[]))
        self.edit('project', lambda o: (o.pop('profiles'), o.pop('relations')))
        self.edit('guide', lambda o: o.update(relations=[dict(type='references', target='project')]))
        validate(self.root)
        self.reject('guide', lambda o: o['relations'][0].update(quantity=2))

    def test_publication_comparison_and_index_tampering(self):
        self.edit('setup', lambda o: o['relations'][1].update(quantity=4))
        with self.assertRaisesRegex(ValueError, 'revision increase'):
            compare(EXAMPLE, self.root)
        self.edit('setup', lambda o: o.update(revision=2))
        compare(EXAMPLE, self.root)
        build(self.root)
        m = load(self.path(None))
        desc = m['index']['shards'][0]
        path = self.root / desc['path']
        shard = load(path)
        entry = next(e for e in shard['entries'] if e['metadata']['id'] == 'setup')
        for pos, count in [(1, 5), (0, 1)]:
            entry['metadata']['relations'][pos]['quantity'] = count
            data = encoded(shard)
            path.write_bytes(data)
            desc.update(sha256=digest(data), size=len(data))
            self.path(None).write_bytes(encoded(m))
            if pos == 1:
                with self.assertRaisesRegex(ValueError, 'inconsistent'):
                    validate(self.root)
            else:
                with self.assertRaisesRegex(ValueError, 'quantity'):
                    read_index(self.root, m)

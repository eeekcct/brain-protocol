"""Two collections over the same category can serve different readers."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from build_index import build, read_index
from projections import resolve_projection
from validate import load, validate


class TopicLists(unittest.TestCase):
    def test_direct_and_catalog_reads_keep_the_directory_reachable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'example'
            shutil.copytree(ROOT / 'examples/taxonomy', root)

            def save(path, data):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(data), encoding='utf-8')

            def path(key):
                return root / 'objects' / key / 'object.json'

            manifest = load(root / 'brain.json')
            manifest['required_features'].append('brain:entity-graph-v1')
            manifest['objects'].append('directory')
            save(root / 'brain.json', manifest)
            guide, tool = load(path('note-a')), load(path('note-b'))
            guide['type'] = tool['type'] = 'concept'
            for obj in (guide, tool):
                obj['provenance'] = dict(assertion='statement', review='unreviewed',
                                         sources=[dict(locator='synthetic')])
            guide['relations'] = [dict(type='references', target='note-b')]
            tool.update(title='Measuring instrument', tags=['instrument'],
                        profiles={'brain:entity': dict(version=1, data=dict(kind='tool'))})
            save(path('note-a'), guide)
            save(path('note-b'), tool)
            for key, selection in [('library', dict(ids=['note-a', 'note-d'])),
                                   ('directory', dict(tags_all=['instrument']))]:
                obj = load(path('library'))
                obj['id'] = key
                obj['data']['query'] = dict(categories_all=['database-category'], **selection)
                if key == 'library':
                    obj['relations'] = [dict(type='references', target='directory')]
                else:
                    obj.pop('relations', None)
                save(path(key), obj)
            validate(root)
            def ids(key):
                return [o['id'] for o in resolve_projection(root, key, 'by-category')['items']]
            for indexed in (False, True):
                with self.subTest(indexed=indexed):
                    if indexed:
                        build(root)
                        m = load(root / 'brain.json')
                        self.assertEqual({'library', 'directory'}, {d['collection'] for d in m['index']['catalogs']})
                        rows = read_index(root, m)
                        self.assertEqual(rows['note-a']['metadata']['relations'], guide['relations'])
                        self.assertEqual(rows['note-b']['metadata']['profiles'], tool['profiles'])
                    self.assertEqual(ids('library'), ['note-a'])
                    self.assertEqual(ids('directory'), ['note-b'])

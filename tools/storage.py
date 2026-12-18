"""Resolve a snapshot's declared layout without discovering files by traversal."""
from domains import CREATIVE, GRAPH_DOMAINS, PUBLISHING
from taxonomy import FEATURE as TAXONOMY
from entity_graph import FEATURE as ENTITY_GRAPH, TYPED, EVIDENCE, EXTERNAL, WEB_LINKS, PROPERTY_EVIDENCE, CONTEXT

ROOTS = 'brain:object-roots-v1'
CHAPTERS = 'brain:local-chapters-v1'
PARTS = 'brain:dataset-parts-v1'
GRAPH_FEATURES = GRAPH_DOMAINS | {TYPED, EVIDENCE, EXTERNAL, PROPERTY_EVIDENCE, CONTEXT}


def check_layout(manifest):
    features = set(manifest.get('required_features', []))
    if features & GRAPH_FEATURES and ENTITY_GRAPH not in features:
        raise ValueError('graph features require the entity graph')
    if CREATIVE in features and TYPED not in features:
        raise ValueError('creative roles require ' + TYPED)
    if features - GRAPH_FEATURES - {PUBLISHING, WEB_LINKS, TAXONOMY, ENTITY_GRAPH, ROOTS, CHAPTERS, PARTS}:
        raise ValueError('unsupported required_features')
    roots = manifest.get('object_roots', {})
    if 'object_roots' in manifest and ROOTS not in features:
        raise ValueError('object_roots requires ' + ROOTS)
    if roots.keys() - set(manifest['objects']):
        raise ValueError('unlisted object root')
    occupied = {'brain.json'}
    object_dirs = {directory(manifest, i) for i in manifest['objects']}
    for field in ('maintenance', 'ingestion'):
        if field not in manifest:
            continue
        path = manifest[field]
        if path == 'index' or path.startswith('index/'):
            raise ValueError('reserved index namespace')
        if path in occupied or '/'.join(path.split('/')[:2]) in object_dirs:
            raise ValueError('object root or metadata overlaps ' + field)
        occupied.add(path)


def directory(manifest, ident):
    return manifest.get('object_roots', {}).get(ident, 'objects') + '/' + ident


def object_path(manifest, ident):
    return directory(manifest, ident) + '/object.json'


def check_chapters(root, manifest, obj, resolve):
    from chapters import verify_ranges
    ident = obj['id']
    local = {f['path']: f for f in obj.get('content', []) if f['role'] == 'chapter'}
    if local and obj['type'] != 'work':
        raise ValueError('chapter content requires a work')
    if obj['type'] != 'work':
        return
    editions = obj['data']['editions']
    if len({e['id'] for e in editions}) != len(editions):
        raise ValueError('duplicate edition ID')
    ranges = {}
    for edition in editions:
        if len({c['id'] for c in edition['chapters']}) != len(edition['chapters']):
            raise ValueError('duplicate chapter ID')
        for chapter in edition['chapters']:
            if 'path' in chapter:
                if CHAPTERS not in manifest.get('required_features', []):
                    raise ValueError('local chapter requires ' + CHAPTERS)
                path = chapter['path']
                if path == 'object.json' or path not in local or not local[path]['media_type'].startswith('text/'):
                    raise ValueError('undeclared or non-text chapter: ' + ident)
                if type(chapter['offset']) is not int or type(chapter['length']) is not int:
                    raise ValueError('expected integer chapter coordinates')
                ranges.setdefault(path, set()).add((chapter['offset'], chapter['length']))
            else:
                target = resolve(chapter['object'])
                if not any(f['role'] == 'primary' and f['media_type'].startswith('text/')
                           for f in target.get('content', [])):
                    raise ValueError('chapter lacks text body: ' + ident)
    if ranges.keys() != local.keys():
        raise ValueError('unreferenced chapter file: ' + ident)
    verify_ranges(root, manifest, obj, local, ranges)

"""Validate model bindings and scene composition without rendering geometry."""
import re
import struct

from reproduction import keyed, require

MODEL = 'brain:model-3d'
SCENE = 'brain:scene-3d'
VARIANTS = 'KHR_materials_variants'


def read_scene(path, decode):
    """Read just the GLB header and JSON. Skip binary buffers without decoding them."""
    size = path.stat().st_size
    with path.open('rb') as src:
        header = src.read(20)
        require(len(header) == 20, 'truncated GLB header')
        magic, version, length, count, kind = struct.unpack('<4sIII4s', header)
        require((magic, version, length, kind) == (b'glTF', 2, size, b'JSON')
                and count <= size - 20 and count % 4 == 0, 'invalid GLB header')
        scene = decode(src.read(count))
        if src.tell() < size:
            chunk = src.read(8)
            require(len(chunk) == 8, 'truncated GLB BIN header')
            count, kind = struct.unpack('<I4s', chunk)
            require(kind == b'BIN\0' and count % 4 == 0 and count == size - src.tell(),
                    'invalid GLB BIN chunk')
    require(isinstance(scene, dict) and isinstance(scene.get('asset'), dict)
            and scene['asset'].get('version') == '2.0', 'expected glTF 2.0')
    for key in ('images', 'buffers'):
        entries = scene.get(key, [])
        require(isinstance(entries, list) and all(isinstance(e, dict) and 'uri' not in e
                                                  for e in entries), 'GLB URI or invalid resource')
    return scene


def selectable_nodes(scene):
    scenes = scene.get('scenes')
    index = scene.get('scene')
    require(isinstance(scenes, list) and type(index) is int and 0 <= index < len(scenes)
            and isinstance(scenes[index], dict), 'invalid default scene')
    nodes = scene.get('nodes', [])
    meshes = scene.get('meshes', [])
    roots = scenes[index].get('nodes', [])
    require(all(isinstance(x, list) for x in (nodes, meshes, roots)), 'invalid scene arrays')
    pending = list(roots)
    visited, available = set(), set()
    while pending:
        idx = pending.pop()
        require(type(idx) is int and 0 <= idx < len(nodes) and idx not in visited,
                'invalid or repeated scene node')
        visited.add(idx)
        node = nodes[idx]
        require(isinstance(node, dict) and isinstance(node.get('children', []), list),
                'invalid scene node')
        pending.extend(node.get('children', []))
        extra = node.get('extras')
        if isinstance(extra, dict) and 'brainNodeId' in extra:
            key = extra['brainNodeId']
            mesh = node.get('mesh')
            require(isinstance(key, str) and re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', key)
                    and type(mesh) is int and 0 <= mesh < len(meshes), 'invalid selectable node')
            require(key not in available, 'duplicate brainNodeId')
            available.add(key)
    return available


def valid_index(index, items):
    return type(index) is int and 0 <= index < len(items)


def variant_indices(gltf, materials):
    """Check material substitutions on individual primitives, including duplicate mappings."""
    declared = gltf.get('extensionsUsed', [])
    require(isinstance(declared, list) and VARIANTS in declared, 'missing material variants extension')
    root = gltf.get('extensions', {})
    require(isinstance(root, dict) and isinstance(root.get(VARIANTS), dict), 'missing variants')
    variants = root[VARIANTS].get('variants')
    require(isinstance(variants, list) and all(isinstance(v, dict) and isinstance(v.get('name'), str)
                                              for v in variants), 'invalid material variants')
    used = set()
    for mesh in gltf.get('meshes', []):
        require(isinstance(mesh, dict) and isinstance(mesh.get('primitives'), list), 'invalid mesh')
        for primitive in mesh['primitives']:
            require(isinstance(primitive, dict), 'invalid primitive')
            if 'material' in primitive:
                require(valid_index(primitive['material'], materials), 'invalid base material')
            extensions = primitive.get('extensions', {})
            require(isinstance(extensions, dict), 'invalid primitive extensions')
            if VARIANTS not in extensions:
                continue
            extension = extensions[VARIANTS]
            require(isinstance(extension, dict) and isinstance(extension.get('mappings'), list)
                    and extension['mappings'], 'invalid variant mappings')
            seen = set()
            for mapping in extension['mappings']:
                require(isinstance(mapping, dict) and valid_index(mapping.get('material'), materials),
                        'invalid mapped material')
                indices = mapping.get('variants')
                require(isinstance(indices, list) and indices, 'missing mapped variants')
                for index in indices:
                    require(valid_index(index, variants) and index not in seen, 'invalid variant mapping')
                    seen.add(index)
            used.update(seen)
    return used


def model_keys(data, gltf, bindings, edges):
    """Translate stable IDs into indices scoped to these exact GLB bytes."""
    keys = {}
    for kind in ('materials', 'variants', 'animations'):
        entries = data.get(kind, [])
        keys[kind] = set(keyed(entries, 'id'))
        keyed(entries, 'index')
        if not entries:
            continue
        if kind == 'variants':
            materials = gltf.get('materials', [])
            require(isinstance(materials, list), 'invalid materials')
            used = variant_indices(gltf, materials)
        else:
            items = gltf.get(kind, [])
            require(isinstance(items, list), 'invalid ' + kind)
        for entry in entries:
            index = entry['index']
            if kind == 'variants':
                require(index in used, 'unmapped variant')
            else:
                require(valid_index(index, items) and isinstance(items[index], dict),
                        'invalid ' + kind + ' index')
            if 'target' in entry:
                bindings.linked(edges, 'references', entry['target'])
    return keys


def check_rotation(item):
    if 'rotation' in item:
        norm_squared = sum(float(component)**2 for component in item['rotation'])
        require(abs(norm_squared - 1) <= 1e-5, 'expected unit quaternion')


def check_scenes(objects, bindings, decode, check, acyclic):
    # Each model is read once even when many scene instances share it.
    models, scenes = {}, {}
    for ident, owner in objects.items():
        profiles = owner.get('profiles', {})
        if MODEL in profiles:
            models[ident] = check_model(owner, bindings, decode, check, acyclic)
        if SCENE in profiles:
            scenes[ident] = profiles[SCENE]['data']
    graph = {key: [] for key in scenes}
    for key, data in scenes.items():
        edges = bindings.edges(objects[key])
        check_rotation(data.get('camera', {}))
        for light in data.get('lights', []):
            check_rotation(light)
        for item in keyed(data['instances'], 'id').values():
            check_rotation(item)
            bindings.linked(edges, 'depends_on', item['object'])
            ident = bindings.resolve(item['object'])['id']
            if ident in scenes:
                graph[key].append(ident)
            if bindings.current(item) is None:
                continue  # An unavailable version cannot validate local selectors.
            if ident in scenes:
                require('variant' not in item and 'pose' not in item, 'model selector on nested scene')
                continue
            require(ident in models, 'expected a model or scene')
            if 'variant' in item:
                require(item['variant'] in models[ident]['variants'], 'unknown material variant')
            if 'pose' in item:
                require(item['pose']['animation'] in models[ident]['animations'], 'unknown animation')
    acyclic(graph, 'scene composition')


def check_model(owner, bindings, decode, check, acyclic):
    data = owner['profiles'][MODEL]['data']
    edges = bindings.edges(owner)
    if 'subject' in data:
        bindings.linked(edges, 'references', data['subject'])
    model = bindings.file(owner, data['model'], 'primary', 'model/gltf-binary')
    require(bindings.digest(model) == data['sha256'], 'model digest mismatch')
    gltf = read_scene(model, decode)
    available = selectable_nodes(gltf)
    keys = model_keys(data, gltf, bindings, edges)
    if 'parts' not in data:
        return keys
    path = bindings.file(owner, data['parts'], 'attachment', 'application/json')
    mapping = decode(path.read_bytes())
    check('model-parts', mapping)
    require(mapping['modelSha256'] == data['sha256'], 'stale part map')
    parts = keyed(mapping['parts'], 'id')
    parents = {key: [] for key in parts}
    for key, part in parts.items():
        if 'parent' in part:
            require(part['parent'] in parts, 'unknown parent part')
            parents[key].append(part['parent'])
        for node in part.get('nodes', []):
            require(node in available, 'unknown or already assigned node')
            available.remove(node)
        for link in part.get('links', []):
            bindings.linked(edges, link['type'], link['target'])
            if 'revision' in link:
                target = bindings.current({'object': link['target'], 'revision': link['revision']})
                if target:
                    texts = [c for c in target.get('content', []) if c['role'] == 'primary'
                             and c['media_type'] in ('text/markdown', 'text/plain')]
                    require(len(texts) == 1, 'ambiguous text source')
                    text = bindings.file(target, texts[0]['path']).read_bytes().decode('utf-8')
                    pos = text.find(link['quote'])
                    require(pos >= 0 and text.find(link['quote'], pos + 1) < 0, 'unresolved quote')
    acyclic(parents, 'part hierarchy')
    groups = {p for values in parents.values() for p in values}
    require(all(part.get('nodes') or key in groups for key, part in parts.items()), 'empty leaf part')
    return keys


def select_part(mapping, part_id):
    """Resolve a selection in a verified, authorized map, preserving link ownership."""
    parts = keyed(mapping['parts'], 'id')
    require(part_id in parts, 'unknown part')
    children = {}
    for part in parts.values():
        children.setdefault(part.get('parent'), []).append(part['id'])
    nodes, pending = [], [part_id]
    while pending:
        key = pending.pop()
        nodes.extend(parts[key].get('nodes', []))
        pending.extend(reversed(children.get(key, [])))
    links = []
    key = part_id
    while key:
        links.extend({'part': key, 'link': link} for link in parts[key].get('links', []))
        key = parts[key].get('parent')
    return {'nodes': nodes, 'links': links}

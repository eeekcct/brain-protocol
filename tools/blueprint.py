"""Check design structure and resource pins without loading or executing drawings."""
from model_history import model_at
from reproduction import RECIPE, keyed, require
from scene import MODEL, SCENE

BLUEPRINT = 'brain:blueprint'
REPRESENTATIONS = {'drawing', 'diagram', 'model', 'scene'}
PROFILES = {'recipe': RECIPE, 'model': MODEL, 'scene': SCENE, 'blueprint': BLUEPRINT}


def check_blueprint(owner, bindings, acyclic, part_refs):
    profile = owner.get('profiles', {}).get(BLUEPRINT)
    if not profile:
        return
    data = profile['data']
    components = keyed(data.get('components', []), 'id')
    resources = keyed(data.get('resources', []), 'id')
    parents = {key: [] for key in components}
    for key, component in components.items():
        if 'parent' in component:
            parent = component['parent']
            require(parent in components, 'unknown blueprint parent')
            parents[key].append(parent)
        require(set(component.get('resources', [])) <= resources.keys(), 'unknown component resource')
    acyclic(parents, 'blueprint hierarchy')
    for link in keyed(data.get('connections', []), 'id').values():
        require(link['from'] in components and link['to'] in components, 'unknown connection endpoint')
    for spec in keyed(data.get('specifications', []), 'id').values():
        require('component' not in spec or spec['component'] in components, 'unknown specification component')
        require(set(spec.get('evidence', [])) <= resources.keys(), 'unknown specification evidence')
    if 'primary' in data:
        target = resources.get(data['primary'])
        require(target and target['role'] in REPRESENTATIONS, 'invalid primary representation')

    edges = bindings.edges(owner)

    def reference(ident):
        bindings.linked(edges, 'references', ident)
        require(bindings.resolve(ident)['id'] != owner['id'], 'self-referencing blueprint')

    if 'subject' in data:
        reference(data['subject'])
    for item in resources.values():
        reference(item['object'])
        target = bindings.current(item)
        role = item['role']
        if 'path' in item:
            bindings.verify_pin(item)
        if target:
            if role in PROFILES:
                require(PROFILES[role] in target.get('profiles', {}), 'wrong blueprint resource profile')
            if role in ('record', 'decision'):
                require(target['type'] == role, 'wrong blueprint resource type')
        elif role in ('scene', 'recipe', 'blueprint', 'record', 'decision'):
            # A retained binding establishes an asset with model-3d at this exact
            # revision. A missing binding or redirect establishes no such fact.
            named = bindings.objects[item['object']]
            if MODEL in named.get('profiles', {}):
                require(model_at(named, item['revision']) is None,
                        'incompatible blueprint role for retained model')
        # Check local IDs even when the target revision is unavailable. The scene
        # validator checks model-side IDs once per exact current or retained edition.
        for pair in item.get('parts', []):
            require(pair['component'] in components, 'unknown mapped component')
            key = (item['object'], item['revision'])
            part_refs.setdefault(key, set()).add(pair['part'])

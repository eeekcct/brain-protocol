"""Check drawing-based production plans and isolated attempts. Never execute a plan."""
from hashlib import sha256

from blueprint import BLUEPRINT
from model_history import MODEL, model_at
from reproduction import RECIPE, RUN, keyed, require

FABRICATION = 'brain:fabrication'
TRIAL = 'brain:fabrication-run'
DRAWINGS = {'drawing', 'diagram'}
EMPTY_DIGEST = sha256(b'').hexdigest()
DRAWING_MEDIA = {'application/pdf', 'application/dxf', 'application/x-dxf'}
DOCUMENT_MEDIA = {
    'application/json', 'text/plain', 'text/markdown', 'text/csv', 'text/tab-separated-values',
}


def file_key(item):
    return tuple(item[k] for k in ('object', 'revision', 'path', 'sha256'))


def check_document(pin, bindings, *, drawing=False):
    # Blueprint and recipe validation already checked the path and bytes.
    require(pin['sha256'] != EMPTY_DIGEST, 'empty fabrication document')
    owner = bindings.current(pin)
    if not owner:
        return False
    media = next(c['media_type'] for c in owner['content'] if c['path'] == pin['path']).lower()
    require(media.startswith('image/') or media in DRAWING_MEDIA or (not drawing and media in DOCUMENT_MEDIA),
            'unsupported fabrication document media')
    return True


def check_plan_files(target, bindings):
    """Check the exact recipe even if its companion design is no longer available."""
    plan = target['profiles'][RECIPE]['data']
    inputs = plan['inputs']
    require(inputs and all(i['required'] and 'file' in i for i in inputs),
            'fabrication inputs must be required files')
    pins = {file_key(i['file']) for i in inputs}
    require(len(inputs) == len(pins), 'fabrication input coverage mismatch')
    dependencies = {key for role, key in bindings.edges(target) if role == 'depends_on'}
    require(dependencies == {bindings.resolve(i['file']['object'])['id'] for i in inputs},
            'unexpected fabrication plan dependency')
    require({c['output'] for c in plan['checks']} == {o['id'] for o in plan['outputs']},
            'unchecked fabrication output')
    return pins


def check_design(profiles, bindings):
    design = profiles[BLUEPRINT]['data']
    data = profiles[FABRICATION]['data']
    components = keyed(design.get('components', []), 'id')
    leaves = components.keys() - {c.get('parent') for c in components.values()}
    parts = keyed(data['parts'], 'component')
    require(parts.keys() == leaves, 'fabrication part coverage mismatch')
    joints = keyed(data.get('joints', []), 'connection')
    require(joints.keys() == {c['id'] for c in design.get('connections', [])},
            'fabrication joint coverage mismatch')

    resources = keyed(design.get('resources', []), 'id')
    specs = keyed(design.get('specifications', []), 'id')
    drawings = set()
    for key, part in parts.items():
        require(set(part['drawings']) <= set(components[key].get('resources', [])),
                'drawing not linked to component')
        drawings.update(part['drawings'])
        for ident in part['dimensions']:
            spec = specs.get(ident)
            # Blueprint schema permits a unit only on a numeric specification.
            require(spec and spec['basis'] == 'adopted' and 'unit' in spec
                    and spec.get('component', key) == key, 'invalid fabrication dimension')

    docs = set(data.get('documents', []))
    require(drawings.isdisjoint(docs), 'duplicate fabrication document')
    primary = design.get('primary')
    require(primary in drawings | docs and resources[primary]['role'] in DRAWINGS,
            'missing primary fabrication drawing')
    available = True
    pins = set()
    for ident in drawings | docs:
        item = resources.get(ident)
        roles = DRAWINGS if ident in drawings else DRAWINGS | {'source', 'reference'}
        require(item and item['role'] in roles and 'path' in item, 'expected pinned fabrication document')
        if not check_document(item, bindings, drawing=item['role'] in DRAWINGS):
            available = False
        pins.add(file_key(item))
    require(len(pins) == len(drawings) + len(docs), 'duplicate fabrication file pin')

    resource = resources.get(data['plan'])
    require(resource and resource['role'] == 'recipe', 'expected fabrication recipe')
    plan_pin = {k: resource[k] for k in ('object', 'revision')}
    target = bindings.current(plan_pin)
    if target:
        require(check_plan_files(target, bindings) == pins, 'fabrication input coverage mismatch')
    return plan_pin, pins, available and target is not None


def check_trial(owner, designs, bindings):
    profiles = owner['profiles']
    pin = profiles[TRIAL]['data']['design']
    bindings.linked(bindings.edges(owner), 'references', pin['object'])
    design = bindings.current(pin)
    run = profiles[RUN]['data']
    available = False
    statuses = {s['status'] for s in run['steps'] + run['results']}
    used = set()
    for item in run['inputs']:
        require('file' in item and 'substitution' not in item, 'substituted fabrication input')
        used.add(file_key(item['file']))
    require(len(used) == len(run['inputs']), 'duplicate fabrication input')
    outputs = [o['file'] for o in run['outputs'] if 'file' in o]
    if design:
        require(design['id'] in designs, 'trial requires a fabrication design')
        plan, pins, available = designs[design['id']]
        require(run['recipe'] == plan, 'fabrication plan revision mismatch')
        require(used <= pins, 'unexpected fabrication input')
        if statuses == {'pass'}:
            require(used == pins, 'incomplete fabrication inputs')
    else:
        # Neither a design nor its recipe may be a known earlier model edition.
        for ref in (pin, run['recipe']):
            named = bindings.objects[ref['object']]
            if MODEL in named.get('profiles', {}):
                require(model_at(named, ref['revision']) is None, 'incompatible retained model')
        target = bindings.current(run['recipe'])
        if target:
            pins = check_plan_files(target, bindings)
            inputs = target['profiles'][RECIPE]['data']['inputs']
        else:
            pins, inputs = used, run['inputs']
        for item in inputs:
            check_document(item['file'], bindings)
    require(pins.isdisjoint(file_key(o) for o in outputs), 'fabrication document reused as output')
    if not available or any(not bindings.current(o) for o in outputs):
        return 'unverified'
    if 'fail' in statuses:
        return 'reported failure'
    return 'reported pass' if statuses == {'pass'} else 'incomplete'


def check_fabrication(objects, bindings):
    """Run after all local blueprint and recipe checks, regardless of manifest order."""
    designs = {key: check_design(o['profiles'], bindings) for key, o in objects.items()
               if FABRICATION in o.get('profiles', {})}
    report = {key: 'plan and document pins checked' if ready else 'unverified'
              for key, (_, _, ready) in designs.items()}
    for key, owner in objects.items():
        if TRIAL in owner.get('profiles', {}):
            report[key] = check_trial(owner, designs, bindings)
    return report

"""Publication checks for recipe plans and observations. Never execute instructions."""
from functools import lru_cache

from dataset_rows import content_digest
from exact import when
from storage import directory

RECIPE = 'brain:recipe'
RUN = 'brain:recipe-run'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def keyed(items, key):
    result = {item[key]: item for item in items}
    require(len(result) == len(items), 'duplicate ' + key)
    return result


class Bindings:
    """Check exact pins against one snapshot, without substituting newer content."""

    def __init__(self, root, manifest, objects, resolve, within):
        self.root = root
        self.manifest = manifest
        self.objects = objects
        self.resolve = resolve
        self.within = within
        self.digest = lru_cache(maxsize=None)(content_digest)

    def file(self, owner, path, role=None, media=None):
        entry = next((c for c in owner.get('content', []) if c['path'] == path), None)
        require(entry and (not role or entry['role'] == role)
                and (not media or entry['media_type'] == media), 'missing or incompatible content')
        return self.within(self.root, directory(self.manifest, owner['id']) + '/' + path)

    def current(self, pin):
        obj = self.resolve(pin['object'])
        revision = self.objects[pin['object']]['revision']
        require(pin['revision'] <= revision, 'future pinned revision')
        if obj['id'] == pin['object'] and revision == pin['revision']:
            return obj
        return None

    def verify_pin(self, pin, media=None):
        path = pin['path']
        require(all(p and p not in ('.', '..') for p in path.split('/'))
                and not any(c in '\\:' or ord(c) < 32 for c in path)
                and path != 'object.json', 'invalid pinned path')
        owner = self.current(pin)
        if owner:
            file = self.file(owner, path, media=media)
            require(self.digest(file) == pin['sha256'], 'file digest mismatch')

    def edges(self, owner):
        return {(r['type'], self.resolve(r['target'])['id']) for r in owner.get('relations', [])}

    def linked(self, edges, role, target):
        require((role, self.resolve(target)['id']) in edges, 'missing relation for ' + role)


def check_plan(plan, procedure):
    inputs = keyed(plan['inputs'], 'id')
    outputs = keyed(plan['outputs'], 'id')
    checks = keyed(plan['checks'], 'id')
    order = [s['id'] for s in procedure['steps']]
    require([s['step'] for s in plan['steps']] == order, 'procedure step mismatch')
    previous, used, produced, tested = set(), set(), set(), set()
    for step in plan['steps']:
        require(set(step.get('after', [])) <= previous, 'step dependency must precede step')
        previous.add(step['step'])
        used.update(step.get('inputs', []))
        for key in step.get('outputs', []):
            require(key not in produced, 'duplicate output producer')
            produced.add(key)
        for key in step.get('checks', []):
            require(key in checks and checks[key]['output'] in produced, 'check before output')
            require(key not in tested, 'duplicate check assignment')
            tested.add(key)
    require(used == inputs.keys(), 'input coverage mismatch')
    require(produced == outputs.keys(), 'output coverage mismatch')
    require(tested == checks.keys(), 'check coverage mismatch')


def check_run(run, plan, inputs, outputs):
    steps = keyed(run['steps'], 'step')
    results = keyed(run['results'], 'check')
    for result in results.values():
        if result['status'] in ('pass', 'fail'):
            require(any(k in result for k in ('value', 'observation', 'evidence')), 'missing observation')
    if plan is None:
        return  # Historical plan unavailable. Never bind its local IDs against a newer plan.
    planned = keyed(plan['inputs'], 'id')
    require(inputs.keys() <= planned.keys(), 'unknown run input')
    require(outputs.keys() <= keyed(plan['outputs'], 'id').keys(), 'unknown run output')
    require(list(steps) == [s['step'] for s in plan['steps']], 'run step mismatch')
    checks = keyed(plan['checks'], 'id')
    require(results.keys() == checks.keys(), 'run check mismatch')
    for key, item in inputs.items():
        if 'file' in planned[key] and item.get('file') != planned[key]['file']:
            require('substitution' in item, 'undocumented substitution')
    for step in plan['steps']:
        status = steps[step['step']]['status']
        if status == 'pass':
            require(all(steps[k]['status'] == 'pass' for k in step.get('after', [])),
                    'unsatisfied step dependency')
            require(all(k in inputs or not planned[k]['required'] for k in step.get('inputs', [])),
                    'missing required input')
            require(set(step.get('outputs', [])) <= outputs.keys(), 'missing produced output')
        if status in ('blocked', 'not-run'):
            require(outputs.keys().isdisjoint(step.get('outputs', [])), 'output of unexecuted step')
        for key in step.get('checks', []):
            result = results[key]
            if status == 'pass':
                require(result['status'] in ('pass', 'fail'), 'missing check on completed step')
            if result['status'] in ('pass', 'fail'):
                require(status in ('pass', 'fail') and checks[key]['output'] in outputs,
                        'check without execution or output')
                if 'value' in result and 'unit' in checks[key]:
                    require(result.get('unit') == checks[key]['unit'], 'measurement unit mismatch')


def check_reproduction(owner, bindings):
    profiles = owner.get('profiles', {})
    if RECIPE in profiles:
        plan = profiles[RECIPE]['data']
        check_plan(plan, profiles['brain:procedure']['data'])
        edges = bindings.edges(owner)
        for step in plan['steps']:
            for target in step.get('decisions', []):
                bindings.linked(edges, 'references', target)
                require(bindings.resolve(target)['type'] == 'decision', 'expected decision')
        for item in plan['inputs']:
            if 'file' in item:
                bindings.linked(edges, 'depends_on', item['file']['object'])
                bindings.verify_pin(item['file'])
    if RUN not in profiles:
        return
    run = profiles[RUN]['data']
    when(run['at'])
    edges = bindings.edges(owner)
    bindings.linked(edges, 'references', run['recipe']['object'])
    target = bindings.current(run['recipe'])
    plan = None
    if target:
        require(RECIPE in target.get('profiles', {}), 'run target is not a recipe')
        plan = target['profiles'][RECIPE]['data']
    inputs = keyed(run['inputs'], 'id')
    outputs = keyed(run['outputs'], 'id')
    check_run(run, plan, inputs, outputs)
    media = {o['id']: o.get('media_type') for o in plan['outputs']} if plan else {}
    for items, types in ((inputs, {}), (outputs, media)):
        for key, item in items.items():
            if types.get(key):
                require('file' in item, 'missing file for typed output')
            if 'file' in item:
                bindings.linked(edges, 'references', item['file']['object'])
                bindings.verify_pin(item['file'], types.get(key))
    for items, name in ((run['steps'], 'log'), (run['results'], 'evidence'), ([run], 'snapshot')):
        for item in items:
            if name in item:
                bindings.file(owner, item[name], 'attachment')

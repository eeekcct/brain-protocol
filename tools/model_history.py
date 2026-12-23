"""Append-only model editions inside one asset. Files remain protected by Core comparison."""
from reproduction import require

MODEL = 'brain:model-3d'


def current_binding(data):
    return {k: v for k, v in data.items() if k != 'previous'}


def versions(owner):
    """Yield exact model bindings, never an approximation for an absent revision."""
    data = owner['profiles'][MODEL]['data']
    last = 0
    for item in data.get('previous', []):
        require(last < item['revision'] < owner['revision'], 'invalid model revision order')
        last = item['revision']
        yield last, item['binding']
    yield owner['revision'], current_binding(data)


def model_at(owner, revision):
    return next((b for r, b in versions(owner) if r == revision), None)


def appended_files(old, new):
    """Return only the paths eligible for the narrow append exception in compare()."""
    if MODEL not in old.get('profiles', {}):
        return set()
    require(MODEL in new.get('profiles', {}), 'lost model profile')
    before = list(versions(old))
    after = list(versions(new))
    # A comparison may span several publications. Preserve the entire old
    # sequence, including its then-current binding, as an exact prefix.
    require(after[:len(before)] == before, 'previous model binding must be retained exactly')
    return {binding[key] for _, binding in after[len(before):]
            for key in ('model', 'parts') if key in binding}


def check_continuity(previous, current, retired, declaration):
    """Require explicit removal and prevent recycling or silent reassignment of stable IDs."""
    for kind in ('nodes', 'parts', 'groups', 'controls', 'materials', 'variants', 'animations'):
        prior = set(previous.get(kind, ()))
        live = set(current[kind])
        removed = prior - live
        if kind in ('nodes', 'parts'):
            require(set(declaration.get(kind, [])) == removed, 'undeclared or spurious retired ' + kind)
        past = retired.setdefault(kind, set())
        require(not live.intersection(past), 'reused retired ' + kind)
        past.update(removed)
    for node, owner in previous.get('owners', {}).items():
        if node in current['nodes']:
            require(current['owners'].get(node) == owner, 'reassigned stable node')

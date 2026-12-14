"""Mechanical checks on a plan, its pinned base, and an optional staged result."""
from pathlib import Path

from storage import check_layout, object_path


def check_plan(plan, root=None, *, base_id=None):
    from validate import check, fail, load, unique, unit_value, within
    check('changeset', plan)
    if base_id is not None and plan['base'] != base_id:
        fail('plan base mismatch')
    expected = {}
    units_seen = set()
    review = set()
    if root is not None:
        root = Path(root).resolve()
        m = load(within(root, 'brain.json'))
        snapshot = None
        if isinstance(m, dict) and 'pages' in m:
            from paged import Snapshot
            snapshot = Snapshot(root, m)
            m, members = snapshot.directory()
        check('manifest', m)
        check_layout(m)
        ids = set(m['objects'])
        retired = set(m.get('tombstones', []))
        policy = {}
        if 'maintenance' in m:
            policy = load(within(root, m['maintenance']))
            check('maintenance', policy)
        cache = {}

        def original(key):
            if key not in ids:
                fail('missing base object: ' + key)
            if key not in cache:
                cache[key] = snapshot.object(key, members[key]) if snapshot else load(within(root, object_path(m, key)))
            return cache[key]

    for change in plan['changes']:
        op = change['operation']
        targets = change['targets']
        unique([t['id'] for t in targets], 'change target')
        local = {t['id']: t['expected_revision'] for t in targets}
        for key, rev in local.items():
            if expected.setdefault(key, rev) != rev:
                fail('conflicting expected revisions')
        if op == 'create' and any(r is not None for r in local.values()):
            fail('create requires new identities')
        if op in ('prune', 'archive') and None in local.values():
            fail('operation requires existing targets')
        if op == 'merge' and (change['destination'] not in local or None in local.values()):
            fail('merge requires an existing destination among its targets')
        if op == 'supersede' and not (local.keys() - {change['destination']}):
            fail('supersede requires a distinct replacement')
        for unit in change.get('units', []):
            key = unit['object']
            if key not in local or local[key] is None:
                fail('affected unit requires existing target')
            identity = (key, unit['unit']['kind'], unit['unit']['selector'])
            if identity in units_seen:
                fail('duplicate affected unit across changes')
            units_seen.add(identity)
            if unit['disposition'] == 'transferred' and unit['destination'] not in local:
                fail('transfer destination outside targets')
        if root is None:
            continue
        mode = policy.get('operations', {}).get(op, 'deny')
        if mode == 'deny':
            fail('operation denied by base policy: ' + op)
        if op == 'purge':
            fail('purge requires separate erasure procedure')
        if mode == 'conditional':
            review.add(op)
        for key, rev in local.items():
            if rev is None:
                if key in ids or key in retired:
                    fail('expected new ID exists or retired')
            elif key not in ids or original(key)['revision'] != rev:
                fail('expected revision mismatch')
        dest = change.get('destination')
        if dest is not None and dest not in local and dest not in ids:
            fail('unresolved change destination')
        if op == 'merge' and original(dest)['type'] == 'redirect':
            fail('merge destination must be canonical')
        for src in change.get('sources', []):
            if 'object' in src:
                obj = original(src['object'])
                if src.get('revision', 1) > obj['revision']:
                    fail('future plan source revision')
        for unit in change.get('units', []):
            if unit['disposition'] == 'unknown':
                fail('unknown loss blocks application')
            if unit['disposition'] == 'authorized_loss':
                review.add('authorized_loss')
            unit_value(root, m, original(unit['object']), unit['unit'])
    return sorted(review)


def check_outcome(plan, before, old_manifest, old, after, new_manifest, new):
    """Both snapshots must already pass the ordinary comparison."""
    from validate import fail, unit_value
    changed = {i for i in old.keys() | new.keys() if old.get(i) != new.get(i)}
    targets = {t['id'] for c in plan['changes'] for t in c['targets']}
    if changed - targets:
        fail('unplanned object changes: ' + ', '.join(sorted(changed - targets)))

    def live(key):
        if key not in new or new[key]['type'] == 'redirect':
            fail('missing canonical destination: ' + key)
        return new[key]

    actions = {}
    for change in plan['changes']:
        for t in change['targets']:
            actions.setdefault(t['id'], set()).add(change['operation'])
    for key in new.keys() - old.keys():
        if actions[key].isdisjoint({'create', 'split'}):
            fail('new object requires create or split')
    for key in old.keys() - new.keys():
        if 'prune' not in actions[key]:
            fail('removed object requires prune')
    for key in changed & old.keys() & new.keys():
        prev, current = old[key], new[key]
        if prev['type'] != 'redirect' and current['type'] == 'redirect' and 'merge' not in actions[key]:
            fail('redirect creation requires merge')
        status = current.get('status')
        if prev.get('status') != status:
            for state, action in (('archived', 'archive'), ('superseded', 'supersede')):
                if status == state and action not in actions[key]:
                    fail('state change requires ' + action)

    for change in plan['changes']:
        op = change['operation']
        dest = change.get('destination')
        if dest is not None:
            live(dest)
        for target in change['targets']:
            key = target['id']
            if target['expected_revision'] is None:
                live(key)
            if op == 'merge' and key != dest:
                if new.get(key, {}).get('target') != dest:
                    fail('merge target did not redirect to destination')
            if op == 'archive' and live(key)['status'] != 'archived':
                fail('archive target still visible')
            if op == 'supersede' and key != dest:
                if live(key)['status'] != 'superseded':
                    fail('supersede target still current')
                links = live(dest).get('relations', [])
                if not any(link['type'] == 'supersedes' and link['target'] == key for link in links):
                    fail('missing supersedes link')
            if op == 'prune' and key in new:
                fail('pruned identity still present')
        for unit in change.get('units', []):
            key = unit['object']
            if unit['disposition'] == 'transferred':
                live(unit['destination'])
            if unit['disposition'] == 'retained':
                value = unit_value(before, old_manifest, old[key], unit['unit'])
                if value != unit_value(after, new_manifest, live(key), unit['unit']):
                    fail('retained unit changed')

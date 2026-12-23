"""Read-only inventory for the domain split. Run on an authorized, validated old snapshot."""
import argparse
from collections import Counter
from pathlib import Path

from domains import required_domains
from exact import dumps
from storage import check_layout, object_path
from validate import check, load, within

RETIRED = {'brain:' + key for key in ('architecture', 'book', 'model-3d', 'comparison', 'learning-path')}


def inspect(root):
    root = Path(root).resolve()
    manifest = load(within(root, 'brain.json'))
    check('manifest', manifest)
    snapshot = None
    if 'pages' in manifest:
        from paged import Snapshot
        snapshot = Snapshot(root, manifest)
        manifest, members = snapshot.directory()
    else:
        check_layout(manifest)

    features = set(manifest.get('required_features', []))
    needed = set()
    retired = Counter()
    for ident in manifest['objects']:
        if snapshot:
            # An old publication can legitimately lack the new declarations.
            obj, _ = snapshot.stored_header(ident, members[ident])
        else:
            obj = load(within(root, object_path(manifest, ident)))
        if obj['id'] != ident:
            raise ValueError('object ID mismatch')
        needed.update(required_domains(obj, features))
        profiles = obj.get('profiles', {})
        markers = RETIRED.intersection(profiles)
        if profiles.get('brain:model-3d', {}).get('version') == 2:
            markers.discard('brain:model-3d')
        retired.update(markers)
    policy = load(within(root, manifest['maintenance'])) if 'maintenance' in manifest else {}
    return dict(add_features=sorted(needed - features), retired_profiles=dict(sorted(retired.items())),
                move_review_budget='review_budget' in policy)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root')
    print(dumps(inspect(parser.parse_args().root)))

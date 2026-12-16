"""Explicit one-step resolution against separately authorized, immutable directories."""
import argparse
from pathlib import Path

from jsonschema import ValidationError

from build_index import digest
from entity_graph import (SEMANTIC_ROLES, check_role, enabled, external_links, require)
from exact import dumps
from storage import object_path
from validate import load, validate, within
from view_resolver import dependency_check


class Publication:
    """Conservative local example. The caller supplies full read access per mount."""
    def __init__(self, directory):
        self.root = Path(directory).resolve()
        validate(self.root)
        self.manifest = load(within(self.root, 'brain.json'))
        self.paged = None
        if 'pages' in self.manifest:
            from paged import Snapshot
            self.paged = Snapshot(self.root, self.manifest)
        self.current = dependency_check(lambda ident: self.read(ident)[0])

    def read(self, ident):
        if self.paged:
            obj, path = self.paged.header(ident)
        else:
            require(ident in self.manifest['objects'], 'unknown object')
            path = object_path(self.manifest, ident)
            obj = load(within(self.root, path))
        return obj, path

    def active(self, ident):
        obj, path = self.read(ident)
        require(obj['type'] != 'redirect' and obj['status'] == 'active' and self.current(obj),
                'unavailable object')
        return obj, path


def resolve_links(directory, ident, mounts):
    """Report the same failure for an absent grant, wrong pin or unusable target."""
    local = Publication(directory)
    source, _ = local.active(ident)
    opened = {}
    results = []
    for link in external_links(source):
        brain = link['brain']
        row = dict(link, status='unavailable')
        results.append(row)
        if brain not in mounts:
            continue
        try:
            if brain not in opened:
                opened[brain] = None
                remote = Publication(mounts[brain])
                require(remote.manifest['id'] == brain, 'wrong mount')
                opened[brain] = remote
            remote = opened[brain]
            if remote is None:
                continue
            target, path = remote.active(link['target'])
            require(link['revision'] == target['revision'] and
                    link['sha256'] == digest(within(remote.root, path).read_bytes()), 'wrong pin')
            if link['type'] in SEMANTIC_ROLES:
                require(enabled(remote.manifest), 'remote graph semantics not enabled')
                check_role(source, link['type'], target, external=True)
            row.update(status='resolved', title=target['title'], target_type=target['type'])
        except (OSError, ValueError, KeyError, TypeError, ValidationError):
            continue
    return dict(brain=local.manifest['id'], source=ident, items=results,
                coverage='partial' if any(x['status'] != 'resolved' for x in results) else 'complete')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root')
    parser.add_argument('id')
    parser.add_argument('--mount', nargs=2, action='append', default=[], metavar=('BRAIN', 'DIRECTORY'))
    args = parser.parse_args()
    mounts = dict(args.mount)
    if len(mounts) != len(args.mount):
        parser.error('ambiguous mount')
    print(dumps(resolve_links(args.root, args.id, mounts)))


if __name__ == '__main__':
    main()

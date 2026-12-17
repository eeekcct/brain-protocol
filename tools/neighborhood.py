"""One-hop reads on a pinned, fully authorized, publisher-validated local bundle."""
import argparse
from collections import defaultdict
from copy import deepcopy
from datetime import date, timezone
from decimal import Decimal, localcontext
from pathlib import Path

from build_index import digest, encoded, metadata, read_index
from entity_graph import (CONTEXT, ENTITY, EVENT, PROPERTIES, SECTIONS, section as context_section,
                          check_graph, confirmed_use, confirmed_evidence,
                          applies, enabled, profile, property_evidence, require, web_links)
from exact import dumps, when
from page_tree import verified
from storage import check_layout, object_path
from validate import check, decode, load, within
from view_resolver import calendar_zone, dependency_check


def event_order(row, zone):
    event = row.get('event', {})
    if 'at' in event:
        instant, fraction = when(event['at'])
        day = instant.astimezone(zone).date().toordinal()
        utc = instant.astimezone(timezone.utc)
        second = (utc.hour * 60 + utc.minute) * 60 + utc.second
        # Keep all fractional digits, including beyond the Decimal context precision.
        return -day, 0, -utc.toordinal(), -second, fraction.copy_negate()
    return (-date.fromisoformat(event['on']).toordinal() if 'on' in event else 0, 1)


class Neighborhood:
    """Build adjacency once. Supply a separate, pre-authorized bundle per access scope."""

    def __init__(self, root, *, scope='local', snapshot_id=None):
        self.root = Path(root).resolve()
        m = self.manifest = load(within(self.root, 'brain.json'))
        check('manifest', m)
        require(enabled(m), 'entity graph feature not enabled')
        self.paged = 'pages' in m
        if self.paged:
            from paged import Snapshot
            self.snapshot = Snapshot(self.root, m)
            self.manifest, self.entries = self.snapshot.directory()
            self.objects = {i: self.snapshot.header(i, item)[0] for i, item in self.entries.items()}
        elif 'index' in m:
            self.entries = read_index(self.root, m)
            self.objects = {i: e['metadata'] for i, e in self.entries.items()}
        else:
            check_layout(m)
            self.entries, self.objects = {}, {}
            for i in m['objects']:
                blob = within(self.root, object_path(m, i)).read_bytes()
                obj = decode(blob)
                check('object', obj)
                require(obj['id'] == i, 'object ID mismatch')
                self.objects[i] = obj
                self.entries[i] = dict(sha256=digest(blob), size=len(blob))
        # The manifest covers all paged/indexed object digests. Bind bare files too.
        hashes = self.entries if 'index' not in m and 'pages' not in m else None
        self.binding = digest(encoded([str(self.root), scope, snapshot_id, m, hashes]))
        self.current = dependency_check(self.objects.__getitem__)
        self.context = CONTEXT in m.get('required_features', [])
        self.quantities = {}
        self.qualified = set()
        self.links = defaultdict(lambda: defaultdict(set))
        for ident, obj in self.objects.items():
            if obj['type'] == 'redirect':
                self.resolve(ident)
                continue
            if self.context and 'index' not in self.manifest:
                check_graph(obj, self.resolve, self.manifest)
            for edge in obj.get('relations', []):
                other = self.resolve(edge['target'])['id']
                if self.context and 'quantity' in edge:
                    self.quantities[ident, edge['type'], other] = edge['quantity']
                if 'evidence' in edge or edge.get('qualified'):
                    self.qualified.add((ident, edge['type'], other))
                self.links[ident]['out', other].add(edge['type'])
                self.links[other]['in', ident].add(edge['type'])

    def resolve(self, ident):
        obj = self.objects.get(ident)
        if obj and obj['type'] == 'redirect':
            obj = self.objects.get(obj['target'])
        require(obj and obj['type'] != 'redirect', 'unavailable graph target')
        return obj

    def canonical(self, ident):
        if 'index' not in self.manifest:
            return self.objects[ident]
        entry = self.entries[ident]
        obj = verified(self.root, object_path(self.manifest, ident), entry)
        check('object', obj)
        require(obj['id'] == ident, 'object ID mismatch')
        require(entry['metadata'] == metadata(obj, self.manifest), 'inconsistent object metadata')
        return obj

    def qualified_roles(self, ident, side, other, labels):
        source, target = (ident, other) if side == 'out' else (other, ident)
        return sorted(r for r in labels if (source, r, target) in self.qualified)

    def edge(self, source, role, target, *, at=None):
        """Look up a directed assertion in its canonical owner, never in a backlink."""
        point = when(at) if at is not None else None
        src, dst = self.resolve(source), self.resolve(target)
        require(all(o['status'] == 'active' and self.current(o) for o in (src, dst)),
                'unavailable endpoint')
        require(role in self.links.get(src['id'], {}).get(('out', dst['id']), ()), 'unknown edge')
        result = dict(source=src['id'], type=role, target=dst['id'])
        for link in self.canonical(src['id']).get('relations', []):
            if link['type'] == role and self.resolve(link['target'])['id'] == dst['id']:
                if self.context and 'quantity' in link:
                    result['quantity'] = link['quantity']
                if 'evidence' in link:
                    result['evidence'] = deepcopy(link['evidence'])
                    if point is not None:
                        result['in_interval'] = applies(link['evidence'], point)
                return result
        raise ValueError('inconsistent edge')

    def neighbors(self, ident, direction, roles, kinds):
        for (side, other), labels in self.links.get(ident, {}).items():
            if direction not in (side, 'both') or (roles and labels.isdisjoint(roles)):
                continue
            obj = self.objects[other]
            event = profile(obj, EVENT)
            if kinds and event.get('kind') not in kinds:
                continue
            if obj['status'] == 'active' and self.current(obj):
                yield side, labels, obj

    def query(self, ident, *, direction='both', roles=(), event_kinds=(), limit=20,
              cursor=None, zone='UTC', section=None, actor=None):
        require(direction in ('in', 'out', 'both'), 'invalid direction')
        require(type(limit) is int and 1 <= limit <= 100, 'invalid limit')
        tz = calendar_zone(zone)
        target = self.resolve(ident)
        require(self.current(target), 'stale derived target')
        key = target['id']
        focus = {k: target[k] for k in ('id', 'title', 'type', 'status', 'summary') if k in target}
        if profile(target, ENTITY):
            focus['entity'] = profile(target, ENTITY)
        if self.context:
            focus['section'] = context_section(target)
        require(self.context or (section is None and actor is None), 'entity context not enabled')
        require(section is None or section in SECTIONS, 'unknown section')
        if actor is not None:
            party = self.resolve(actor)
            require(party['status'] == 'active' and self.current(party) and
                    profile(party, ENTITY).get('kind') in ('person', 'organization'), 'invalid actor filter')
            actor = party['id']
        roles, kinds = sorted(set(roles)), sorted(set(event_kinds))
        rows = []
        for side, labels, obj in self.neighbors(key, direction, roles, kinds):
            row = dict(id=obj['id'], title=obj['title'], direction=side,
                       roles=sorted(labels), status=obj['status'])
            if self.context:
                other = obj['id']
                row['section'] = context_section(obj)
                if section is not None and row['section'] != section:
                    continue
                if actor is not None:
                    if 'brain:actor' not in self.links.get(other, {}).get(('out', actor), ()):
                        continue
                    if (other, 'brain:actor', actor) in self.qualified:
                        row['actor_qualified'] = True
                if profile(obj, ENTITY):
                    row['entity'] = profile(obj, ENTITY)
                src, dst = (key, other) if side == 'out' else (other, key)
                amounts = {r: self.quantities[src, r, dst] for r in labels
                           if (src, r, dst) in self.quantities}
                if amounts:
                    row['quantities'] = amounts
            if profile(obj, EVENT):
                row['event'] = profile(obj, EVENT)
            qualified = self.qualified_roles(key, side, obj['id'], labels)
            if qualified:
                row['qualified_roles'] = qualified
            rows.append(row)
        rows.sort(key=lambda row: (event_order(row, tz), row['id'], row['direction']))
        request = [self.binding, ident, direction, roles, kinds, zone]
        if self.context:
            request.extend([section, actor])

        def token(offset):
            last = rows[offset - 1]
            return str(offset) + '.' + digest(encoded([request, last]))

        start = 0
        if cursor is not None:
            raw = cursor.partition('.')[0]
            require(raw.isdecimal() and len(raw) <= 16, 'invalid cursor')
            start = int(raw)
            require(0 < start < len(rows) and token(start) == cursor, 'invalid cursor')
        end = start + limit
        # Detach the nested profiles only on the requested page. Formatting the
        # result must never mutate a later query, cursor or usage calculation.
        return dict(target=deepcopy(focus), items=deepcopy(rows[start:end]), coverage='complete',
                    next_cursor=token(end) if end < len(rows) else None)

    def details(self, ident):
        """Read the subject's own canonical values without inheriting related data."""
        target = self.resolve(ident)
        require(self.current(target), 'stale derived target')
        obj = self.canonical(target['id'])
        if self.paged:
            # Restore CSV declarations from the part tree only for the requested dataset.
            if obj['type'] == 'dataset' and 'part_tree' in obj['data']:
                obj = self.snapshot.object(target['id'], self.entries[target['id']])
            check('object', obj)
        check_graph(obj, self.resolve, self.manifest)
        result = {k: obj[k] for k in ('id', 'revision', 'title', 'status', 'summary', 'provenance')
                  if k in obj}
        result['primary'] = [f for f in obj.get('content', []) if f['role'] == 'primary']
        result['web_links'] = web_links(obj)
        evidence = property_evidence(obj)
        result['properties'] = {}
        for key, value in profile(obj, PROPERTIES).get('values', {}).items():
            row = result['properties'][key] = dict(value=value)
            if key in evidence:
                row['evidence'] = evidence[key]
        return deepcopy(result)

    def usage(self, ident):
        """Optional metric over the entire active neighborhood, never a single page."""
        target = self.resolve(ident)
        require(self.current(target), 'stale derived target')
        count = runs = unconfirmed = 0
        distances = []
        for _, _, obj in self.neighbors(target['id'], 'in', {'brain:instrument'}, {'use', 'run'}):
            record = self.canonical(obj['id'])
            # Flat and indexed records already passed the object schema above.
            # Paged headers have only been checked against their file digests.
            if self.paged:
                check('object', record)
            check_graph(record, self.resolve, self.manifest)
            evidence = record.get('provenance', {})
            instrument = next(r for r in record['relations'] if r['type'] == 'brain:instrument'
                              and self.resolve(r['target'])['id'] == target['id'])
            if (not confirmed_use(instrument, profile(record, EVENT).get('at'))
                    or evidence.get('review') != 'confirmed'
                    or evidence.get('assertion') not in ('statement', 'observation')):
                unconfirmed += 1
                continue
            count += 1
            if profile(record, EVENT)['kind'] == 'run':
                runs += 1
                distance = profile(record, PROPERTIES).get('values', {}).get('brain:distance')
                proof = property_evidence(record).get('brain:distance')
                if distance is not None and confirmed_evidence(proof):
                    distances.append(distance['number'])
        total = None
        if distances:
            with localcontext() as ctx:
                ctx.prec = 2 * max(map(len, distances)) + len(str(len(distances)))
                total = format(sum(map(Decimal, distances)), 'f')
        return dict(uses=count, runs=runs, measured_runs=len(distances), meters=total,
                    unconfirmed=unconfirmed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root')
    parser.add_argument('id')
    parser.add_argument('--direction', choices=['in', 'out', 'both'], default='both')
    parser.add_argument('--role', action='append', default=[])
    parser.add_argument('--event-kind', action='append', default=[])
    parser.add_argument('--section', choices=SECTIONS, help='restrict neighbors by context')
    parser.add_argument('--actor', help='require a direct actor role on the neighboring event')
    parser.add_argument('--limit', type=int, default=20)
    parser.add_argument('--cursor')
    parser.add_argument('--zone', default='UTC')
    parser.add_argument('--edge', nargs=2, metavar=('ROLE', 'TARGET'))
    parser.add_argument('--at', help='instant for --edge interval check')
    parser.add_argument('--usage', action='store_true', help='compute full usage independently of filters')
    parser.add_argument('--details', action='store_true', help='include canonical subject details')
    args = parser.parse_args()
    graph = Neighborhood(args.root)
    if args.edge:
        print(dumps(graph.edge(args.id, *args.edge, at=args.at)))
        return
    if args.at:
        parser.error('--at requires --edge')
    result = graph.query(args.id, direction=args.direction, roles=args.role, event_kinds=args.event_kind,
                         limit=args.limit, cursor=args.cursor, zone=args.zone,
                         section=args.section, actor=args.actor)
    if args.usage:
        result['usage'] = graph.usage(args.id)
    if args.details:
        result['details'] = graph.details(args.id)
    print(dumps(result))


if __name__ == '__main__':
    main()

"""Optional running metrics for a validated, fully authorized snapshot."""
import argparse
from decimal import Decimal, localcontext

from domains import RUNNING
from entity_graph import (EVENT, PROPERTIES, applies, check_graph,
                          profile, property_evidence, require)
from exact import dumps, when
from neighborhood import Neighborhood
from validate import check


def confirmed_use(edge, at):
    return confirmed_evidence(edge.get('evidence'), at)


def confirmed_evidence(evidence, at=None):
    if evidence is None:
        return True
    proof = evidence['provenance']
    if ('condition' in evidence or proof['review'] != 'confirmed'
            or proof['assertion'] not in ('statement', 'observation')):
        return False
    if 'valid_from' in evidence or 'valid_until' in evidence:
        return bool(at and applies(evidence, when(at)))
    return True


def running_usage(graph, ident):
    """Optional metric over the entire active neighborhood, never a single page."""
    require(RUNNING in graph.manifest.get('required_features', []), 'running feature not enabled')
    target = graph.resolve(ident)
    require(graph.current(target), 'stale derived target')
    count = runs = unconfirmed = 0
    distances = []
    for _, _, obj in graph.neighbors(target['id'], 'in', {'brain:instrument'}, {'use', 'run'}):
        record = graph.canonical(obj['id'])
        # Flat and indexed records already passed the object schema above.
        # Paged headers have only been checked against their file digests.
        if graph.paged:
            check('object', record)
        check_graph(record, graph.resolve, graph.manifest)
        evidence = record.get('provenance', {})
        instrument = next(r for r in record['relations'] if r['type'] == 'brain:instrument'
                          and graph.resolve(r['target'])['id'] == target['id'])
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


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root')
    parser.add_argument('id')
    args = parser.parse_args()
    print(dumps(running_usage(Neighborhood(args.root), args.id)))

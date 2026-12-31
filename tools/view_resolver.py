"""Reference checks and resolution of object, aggregate and geographic views without rendering."""
import argparse
import json
import math
from datetime import timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dataset_rows import dataset_rows, read_window
from entity_graph import SUBJECT_TYPES

ALLOWED = {
    'blueprint': {'concept', 'project'},
    'fabrication': {'concept', 'project'}, 'fabrication-run': {'record'},
    'recipe': {'concept', 'work'}, 'recipe-run': {'record'}, 'model-3d': {'asset'}, 'scene-3d': {'asset'},
    'question': {'record','concept'}, 'procedure': {'concept','work'},
    'entity': {'record','concept'}, 'annotation': {'record'},
    'workflow': {'project','record','concept'}, 'time-series': {'dataset'},
    'measurement': {'dataset'}, 'geo-spatial': {'dataset'}, 'activity': {'record'},
    'property-evidence': {'record','concept'} | SUBJECT_TYPES,
    'event': {'record'}, 'properties': {'record','concept'} | SUBJECT_TYPES,
    'taxonomy': {'concept','collection'},
}
NUM = {'number','integer'}

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def column(cols, field, types=None, unit=None):
    c=cols.get(field)
    require(c is not None and (types is None or c['type'] in types)
            and (unit is None or c.get('unit') == unit), 'invalid column: '+field)
    return c

def calendar_zone(name):
    if name == 'UTC':
        return timezone.utc
    if name.startswith(('posix/', 'right/')):
        raise ValueError('unsupported timezone')
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError('unsupported timezone: ' + name) from exc


def check_zones(collection):
    """Publication checks all zones. Readers need zone rules only for a chosen rollup."""
    data = collection['data']
    for item in [*data['views'], *data.get('projections', [])]:
        if 'aggregate' in item:
            calendar_zone(item['aggregate']['timezone'])


def check_profiles(o, cols, resolve, objects):
    for name, p in o.get('profiles',{}).items():
        if not name.startswith('brain:'):
            continue
        kind=name.split(':',1)[1]
        if kind in ('mentions', 'external-links', 'web-links'):
            continue  # These profiles are checked by entity_graph on any live object.
        require(kind in ALLOWED and o['type'] in ALLOWED[kind], 'invalid core profile/type')
        d=p['data']; cs=cols.get(o['id'],{})
        if kind=='question':
            require(d['state']!='resolved' or 'resolution' in d,'missing resolution')
            if 'resolution' in d: resolve(d['resolution'])
        elif kind=='procedure':
            require(len({s['id'] for s in d['steps']})==len(d['steps']),'duplicate step')
        elif kind=='annotation':
            target=resolve(d['target'])
            # Check the referenced identity's revision, not its replacement's.
            require(d['revision']<=objects[d['target']]['revision'],'future annotation revision')
            if target['id']==d['target'] and d['revision']==target['revision']:
                require(any(c['path']==d['path'] and c['media_type'].startswith('text/') for c in target.get('content',[])), 'invalid annotation path')
        elif kind=='time-series': column(cs,d['time_field'],{'datetime'})
        elif kind=='measurement':
            require(bool(column(cs,d['value_field'],NUM).get('unit')),'measurement requires unit')
        elif kind=='geo-spatial':
            require(d['latitude'] != d['longitude'], 'duplicate geographic column')
            for k in ('latitude','longitude'): column(cs,d[k],NUM,'degree')

def check_view(v,q,cols,resolve,matches,objects,collection_id):
    if v['kind']=='diff':
        for side in ('left','right'):
            ref=v[side];target=resolve(ref['object'])
            require(target['id']!=collection_id and matches(target,q),'diff outside collection')
            require(ref['revision']<=objects[ref['object']]['revision'],'future diff revision')
    if 'dataset' not in v: return
    target=resolve(v['dataset']);cs=cols.get(target['id'])
    require(cs is not None and matches(target,q),'dataset outside collection')
    if v['kind'] in ('map','route'):
        require(v['latitude'] != v['longitude'], 'duplicate geographic column')
        for k in ('latitude','longitude'):
            column(cs,v[k],NUM,'degree')
    if v['kind']=='route':
        column(cs,v['order_by'],{'datetime'})
        if 'segment_by' in v:
            column(cs,v['segment_by'],{'string'})
    if v['kind'] in ('metric','rollup-chart'):
        a=v if v['kind']=='metric' else v['aggregate']
        column(cs,a['field'],None if a['operation']=='count' else NUM)
        if v['kind']=='rollup-chart':column(cs,a['time_field'],{'datetime'})

def instant(value):
    from validate import when
    return when(value)

def metric(rows, field, operation, c):
    values=[r[field] for r in rows if r[field]!='']
    n=len(values)
    if operation=='count':
        return {'value':n,'unit':'1','count':n,'rows':len(rows)}
    vals=[]
    for raw in values:
        if c['type']=='integer':
            require(abs(int(raw))<=9007199254740991,'unsupported large integer')
        x=float(raw);require(math.isfinite(x),'non-finite input');vals.append(x)
    if not vals: result=None
    elif operation in ('sum','mean'):
        result=0.0
        for x in vals:
            result+=x;require(math.isfinite(result),'non-finite aggregate')
        if operation=='mean':result/=n
    elif operation=='min':result=min(vals)
    elif operation=='max':result=max(vals)
    else:raise ValueError('unsupported operation')
    if result==0:result=0.0
    return {'value':result,'unit':c.get('unit'),'count':n,'rows':len(rows)}

def dependency_check(raw):
    def current(o):
        # The validated dependency graph is acyclic. Visit each dependency once.
        seen=set();pending=[o]
        while pending:
            node=pending.pop()
            if node['id'] in seen:continue
            seen.add(node['id'])
            for s in node.get('derivation',{}).get('sources',[]):
                source=raw(s['object'])
                if source['type']=='redirect' or source['revision']!=s['revision']:
                    return False
                pending.append(source)
        return True
    return current

def resolution_context(root, collection, manifest=None):
    # Opening a published snapshot must not rerun the writer over every body.
    from validate import validate, load, within
    from storage import object_path
    from build_index import read_index
    root = Path(root).resolve()
    if manifest is None:
        manifest = load(within(root, 'brain.json'))
    snapshot = None
    paths = {}
    if 'pages' in manifest:
        from paged import Snapshot
        snapshot = Snapshot(root, manifest)
        entries, cache = None, {}
    elif 'index' in manifest:
        entries = read_index(root, manifest)
        cache = {i: e['metadata'] for i, e in entries.items()}
    else:
        validate(root, verify_zones=False)
        entries, cache = None, {}
    ids = None if snapshot else set(manifest['objects'])

    def all_ids():
        # Only a query without a usable catalog needs the complete member map.
        if snapshot:
            _, members = snapshot.directory()
            for i, member in members.items():
                if i not in cache:
                    cache[i], paths[i] = snapshot.header(i, member)
            return set(members)
        return ids

    def raw(i):
        if i not in cache:
            if snapshot:
                cache[i], paths[i] = snapshot.header(i)
            else:
                require(i in ids, 'object not in manifest')
                cache[i] = load(within(root, object_path(manifest, i)))
        return cache[i]

    def get(i):
        o=raw(i)
        return get(o['target']) if o['type']=='redirect' else o
    current=dependency_check(raw)
    coll=get(collection);require(coll['type']=='collection','not a collection')
    require(current(coll),'stale derived collection')
    def dataset(view, window=None):
        from validate import matches, check, decode
        from taxonomy import Taxonomy
        from build_index import encoded, entry_for
        target = get(view['dataset'])
        require(target['type'] == 'dataset', 'not a dataset')
        require(current(target), 'stale derived dataset')
        ident = target['id']
        data = target['data']
        columns = {c['name']: c for c in data['columns']}
        if snapshot:
            if window is not None:
                return snapshot._table(target, paths[ident], *window)
            return dataset_view(snapshot.rows(target, paths[ident]), view, target, columns)
        if entries is not None:
            # Use ordinary collection semantics, including redirects and category predicates.
            taxonomy = Taxonomy(cache, get)
            query = taxonomy.query(coll['data'].get('query', {}))
            if 'ids' in query:
                query = dict(query, ids={get(key)['id'] for key in query['ids']})
            check_view(view, query, {ident: columns}, get,
                       lambda obj, q: matches(obj, q, taxonomy), cache, coll['id'])
            object_file = within(root, object_path(manifest, ident))
            require(object_file.stat().st_size == entries[ident]['size'],
                    'dataset metadata does not match index')
            blob = object_file.read_bytes()
            canonical = decode(blob)
            check('object', canonical)
            require(encoded(entry_for(canonical, blob, manifest)) == encoded(entries[ident]),
                    'dataset metadata does not match index')
        if window is not None:
            return read_window(root, manifest, target, *window)
        return dataset_view(dataset_rows(root, manifest, target), view, target, columns)

    return dataset, coll, get, raw, current, all_ids


def resolve_view(root, collection, view_id, *, manifest=None, offset=0, limit=100):
    from projections import expand_view, find_projection, object_projection
    from validate import load, within
    if manifest is None:
        manifest = load(within(Path(root).resolve(), 'brain.json'))
    dataset,coll,get,raw,current,all_ids=resolution_context(root,collection,manifest)
    v=next((v for v in coll['data']['views'] if v.get('id')==view_id),None)
    require(v is not None,'unknown view')
    v=expand_view(coll['data'],v)
    if v['kind'] in ('list','summary') or (v['kind']=='bookshelf' and 'projection' in v):
        if 'projection' in v:
            p=find_projection(coll['data'],v['projection'])
            if 'pages' in manifest:
                from paged import Snapshot
                result = Snapshot(root, manifest).projection(coll['id'], v['projection'])
                if result is not None:
                    return result
        else:
            p={'select':['title','type','status','revision','summary','tags']}
        return object_projection(coll,p,get,raw,current,all_ids())
    if v['kind']=='table':
        return dataset(v, window=(offset, limit))
    require(v['kind'] in ('metric','rollup-chart','route','map'),'unsupported resolver view')
    return dataset(v)


def resolve_table(root, collection, view_id, *, offset=0, limit=100, manifest=None):
    dataset, coll, *_ = resolution_context(root, collection, manifest)
    view = next((v for v in coll['data']['views'] if v.get('id') == view_id), None)
    require(view is not None and view['kind'] == 'table', 'unknown table')
    return dataset(view, window=(offset, limit))


def dataset_view(source, v, o, cs):
    rows=[]
    for r in source:
        require(len(rows)<100000,'row limit exceeded')
        rows.append(r)
    out={'kind':v['kind'],'source':{'object':o['id'],'revision':o['revision']}}
    if v['kind'] in ('route','map'):
        return {**out, **geography(v,rows)}
    a=v if v['kind']=='metric' else v['aggregate'];field=a['field'];op=a['operation']
    if v['kind']=='metric':return {**out,**metric(rows,field,op,cs[field])}
    zone=calendar_zone(a['timezone'])
    groups={};missing=0
    for r in rows:
        t=r[a['time_field']]
        if not t:missing+=1;continue
        dt=instant(t)[0].astimezone(zone);key=dt.date().isoformat()[:{'day':10,'month':7,'year':4}[a['interval']]]
        groups.setdefault(key,[]).append(r)
    return {**out,'timezone':a['timezone'],'missing_time':missing,'rows':len(rows),
            'buckets':[{'bucket':k,**metric(groups[k],field,op,cs[field])} for k in sorted(groups)]}

def geography(view, rows):
    """Return ordered WGS84 points. Only route segments denote connected paths."""
    route = view['kind'] == 'route'
    segment_by = view.get('segment_by')
    ordered = list(enumerate(rows))
    if route:
        time = view['order_by']
        ordered = [(i, row) for i, row in ordered if row[time]]
        ordered.sort(key=lambda pair: instant(pair[1][time]))
    segments, line = [], []
    missing_coordinates = 0
    previous = None
    for index, row in ordered:
        group = row[segment_by] if segment_by else None
        if segment_by and (group != previous or not group):
            line = []
        previous = group
        lat, lon = row[view['latitude']], row[view['longitude']]
        if not lat or not lon or abs(float(lat)) > 90 or abs(float(lon)) > 180:
            missing_coordinates += 1
            line = []
            continue
        if not line:
            line = []
            segments.append(line)
        line.append(dict(row=index,lat=float(lat),lon=float(lon)))
        if not route:
            line = []
    return dict(rows=len(rows), missing_time=len(rows)-len(ordered),
                missing_coordinates=missing_coordinates, segments=segments)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root');p.add_argument('collection');p.add_argument('view');p.add_argument('--projection',action='store_true')
    p.add_argument('--offset',type=int)
    p.add_argument('--limit',type=int)
    a=p.parse_args()
    if a.offset is not None or a.limit is not None:
        offset = a.offset if a.offset is not None else 0
        limit = a.limit if a.limit is not None else 100
        if a.projection:
            from paged import Snapshot
            from validate import load, within
            root = Path(a.root).resolve()
            manifest = load(within(root, 'brain.json'))
            if 'pages' not in manifest:
                p.error('projection windows require a paged bundle')
            result = Snapshot(root, manifest).projection(a.collection, a.view, offset=offset, limit=limit)
            if result is None:
                p.error('no paged catalog for that projection')
        else:
            result = resolve_table(a.root, a.collection, a.view, offset=offset, limit=limit)
    elif a.projection:
        from projections import resolve_projection
        result=resolve_projection(a.root,a.collection,a.view)
    else:result=resolve_view(a.root,a.collection,a.view)
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))

if __name__=='__main__':main()

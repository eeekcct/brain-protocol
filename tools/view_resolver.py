"""Reference checks and deterministic metric/rollup resolver; no rendering or authorization."""
import argparse
import csv
import json
import math
from datetime import timezone
from pathlib import Path

ALLOWED = {
    'question': {'record','concept'}, 'procedure': {'concept','work'},
    'entity': {'record','concept'}, 'annotation': {'record'},
    'workflow': {'project','record','concept'}, 'time-series': {'dataset'},
    'measurement': {'dataset'}, 'geo-spatial': {'dataset'}, 'activity': {'record'},
    'architecture': {'concept','project'}, 'book': {'work'}, 'model-3d': {'asset'},
    'comparison': {'dataset'}, 'learning-path': {'collection'},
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

def check_profiles(o, cols, resolve, objects):
    for name, p in o.get('profiles',{}).items():
        if not name.startswith('brain:'):
            continue
        kind=name.split(':',1)[1]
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
    if v['kind']=='route':
        column(cs,v['order_by'],{'datetime'})
    if v['kind'] in ('metric','rollup-chart'):
        a=v if v['kind']=='metric' else v['aggregate']
        column(cs,a['field'],None if a['operation']=='count' else NUM)
        if v['kind']=='rollup-chart':column(cs,a['time_field'],{'datetime'})

def instant(value):
    from validate import when
    return when(value).astimezone(timezone.utc)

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

def resolution_context(root, collection):
    # Local trusted/authorized fixture only. Production adapters own authorization.
    from validate import validate,load,within
    root=Path(root).resolve();validate(root)
    from storage import object_path
    manifest=load(within(root,'brain.json'))
    ids=set(manifest['objects'])
    cache={}
    def raw(i):
        require(i in ids,'object not in manifest')
        if i not in cache:cache[i]=load(within(root,object_path(manifest,i)))
        return cache[i]
    def get(i):
        o=raw(i)
        return get(o['target']) if o['type']=='redirect' else o
    current=dependency_check(raw)
    coll=get(collection);require(coll['type']=='collection','not a collection')
    require(current(coll),'stale derived collection')
    return root, coll, get, raw, current, ids

def resolve_view(root, collection, view_id):
    from projections import expand_view, find_projection, object_projection
    root,coll,get,raw,current,ids=resolution_context(root,collection)
    v=next((v for v in coll['data']['views'] if v.get('id')==view_id),None)
    require(v is not None,'unknown view')
    if 'projection' in v:
        p=find_projection(coll['data'],v['projection'])
        if p['kind']=='objects':return object_projection(coll,p,get,raw,current,ids)
    v=expand_view(coll['data'],v)
    require(v['kind'] in ('metric','rollup-chart'),'unsupported resolver view')
    return aggregate_view(root,v,get,current)

def aggregate_view(root,v,get,current):
    from validate import within
    o=get(v['dataset']);require(current(o),'stale derived dataset')
    d=o['data'];cs={c['name']:c for c in d['columns']}
    from storage import directory
    from validate import load
    folder=directory(load(within(root,'brain.json')),o['id'])
    with within(root,folder+'/'+d['path']).open(encoding='utf-8',newline='') as f:
        rows=[]
        for r in csv.DictReader(f):
            require(len(rows)<100000,'row limit exceeded')
            rows.append(r)
    a=v if v['kind']=='metric' else v['aggregate'];field=a['field'];op=a['operation']
    out={'kind':v['kind'],'source':{'object':o['id'],'revision':o['revision']}}
    if v['kind']=='metric':return {**out,**metric(rows,field,op,cs[field])}
    groups={};missing=0
    for r in rows:
        t=r[a['time_field']]
        if not t:missing+=1;continue
        dt=instant(t);key=dt.date().isoformat()[:{'day':10,'month':7,'year':4}[a['interval']]]
        groups.setdefault(key,[]).append(r)
    return {**out,'timezone':'UTC','missing_time':missing,'rows':len(rows),
            'buckets':[{'bucket':k,**metric(groups[k],field,op,cs[field])} for k in sorted(groups)]}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root');p.add_argument('collection');p.add_argument('view');p.add_argument('--projection',action='store_true')
    a=p.parse_args()
    if a.projection:
        from projections import resolve_projection
        result=resolve_projection(a.root,a.collection,a.view)
    else:result=resolve_view(a.root,a.collection,a.view)
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))

if __name__=='__main__':main()

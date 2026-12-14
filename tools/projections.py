"""Bounded collection projections, independent of presentation."""
from functools import cmp_to_key

DEFAULT_SELECT = ['title','type','status','revision']

def find_projection(data,ident):
    p=next((p for p in data.get('projections',[]) if p['id']==ident),None)
    if p is None:raise ValueError('unknown projection')
    return p

def projection_view(p):
    if p['kind']=='metric':
        return {k:p[k] for k in ('kind','dataset','field','operation')}
    if p['kind']=='rollup':
        return {'kind':'rollup-chart','dataset':p['dataset'],'aggregate':p['aggregate']}
    raise ValueError('not an aggregate projection')

def expand_view(data,v):
    if 'projection' not in v:return v
    p=find_projection(data,v['projection'])
    if p['kind']=='objects':
        if v['kind'] not in ('list','summary','bookshelf'):raise ValueError('incompatible projection')
        return v
    result=projection_view(p)
    if result['kind']!=v['kind']:raise ValueError('incompatible projection')
    return {**v,**result}

def field(o,key):
    if key=='shelf':
        return o.get('data',{}).get('shelf') if o['type']=='work' else None
    if key in ('observed_at','valid_from'):
        return o.get('temporal',{}).get(key)
    return o.get(key)

def object_projection(coll,p,get,raw,current,ids, *, taxonomy=None):
    from validate import matches,when
    from taxonomy import Taxonomy
    if taxonomy is None:
        taxonomy=Taxonomy({i:raw(i) for i in ids},get)
    q=taxonomy.query(coll['data'].get('query',{}))
    candidates = ids
    if 'ids' in q:
        candidates = {get(i)['id'] for i in q['ids']}
        q = dict(q, ids=candidates)
    if '_category_members' in q:
        candidates = q['_category_members'].intersection(candidates)
    members=[raw(i) for i in sorted(candidates) if i!=coll['id'] and matches(raw(i),q,taxonomy)]
    sort=p.get('sort',q.get('sort'))
    if sort:
        key=sort['field'];direction=1 if sort['direction']=='asc' else -1
        def compare(a,b):
            x,y=field(a,key),field(b,key)
            if x is None or y is None:return (x is None)-(y is None) or (a['id']>b['id'])-(a['id']<b['id'])
            if key!='title':x,y=when(x),when(y)
            return direction*((x>y)-(x<y)) or (a['id']>b['id'])-(a['id']<b['id'])
        members.sort(key=cmp_to_key(compare))
    total=len(members);members=members[:p.get('limit',total)]
    keys=p.get('select',DEFAULT_SELECT)
    result={'kind':'objects','source':{'object':coll['id'],'revision':coll['revision']},
            'matched':total,'returned':len(members),
            'items':[{'id':o['id'],**{k:(sorted(taxonomy.memberships.get(o['id'],set())) if k=='classifications' else field(o,k)) for k in keys}} for o in members],
            'stale_ids':[o['id'] for o in members if not current(o)]}
    if p.get('group_by')=='category':
        result['groups']=taxonomy.groups(members)
    elif 'group_by' in p:
        groups={}
        for o in members:groups.setdefault(field(o,p['group_by']),[]).append(o['id'])
        result['groups']=[{'key':k,'ids':groups[k]} for k in sorted(groups,key=lambda k:(k is None,k or ''))]
    return result

def resolve_projection(root,collection,ident):
    from view_resolver import resolution_context
    from catalogs import read_catalog, projection_result
    from validate import load, within
    from pathlib import Path
    root = Path(root).resolve()
    manifest = load(within(root, 'brain.json'))
    if isinstance(manifest, dict) and 'pages' in manifest:
        from paged import Snapshot
        result = Snapshot(root, manifest).projection(collection, ident)
        if result is not None:
            return result
    if isinstance(manifest, dict) and 'index' in manifest:
        catalog = read_catalog(root, manifest, collection, ident)
        if catalog is not None:
            return projection_result(catalog)
    dataset,coll,get,raw,current,all_ids=resolution_context(root,collection,manifest)
    p=find_projection(coll['data'],ident)
    if p['kind']=='objects':return object_projection(coll,p,get,raw,current,all_ids())
    result=dataset(projection_view(p))
    return {**result,'kind':p['kind']}

def work_labels(work):
    """Group optional bookshelf tags using only work metadata, preserving order."""
    if work.get('type') != 'work':
        raise ValueError('expected work')
    labels = {'source_works': [], 'leads': [], 'other': []}
    roles = {'source-work': 'source_works', 'lead': 'leads'}
    for tag in work.get('tags', []):
        prefix, _, value = tag.partition(':')
        if prefix in roles and value.strip() and value == value.strip():
            labels[roles[prefix]].append(value)
        else:
            labels['other'].append(tag)
    return labels

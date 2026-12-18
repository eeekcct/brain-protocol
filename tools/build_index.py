"""Build and verify portable metadata shards in a staged local bundle."""
import argparse
import hashlib
import entity_graph
import json
import os
import tempfile
from pathlib import Path
from domains import check_domains
from storage import check_layout, object_path
from catalogs import MAX_CATALOG_BYTES, check_descriptors, render_catalogs, verify_catalogs

FIELDS=('id','type','title','revision','status','created_at','updated_at','language',
        'summary','tags','aliases','scope','temporal','content','relations','history','lifecycle','derivation','classifications')

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encoded(value):
    from exact import dumps
    return (dumps(value)+'\n').encode('utf-8')

def metadata(o, manifest=None):
    if o['type']=='redirect':return dict(o)
    result={k:o[k] for k in FIELDS if k in o}
    if 'relations' in o:
        result['relations'] = [
            {**{k: v for k, v in r.items() if k != 'evidence'}, 'qualified': True} if 'evidence' in r else r
            for r in o['relations']]
    from taxonomy import is_category
    if is_category(o):result['profiles']={'brain:taxonomy':o['profiles']['brain:taxonomy']}
    if entity_graph.enabled(manifest or {}):
        for name in (entity_graph.ENTITY, entity_graph.EVENT):
            if name in o.get('profiles', {}):
                result.setdefault('profiles', {})[name] = o['profiles'][name]
    if o['type'] in ('collection','page','dataset'):result['data']=o['data']
    elif o['type']=='work':
        result['data']={k:o['data'][k] for k in ('shelf',) if k in o['data']}
        if 'content' in o:
            result['content']=[f for f in o['content'] if f['role']!='chapter']
    return result

def expected(root,m,o):
    from validate import within
    p=within(root,object_path(m,o['id']))
    return entry_for(o,p.read_bytes(),m)

def entry_for(o,data,manifest=None):
    return {'sha256':digest(data),'size':len(data),'metadata':metadata(o,manifest)}

def _read_shards(root,m,limit=None):
    from validate import check,decode,within
    root=Path(root).resolve();check('manifest',m)
    check_layout(m)
    members=set(m['objects'])
    check_descriptors(m)
    descriptors=m['index']['shards']
    entries={}
    for d in descriptors[:limit]:
        p=within(root,d['path'])
        if p.stat().st_size!=d['size']:raise ValueError('index byte size mismatch')
        data=p.read_bytes()
        if digest(data)!=d['sha256']:raise ValueError('index checksum mismatch')
        shard=decode(data);check('index-shard',shard)
        if len(shard['entries'])!=d['count']:raise ValueError('index count mismatch')
        keys=[e['metadata']['id'] for e in shard['entries']]
        if keys!=sorted(keys) or len(set(keys))!=len(keys) or any(k in entries for k in keys):
            raise ValueError('index order or duplicate ID')
        if not members.issuperset(keys):raise ValueError('unlisted index entry')
        entries.update(zip(keys,shard['entries']))
    return entries


def read_preview(root,m,limit=1):
    """Provisional titles and tags only. No link resolution or search claims."""
    if type(limit) is not int or limit<1:raise ValueError('invalid preview limit')
    entries=_read_shards(root,m,limit)
    for entry in entries.values():
        check_domains(entry['metadata'], m)
    items=[{k:o[k] for k in ('id','title','type','tags') if k in o}
           for row in entries.values() if (o:=row['metadata']).get('status')=='active']
    return {'partial':True,'items':items}


def read_index(root,m):
    """Check index structure, checksums and coverage without fetching object files."""
    entries=_read_shards(root,m)
    if set(entries)!=set(m['objects']):raise ValueError('index coverage mismatch')
    for i,e in entries.items():
        o=e['metadata']
        if o['type']=='redirect' and (o['target'] not in entries or entries[o['target']]['metadata']['type']=='redirect'):
            raise ValueError('invalid indexed redirect')
    from taxonomy import Taxonomy,check_feature
    objects={i:e['metadata'] for i,e in entries.items()}
    check_feature(m,objects)
    def resolve(i):
        if i not in objects:raise ValueError('unresolved indexed reference')
        o=objects[i];return objects[o['target']] if o['type']=='redirect' else o
    from validate import acyclic, check, unique
    dependencies = {}
    taxonomy=Taxonomy(objects,resolve)
    for o in objects.values():
        ident = o['id']
        entity_graph.check_graph(o, resolve, m, indexed=True)
        sources = o.get('derivation', {}).get('sources', [])
        unique([source['object'] for source in sources], 'derivation source')
        dependencies[ident] = []
        for source in sources:
            key = source['object']
            target = resolve(key)
            if source['revision'] > objects[key]['revision']:
                raise ValueError('future derivation revision')
            dependencies[ident].append(target['id'])
        if o['type'] in ('collection', 'dataset'):
            # Only the index may carry a redacted qualification marker.
            projected = dict(o)
            if 'relations' in o:
                projected['relations'] = [dict(type=r['type'], target=r['target']) for r in o['relations']]
            check('object', projected)
        if o['type']=='dataset':
            from dataset_rows import check_dataset
            check_dataset(m,o)
        if o['type']=='collection':
            unique([v['id'] for v in o['data']['views'] if 'id' in v], 'view ID')
            unique([p['id'] for p in o['data'].get('projections',[])], 'projection ID')
            taxonomy.query(o['data'].get('query',{}),evaluate=False)
    acyclic(dependencies, 'derivation')
    return entries

def verify(root,m,objects):
    entries=read_index(root,m)
    for i,o in objects.items():
        if encoded(entries[i])!=encoded(expected(root,m,o)):raise ValueError('stale or inconsistent index: '+i)

    verify_catalogs(Path(root),m,entries)

def replace_file(path,data):
    if path.is_symlink():raise ValueError('symlink output path')
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        name=f.name
        try:f.write(data)
        except BaseException:
            f.close();os.unlink(name);raise
    try:os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

def build(root,prefix_length=0,max_shard_bytes=512*1024,*,split_inactive=False,include_catalogs=True):
    from validate import validate,load,within,check,decode
    if split_inactive and prefix_length:raise ValueError('choose one partition strategy')
    if prefix_length not in (0,1,2):raise ValueError('prefix length must be 0, 1 or 2')
    if not isinstance(max_shard_bytes,int) or max_shard_bytes<1:raise ValueError('invalid shard byte limit')
    root=Path(root).resolve();validate(root,verify_index=False)
    mp=within(root,'brain.json');m=load(mp);old=m.get('index',{}).get('shards',[])
    if 'pages' in m:raise ValueError('unpack the snapshot before rebuilding a flat index')
    old_catalogs=m.get('index',{}).get('catalogs',[])
    directory=root/'index'
    if directory.is_symlink():raise ValueError('symlink index directory')
    groups={}
    by_id={}
    for i in sorted(m['objects']):
        data=within(root,object_path(m,i)).read_bytes()
        o=decode(data)
        if split_inactive:
            key='cold' if o.get('status') in ('archived','superseded') else 'hot'
        else:
            key=digest(i.encode('ascii'))[:prefix_length]
        by_id[i]=entry_for(o,data,m)
        groups.setdefault(key,[]).append(by_id[i])
    prepared={};descriptors=[]
    # Keep existing split boundaries to avoid merging and refetching unaffected
    # partitions after deletion. Only preserve recognized generator names.
    import re
    if split_inactive:
        split_prefixes=set()
        for descriptor in old:
            match=re.fullmatch(r'index/(hot|cold)([01]*)\.json',descriptor['path'])
            if match:
                group,bits=match.groups()
                split_prefixes.update(group+bits[:n] for n in range(len(bits)))
        pending=[(key,groups[key]) for key in ('cold','hot') if key in groups]
    else:
        old_prefixes=[Path(d['path']).stem for d in old
                      if re.fullmatch(r'index/[0-9a-f]{1,64}\.json',d['path'])]
        split_prefixes={p[:n] for p in old_prefixes for n in range(len(p))}
        pending=list(reversed(sorted(groups.items())))
    while pending:
        key,entries=pending.pop()
        shard={'version':1,'entries':entries};data=encoded(shard)
        if len(data)>max_shard_bytes or len(entries)>100000 or key in split_prefixes:
            if len(entries)==1 and len(data)>max_shard_bytes:raise ValueError('single index entry exceeds shard byte limit')
            if len(key)>=64:raise ValueError('cannot split index further')
            sub={}
            for e in entries:
                h=digest(e['metadata']['id'].encode('ascii'))
                if split_inactive:
                    bit=len(key.removeprefix('hot').removeprefix('cold'))
                    k=key+format(int(h,16),'0256b')[bit]
                else:
                    k=h[:len(key)+1]
                sub.setdefault(k,[]).append(e)
            pending.extend(reversed(sorted(sub.items())))
            continue
        check('index-shard',shard)
        path='index/'+(key or 'all')+'.json';prepared[path]=data
        descriptors.append({'path':path,'sha256':digest(data),'size':len(data),'count':len(entries)})
        if len(descriptors)>4096:raise ValueError('too many index shards')
    m['index']={'version':1,'shards':descriptors}
    # Materialize each selected object projection once, independent of view count.
    for catalog in render_catalogs(by_id) if include_catalogs else ():
        if len(m['index'].get('catalogs',[]))>=4096:
            break
        data=encoded(catalog)
        if len(data)>MAX_CATALOG_BYTES:
            continue
        check('catalog',catalog)
        key={k:catalog[k] for k in ('collection','projection')}
        path='index/catalog-'+digest(encoded(key))[:40]+'.json'
        if path in prepared:raise ValueError('catalog path collision')
        prepared[path]=data
        m['index'].setdefault('catalogs',[]).append(dict(
            key,path=path,sha256=digest(data),size=len(data),count=len(catalog['items'])))
    check('manifest',m)
    # Refuse collisions before changing any generated file.
    owned = {d['path'] for d in old + old_catalogs}
    for path in owned | prepared.keys():
        dest = root / path
        if dest.is_symlink() or (dest.exists() and (not dest.is_file() or path not in owned)):
            raise ValueError('index output conflicts with existing path: ' + path)
    directory.mkdir(exist_ok=True)
    for path,data in prepared.items():
        dest=root/path
        if dest.is_symlink():raise ValueError('symlink index output')
        if not dest.exists() or dest.read_bytes()!=data:replace_file(dest,data)
    manifest_bytes=encoded(m)
    if mp.read_bytes()!=manifest_bytes:replace_file(mp,manifest_bytes)
    # Only remove obsolete previously declared generated paths; no history erasure.
    for d in old+old_catalogs:
        if d['path'] not in prepared:
            p=root/d['path']
            if p.is_symlink():raise ValueError('symlink obsolete shard')
            if p.is_file():p.unlink()
    validate(root)
    return m['index']

def plan_shards(previous,current,*,same_repository=False):
    """Candidate reuse only; callers establish repository identity and access."""
    same_scope=same_repository and previous.get('id')==current.get('id') and previous.get('version')==current.get('version')
    old={(d['sha256'],d['size']) for d in previous.get('index',{}).get('shards',[])} if same_scope else set()
    return {'reuse':[d['path'] for d in current.get('index',{}).get('shards',[]) if (d['sha256'],d['size']) in old],
            'fetch':[d['path'] for d in current.get('index',{}).get('shards',[]) if (d['sha256'],d['size']) not in old]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('--prefix-length',type=int,choices=(0,1,2),default=0)
    p.add_argument('--max-shard-bytes',type=int,default=512*1024)
    p.add_argument('--split-inactive',action='store_true',help='order active metadata first and split by hash bits')
    p.add_argument('--no-catalogs',action='store_true',help='generate only the global metadata index')
    args=p.parse_args()
    print(json.dumps(build(args.root,args.prefix_length,args.max_shard_bytes,split_inactive=args.split_inactive,include_catalogs=not args.no_catalogs),indent=2))

if __name__=='__main__':main()

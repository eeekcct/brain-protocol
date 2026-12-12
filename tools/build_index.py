"""Build and verify portable metadata shards in a staged local bundle."""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

FIELDS=('id','type','title','revision','status','created_at','updated_at','language',
        'summary','tags','aliases','scope','temporal','content','relations','history','lifecycle','derivation','classifications')

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encoded(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('utf-8')

def metadata(o):
    if o['type']=='redirect':return dict(o)
    result={k:o[k] for k in FIELDS if k in o}
    from taxonomy import is_category
    if is_category(o):result['profiles']={'brain:taxonomy':o['profiles']['brain:taxonomy']}
    if o['type'] in ('collection','page','dataset'):result['data']=o['data']
    elif o['type']=='work':result['data']={k:o['data'][k] for k in ('shelf',) if k in o['data']}
    return result

def expected(root,o):
    from validate import within
    p=within(root,'objects/'+o['id']+'/object.json')
    data=p.read_bytes()
    return {'sha256':digest(data),'size':len(data),'metadata':metadata(o)}

def read_index(root,m):
    """Check index structure, checksums and coverage without fetching object files."""
    from validate import check,load,within
    root=Path(root).resolve();check('manifest',m)
    from taxonomy import FEATURE
    if set(m.get('required_features',[]))-{FEATURE}:raise ValueError('unsupported required_features')
    if set(m['objects']) & set(m.get('tombstones',[])):raise ValueError('live/tombstone overlap')
    for field in ('maintenance','ingestion'):
        if m.get(field,'').startswith('index/'):raise ValueError('reserved index namespace')
    descriptors=m['index']['shards'];seen=set();entries={}
    for d in descriptors:
        path=d['path']
        if path in seen:raise ValueError('duplicate index shard')
        seen.add(path);p=within(root,path)
        if p.stat().st_size!=d['size']:raise ValueError('index byte size mismatch')
        if digest(p.read_bytes())!=d['sha256']:raise ValueError('index checksum mismatch')
        shard=load(p);check('index-shard',shard)
        if len(shard['entries'])!=d['count']:raise ValueError('index count mismatch')
        keys=[e['metadata']['id'] for e in shard['entries']]
        if keys!=sorted(keys) or len(set(keys))!=len(keys) or set(keys)&set(entries):
            raise ValueError('index order or duplicate ID')
        entries.update(zip(keys,shard['entries']))
    if set(entries)!=set(m['objects']):raise ValueError('index coverage mismatch')
    for i,e in entries.items():
        o=e['metadata']
        if o['type']=='redirect' and (o['target'] not in entries or entries[o['target']]['metadata']['type']=='redirect'):
            raise ValueError('invalid indexed redirect')
    from taxonomy import Taxonomy,check_feature
    objects={i:e['metadata'] for i,e in entries.items()}
    check_feature(m,objects)
    def resolve(i):
        if i not in objects:raise ValueError('unresolved indexed classification reference')
        o=objects[i];return objects[o['target']] if o['type']=='redirect' else o
    taxonomy=Taxonomy(objects,resolve)
    for o in objects.values():
        if o['type']=='collection':taxonomy.query(o['data'].get('query',{}),evaluate=False)
    return entries

def verify(root,m,objects):
    entries=read_index(root,m)
    for i,o in objects.items():
        if encoded(entries[i])!=encoded(expected(root,o)):raise ValueError('stale or inconsistent index: '+i)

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

def build(root,prefix_length=0,max_shard_bytes=512*1024):
    from validate import validate,load,within,check
    if prefix_length not in (0,1,2):raise ValueError('prefix length must be 0, 1 or 2')
    if not isinstance(max_shard_bytes,int) or max_shard_bytes<1:raise ValueError('invalid shard byte limit')
    root=Path(root).resolve();validate(root,verify_index=False)
    mp=within(root,'brain.json');m=load(mp);old=m.get('index',{}).get('shards',[])
    directory=root/'index'
    if directory.is_symlink():raise ValueError('symlink index directory')
    groups={}
    for i in sorted(m['objects']):
        o=load(within(root,'objects/'+i+'/object.json'))
        key=digest(i.encode('ascii'))[:prefix_length]
        groups.setdefault(key,[]).append(expected(root,o))
    prepared={};descriptors=[]
    # Keep existing split boundaries to avoid merging and refetching unaffected
    # partitions after deletion. Only preserve recognized generator names.
    import re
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
                k=digest(e['metadata']['id'].encode('ascii'))[:len(key)+1]
                sub.setdefault(k,[]).append(e)
            pending.extend(reversed(sorted(sub.items())))
            continue
        check('index-shard',shard)
        path='index/'+(key or 'all')+'.json';prepared[path]=data
        descriptors.append({'path':path,'sha256':digest(data),'size':len(data),'count':len(entries)})
        if len(descriptors)>4096:raise ValueError('too many index shards')
    m['index']={'version':1,'shards':descriptors}
    check('manifest',m)
    directory.mkdir(exist_ok=True)
    for path,data in prepared.items():
        dest=root/path
        if dest.is_symlink():raise ValueError('symlink index output')
        if not dest.exists() or dest.read_bytes()!=data:replace_file(dest,data)
    replace_file(mp,encoded(m))
    # Only remove obsolete previously declared generated paths; no history erasure.
    for d in old:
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
    args=p.parse_args();print(json.dumps(build(args.root,args.prefix_length,args.max_shard_bytes),indent=2))

if __name__=='__main__':main()

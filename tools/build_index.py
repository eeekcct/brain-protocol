"""Build and verify portable metadata shards in a staged local bundle."""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

FIELDS=('id','type','title','revision','status','created_at','updated_at','language',
        'summary','tags','aliases','scope','temporal','content','relations','history','lifecycle','derivation')

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encoded(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('utf-8')

def metadata(o):
    if o['type']=='redirect':return dict(o)
    result={k:o[k] for k in FIELDS if k in o}
    if o['type'] in ('collection','page','dataset'):result['data']=o['data']
    elif o['type']=='work':result['data']={k:o['data'][k] for k in ('shelf',) if k in o['data']}
    return result

def expected(root,o):
    from validate import within
    p=within(root,'objects/'+o['id']+'/object.json')
    return {'sha256':digest(p.read_bytes()),'metadata':metadata(o)}

def read_index(root,m):
    """Check index structure, checksums and coverage without fetching object files."""
    from validate import check,load,within
    root=Path(root).resolve();check('manifest',m)
    if m.get('required_features'):raise ValueError('unsupported required_features')
    if set(m['objects']) & set(m.get('tombstones',[])):raise ValueError('live/tombstone overlap')
    for field in ('maintenance','ingestion'):
        if m.get(field,'').startswith('index/'):raise ValueError('reserved index namespace')
    descriptors=m['index']['shards'];seen=set();entries={}
    for d in descriptors:
        path=d['path']
        if path in seen:raise ValueError('duplicate index shard')
        seen.add(path);p=within(root,path)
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

def build(root,prefix_length=0):
    from validate import validate,load,within,check
    if prefix_length not in (0,1,2):raise ValueError('prefix length must be 0, 1 or 2')
    root=Path(root).resolve();validate(root,verify_index=False)
    mp=within(root,'brain.json');m=load(mp);old=m.get('index',{}).get('shards',[])
    directory=root/'index'
    if directory.is_symlink():raise ValueError('symlink index directory')
    groups={}
    for i in sorted(m['objects']):
        o=load(within(root,'objects/'+i+'/object.json'))
        key=digest(i.encode('ascii'))[:prefix_length] or 'all'
        groups.setdefault(key,[]).append(expected(root,o))
    prepared={}
    for key,entries in sorted(groups.items()):
        shard={'version':1,'entries':entries};check('index-shard',shard)
        path='index/'+key+'.json';data=encoded(shard);prepared[path]=data
    m['index']={'version':1,'shards':[{'path':p,'sha256':digest(data),'count':len(groups[Path(p).stem])} for p,data in prepared.items()]}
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
    old={d['sha256'] for d in previous.get('index',{}).get('shards',[])} if same_scope else set()
    return {'reuse':[d['path'] for d in current.get('index',{}).get('shards',[]) if d['sha256'] in old],
            'fetch':[d['path'] for d in current.get('index',{}).get('shards',[]) if d['sha256'] not in old]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('--prefix-length',type=int,choices=(0,1,2),default=0)
    args=p.parse_args();print(json.dumps(build(args.root,args.prefix_length),indent=2))

if __name__=='__main__':main()

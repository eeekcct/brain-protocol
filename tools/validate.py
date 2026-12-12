"""Reference validation for the draft file binding; not a maintenance engine."""
import argparse, csv, json, math, sys
from pathlib import Path
from datetime import datetime
from jsonschema import Draft202012Validator, FormatChecker
SCHEMAS=Path(__file__).resolve().parents[1]/'schema'

def fail(s): raise ValueError(s)
def pairs(items):
    d={}
    for k,v in items:
        if k in d: fail(f'duplicate key: {k}')
        d[k]=v
    return d

def finite(s): fail(f'non-finite JSON value: {s}')
def load(p): return json.loads(p.read_text(encoding='utf-8'),object_pairs_hook=pairs,parse_constant=finite)
def check(kind,d):
    Draft202012Validator(load(SCHEMAS/f'{kind}.schema.json'),format_checker=FormatChecker()).validate(d)

def within(root, rel):
    parts=rel.split('/')
    if any(not p or p in {'.','..'} or '\\' in p or ':' in p or any(ord(c)<32 for c in p) for p in parts): fail(f'unsafe path: {rel}')
    p=root
    for part in parts:
        p=p/part
        if p.is_symlink(): fail(f'symlink: {p}')
    if not p.is_file(): fail(f'missing file: {p}')
    return p

def unique(items, label):
    if len(set(items))!=len(items): fail(f'duplicate {label}')

def when(s): return datetime.fromisoformat(s.replace('Z','+00:00'))
def matches(o,q):
    return o['type']!='redirect' and o['status'] in q.get('status',['active']) and ('type' not in q or o['type'] in q['type']) and ('ids' not in q or o['id'] in q['ids']) and set(q.get('tags_all',[]))<=set(o.get('tags',[]))

def validate(root):
    root=Path(root).resolve(); m=load(within(root,'brain.json'));check('manifest',m)
    if m.get('required_features'): fail('unsupported required_features')
    if 'maintenance' in m: check('maintenance',load(within(root,m['maintenance'])))
    ids=set(m['objects']); tomb=set(m.get('tombstones',[]))
    if ids&tomb: fail('live/tombstone ID overlap')
    objects={}; cols={}
    for i in m['objects']:
        p=within(root,f'objects/{i}/object.json');o=load(p);check('object',o)
        if o['id']!=i: fail(f'ID mismatch: {i}')
        objects[i]=o
        if o['type']=='redirect': continue
        if when(o['updated_at'])<when(o['created_at']): fail(f'updated before created: {i}')
        t=o.get('temporal',{});
        if 'valid_from' in t and 'valid_until' in t and when(t['valid_until'])<when(t['valid_from']): fail(f'invalid temporal range: {i}')
        files={}
        for c in o.get('content',[]):
            if c['path'] in files: fail(f'duplicate content path: {i}')
            files[c['path']]=c['media_type'];within(p.parent,c['path'])
        if o['type']=='dataset':
            d=o['data']; names=[c['name'] for c in d['columns']];unique(names,'column name');cols[i]={c['name']:c for c in d['columns']}
            if files.get(d['path'])!='text/csv': fail(f'undeclared CSV: {i}')
            with within(p.parent,d['path']).open(encoding='utf-8',newline='') as f:
                reader=csv.reader(f,strict=True)
                if next(reader,None)!=names: fail(f'CSV header mismatch: {i}')
                for row in reader:
                    if len(row)!=len(names): fail(f'CSV row mismatch: {i}')
                    for c,v in zip(d['columns'],row):
                        if v=='':continue
                        typ=c['type']
                        if typ=='number' and not math.isfinite(float(v)): fail(f'non-finite CSV: {i}')
                        if typ=='integer': int(v)
                        if typ=='boolean' and v not in ('true','false'):fail(f'invalid boolean: {i}')
                        if typ=='datetime' and not FormatChecker().conforms(v,'date-time'):fail(f'invalid timestamp: {i}')
    def resolve(i):
        if i not in objects: fail(f'unresolved live reference: {i}')
        o=objects[i]
        if o['type']=='redirect':
            target=objects.get(o['target'])
            if not target or target['type']=='redirect': fail(f'invalid redirect: {i}')
            return target
        return o
    graph={}
    for i,o in objects.items():
        if o['type']=='redirect': resolve(i);continue
        graph[i]=[]
        for link in o.get('relations',[]):
            target=resolve(link['target'])
            if link['type']=='part_of': graph[i].append(target['id'])
        for src in o.get('provenance',{}).get('sources',[]):
            if 'object' in src:
                target=resolve(src['object'])
                original=objects[src['object']]
                if src.get('revision',1)>original['revision']: fail(f'future source revision: {i}')
        if o['type']=='work':
            editions=o['data']['editions'];unique([e['id'] for e in editions],'edition ID')
            for e in editions:
                unique([c['id'] for c in e['chapters']],'chapter ID')
                for c in e['chapters']:
                    target=resolve(c['object'])
                    if not any(f['role']=='primary' and f['media_type'].startswith('text/') for f in target.get('content',[])):fail(f'chapter lacks text body: {i}')
        if o['type']=='collection':
            d=o['data'];q=d.get('query',{})
            for ident in q.get('ids',[]):
                if ident not in objects or objects[ident]['type']=='redirect':fail(f'invalid collection ID: {ident}')
            for v in d['views']:
                if 'dataset' not in v: continue
                did=v['dataset']; target=resolve(did)
                if did not in cols or not matches(target,q):fail(f'dataset not in collection: {i}/{did}')
                for field in ('x','y','latitude','longitude'):
                    if field not in v:continue
                    c=cols[did].get(v[field]);
                    if not c:fail(f'missing view column: {i}/{field}')
                    if field!='x' and c['type'] not in ('number','integer'):fail(f'non-numeric view column: {i}/{field}')
                    if field in ('latitude','longitude') and c.get('unit')!='degree':fail(f'map unit not degree: {i}/{field}')
    seen=set(); visiting=set()
    def visit(i):
        if i in visiting:fail(f'part_of cycle: {i}')
        if i in seen:return
        visiting.add(i)
        for j in graph[i]:visit(j)
        visiting.remove(i);seen.add(i)
    for i in graph:visit(i)
    return len(objects)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--changeset',type=Path);a=p.parse_args()
    try:
        n=validate(a.root)
        if a.changeset:check('changeset',load(a.changeset))
        print(f'PASS: {n} objects; structure and supported semantic checks')
    except Exception as e:print(f'FAIL: {e}',file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())

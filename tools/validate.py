"""Reference validation for the draft file binding; not a maintenance engine."""
import argparse, json, sys
import entity_graph as graph_rules
from dataset_rows import dataset_rows, content_digest
from change_plan import check_plan, check_outcome
from functools import cache
from pathlib import Path
from domains import DOMAINS
from reproduction import Bindings, RUN, check_reproduction
from model_history import appended_files
from scene import check_scenes
from blueprint import check_blueprint
from fabrication import TRIAL, check_fabrication
from storage import check_layout, check_chapters, directory, object_path
from exact import dumps, number, when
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
def decode(data): return json.loads(data.decode('utf-8'),object_pairs_hook=pairs,parse_constant=finite,parse_float=number)
def load(p): return decode(p.read_bytes())

@cache
def validator(kind):
    return Draft202012Validator(load(SCHEMAS/f'{kind}.schema.json'),format_checker=FormatChecker())

def check(kind,d):
    validator(kind).validate(d)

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

def matches(o,q,category_context=None):
    if any(k in q for k in ('categories_all','categories_any','categories_none')):
        if category_context is None:fail('category context required')
        if not category_context.matches(o,q):return False
    return o['type']!='redirect' and o['status'] in q.get('status',['active']) and ('type' not in q or o['type'] in q['type']) and ('ids' not in q or o['id'] in q['ids']) and set(q.get('tags_all',[]))<=set(o.get('tags',[])) and ('tags_any' not in q or bool(set(q['tags_any']) & set(o.get('tags',[])))) and not (set(q.get('tags_none',[])) & set(o.get('tags',[])))

def unit_value(root,m,o,u):
    sel=u['selector']
    if u['kind']=='file':
        if not any(c['path']==sel for c in o.get('content',[])):fail('undeclared protected file')
        return within(root,directory(m,o['id'])+'/'+sel).read_bytes()
    if not sel.startswith('/'):fail('invalid pointer')
    import re
    v=o
    for token in sel[1:].split('/'):
        if re.search(r'~(?![01])',token):fail('invalid pointer escape')
        key=token.replace('~1','/').replace('~0','~')
        if isinstance(v,dict) and key in v:v=v[key]
        elif isinstance(v,list) and re.fullmatch(r'0|[1-9][0-9]*',key) and int(key)<len(v):v=v[int(key)]
        else:fail('unresolved protected pointer')
    return dumps(v)

def acyclic(edges, label):
    # Iterative traversal avoids the Python recursion limit on deep valid graphs.
    done=set();active=set()
    for start in edges:
        if start in done:continue
        stack=[(start,iter(edges[start]))];active.add(start)
        while stack:
            i,children=stack[-1]
            child=next(children,None)
            if child is None:
                stack.pop();active.remove(i);done.add(i)
            elif child in active:fail(f'{label} cycle: {child}')
            elif child not in done:
                active.add(child);stack.append((child,iter(edges[child])))

def validate(root, *, verify_index=True, verify_zones=True, page_paths=None, fabrication_report=None):
    # A report describes one valid snapshot. Never leave earlier passes on failure.
    if fabrication_report is not None:
        fabrication_report.clear()
    root=Path(root).resolve(); m=load(within(root,'brain.json'))
    snapshot = None
    if isinstance(m, dict) and 'pages' in m:
        from paged import Snapshot
        snapshot = Snapshot(root, m)
        m, members = snapshot.directory()
    check('manifest',m)
    check_layout(m)
    if 'maintenance' in m: check('maintenance',load(within(root,m['maintenance'])))
    ingestion=None
    if 'ingestion' in m:
        ingestion=snapshot.receipts() if snapshot else load(within(root,m['ingestion']))
    if 'ingestion' in m: check('ingestion',ingestion)
    ids=set(m['objects']); tomb=set(m.get('tombstones',[]))
    if ids&tomb: fail('live/tombstone ID overlap')
    objects={}; cols={}
    for i in m['objects']:
        p=within(root,object_path(m,i))
        o=snapshot.object(i, members[i]) if snapshot else load(p)
        check('object',o)
        if o['id']!=i: fail(f'ID mismatch: {i}')
        objects[i]=o
        if o['type']=='redirect': continue
        if when(o['updated_at'])<when(o['created_at']): fail(f'updated before created: {i}')
        t=o.get('temporal',{});
        if 'valid_from' in t and 'valid_until' in t and when(t['valid_until'])<when(t['valid_from']): fail(f'invalid temporal range: {i}')
        files={}
        for c in o.get('content',[]):
            if c['path']=='object.json': fail('metadata cannot be content: ' + c['role'])
            if c['path'] in files: fail(f'duplicate content path: {i}')
            files[c['path']]=c['media_type'];within(p.parent,c['path'])
        for u in o.get('retention',{}).get('protect',[]):unit_value(root,m,o,u)
        h=o.get('history',{})
        if 'from' in h and 'until' in h and when(h['from'])>when(h['until']):fail('invalid history bounds')
        if o['type']=='dataset':
            d=o['data']; names=[c['name'] for c in d['columns']];unique(names,'column name');cols[i]={c['name']:c for c in d['columns']}
            for _ in dataset_rows(root, m, o):
                pass
    def resolve(i):
        if i not in objects: fail(f'unresolved live reference: {i}')
        o=objects[i]
        if o['type']=='redirect':
            target=objects.get(o['target'])
            if not target or target['type']=='redirect': fail(f'invalid redirect: {i}')
            return target
        return o
    from taxonomy import Taxonomy,check_feature
    check_feature(m,objects)
    taxonomy=Taxonomy(objects,resolve)
    for ident in m.get('home',[]):
        if resolve(ident)['type'] not in ('page','collection'):fail('invalid home target')
    if ingestion is not None:
        unique([s['id'] for s in ingestion['sources']],'ingestion source')
        for s in ingestion['sources']:
            unique([(x['key'],x['digest']) for x in s['items']],'ingestion identity')
            for x in s['items']:
                for ident in x.get('objects',[]):resolve(ident)
    from projections import expand_view, projection_view
    unique([e['id'] for e in m.get('entry_points',[])],'entry point ID')
    for e in m.get('entry_points',[]):
        target=resolve(e['target'])
        for key,field in (('view','views'),('projection','projections')):
            if key in e and (target['type']!='collection' or not any(v.get('id')==e[key] for v in target['data'].get(field,[]))):fail('invalid entry point '+key)
    bindings = Bindings(root, m, objects, resolve, within)
    blueprint_parts = {}
    graph={}; derivation_graph={}
    from view_resolver import check_view, check_profiles, check_zones
    for i,o in objects.items():
        if o['type']=='redirect': resolve(i);continue
        graph[i]=[];derivation_graph[i]=[]
        lifecycle=o.get('lifecycle',{})
        if 'verified_at' in lifecycle and when(lifecycle['verified_at'])>when(o['updated_at']):fail('verification after update')
        if 'verified_at' in lifecycle and 'review_due' in lifecycle and when(lifecycle['review_due'])<when(lifecycle['verified_at']):fail('review before verification')
        check_profiles(o,cols,resolve,objects)
        graph_rules.check_graph(o, resolve, m)
        check_reproduction(o, bindings)
        check_blueprint(o, bindings, acyclic, blueprint_parts)
        graph_rules.check_mentions(o, lambda path: within(root, directory(m, i)+'/'+path).read_bytes(), resolve)
        if 'derivation' in o:
            sources=o['derivation']['sources'];unique([s['object'] for s in sources],'derivation source')
            for s in sources:
                target=resolve(s['object'])
                if s['revision']>objects[s['object']]['revision']:fail('future derivation revision')
                derivation_graph[i].append(target['id'])
        for link in o.get('relations',[]):
            target=resolve(link['target'])
            if link['type']=='part_of': graph[i].append(target['id'])
        sources = list(o.get('provenance', {}).get('sources', []))
        for detail in graph_rules.property_evidence(o).values():
            sources.extend(detail['provenance']['sources'])
        for edge in o.get('relations', []) + graph_rules.external_links(o):
            if 'evidence' in edge:
                sources.extend(edge['evidence']['provenance']['sources'])
        for src in sources:
            if 'object' in src:
                target=resolve(src['object'])
                original=objects[src['object']]
                if src.get('revision',1)>original['revision']: fail(f'future source revision: {i}')
        check_chapters(root,m,o,resolve)
        if o['type']=='collection':
            if verify_zones:check_zones(o)
            d=o['data'];q=taxonomy.query(d.get('query',{}))
            def scoped_matches(target,query):return matches(target,query,taxonomy)
            if 'ids' in q:q={**q,'ids':list({resolve(ident)['id'] for ident in q['ids']})}
            unique([v['id'] for v in d['views'] if 'id' in v],'view ID')
            if 'default_view' in d and not any(v.get('id')==d['default_view'] for v in d['views']):fail('invalid default view')
            unique([p['id'] for p in d.get('projections',[])],'projection ID')
            for p in d.get('projections',[]):
                if p['kind']!='objects':check_view(projection_view(p),q,cols,resolve,scoped_matches,objects,i)
            for raw_view in d['views']:
                v=expand_view(d,raw_view)
                check_view(v,q,cols,resolve,scoped_matches,objects,i)
                if 'history_of' in v:resolve(v['history_of'])
                if 'dataset' not in v: continue
                target=resolve(v['dataset']);did=target['id']
                if did not in cols or not scoped_matches(target,q):fail(f'dataset not in collection: {i}/{did}')
                for field in ('x','y','latitude','longitude'):
                    if field not in v:continue
                    c=cols[did].get(v[field]);
                    if not c:fail(f'missing view column: {i}/{field}')
                    if field!='x' and c['type'] not in ('number','integer'):fail(f'non-numeric view column: {i}/{field}')
                    if field in ('latitude','longitude') and c.get('unit')!='degree':fail(f'map unit not degree: {i}/{field}')
        if o['type']=='page':
            sections=o['data']['sections'];unique([sec['id'] for sec in sections],'section ID')
            for sec in sections:
                if 'object' in sec:
                    if resolve(sec['object'])['type'] in ('page','collection'):fail('invalid detail section')
                else:
                    target=resolve(sec['collection'])
                    if target['type']!='collection' or not any(v.get('id')==sec['view'] for v in target['data']['views']):fail('invalid page view reference')
    check_scenes(objects, bindings, decode, check, acyclic, blueprint_parts)
    fabrication = check_fabrication(objects, bindings)
    acyclic(graph,'part_of')
    acyclic(derivation_graph,'derivation')
    if snapshot:
        snapshot.verify_catalogs(objects, members)
        if page_paths is not None:
            page_paths.update(snapshot.store.visited)
    if 'index' in m and verify_index:
        from build_index import verify
        verify(root,m,objects)
    if fabrication_report is not None:
        fabrication_report.update(fabrication)
    return len(objects)

STANDARD_RELATIONS={'related_to','part_of','derived_from','depends_on','supports','contradicts','supersedes','implements','references'}

def preserve_opaque(old,new,label):
    # Compare JSON values conservatively, distinguishing booleans from numbers.
    for key,value in old.items():
        if key not in new or dumps(value)!=dumps(new[key]):
            fail(f'opaque {label} changed: {key}')

def opaque_profiles(o):
    return {k:v for k,v in o.get('profiles',{}).items() if not k.startswith('brain:')}

def opaque_relations(o, manifest):
    known = STANDARD_RELATIONS | graph_rules.ROLES if graph_rules.enabled(manifest) else STANDARD_RELATIONS
    if graph_rules.TYPED in manifest.get('required_features', []):
        known = known | graph_rules.SEMANTIC_ROLES
    if graph_rules.CONTEXT in manifest.get('required_features', []):
        known = known | graph_rules.CONTEXT_ROLES
    return {dumps(r) for r in o.get('relations',[]) if r['type'] not in known}

def receipt_ids(root, manifest, *, outstanding=False, snapshot=None):
    if 'ingestion' not in manifest:
        return set()
    sources = (snapshot.receipts() if snapshot else load(within(root, manifest['ingestion'])))['sources']
    return {(source['id'], item['key'], item['digest'])
            for source in sources for item in source['items']
            if not outstanding or item['status'] in ('pending', 'failed')}


def check_history(old, new, *, compact_planned=None):
    if not old:
        return
    if not new:
        fail('history coverage removed')
    changed = old['mode'] != new['mode'] or old['reduced'] != new['reduced']
    for key in ('from', 'until'):
        if key not in old:
            continue
        if key not in new:
            changed = True
            continue
        previous, current = when(old[key]), when(new[key])
        if (key == 'from' and current > previous) or (key == 'until' and current < previous):
            changed = True
    if changed and not new['reduced']:
        fail('history coverage change not disclosed')
    if changed and compact_planned is False:
        fail('history coverage change requires a compact plan for this object')


def compare(before,after,*,plan=None,base_id=None,review_required=None):
    # Conservative mechanical comparison, not approval or semantic verification.
    before=Path(before).resolve();after=Path(after).resolve()
    validate(before)
    if plan is not None:
        review = check_plan(plan, before, base_id=base_id)
        if review_required is not None:
            review_required.extend(review)
    validate(after)
    def logical(root):
        m=load(root/'brain.json')
        if 'pages' in m:
            from paged import Snapshot
            snap=Snapshot(root,m)
            return (*snap.all_objects(),snap)
        return m,{i:load(within(root,object_path(m,i))) for i in m['objects']},None
    bm,b,bs=logical(before)
    am,a,after_snapshot=logical(after)
    if bm['id']!=am['id']:fail('different brains')
    removed = set(bm.get('required_features', [])) - set(am.get('required_features', []))
    if graph_rules.CONTEXT in removed:
        fail('removing entity context requires reviewed migration')
    if removed & {graph_rules.WEB_LINKS, graph_rules.PROPERTY_EVIDENCE}:
        fail('removing reference details requires reviewed migration')
    if graph_rules.EXTERNAL in removed:
        fail('removing external links requires reviewed migration')
    if graph_rules.EVIDENCE in removed:
        fail('removing edge evidence requires reviewed migration')
    if graph_rules.TYPED in removed:
        fail('removing typed relations requires reviewed migration')
    if removed & DOMAINS:
        fail('removing domain features requires reviewed migration')
    if graph_rules.enabled(bm) and not graph_rules.enabled(am):
        fail('removing entity graph semantics requires reviewed migration')
    if graph_rules.enabled(bm):
        def identity(objects, obj):
            if obj and obj['type'] == 'redirect':
                obj = objects[obj['target']]
            return graph_rules.profile(obj or {}, graph_rules.ENTITY).get('kind')
        for key, prior in b.items():
            kind = identity(b, prior)
            if kind and identity(a, a.get(key)) != kind:
                fail('entity kind changed or lost')
    retries = receipt_ids(before, bm, outstanding=True, snapshot=bs)
    if retries and not retries <= receipt_ids(after, am, snapshot=after_snapshot):
        fail('outstanding ingestion receipt removed without reconciliation')
    preserve_opaque(bm.get('extensions',{}),am.get('extensions',{}),'manifest extension')
    if not set(bm.get('tombstones',[]))<=set(am.get('tombstones',[])):fail('removed tombstone')
    from taxonomy import is_category
    policy=load(within(before,bm['maintenance'])) if 'maintenance' in bm else {}
    if bm.get('maintenance')!=am.get('maintenance') or ('maintenance' in bm and policy!=load(within(after,am['maintenance']))):fail('policy change requires separate review')
    chapters={c['object'] for o in b.values() if o['type']=='work' for e in o['data']['editions'] for c in e['chapters'] if 'object' in c}
    chapters={b[i]['target'] if b[i]['type']=='redirect' else i for i in chapters}
    def body(root,m,o):
        # Both snapshots are pinned and already validated. Reuse verified part hashes.
        verified = {part['path']: part['sha256'] for part in o['data'].get('parts', [])} if o['type']=='dataset' else {}
        result = {}
        for c in o.get('content', []):
            name = c['path']
            digest = verified.get(name) or content_digest(within(root, directory(m, o['id']) + '/' + name))
            result[name] = (c['role'], c['media_type'], digest)
        return result
    def primary_order(files):
        return [name for name, (role, _, _) in files.items() if role == 'primary']

    compacted = None if plan is None else {
        u['object'] for c in plan['changes'] if c['operation'] == 'compact' for u in c['units']
    }
    for i,o in b.items():
        n=a.get(i);ret=o.get('retention');exact=(o['type'] in set(policy.get('protected_types',[]))|{'record','work','dataset','asset'} or i in chapters or (ret and ret['fidelity']=='exact'))
        if RUN in o.get('profiles', {}):
            profiles = (n or {}).get('profiles', {})
            if o['profiles'][RUN] != profiles.get(RUN):
                fail('existing recipe run changed')
            if o['profiles'].get(TRIAL) != profiles.get(TRIAL):
                fail('existing fabrication run binding changed')
        # Third-party semantics are opaque to this reference comparator.
        preserve_opaque(o.get('extensions',{}),(n or {}).get('extensions',{}),'object extension')
        preserve_opaque(opaque_profiles(o),opaque_profiles(n or {}),'profile')
        if not opaque_relations(o,bm)<=opaque_relations(n or {},am):fail('opaque relation changed')
        # A category alias remains a category identity after a merge, including
        # in subsequent comparisons when no current object references the alias.
        was_category_alias=o['type']=='redirect' and is_category(b.get(o['target'],{}))
        if is_category(o) or was_category_alias:
            if n is None or not is_category(a.get(n.get('target'),{}) if n['type']=='redirect' else n):
                fail('category identity must remain a category or redirect to a category')
            if was_category_alias and n['type']!='redirect':
                fail('category redirect identity cannot be reused')
        if n is None:
            if exact or ret:fail('protected object removed')
            if i not in am.get('tombstones',[]):fail('missing tombstone')
            continue
        if o['type']=='redirect' and n['type']!='redirect':fail('redirect identity cannot be reused')
        if o['type']=='redirect' and n['target']!=o['target']:
            if a.get(o['target'],{}).get('target')!=n['target']:
                fail('redirect retargeted without a corresponding merge')
        if o['type']!='redirect' and n['type']!='redirect':
            graph_rules.check_reverification(o, n)
            if when(n['created_at'])!=when(o['created_at']):fail('creation instant changed')
            if when(n['updated_at'])<when(o['updated_at']):fail('update instant decreased')
        if n['revision']<o['revision']:fail('revision decreased')
        old_files=body(before,bm,o)
        new_files=body(after,am,n)
        if (n!=o or old_files!=new_files) and n['revision']<=o['revision']:fail('changed without revision increase')
        if ret and n.get('retention')!=ret:fail('retention change requires separate review')
        for u in (ret or {}).get('protect',[]):
            if unit_value(before,bm,o,u)!=unit_value(after,am,n,u):fail('protected unit changed')
        if exact:
            # Permit only the content added by a verified edition or append.
            # Existing files and other attachments remain exact.
            preserved = dict(new_files)
            for path in appended_files(o, n):
                if path not in old_files:
                    del preserved[path]
            if o['type']=='work':
                for path in new_files.keys()-old_files.keys():
                    if new_files[path][0]=='chapter':
                        del preserved[path]
            if o['type']=='dataset' and n['type']=='dataset':
                from dataset_rows import check_append
                added = check_append(o['data'], n['data'])
                for path in added:
                    if path in old_files:fail('append requires a fresh CSV path')
                    del preserved[path]
            if n['type']!=o['type'] or old_files!=preserved:fail('exact object content changed')
            # Primary content is read in declaration order. Equality of path maps
            # alone would allow the parts of a protected text to be rearranged.
            if primary_order(old_files) != primary_order(preserved):
                fail('exact object primary content reordered')
        if o['type']=='work':
            old_editions = o['data']['editions']
            registered = {e['id'] for e in old_editions}
            if [e for e in n['data']['editions'] if e['id'] in registered] != old_editions:
                fail('existing edition changed or reordered')
            for e in o['data']['editions']:
                for c in e['chapters']:
                    if 'path' in c:continue
                    ident=c['object'];old_target=b[ident].get('target',ident);new_target=a[ident].get('target',ident)
                    if old_target!=new_target:fail('existing chapter target changed')
        check_history(o.get('history'), n.get('history'),
                      compact_planned=None if compacted is None else i in compacted)
    if plan is not None:
        check_outcome(plan, before, bm, b, after, am, a)
    return len(a)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--changeset', type=Path)
    p.add_argument('--before', type=Path)
    p.add_argument('--base-id', help='snapshot identity supplied independently by the storage adapter')
    a = p.parse_args()
    if a.base_id is not None and not (a.before and a.changeset):
        p.error('--base-id requires --before and --changeset')
    try:
        plan = load(a.changeset) if a.changeset else None
        if a.changeset and plan is None:
            fail('invalid changeset')
        if a.before:
            review = []
            n = compare(a.before, a.root, plan=plan, base_id=a.base_id, review_required=review)
        else:
            fabrication = {}
            n = validate(a.root, fabrication_report=fabrication)
            if plan is not None:
                check_plan(plan)
            for key, result in fabrication.items():
                print(f'Fabrication {key}: {result}')
        print(f'PASS: {n} objects; structure and supported semantic checks')
        if plan is not None:
            if not a.before:
                print('Plan shape only. No base, policy or outcome checked.')
            else:
                if a.base_id is None:
                    print('Base snapshot identity not checked.')
                if review:
                    print('Separate review required for ' + ', '.join(review))
                print('Staged object checks only. Authorization and publication remain external.')
    except Exception as e:
        print(f'FAIL: {e}', file=sys.stderr)
        return 1
    return 0


if __name__=='__main__':sys.exit(main())

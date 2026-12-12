"""Snapshot-local classification graph, independent of content/media and UI."""
FEATURE='brain:taxonomy-v1'
CATEGORY_KEYS=('categories_all','categories_any','categories_none')

def is_category(o):
    return (o.get('type')=='concept' and
            o.get('profiles',{}).get('brain:taxonomy',{}).get('data',{}).get('kind')=='category')

def uses_taxonomy(o):
    if 'classifications' in o or o.get('profiles',{}).get('brain:taxonomy',{}).get('data',{}).get('kind')=='category':
        return True
    if o.get('type')!='collection':return False
    d=o.get('data',{});q=d.get('query',{})
    return (any(k in q for k in (*CATEGORY_KEYS,'include_descendants'))
            or any(p.get('group_by')=='category' or 'classifications' in p.get('select',[]) for p in d.get('projections',[])))

def check_feature(manifest,objects):
    features=set(manifest.get('required_features',[]))
    if features-{FEATURE}:raise ValueError('unsupported required_features')
    if FEATURE not in features and any(uses_taxonomy(o) for o in objects.values()):
        raise ValueError('taxonomy requires brain:taxonomy-v1')

class Taxonomy:
    def __init__(self,objects,resolve):
        self.objects=objects;self.resolve=resolve
        self.categories={i:o for i,o in objects.items() if is_category(o)}
        self.parents={}
        self.memberships={}
        self.direct_members={i:set() for i in self.categories}
        for i,o in objects.items():
            if o['type']=='redirect':continue
            marker=o.get('profiles',{}).get('brain:taxonomy',{}).get('data',{}).get('kind')
            if marker=='category' and not is_category(o):
                raise ValueError('category must be a concept')
            direct={self.category(c) for c in o.get('classifications',[])}
            if i in direct:raise ValueError('self classification')
            self.memberships[i]=direct
            for c in direct:self.direct_members[c].add(i)
            if i in self.categories:
                parents={self.category(r['target']) for r in o.get('relations',[]) if r['type']=='part_of'}
                if direct:raise ValueError('category hierarchy uses part_of, not classifications')
                self.parents[i]=parents
        # Iterative cycle check; no transitive closure matrix.
        remaining={i:len(ps) for i,ps in self.parents.items()}
        children={i:set() for i in remaining}
        for i,ps in self.parents.items():
            for p in ps:children[p].add(i)
        ready=[i for i,n in remaining.items() if n==0];visited=0
        while ready:
            i=ready.pop();visited+=1
            for child in children[i]:
                remaining[child]-=1
                if remaining[child]==0:ready.append(child)
        if visited!=len(remaining):raise ValueError('classification hierarchy cycle')
        self.children=children
    def category(self,ident):
        o=self.resolve(ident)
        if not is_category(o):raise ValueError('classification target is not a category')
        return o['id']
    def descendants(self,ident):
        seen=set();pending=[ident]
        while pending:
            i=pending.pop()
            if i in seen:continue
            seen.add(i);pending.extend(self.children[i])
        return seen
    def category_members(self,ident,recursive):
        result=set()
        for c in self.descendants(ident) if recursive else (ident,):
            result.update(self.direct_members[c])
        return result
    def query(self,q,*,evaluate=True):
        result=dict(q)
        for k in CATEGORY_KEYS:
            if k in q:result[k]=sorted({self.category(i) for i in q[k]})
        has_categories=any(k in q for k in CATEGORY_KEYS)
        if 'include_descendants' in q and not has_categories:
            raise ValueError('include_descendants requires category predicates')
        if evaluate and has_categories:
            recursive=q.get('include_descendants',False)
            # Build one eligible-ID set per query, not one traversal per object.
            selected=None
            for c in result.get('categories_all',[]):
                ids=self.category_members(c,recursive)
                selected=ids if selected is None else selected&ids
            if 'categories_any' in result:
                ids=set()
                for c in result['categories_any']:ids.update(self.category_members(c,recursive))
                selected=ids if selected is None else selected&ids
            if selected is None:selected=set(self.memberships)
            for c in result.get('categories_none',[]):selected.difference_update(self.category_members(c,recursive))
            result['_category_members']=selected
        return result
    def matches(self,o,q):
        if '_category_members' not in q:raise ValueError('category query must be prepared')
        return o['id'] in q['_category_members']
    def groups(self,items):
        result={}
        for o in items:
            direct=self.memberships.get(o['id'],set())
            for c in sorted(direct) if direct else [None]:result.setdefault(c,[]).append(o['id'])
        return [{'key':k,'ids':result[k]} for k in sorted(result,key=lambda k:(k is None,k or ''))]

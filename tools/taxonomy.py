"""Snapshot-local classification graph, independent of content/media and UI."""
CATEGORY_KEYS=('categories_all','categories_any','categories_none')

def is_category(o):
    return (o.get('type')=='concept' and
            o.get('profiles',{}).get('brain:taxonomy',{}).get('data',{}).get('kind')=='category')

class Taxonomy:
    def __init__(self,objects,resolve):
        self.objects=objects;self.resolve=resolve
        self.categories={i:o for i,o in objects.items() if is_category(o)}
        self.parents={}
        self.memberships={}
        for i,o in objects.items():
            if o['type']=='redirect':continue
            marker=o.get('profiles',{}).get('brain:taxonomy',{}).get('data',{}).get('kind')
            if marker=='category' and not is_category(o):
                raise ValueError('category must be a concept')
            direct={self.category(c) for c in o.get('classifications',[])}
            if i in direct:raise ValueError('self classification')
            self.memberships[i]=direct
            if i in self.categories:
                parents={self.category(r['target']) for r in o.get('relations',[]) if r['type']=='part_of'}
                if direct:raise ValueError('category hierarchy uses part_of, not classifications')
                self.parents[i]=parents
        # Kahn-style traversal: iterative, no recursion, no materialized transitive closure.
        remaining={i:len(ps) for i,ps in self.parents.items()}
        children={i:set() for i in remaining}
        for i,ps in self.parents.items():
            for p in ps:children[p].add(i)
        ready=[i for i,n in remaining.items() if not n];visited=0
        while ready:
            i=ready.pop();visited+=1
            for child in children[i]:
                remaining[child]-=1
                if remaining[child]==0:ready.append(child)
        if visited!=len(remaining):raise ValueError('classification hierarchy cycle')
        self.children=children
        self.cache={}
    def category(self,ident):
        o=self.resolve(ident)
        if not is_category(o):raise ValueError('classification target is not a category')
        return o['id']
    def query(self,q):
        result=dict(q)
        for k in CATEGORY_KEYS:
            if k in q:result[k]=sorted({self.category(i) for i in q[k]})
        if 'include_descendants' in q and not any(k in q for k in CATEGORY_KEYS):
            raise ValueError('include_descendants requires category predicates')
        return result
    def descendants(self,ident):
        if ident not in self.cache:
            seen=set();pending=[ident]
            while pending:
                i=pending.pop()
                if i in seen:continue
                seen.add(i);pending.extend(self.children[i])
            # Bound retained sets; large graphs are evaluated on demand.
            if len(seen)<=10000 and len(self.cache)<32:self.cache[ident]=seen
            return seen
        return self.cache[ident]
    def matches(self,o,q):
        direct=self.memberships.get(o['id'],set())
        def match(i):
            return bool(direct & self.descendants(i)) if q.get('include_descendants',False) else i in direct
        return (all(match(i) for i in q.get('categories_all',[]))
                and ('categories_any' not in q or any(match(i) for i in q['categories_any']))
                and not any(match(i) for i in q.get('categories_none',[])))
    def groups(self,items):
        result={}
        for o in items:
            direct=self.memberships.get(o['id'],set())
            for c in sorted(direct) if direct else [None]:result.setdefault(c,[]).append(o['id'])
        return [{'key':k,'ids':result[k]} for k in sorted(result,key=lambda k:(k is None,k or ''))]

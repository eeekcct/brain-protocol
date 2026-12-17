"""Semantic checks shared by publication, index verification and graph reads."""
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256
from urllib.parse import urlsplit

from exact import when

FEATURE = 'brain:entity-graph-v1'
EXTERNAL = 'brain:external-links-v1'
EXTERNAL_PROFILE = 'brain:external-links'
EVIDENCE = 'brain:edge-evidence-v1'
TYPED = 'brain:relation-types-v1'
SEMANTIC_ROLES = {'brain:' + k for k in ('based-on', 'lead', 'character-of', 'about', 'uses', 'lists')}
EVENT = 'brain:event'
ENTITY = 'brain:entity'
PROPERTIES = 'brain:properties'
PROPERTY_PROFILE = 'brain:property-evidence'
PROPERTY_EVIDENCE = PROPERTY_PROFILE + '-v1'
WEB_PROFILE = 'brain:web-links'
WEB_LINKS = WEB_PROFILE + '-v1'
MENTIONS = 'brain:mentions'
NEW_PROFILES = {EVENT, PROPERTIES, MENTIONS}
EVENT_ROLES = {'actor', 'item', 'instrument', 'place', 'from', 'to'}
ROLES = {'brain:' + r for r in EVENT_ROLES | {'instance-of', 'manufacturer', 'candidate'}}
TRANSFERS = {'purchase', 'sale', 'transfer'}
CONTEXT = 'brain:entity-context-v1'
CONTEXT_ROLES = {'brain:configuration-of', 'brain:component', 'brain:seller',
                 'brain:provider', 'brain:located-in', 'brain:implemented-in'}
SECTIONS = ('subject', 'individual', 'configuration', 'event', 'other')
SUBJECT_TYPES = {'project', 'work', 'asset'}


def enabled(manifest):
    return FEATURE in manifest.get('required_features', [])


def profile(obj, key):
    return obj.get('profiles', {}).get(key, {}).get('data', {})


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_role_source(source, role):
    src = profile(source, ENTITY).get('kind')
    valid = {
        'brain:based-on': source['type'] == 'work',
        'brain:lead': source['type'] == 'work',
        'brain:character-of': src == 'character',
        'brain:about': source['type'] in ('work', 'concept', 'record', 'claim', 'experience', 'project'),
        'brain:uses': source['type'] == 'project',
        'brain:lists': src == 'organization' or source['type'] == 'collection',
    }
    require(valid[role], 'invalid source for ' + role)


def check_role(source, role, target, *, external=False):
    """Apply only after opt-in and canonical identity resolution."""
    check_role_source(source, role)
    require(external or source['id'] != target['id'], 'self-directed semantic role')
    dst = profile(target, ENTITY).get('kind')
    title = target['type'] == 'work' or dst in ('media-title', 'book')
    valid = {
        'brain:based-on': title,
        'brain:lead': dst in ('character', 'person'),
        'brain:character-of': title,
        'brain:about': True,
        'brain:uses': dst in ('technology', 'service', 'tool') or target['type'] in ('project', 'asset'),
        'brain:lists': title,
    }
    require(valid[role], 'invalid target for ' + role)


def check_interval(evidence):
    start = when(evidence['valid_from']) if 'valid_from' in evidence else None
    end = when(evidence['valid_until']) if 'valid_until' in evidence else None
    if start is not None and end is not None:
        require(start < end, 'empty or reversed relation interval')


def external_links(obj):
    return profile(obj, EXTERNAL_PROFILE).get('links', [])


def web_links(obj):
    return profile(obj, WEB_PROFILE).get('links', [])


def property_evidence(obj):
    return profile(obj, PROPERTY_PROFILE).get('by_key', {})


def check_details(obj, manifest):
    features = manifest.get('required_features', [])
    links, evidence = web_links(obj), property_evidence(obj)
    if not links and not evidence:
        return
    updated = when(obj['updated_at'])
    for entry in [*links, *evidence.values()]:
        if 'verified_at' in entry:
            require(when(entry['verified_at']) <= updated, 'detail verification after update')
    if evidence:
        require(PROPERTY_EVIDENCE in features, 'undeclared property evidence')
        values = profile(obj, PROPERTIES).get('values', {})
        require(evidence.keys() <= values.keys(), 'evidence without a property')
    seen = set()
    for link in links:
        require(WEB_LINKS in features, 'undeclared web links')
        url = link['url']
        parsed = urlsplit(url)
        require(parsed.hostname and '@' not in parsed.netloc and '%' not in parsed.netloc
                and not parsed.netloc.endswith(':') and parsed.port != 0, 'invalid web authority')
        key = link['rel'], url
        require(key not in seen, 'duplicate web link')
        seen.add(key)


def check_reverification(old, new):
    """A changed value or condition cannot inherit the previous check time."""
    before, after = property_evidence(old), property_evidence(new)
    for key in before.keys() & after.keys():
        previous, current = before[key], after[key]
        if 'verified_at' not in previous or 'verified_at' not in current:
            continue
        if (profile(old, PROPERTIES)['values'][key] != profile(new, PROPERTIES)['values'][key]
                or previous.get('condition') != current.get('condition')):
            require(when(current['verified_at']) > when(previous['verified_at']),
                    'changed property retained stale verification')


def check_external(obj, manifest):
    features = manifest.get('required_features', [])
    seen = set()
    for edge in external_links(obj):
        require(EXTERNAL in features, 'undeclared external links')
        require(edge['brain'] != manifest['id'], 'use a local relation')
        key = edge['brain'], edge['target'], edge['type']
        require(key not in seen, 'duplicate external role')
        seen.add(key)
        if edge['type'] in SEMANTIC_ROLES:
            require(TYPED in features, 'undeclared external relation type')
            check_role_source(obj, edge['type'])
        if 'evidence' in edge:
            require(EVIDENCE in features, 'undeclared external evidence')
            check_interval(edge['evidence'])


def check_evidence(obj, resolve, manifest, indexed):
    marker = 'qualified' if indexed else 'evidence'
    edges = obj.get('relations', [])
    if not any(marker in r for r in edges):
        return
    require(EVIDENCE in manifest.get('required_features', []), 'undeclared edge evidence')
    pairs = {}
    for edge in edges:
        key = edge['type'], resolve(edge['target'])['id']
        qualified = marker in edge
        require(key not in pairs or not (qualified or pairs[key]), 'ambiguous qualified relation')
        pairs[key] = qualified
        if qualified and not indexed:
            check_interval(edge['evidence'])


def applies(evidence, point):
    """Test an exact timestamp from when(). Free text conditions require review."""
    return (('valid_from' not in evidence or when(evidence['valid_from']) <= point)
            and ('valid_until' not in evidence or point < when(evidence['valid_until'])))


def confirmed_use(edge, at):
    return confirmed_evidence(edge.get('evidence'), at)


def confirmed_evidence(evidence, at=None):
    if evidence is None:
        return True
    proof = evidence['provenance']
    if ('condition' in evidence or proof['review'] != 'confirmed'
            or proof['assertion'] not in ('statement', 'observation')):
        return False
    if 'valid_from' in evidence or 'valid_until' in evidence:
        return bool(at and applies(evidence, when(at)))
    return True


def section(obj):
    """Classify only within an opted-in snapshot. Plain notes stay separate."""
    if profile(obj, EVENT):
        return 'event'
    kind = profile(obj, ENTITY).get('kind')
    if kind == 'item':
        return 'individual'
    if kind or obj['type'] in SUBJECT_TYPES:
        return 'subject'
    if any(e['type'] == 'brain:configuration-of' for e in obj.get('relations', [])):
        return 'configuration'
    return 'other'


def check_context(obj, resolve, indexed):
    event = profile(obj, EVENT).get('kind')
    kind = profile(obj, ENTITY).get('kind')
    require(not (event and kind), 'separate subject and occurrence')
    seen = set()
    components, hosts, sellers = set(), set(), set()
    for edge in obj.get('relations', []):
        role = edge['type']
        if role not in CONTEXT_ROLES and role != 'brain:item':
            require('quantity' not in edge, 'unexpected quantity')
            continue
        target = resolve(edge['target'])
        ident = target['id']
        dst = profile(target, ENTITY).get('kind')
        require(obj['id'] != ident, 'self-directed context role')
        pair = role, ident
        require(pair not in seen, 'duplicate context role after resolution')
        seen.add(pair)
        if 'quantity' in edge:
            require(role == 'brain:component' or (role == 'brain:item' and event in TRANSFERS),
                    'quantity requires a component or transaction item')
            require(dst != 'item' or edge['quantity'] == 1, 'multiple copies of one individual')
        if role in ('brain:component', 'brain:configuration-of'):
            require(obj['type'] == 'record' and not (kind or event) and (indexed or 'provenance' in obj),
                    'configuration requires an independent record with provenance')
            require(section(target) in ('subject', 'individual'), 'invalid configuration target')
            (components if role == 'brain:component' else hosts).add(ident)
        elif role == 'brain:seller':
            require(event in ('purchase', 'sale') and dst in ('person', 'organization'), 'invalid seller')
            sellers.add(ident)
        elif role == 'brain:located-in':
            require(kind in ('organization', 'place') and dst == 'place', 'invalid location')
        elif role in ('brain:provider', 'brain:implemented-in'):
            require(kind in ('service', 'tool', 'software') or obj['type'] == 'project',
                    'invalid source for ' + role)
            allowed = ('person', 'organization') if role == 'brain:provider' else ('language', 'technology')
            require(dst in allowed, 'invalid target for ' + role)
    if hosts or components:
        require(len(hosts) == 1 and components and hosts.isdisjoint(components),
                'configuration requires one host and distinct components')
    require(len(sellers) <= 1, 'ambiguous transaction seller')


def check_graph(obj, resolve, manifest, *, indexed=False):
    check_details(obj, manifest)
    check_external(obj, manifest)
    check_evidence(obj, resolve, manifest, indexed)
    context = CONTEXT in manifest.get('required_features', [])
    if context:
        check_context(obj, resolve, indexed)
    else:
        require(all('quantity' not in e for e in obj.get('relations', [])), 'undeclared entity context')
    profiles = obj.get('profiles', {})
    if not enabled(manifest):
        require(not NEW_PROFILES.intersection(profiles) and not (indexed and ENTITY in profiles),
                'entity graph requires ' + FEATURE)
        return  # Existing third-party relation spellings remain opaque.
    event = profile(obj, EVENT).get('kind')
    entity = profile(obj, ENTITY).get('kind')
    if entity:
        require(obj['type'] in ('concept', 'record'), 'invalid entity type')
    if event:
        require(obj['type'] == 'record' and (indexed or 'provenance' in obj),
                'event requires a record with provenance')
    edges = defaultdict(set)
    for link in obj.get('relations', []):
        target = resolve(link['target'])
        if TYPED in manifest.get('required_features', []) and link['type'] in SEMANTIC_ROLES:
            check_role(obj, link['type'], target)
        if link['type'] not in ROLES:
            continue
        role = link['type'][6:]
        require(target['id'] != obj['id'], 'self-directed graph role')
        kind = profile(target, ENTITY).get('kind')
        edges[role].add(target['id'])
        if role in EVENT_ROLES:
            require(event, 'role requires an event')
        if role in ('actor', 'from', 'to'):
            require(kind in ('person', 'organization'), 'invalid party')
        elif role == 'place':
            require(kind == 'place', 'invalid place')
        elif role in ('item', 'instrument'):
            require(kind or target['type'] in ('concept', 'project', 'work', 'asset'),
                    'invalid item or instrument')
        elif role == 'instance-of':
            require(entity == 'item' and kind == 'product-model', 'invalid instance-of')
        elif role == 'manufacturer':
            require(entity == 'product-model' and kind == 'organization', 'invalid manufacturer')
        elif role == 'candidate':
            require(obj['type'] in ('decision', 'concept', 'record'), 'invalid candidate source')

    require(len(edges['instance-of']) <= 1, 'multiple product models')
    if event in TRANSFERS or event == 'failure':
        require(edges['item'], 'event requires an item')
    if event == 'use':
        require(edges['instrument'], 'use requires an instrument')
    if edges['from'] or edges['to']:
        require(event in TRANSFERS and len(edges['item']) == 1 and
                profile(resolve(next(iter(edges['item']))), ENTITY).get('kind') == 'item',
                'transfer requires one individual item')
        require(len(edges['from']) <= 1 and len(edges['to']) <= 1 and
                not edges['from'].intersection(edges['to']), 'invalid transfer parties')

    if PROPERTIES in profiles:
        require(entity or event or (context and obj['type'] in SUBJECT_TYPES),
                'properties require an entity, event or opted-in subject')
        values = profile(obj, PROPERTIES)['values']
        if 'brain:price' in values:
            price = values['brain:price']
            require(event in ('purchase', 'sale') and 'amount' in price and
                    Decimal(price['amount']) >= 0, 'invalid transaction price')
        if 'brain:distance' in values:
            distance = values['brain:distance']
            require(event == 'run' and distance.get('unit') == 'm' and
                    Decimal(distance['number']) >= 0, 'invalid run distance')


def locate(text, anchor):
    """Return a unique code-point interval, including overlapping search hits."""
    quote = anchor['quote']
    start = 0
    found = None
    while (pos := text.find(quote, start)) >= 0:
        end = pos + len(quote)
        if (text.endswith(anchor.get('prefix', ''), 0, pos)
                and text.startswith(anchor.get('suffix', ''), end)):
            if found is not None:
                return None
            found = (pos, end)
        start = pos + 1
    return found


def resolve_mentions(obj, read_bytes, resolve):
    """Return only verified anchors. Renderer must also verify visible text mapping."""
    paths = {f['path'] for f in obj.get('content', []) if f['role'] == 'primary'
             and f['media_type'] in ('text/plain', 'text/markdown')}
    def resolved(key):
        try:
            return resolve(key)['id']
        except (KeyError, ValueError, PermissionError):
            return None

    targets = {resolved(r['target']) for r in obj.get('relations', [])} - {None}
    groups = defaultdict(list)
    for anchor in profile(obj, MENTIONS).get('anchors', []):
        path = anchor['path']
        target = resolved(anchor['target'])
        if path in paths and target in targets:
            groups[path].append((anchor, target))
    result = []
    for path, anchors in groups.items():
        try:
            data = read_bytes(path)
            text = data.decode('utf-8')
        except (OSError, ValueError):
            continue
        digest = sha256(data).hexdigest()
        matches = []
        for anchor, target in anchors:
            if digest == anchor['sha256'] and (span := locate(text, anchor)):
                matches.append((*span, target))
        matches.sort()
        furthest = 0
        for i, (start, end, target) in enumerate(matches):
            if start >= furthest and (i + 1 == len(matches) or matches[i + 1][0] >= end):
                result.append(dict(path=path, start=start, end=end, target=target))
            furthest = max(furthest, end)
    return result


def check_mentions(obj, read_bytes, resolve):
    anchors = profile(obj, MENTIONS).get('anchors', [])
    if anchors:
        require(len(resolve_mentions(obj, read_bytes, resolve)) == len(anchors),
                'unresolved, stale or overlapping mention')

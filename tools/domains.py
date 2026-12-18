"""Opt-in contracts shared by canonical validation and index readers."""

PUBLISHING = 'brain:publishing-v1'
PRODUCTS = 'brain:products-v1'
TRANSACTIONS = 'brain:transactions-v1'
RUNNING = 'brain:running-v1'
CREATIVE = 'brain:creative-works-v1'
GRAPH_DOMAINS = {PRODUCTS, TRANSACTIONS, RUNNING, CREATIVE}
DOMAINS = GRAPH_DOMAINS | {PUBLISHING}

TRANSFERS = {'purchase', 'sale', 'transfer'}
CREATIVE_ROLES = {'brain:based-on', 'brain:lead', 'brain:character-of', 'brain:lists'}


def required_domains(obj, features):
    """Return the domains used by one object. Never promote opaque roles."""
    needed = set()
    if obj['type'] == 'work':
        needed.add(PUBLISHING)
    if 'brain:entity-graph-v1' not in features:
        return needed

    profiles = obj.get('profiles', {})
    event = profiles.get('brain:event', {}).get('data', {}).get('kind')
    roles = {edge['type'] for edge in obj.get('relations', [])}
    if event == 'run':
        needed.add(RUNNING)
    if event in TRANSFERS or roles & {'brain:from', 'brain:to'}:
        needed.add(TRANSACTIONS)
    if event == 'failure' or roles & {'brain:instance-of', 'brain:manufacturer'}:
        needed.add(PRODUCTS)
    if 'brain:entity-context-v1' in features:
        if roles & {'brain:component', 'brain:configuration-of'}:
            needed.add(PRODUCTS)
        if 'brain:seller' in roles:
            needed.add(TRANSACTIONS)
    if 'brain:relation-types-v1' in features:
        external = profiles.get('brain:external-links', {}).get('data', {}).get('links', [])
        if roles & CREATIVE_ROLES or any(edge['type'] in CREATIVE_ROLES for edge in external):
            needed.add(CREATIVE)
    return needed


def check_domains(obj, manifest):
    features = set(manifest.get('required_features', []))
    missing = required_domains(obj, features) - features
    if missing:
        raise ValueError(obj['id'] + ' requires ' + ', '.join(sorted(missing)))

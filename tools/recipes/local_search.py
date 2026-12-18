"""Example reader policies. No protocol meaning is assigned to tag prefixes."""
from unicodedata import normalize


def filter_catalog(catalog, query='', *, tags_all=(), types=()):
    """Example local search. Preserve original coverage and return a separate subset."""
    words = normalize('NFKC', query).lower().split()
    tags = set(tags_all)
    allowed = set(types)

    def matches(row):
        labels = row.get('tags', [])
        fields = [row['title'], row['id'], row['type'], row.get('summary', ''),
                  *labels, *row.get('aliases', [])]
        text = normalize('NFKC', ' '.join(fields)).lower()
        return ((not allowed or row['type'] in allowed) and tags.issubset(labels)
                and all(word in text for word in words))

    items = [row for row in catalog['items'] if matches(row)]
    ids = {row['id'] for row in items}
    result = dict(items=items, limited=catalog['limited'],
                  stale_ids=[i for i in catalog['stale_ids'] if i in ids])
    if 'groups' in catalog:
        result['group_by'] = catalog['group_by']
        result['groups'] = [dict(g, ids=members) for g in catalog['groups']
                            if (members := [i for i in g['ids'] if i in ids])]
    return result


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

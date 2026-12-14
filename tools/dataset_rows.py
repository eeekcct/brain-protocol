"""Shared typed CSV decoding for publication checks and selected views."""
import csv
import math
import re

from jsonschema import FormatChecker

DECIMAL = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?')
INTEGER = re.compile(r'[+-]?[0-9]+')
FORMATS = FormatChecker()


def rows(path, columns):
    names = [c['name'] for c in columns]
    if len(set(names)) != len(names):
        raise ValueError('duplicate column name')
    with path.open(encoding='utf-8', newline='') as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != names:
            raise ValueError('CSV header mismatch')
        for line, row in enumerate(reader, 2):
            if len(row) != len(names):
                raise ValueError(f'CSV row mismatch at record {line}')
            for col, cell in zip(columns, row):
                if cell == '':
                    continue
                kind = col['type']
                if kind == 'number':
                    valid = DECIMAL.fullmatch(cell) and math.isfinite(float(cell))
                elif kind == 'integer':
                    valid = INTEGER.fullmatch(cell)
                elif kind == 'datetime':
                    valid = FORMATS.conforms(cell, 'date-time')
                elif kind == 'boolean':
                    valid = cell in ('true', 'false')
                else:
                    valid = kind == 'string'
                if not valid:
                    raise ValueError(f'invalid CSV {kind} at record {line}, column {col["name"]}')
            yield dict(zip(names, row))


def content_digest(path):
    """Hash large files with bounded memory on Python 3.10+."""
    from hashlib import sha256
    digest = sha256()
    with path.open('rb') as src:
        for block in iter(lambda: src.read(128 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def check_dataset(manifest, obj):
    from storage import PARTS
    data = obj['data']
    content = obj.get('content', [])
    files = {f['path']: f for f in content}
    if len(files) != len(content) or 'object.json' in files:
        raise ValueError('invalid dataset content path')
    if 'path' in data:
        if files.get(data['path'], {}).get('media_type') != 'text/csv':
            raise ValueError('undeclared CSV')
        return
    if PARTS not in manifest.get('required_features', []):
        raise ValueError('partitioned dataset requires ' + PARTS)
    seen = set()
    total = 0
    for part in data['parts']:
        name = part['path']
        f = files.get(name, {})
        if name in seen or f.get('role') != 'primary' or f.get('media_type') != 'text/csv':
            raise ValueError('duplicate or undeclared CSV part')
        if any(type(part[k]) is not int for k in ('size', 'rows')):
            raise ValueError('invalid CSV part size or row count')
        seen.add(name)
        total += part['rows']
    if total > 9007199254740991:
        raise ValueError('dataset row count exceeds safe integer range')


def check_append(old, new):
    """Return the paths introduced by an exact append, including single-file adoption."""
    if old['columns'] != new['columns']:
        raise ValueError('dataset column definition changed')
    if 'parts' in old:
        prior = old['parts']
        if new.get('parts', [])[:len(prior)] != prior:
            raise ValueError('existing dataset parts changed')
        suffix = new['parts'][len(prior):]
    elif 'parts' in new:
        if new['parts'][0]['path'] != old['path']:
            raise ValueError('first part must retain the previous CSV')
        suffix = new['parts'][1:]
    else:
        if new['path'] != old['path']:
            raise ValueError('dataset path changed')
        suffix = []
    return {p['path'] for p in suffix}


def describe_part(path, name, columns):
    """Describe an immutable staged CSV, counting logical records including quoted newlines."""
    return dict(path=name, size=path.stat().st_size, sha256=content_digest(path),
                rows=sum(1 for _ in rows(path, columns)))


def _verified_part(folder, part, columns):
    from validate import within
    path = within(folder, part['path'])
    if path.stat().st_size != part['size'] or content_digest(path) != part['sha256']:
        raise ValueError('CSV part byte identity mismatch')
    count = 0
    for row in rows(path, columns):
        count += 1
        if count > part['rows']:
            raise ValueError('CSV part row count mismatch')
        yield row
    if count != part['rows']:
        raise ValueError('CSV part row count mismatch')


def dataset_rows(root, manifest, obj):
    """Consume fully before publishing any result. Part boundaries have no data semantics."""
    from storage import directory
    from validate import within
    check_dataset(manifest, obj)
    data = obj['data']
    folder = root / directory(manifest, obj['id'])
    if 'path' in data:
        yield from rows(within(folder, data['path']), data['columns'])
    else:
        for part in data['parts']:
            yield from _verified_part(folder, part, data['columns'])


def read_window(root, manifest, obj, offset, limit):
    """Return a bounded table from one pinned, publisher-validated snapshot."""
    from storage import directory
    if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 10000:
        raise ValueError('invalid table window')
    check_dataset(manifest, obj)
    data = obj['data']
    columns = data['columns']
    folder = root / directory(manifest, obj['id'])
    end = offset + limit

    def table_row(row):
        return {name: cell if cell != '' else None for name, cell in row.items()}

    result = []
    total = 0
    if 'parts' in data:
        for part in data['parts']:
            start = total
            total += part['rows']
            if start >= end or total <= offset or not part['rows']:
                continue
            for i, row in enumerate(_verified_part(folder, part, columns), start):
                if offset <= i < end:
                    result.append(table_row(row))
    else:
        for i, row in enumerate(dataset_rows(root, manifest, obj)):
            total += 1
            if offset <= i < end:
                result.append(table_row(row))
    return dict(kind='table', source=dict(object=obj['id'], revision=obj['revision']),
                columns=columns, offset=offset, total=total, items=result,
                next_offset=end if end < total else None)

"""JSON numbers and timestamp ordering without binary rounding."""
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation


def number(token):
    try:
        return Decimal(token)
    except InvalidOperation as error:
        raise ValueError('unsupported decimal exponent') from error


def dumps(value):
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    except TypeError:
        if isinstance(value, Decimal) and value.is_finite():
            return str(value)
        if isinstance(value, dict):
            return '{' + ','.join(dumps(k) + ':' + dumps(value[k]) for k in sorted(value)) + '}'
        if isinstance(value, list):
            return '[' + ','.join(map(dumps, value)) + ']'
        raise


def when(value):
    # datetime handles offsets. Keep the fractional second out of its microsecond field.
    # fromisoformat accepts arbitrary separators and normalizes invalid offset minutes.
    match = re.fullmatch(
        r'(\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2})(?:\.(\d+))?'
        r'([Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)', value, flags=re.ASCII)
    if not match:
        raise ValueError('invalid timestamp')
    base, digits, zone = match.groups()
    return datetime.fromisoformat(base + ('+00:00' if len(zone) == 1 else zone)), Decimal('0.' + (digits or '0'))

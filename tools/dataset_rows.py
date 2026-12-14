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

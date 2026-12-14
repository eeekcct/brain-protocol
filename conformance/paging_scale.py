"""Synthetic scale experiment. Run with python conformance/paging_scale.py."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from build_index import build, encoded
from paged import Snapshot, convert
from validate import compare, load
from view_resolver import resolve_table


def records(root, count):
    root.mkdir()
    template = load(ROOT / 'examples/demo/objects/source-01/object.json')
    del template['content']
    ids = []
    for i in range(count):
        ident = f'entry-{i:05d}'
        ids.append(ident)
        record = dict(template, id=ident, title=f'記録 {i:05d}', summary='週ごとの練習と振り返り。' * 4,
                      tags=['測定' if i < 1600 else '別分類'])
        folder = root / 'objects' / ident
        folder.mkdir(parents=True)
        (folder / 'object.json').write_bytes(encoded(record))
    data = dict(query=dict(type=['record'], tags_all=['測定']), views=[dict(id='list', kind='list')],
                projections=[dict(id=f'set-{i}', kind='objects', select=['title'], limit=i) for i in (1484, 1485)])
    log = dict(template, id='log', type='collection', data=data)
    (root / 'objects/log').mkdir()
    (root / 'objects/log/object.json').write_bytes(encoded(log))
    manifest = dict(protocol='brain', version='0.1.0-draft', id='synthetic', title='Synthetic', objects=ids+['log'])
    (root / 'brain.json').write_bytes(encoded(manifest))


def parts(root, count):
    shutil.copytree(ROOT / 'examples/measurements', root)
    folder = root / 'objects/measurements'
    obj = load(folder / 'object.json')
    part = obj['data']['parts'][0]
    blob = (folder / part['path']).read_bytes()
    obj['content'], obj['data']['parts'] = [], []
    for i in range(count):
        name = f'day-{i:05d}.csv'
        (folder / name).write_bytes(blob)
        obj['content'].append(dict(role='primary', path=name, media_type='text/csv'))
        obj['data']['parts'].append(dict(part, path=name))
    (folder / 'object.json').write_bytes(encoded(obj))


def measure(label, operation):
    paths = set()
    original = Path.open

    def track(file, *args, **kwargs):
        paths.add(file)
        return original(file, *args, **kwargs)

    with patch.object(Path, 'open', track):
        result = operation()
    print(label, len(paths), 'distinct files,', sum(f.stat().st_size for f in paths), 'bytes')
    return result, paths


def file_sizes(root):
    return {p.relative_to(root): p.stat().st_size for p in root.rglob('*') if p.is_file()}


def measure_insert(flat, packed, revised):
    # A matching record near the start changes both limited projections.
    manifest = load(flat/'brain.json')
    ident = 'entry-00000-a'
    obj = load(flat/'objects/entry-00000/object.json')
    obj.update(id=ident, title='追加の記録')
    folder = flat/'objects'/ident
    folder.mkdir()
    (folder/'object.json').write_bytes(encoded(obj))
    manifest['objects'].append(ident)
    (flat/'brain.json').write_bytes(encoded(manifest))
    convert(flat, revised)
    compare(packed, revised)
    old, new = file_sizes(packed), file_sizes(revised)
    changed = {f: n for f, n in new.items()
               if f not in old or (packed/f).read_bytes() != (revised/f).read_bytes()}
    pages = {f for f in old if f.parts[0] == '_pages'}
    print('one matching insert', len(changed), 'new or changed files,', sum(changed.values()), 'bytes,',
          len(pages.intersection(new) - changed.keys()), 'of', len(pages), 'pages reusable')
    print('total bytes after insert, flat without index', sum(file_sizes(flat).values()))
    build(flat)
    print('total bytes after insert, flat with reference index', sum(file_sizes(flat).values()))
    print('total bytes after insert, paged', sum(new.values()))


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        flat, packed = base / 'flat', base / 'packed'
        records(flat, 2400)
        convert(flat, packed)
        print('membership manifest bytes', (flat/'brain.json').stat().st_size, (packed/'brain.json').stat().st_size)
        for n in (1484, 1485):
            result, _ = measure(f'{n} first 20', lambda: Snapshot(packed).projection('log', f'set-{n}', limit=20))
            assert result['total'] == n and result['matched'] == 1600 and result['returned'] == 20
        measure('one object', lambda: Snapshot(packed).object('entry-02399'))
        measure_insert(flat, packed, base/'revised')
        snap = Snapshot(packed)
        before = set((packed / '_pages').glob('*/*.json'))
        # Stage only the directory mutation. No publication or object revision implied.
        ref = snap.pages['members']
        member = dict(id='next-entry', sha256='0' * 64, size=100)
        new = snap.store.update('members', ref, {member['id']: member})
        created = set((packed / '_pages').glob('*/*.json')) - before
        print('one directory insert', len(snap.store.visited), 'pages read,', len(created),
              'new pages,', sum(path.stat().st_size for path in created), 'new bytes')
        assert new['count'] == ref['count'] + 1
        days, daily = base / 'days', base / 'daily'
        parts(days, 3650)
        convert(days, daily)
        print('dataset descriptor bytes', *[(d/'objects/measurements/object.json').stat().st_size for d in (days, daily)])
        result, paths = measure('last row', lambda: resolve_table(daily, 'activity', 'table', offset=3649, limit=1))
        assert result['total'] == 3650 and len(result['items']) == 1
        assert [p.name for p in paths if p.suffix == '.csv'] == ['day-03649.csv']

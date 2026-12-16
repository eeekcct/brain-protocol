"""Opt-in index-only reader exercise. No object files are available for eager reads."""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from build_index import digest, encoded, entry_for
from entity_graph import FEATURE
from neighborhood import Neighborhood


def generate(root, count=50000):
    (root / 'index').mkdir()
    ids = [f'n{i:05}' for i in range(count)]
    shards = []
    stamp = '2026-01-01T00:00:00Z'
    for offset in range(0, count, 500):
        entries = []
        for i in range(offset, min(count, offset + 500)):
            targets = [(i + step) % count for step in range(1, 7)]
            if 1 <= i <= 10000:
                targets[-1] = 0
            obj = dict(id=ids[i], type='record', title=ids[i], revision=1, status='active',
                       created_at=stamp, updated_at=stamp,
                       relations=[dict(type='references', target=ids[t]) for t in targets])
            entries.append(entry_for(obj, encoded(obj)))
        data = encoded(dict(version=1, entries=entries))
        path = f'index/s{offset}.json'
        (root / path).write_bytes(data)
        shards.append(dict(path=path, sha256=digest(data), size=len(data), count=len(entries)))
    meta = encoded(dict(protocol='brain', version='0.1.0-draft', id='scale', title='Synthetic',
                        required_features=[FEATURE], objects=ids, index=dict(version=1, shards=shards)))
    (root / 'brain.json').write_bytes(meta)
    return len(meta) + sum(s['size'] for s in shards)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        size = generate(root)
        start = time.perf_counter()
        graph = Neighborhood(root)
        ready = time.perf_counter()
        page = graph.query('n00000', direction='in')
        first = time.perf_counter()
        again = graph.query('n00000', direction='in')
        second = time.perf_counter()
        assert len(page['items']) == 20 and page['next_cursor'] and again == page
        assert len(graph.links['n00000']) == 10012
        print(f'{size} bytes, open {ready-start:.3f}s, first {first-ready:.3f}s, repeat {second-first:.3f}s')

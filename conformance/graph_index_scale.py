"""Exercise a synthetic high-degree reverse window without canonical object reads."""
import sys
import tempfile
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from entity_graph_scale import generate
from graph import GraphIndex, build_graph, traverse


def exercise(base, count=50000):
    root, index = base / 'source', base / 'derived'
    root.mkdir()
    generate(root, count)
    start = perf_counter()
    pin = build_graph(root, index, scope='test')
    built = perf_counter()
    graph = GraphIndex(root, index, scope='test', sha256=pin)
    page = graph.window('n00000', 'in', 9900, 20)
    elapsed = perf_counter() - built
    touched = len(graph.store.visited)
    assert len(page['items']) == 20 and page['items'][0]['id'] == 'n09901'
    assert page['total'] == 10006 and page['next_offset'] == 9920
    assert 0 < touched < 16
    result = traverse(graph, 'n00000', goal='n00011', direction='out', depth=2)
    assert [item['id'] for item in result['path']] == ['n00006', 'n00011']
    print(f'{count} nodes, build {built-start:.3f}s, reverse window {elapsed:.3f}s, {touched} pages')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        exercise(Path(directory))

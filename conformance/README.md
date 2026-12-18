# Shared conformance cases

Copy examples/demo for each case in cases.json independently, replace the JSON value at each listed file/pointer in order, and validate the result. All pointers use simple RFC 6901 components; the last object property may be added. The valid boolean is expected acceptance, not a certification. view-cases.json provides language-neutral expected metric and UTC rollup output; compare JSON values, not formatting. Run `python -m unittest discover -s conformance/tests -v`. The resolver does not render, enforce production access control, or prove semantic maintenance.

The index tests create their indexed snapshot from a temporary copy of the synthetic demo, then verify canonical coverage, corruption, stale entries and stable-shard reuse candidates. Projection tests compare renderer-independent results and equivalent view expansion. They do not measure network performance or implement a transport.

`taxonomy-cases.json` uses the `examples/taxonomy` fixture: replace `library.data.query` with each query and compare the independent `by-category` projection against `expected`. Additional tests cover feature gating, cycles, invalid references, redirects, rename, index-only resolution and legacy compatibility.

For each case in `catalog-cases.json`, use the specified synthetic fixture. Compare the named projection with the zero-based expected_case entry's expected value in expected_file. Repeat without an index, with global shards only and with just the manifest and the projection catalog available to the reader. The listed consumers must use the same result before any rendering or local filtering. Catalog byte serialization and partition names are writer choices.

Run `python tools/running.py examples/entity-graph watch-1` for the running extension. The individual has two confirmed runs totalling 10000 m. A second individual of the same model has no recorded runs. `python conformance/entity_graph_scale.py` separately exercises a synthetic index of 50000 nodes and 300000 links with no canonical files available. This is a reader workload, not a publishable bundle or a device benchmark.

`test_domains.py` checks feature dependencies, undeclared use across storage bindings, and the read-only migration inventory. Use `examples/walking.json` as a standalone record with `brain:entity-graph-v1`. Its distance is valid outside running. Local search and work-label tests cover example code only.

# Shared conformance cases

Copy examples/demo for each case in cases.json independently, replace the JSON value at each listed file/pointer in order, and validate the result. All pointers use simple RFC 6901 components; the last object property may be added. The valid boolean is expected acceptance, not a certification. view-cases.json provides language-neutral expected metric and UTC rollup output; compare JSON values, not formatting. Run `python -m unittest discover -s conformance/tests -v`. The resolver does not render, enforce production access control, or prove semantic maintenance.

The index tests create their indexed snapshot from a temporary copy of the synthetic demo, then verify canonical coverage, corruption, stale entries and stable-shard reuse candidates. Projection tests compare renderer-independent results and equivalent view expansion. They do not measure network performance or implement a transport.

`taxonomy-cases.json` uses the `examples/taxonomy` fixture: replace `library.data.query` with each query and compare the independent `by-category` projection against `expected`. Additional tests cover feature gating, cycles, invalid references, redirects, rename, index-only resolution and legacy compatibility.

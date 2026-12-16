# Linked graph — 0.1.0-draft

## Typed relations

Declare `brain:relation-types-v1` together with `brain:entity-graph-v1` to use these directed roles. Without opt-in, matching names remain opaque. Writers MUST review existing collisions before activation. The conservative comparator refuses silent reinterpretation or feature removal. The Core relation shape, reverse lookup, redirect resolution and filters apply. Each role can repeat with distinct targets. Resolve endpoints before validation and reject self-links.

Here *title* means a work or an entity of kind `media-title` or `book`. Kinds refer to entity profiles. Other type names refer to Core types.

| Role | Source → target | Meaning |
|---|---|---|
| `brain:based-on` | work → title | creative source, not merely a mention |
| `brain:lead` | work → character or person | principal character or subject |
| `brain:character-of` | character → title | belongs to that fictional work, independent of appearances elsewhere |
| `brain:about` | work, concept, record, claim, experience or project → live object | substantive subject |
| `brain:uses` | project → technology, service, tool, project or asset | actual project use, not a candidate or an individual use event |
| `brain:lists` | organization or collection → title | listed title, without implying authorship, production or consumption |

Do not infer a role from co-occurrence, names, display tags or a path. Multiple leads and originals do not establish pairs. Keep plain references for uncertain roles. No automatic change to collection membership or usage totals.

## Relation evidence

Declare `brain:edge-evidence-v1` with `brain:entity-graph-v1`. A relation may add `evidence` with **required** Core `provenance` (same source, revision and preservation rules) and optional fields:

- `confidence`: low, medium or high. Author assessment, independent of review and assertion. Missing means unknown.
- `valid_from` inclusive and `valid_until` exclusive: RFC 3339 instants with offsets, compared by exact instant. Either bound may be absent. Start MUST precede end. An omitted bound imposes no filter and proves no duration.
- `condition`: nonblank text. Preserve as data. Never execute or assume satisfied.

If one edge carries evidence, the pair (role, resolved target) MUST be unique within that source. Use separate claims or occurrences for repeated intervals or independent disputes. A qualification belongs only to its edge. Changing it requires a new owner revision. Preserve history and sources. A disputed edge remains visible for review.

Structural reads retain all edges and mark each affected row with sorted `qualified_roles` (omit when empty). To inspect one, follow the direction to its canonical **source** and verify the object there. The index replaces the entire evidence field with `"qualified":true`. Canonical objects never contain that marker. Do not promote structural paths to facts or derive truth from absent qualifications. Structural constraints (including acyclicity) still apply. A usage metric also requires any instrument qualification to be a confirmed observation/statement without conditions. If bounded, require an exact event instant in range. Otherwise count as unconfirmed.

`python tools/neighborhood.py examples/linked-graph editor --edge brain:uses language --at 2025-06-01T00:00:00Z` returns the recorded evidence and an interval test. The test evaluates only time.

## Traversal

This optional operation is independent of the chronological one-hop query. Use one immutable, authorized graph snapshot. Resolve the start and optional goal to active current IDs or return an error. No external link is followed.

Walk breadth first, marking each canonical ID when first discovered. Choose out, in or both (default, out first). Within each direction, group by canonical neighbor ID in ascending ASCII order. Use only active, current endpoints. A nonempty role filter must intersect the group's roles. Report all sorted roles, including qualification markers, the preceding ID (`via`), direction relative to that ID and depth. Each row describes one stored edge group, not a new transitive assertion.

Limit depth to 0–32 (default 2), distinct visited nodes including the start to 1–100000 (default 1000) and examined groups including filtered and repeated ones to 1–1000000 (default 10000). Stop before exceeding a budget. Return `start`, `scanned`, and `coverage` plus:

- No goal: `items` in discovery order excluding the start.
- Goal: `path` in walk order for the first shortest match, empty for the start itself. Return null only for a completed miss within the requested depth and filters.
- Budget exhaustion before completion: `partial`, retaining discovered items or omitting path. Otherwise `complete` within the requested scope. Missing data or a failed check is an error.

## Optional adjacency index

A disposable directory outside the Brain supports reverse and forward reads. It neither changes the source manifest nor requires other readers to support it. Start from a fully authorized, validated indexed or paged publication. The caller MUST bind a trusted SHA-256 of the descriptor to the repository, snapshot and access scope. Never trust a digest supplied by the data itself. Publish only after full verification. Rebuild after a change to the snapshot or visibility. A scope label is not access control.

- `graph-index.json` follows [the schema](../schema/graph-index.schema.json) and fits 512 KiB. Verify its raw bytes against the pin, `brain` against the manifest ID, `manifest_sha256` against the exact brain.json bytes and `scope` against the caller's scope. This binds object hashes through shards or member pages.
- Use the [page tree](paging.md) rules under the derived directory. Root is an `adjacency` radix map keyed by ID, one record per active current ID and each redirect resolving to one. A redirect record has only id and target. An ordinary record has only id, in and out. Each side is an array of at most 16 rows or an `edges` counted sequence reference. Each row has weight one, unique canonical neighbor id, ascending distinct roles and optional qualified_roles. Use the same grouping and ID order as traversal, without filters.
- Full verification MUST recompute the logical map and compare all records and rows, including omissions, duplicates, ordering and redirect resolution. Point reads verify every accessed page. A window selects one canonical ID and one direction with zero-based offset and limit 1–100. Return id, direction, total, items and next_offset (null at end). Never reuse offsets across pins, IDs or directions. Corruption, scope mismatch or missing pages must fail explicitly or use a verified fallback on the same snapshot.
- Building and full verification read the whole graph. A pinned window needs only the manifest, descriptor and intersecting map and sequence pages. Traversal budgets bound logical work, not transport or the cost of opening a complete in-memory graph.

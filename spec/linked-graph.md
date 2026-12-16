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

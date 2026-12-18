# Linked graph — 0.1.0-draft

## Typed relations

Declare `brain:relation-types-v1` together with `brain:entity-graph-v1` to use these directed roles. Without opt-in, matching names remain opaque. Writers MUST review existing collisions before activation. The conservative comparator refuses silent reinterpretation or feature removal. The Core relation shape, reverse lookup, redirect resolution and filters apply. Each role can repeat with distinct targets. Resolve endpoints before validation and reject self-links.

| Role | Source → target | Meaning |
|---|---|---|
| `brain:about` | work, concept, record, claim, experience or project → live object | substantive subject |
| `brain:uses` | project → technology, service, tool, project or asset | actual project use, not a candidate or an individual use event |

The [creative works extension](extensions/creative-works.md) defines additional typed roles. See [graph queries](query/graph.md) and [adjacency index](adjacency.md) for traversal and window reads.

## Relation evidence

Declare `brain:edge-evidence-v1` with `brain:entity-graph-v1`. A relation may add `evidence` with **required** Core `provenance` (same source, revision and preservation rules) and optional fields:

- `confidence`: low, medium or high. Author assessment, independent of review and assertion. Missing means unknown.
- `valid_from` inclusive and `valid_until` exclusive: RFC 3339 instants with offsets, compared by exact instant. Either bound may be absent. Start MUST precede end. An omitted bound imposes no filter and proves no duration.
- `condition`: nonblank text. Preserve as data. Never execute or assume satisfied.

If one edge carries evidence, the pair (role, resolved target) MUST be unique within that source. Use separate claims or occurrences for repeated intervals or independent disputes. A qualification belongs only to its edge. Changing it requires a new owner revision. Preserve history and sources. A disputed edge remains visible for review.

Structural reads retain all edges and mark each affected row with sorted `qualified_roles` (omit when empty). To inspect one, follow the direction to its canonical **source** and verify the object there. The index replaces the entire evidence field with `"qualified":true`. Canonical objects never contain that marker. Do not promote structural paths to facts or derive truth from absent qualifications. Structural constraints (including acyclicity) still apply.

## Cross-Brain references

Declare `brain:external-links-v1` with `brain:entity-graph-v1`. Any live source may carry the version 1 profile `brain:external-links`. Each entry in `data.links` MUST name a different Brain by ID (`brain`), an exact object ID (`target`), a positive `revision`, the lower-case SHA-256 of the exact target object.json bytes (`sha256`) and a `type`. The pin covers metadata only. Changes to serialization may require a new pin. Keep one entry per (brain, target, type). The same local ID in two Brains denotes two independent identities.

Use `references`, `related_to`, or a typed role from this document or the [creative works extension](extensions/creative-works.md) with source opt-in and valid source type. Optional `evidence` follows the source Brain's rules, including local provenance references. Local validation checks declarations and shape without accessing another Brain. Keep these profiles out of local indexes, traversal, usage and membership. Do not publish private link metadata in a shared projection.

Resolution requires an independent, explicit grant for the named immutable publication. Never interpret an ID as a location, discover a repository, follow redirects or recurse. Verify the mounted manifest ID, active current target ID, revision and digest before exposing target metadata. For a typed role require target entity graph support and validate both endpoints. No implicit permission for bodies, attachments or other objects follows from a link. Return `resolved` with title and target type on success. For absent grants, failed checks or inaccessible targets return `unavailable` without target details and mark overall coverage `partial`. Never substitute another version or a local object.

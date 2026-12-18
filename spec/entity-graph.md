# Entities and events

## Identity and opt-in

This optional contract uses existing object IDs, profiles and directed `{type,target}` pairs. Writers using the new profiles or interpreting the roles below MUST declare `brain:entity-graph-v1` in `required_features`. The existing `brain:entity` v1 alone does not opt in. Without the feature, legacy relations with matching spellings remain opaque. Before opting in, review any collisions. The conservative comparator refuses silent reinterpretation. Unsupported readers and writers follow [Compatibility](compatibility.md).

Use an existing project, concept, asset or work directly where it already identifies the subject. A new independent entity usually uses `concept` with `brain:entity`. Recommended kinds are `person`, `organization`, `place`, `product-model` and `item`. Other kinds remain valid. Create separate model and individual IDs only as needed. No implicit owner, mandatory “self” ID, entity per noun or mandatory body. Category membership, tags and physical placement remain independent.

## Occurrences and values

`brain:event` version 1 describes one occurrence on a `record` with required `provenance`. Its data contains `kind` and optionally either `on` (calendar date YYYY-MM-DD) or `at` (RFC 3339 instant with offset). Absence means unknown. Do not substitute registration or observation time, invent midnight or convert a plan, negation or hypothetical into an occurrence. `brain:activity` can coexist on the same ID. Additional event kinds use namespaced IDs and have no inferred aggregation semantics.

| kind | required roles |
|---|---|
| `use` | one or more `brain:instrument` |

See [extensions](extensions/README.md) for additional event kinds and directed roles.

`brain:properties` version 1 requires an entity or event. With [entity context](entity-context.md), existing projects, works and assets also qualify directly. Its `data.values` maps 1–64 namespaced keys to exactly one of these shapes:

- `{"text":"black"}` or `{"boolean":true}`
- `{"number":"6000","unit":"m"}` (use `1` for dimensionless quantities)
- `{"amount":"32000","currency":"JPY"}` (three uppercase ASCII letters)

Text and unit must be nonempty. Use decimal strings without exponents, plus signs or redundant leading zeros. Preserve exact precision. `brain:distance` measures nonnegative metres (`m`) on any event, including namespaced kinds. Preserve unfamiliar keys and units. Do not infer conversions. Use relations for object references. Keep stable descriptive values on the entity. Use a separate claim with evidence for independent, disputed or time-limited assertions, and an experience or decision for opinions or rationale.

## Directed roles

Resolve redirects before checking cardinality, grouping or comparing targets. Count distinct canonical IDs. Graph roles prohibit self-links. Roles are optional and repeatable unless constrained below. Different roles may refer to the same ID. Unknown vocabularies retain Core preservation rules.

| role | source → target |
|---|---|
| `brain:actor` | event → person or organization performing the action |
| `brain:item` | event → affected entity, concept, project, work or asset |
| `brain:instrument` | event → actually used entity, concept, project, work or asset |
| `brain:place` | event → place |
| `brain:candidate` | decision, concept or record → object considered |

## Inline mentions

`brain:mentions` version 1 may annotate an object's own declared primary UTF-8 `text/plain` or `text/markdown`. `data.anchors` is a nonempty array. Each anchor specifies `path`, lowercase `sha256` of the entire original file, nonempty exact `quote`, and `target` matching an outgoing relation after redirect resolution. Optional nonempty `prefix` and `suffix` must match immediately before and after the quote. A specific role suffices. Use `references` for a mere mention. Repeated mentions do not add edges.

Writers MUST verify the file, digest, unique exact match including context and disjoint spans before publishing active anchors. On a changed body, retain unresolved evidence separately where required and remove or revalidate active anchors. Readers MUST suppress unavailable, changed, ambiguous, overlapping or unmappable links without guessing another identity. Preserve readable text and independently valid relations. The reference helper returns half-open Unicode code-point intervals in the raw source. A renderer must independently map them to visible text. Cross-object revision annotations and chapter selectors retain their existing contracts.

## Maintenance and implementations

Reconcile input identity through [Ingestion](ingestion.md). Multiple sources for one confirmed occurrence should contribute evidence to that occurrence. Similar dates, aliases and model names alone do not establish identity. Keep unresolved candidates out of confirmed metrics. A diary can remain the original source for several independently addressable event records. Correct errors by revising their owner and record real changes as new occurrences. Preserve protected originals and independent evidence. Merge only equivalent identities, preserving kind through redirects. Review ambiguous splits individually. Reconcile anchors, relations, ingestion state and indexes atomically.

A reverse map is a disposable projection. Changes to sources, evidence, redirects, access scope and membership can invalidate results even if the focus revision is unchanged. Rebuild or invalidate both old and new destinations. Never rely on a stored backlink array or append usage totals to the entity as independent truth.

See [graph queries](query/graph.md) and [linked graph](linked-graph.md) for optional operations, typed roles, evidence and cross-Brain links.

# Entities, events and neighborhoods — 0.1.0-draft

## Identity and opt-in

A record can say “I bought a black watch.” A later run can identify the same watch. The purchase owns the price and the run owns the distance. Both point to the same individual. A second watch of the same model gets another ID. The first watch's revision need not change as its history grows.

This optional contract uses existing object IDs, profiles and directed `{type,target}` pairs. Writers using the new profiles or interpreting the roles below MUST declare `brain:entity-graph-v1` in `required_features`. The existing `brain:entity` v1 alone does not opt in. Without the feature, legacy relations with matching spellings remain opaque. Before opting in, review any collisions. The conservative comparator refuses silent reinterpretation. Unsupported readers and writers follow [Compatibility](compatibility.md).

Use an existing project, concept, asset or work directly where it already identifies the subject. A new independent entity usually uses `concept` with `brain:entity`. Recommended kinds are `person`, `organization`, `place`, `product-model` and `item`. Other kinds remain valid. Create separate model and individual IDs only as needed. No implicit owner, mandatory “self” ID, entity per noun or mandatory body. Category membership, tags and physical placement remain independent.

## Occurrences and values

`brain:event` version 1 describes one occurrence on a `record` with required `provenance`. Its data contains `kind` and optionally either `on` (calendar date YYYY-MM-DD) or `at` (RFC 3339 instant with offset). Absence means unknown. Do not substitute registration or observation time, invent midnight or convert a plan, negation or hypothetical into an occurrence. `brain:activity` can coexist on the same ID. Additional event kinds use namespaced IDs and have no inferred aggregation semantics.

| kind | required roles |
|---|---|
| `purchase`, `sale`, `transfer`, `failure` | one or more `brain:item` |
| `use` | one or more `brain:instrument` |
| `run` | none. Do not infer the device |

`brain:properties` version 1 requires an entity or event. With [entity context](entity-context.md), existing projects, works and assets also qualify directly. Its `data.values` maps 1–64 namespaced keys to exactly one of these shapes:

- `{"text":"black"}` or `{"boolean":true}`
- `{"number":"6000","unit":"m"}` (use `1` for dimensionless quantities)
- `{"amount":"32000","currency":"JPY"}` (three uppercase ASCII letters)

Text and unit must be nonempty. Use decimal strings without exponents, plus signs or redundant leading zeros. Preserve exact precision. `brain:distance` is a nonnegative quantity in metres (`m`) on a run. `brain:price` is a nonnegative transaction total on a purchase or sale. Never assign a multi-item total to every item. Preserve unfamiliar keys and units. Do not infer conversions. Use relations for object references. Keep stable descriptive values on the entity. Use a separate claim with evidence for independent, disputed or time-limited assertions, and an experience or decision for opinions or rationale.

## Directed roles

Resolve redirects before checking cardinality, grouping or comparing targets. Count distinct canonical IDs. Graph roles prohibit self-links. Roles are optional and repeatable unless constrained below. Different roles may refer to the same ID. Unknown vocabularies retain Core preservation rules.

| role | source → target |
|---|---|
| `brain:instance-of` | individual `item` → at most one `product-model` |
| `brain:manufacturer` | `product-model` → `organization` |
| `brain:actor` | event → person or organization performing the action |
| `brain:item` | event → affected entity, concept, project, work or asset |
| `brain:instrument` | event → actually used entity, concept, project, work or asset |
| `brain:place` | event → place |
| `brain:from`, `brain:to` | purchase, sale or transfer → former or new owner, each at most one person or organization |
| `brain:candidate` | decision, concept or record → object considered |

For either ownership role require exactly one individual `item` via `brain:item`. Parties must differ. Use them only for evidenced changes of ownership. A buyer, user or delivery address does not establish ownership. Record a later handover separately. Preserve a single occurrence for a transaction seen from two perspectives. Ordinary `references` and comparisons never imply use or purchase. Never attribute a model-level event to one of its individuals automatically.

## Inline mentions

`brain:mentions` version 1 may annotate an object's own declared primary UTF-8 `text/plain` or `text/markdown`. `data.anchors` is a nonempty array. Each anchor specifies `path`, lowercase `sha256` of the entire original file, nonempty exact `quote`, and `target` matching an outgoing relation after redirect resolution. Optional nonempty `prefix` and `suffix` must match immediately before and after the quote. A specific role suffices. Use `references` for a mere mention. Repeated mentions do not add edges.

Writers MUST verify the file, digest, unique exact match including context and disjoint spans before publishing active anchors. On a changed body, retain unresolved evidence separately where required and remove or revalidate active anchors. Readers MUST suppress unavailable, changed, ambiguous, overlapping or unmappable links without guessing another identity. Preserve readable text and independently valid relations. The reference helper returns half-open Unicode code-point intervals in the raw source. A renderer must independently map them to visible text. Cross-object revision annotations and chapter selectors retain their existing contracts.

## One-hop read

`neighborhood` is a logical operation over one pinned, authorized snapshot. It imposes no transport, layout, rendering or collection membership. Accept an ID, direction `in`, `out` or `both` (default), optional role and event-kind sets, display zone (default UTC), limit 1–100 (default 20) and an optional cursor.

1. Resolve the focus and report unavailable or stale targets explicitly. Return id, type, title, status and any available summary and entity data. Only active current neighbors participate. Apply authorization at every step, including counts.
2. Group edges by direction and canonical neighbor ID, retain distinct roles in ascending order, and require any requested role and any requested neighbor event kind if specified. An empty filter does not constrain. Return one row per group with id, title, status, direction, roles and optional event data. Do not follow additional hops implicitly.
3. Sort by descending local calendar day, timed events before date-only events that day, then timed events by descending exact instant. Do not shift date-only values. Undated results come last. Break ties by ascending ID then direction. Display order is not evidence of causality.
4. Page after grouping. Bind cursors to snapshot, repository, brain, visibility scope, focus, filters, zone and last position. Reject a mismatch. Return `target`, `items`, `next_cursor` (null at end) and `coverage`. `complete` describes coverage within scope, independent of pagination. Incomplete or unavailable reads must report `partial`, `unavailable` or an explicit error. Never expose inaccessible neighbors or infer absence from a failed read.

Optional usage metrics use the entire authorized active, current neighborhood. Count distinct `run` and `use` IDs directly referencing the focus as `brain:instrument`. Only `confirmed` observations and statements qualify. Report unconfirmed records separately. Sum only measured runs in exact metres, applying any [property evidence](reference-details.md) on the distance. Report measured and total runs, and null distance when none are measured. A missing value is not zero. Never claim ownership from usage. If presenting ownership, show only the last evidenced transfer. Partial, contradictory or unordered evidence cannot establish current ownership.

## Maintenance and implementations

Reconcile input identity through [Ingestion](ingestion.md). Multiple sources for one confirmed occurrence should contribute evidence to that occurrence. Similar dates, aliases and model names alone do not establish identity. Keep unresolved candidates out of confirmed metrics. A diary can remain the original source for several independently addressable event records. Correct errors by revising their owner and record real changes as new occurrences. Preserve protected originals and independent evidence. Merge only equivalent identities, preserving kind through redirects. Review ambiguous splits individually. Reconcile anchors, relations, ingestion state and indexes atomically.

A reverse map is a disposable projection. Changes to sources, evidence, redirects, access scope and membership can invalidate results even if the focus revision is unchanged. Rebuild or invalidate both old and new destinations. Never rely on a stored backlink array or append usage totals to the entity as independent truth.

The local [reference reader](../tools/neighborhood.py) expects a fully authorized, publisher-validated immutable bundle. The caller supplies access isolation. It builds adjacency once from the checked flat index or by reading object headers in flat or paged storage. Missing required data raises an error. The optional usage calculation, edge inspection and [subject details](reference-details.md) read canonical information beyond indexed metadata. It implements no automatic identity matching, authorization, ownership inference or interface. See the [synthetic example](../examples/entity-graph) and [tests](../conformance/tests/test_entity_graph.py).

See [Linked graph](linked-graph.md) for additional roles, per-edge evidence and usage constraints, bounded traversal and cross-Brain references.

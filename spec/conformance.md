# Conformance — 0.1.0-draft

Declare exact spec revision, profiles, supported features/media/views and evidence. Profiles are independent.

| Profile | Required contract |
|---|---|
| Reader | Version, stable ID resolution, active listing, basic search, visibility boundary, text or safe metadata fallback, report unsupported/partial/reduced coverage |
| Writer | Preserve IDs, revisions, unknown optional extensions and canonical content; validate paths/references; reject unknown required features; atomic publication |
| Maintainer | Writer plus policy, reconciliation, impact review, staged changes, expected revision/protection checks, defer unknown loss, actual outcome evidence |

Graph, timeline, bookshelf, table, chart, map, gallery and page rendering are optional capabilities; list them and implement fallback when unsupported. A page can fall back to an ordered list of section links. No AI algorithm or UI layout is prescribed. Shared cases in conformance/cases.json describe language-neutral mutations of the synthetic fixture and expected validation outcomes. Python is a limited reference runner, not a profile certificate. Authorization, semantic preservation, factual correctness and actual atomicity need separate evidence.

[Extended views](extensions/views.md) and semantic profiles are optional reader capabilities; declare supported names and versions. Writers preserve unknown third-party profiles. Maintainers using ingestion state apply its atomic cursor and retry contract. conformance/view-cases.json provides expected metric and UTC rollup results; passing these cases does not certify rendering or source authorization.

Named projections and portable indexes are optional capabilities. A writer publishing an index must verify its complete exact projection of canonical objects. A reader using an index verifies hashes and coverage and reports fallback/partial results; network reuse and authorization need separate evidence. Reference tests cover shard generation, stale entries, corruption, incremental reuse candidates, named projections and entry references, not actual network request counts.

[Compatibility](compatibility.md) specifies conservative preservation and fallback behavior. Reference comparison checks existing opaque optional values and unknown relations at the same identity, but does not establish hidden-reference or unlisted-file preservation.

Taxonomy support is declared with `brain:taxonomy-v1`. Reference checks validate category identity, hierarchy, classification references, feature declarations and named projection membership. The comparator conservatively rejects category identity removal or conversion to a non-category, including existing category redirects. Semantic equivalence of merged categories and actual authorization are not mechanically certified.

Optional rendering, geographic segmentation, local calendar arithmetic, catalogs and tag vocabularies do not require bundle-wide feature flags. An implementation MUST honor the complete semantics of a result it claims to support, including every parameter. Otherwise report the affected result as unsupported. Unknown manifest required_features still follow Compatibility. `conformance/catalog-cases.json` exercises identical results across canonical, global-index and catalog access.

## Capability dependencies and evidence

Declare the operations implemented under each role. The following dependencies are cumulative when a capability is claimed. Supporting one optional capability does not imply support for the others.

| Claim | Required semantics | Minimum observable evidence |
|---|---|---|
| Any role | Core, Storage, Compatibility, applicable lifecycle and visibility rules | ID and redirect resolution, explicit unsupported features, no fabricated empty results |
| Read a projection or view | Projection or view contract, relevant profiles, derivation freshness, taxonomy when used | Same scope, order, nulls, groups and stale markers across supported access paths |
| Read pages | Paging and every other required feature on the snapshot | Identify a live and retired ID, verify bytes, reject corrupt paths, reproduce a requested slice |
| Publish a snapshot | Writer rules and every binding emitted | Round-trip opaque values, verify complete coverage, reject invalid references and stale materializations |
| Maintain or migrate | Writer plus applicable maintenance, ingestion, compaction and migration rules | Preserve retries, protected units and identity, record decisions requiring separate review |

The Python tests generate synthetic multi-level trees. An independent Node.js probe reads a mapped ID by hash and seeks an ordered catalog row by count, checking byte identities. This exercises two cross-language reads. It does not certify a complete Reader or Writer. The optional scale experiment measures distinct local file sizes and new directory pages. It does not measure network latency, device performance or total repository growth.

Declare [domain extensions](extensions/README.md), [graph queries](query/graph.md), mention resolution and running metrics separately. Validate feature dependencies, reject undeclared use, and compare results across flat, indexed and paged storage.

Report [linked graph](linked-graph.md) support separately for roles, evidence, traversal, window reads, external link validation and external resolution. Exercise the synthetic linked-graph and linked-catalog examples. The optional `python conformance/graph_index_scale.py` probes synthetic indexes on local storage. It measures neither network nor device performance.

Report support for [web links and property evidence](reference-details.md) separately. Exercise the reference-details fixture across flat, indexed and paged reads. Reject undeclared use, orphan evidence, invalid source references and invalid verification times.

Report [entity context](entity-context.md) validation and support for section and actor filters separately. Exercise the [synthetic example](../examples/entity-context) across flat, indexed and paged storage. Check independent purchase and configuration counts, preservation of unknown quantities, exclusion of other buyers and rejection of duplicates after redirect resolution.

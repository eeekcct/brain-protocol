# Entry points and projections — 0.1.0-draft

## Entry points

The manifest MAY provide ordered `entry_points` with a unique stable id, label and target object ID. An optional view OR projection selects a stable local ID in a target collection; both cannot be specified together. Resolve the target through redirects before validation. A plain target may reference any live object. Existing home remains the ordered default page/collection list, independent of entry_points. A collection's optional default_view must identify one of its declared stable view IDs; without it, use the first declared view or safe list fallback. Absent entry_points permits discovery from home and ordinary search. A declared empty list has no suggested entries.

Entry points serve humans, AI and tools. A projection entry points to structured results; a reader may use a compatible view or a safe table/list representation. No icons, tab limits, menu placement, colors, device preferences or executable configuration are part of the contract. An entry does not confer authorization or force eager fetching. Readers may adapt placement and keep personal overrides separately. Overrides are scoped by repository/brain identity and stable entry/object/view IDs, not path or label. Do not silently retarget a missing override.

A writer or maintainer checks references on every publication and reconciles entries, default views, projections and page sections when reorganizing or pruning knowledge. Preserve entry IDs across meaning-preserving rename or redirect; allocate a new ID for a distinct destination meaning. Do not use entry points to bypass active-status and visibility rules: explicit archived/superseded targets must disclose status.

## Collection query

Extend the existing query with optional tags_any (nonempty array, at least one tag must match) and tags_none (none may match). All predicates intersect; an absent predicate has no restriction. Empty tags_none excludes nothing. Keep existing redirect, active default, sort and missing-value semantics. Unknown or unauthorized data does not establish absence. No arbitrary expressions, remote joins, implicit external fetches or scripts.

## Named projections

Optional collection.data.projections contains uniquely identified, bounded definitions local to that collection. This is a declarative data result, not a stored copy or a visual layout. A consumer may resolve a named projection without rendering or choosing a view. All use the collection's authorized snapshot and query scope; dataset projections refer to a dataset included by that query. Unknown/unsupported projection behavior is explicit, not a fabricated result.

| kind | definition | output |
|---|---|---|
| objects | optional select, sort, group_by, limit | ordered projected objects, matched/returned counts, stale IDs, optional groups |
| metric | dataset, field, operation | scalar with count, unit and rows |
| rollup | dataset, aggregate | Calendar buckets in the declared zone with counts and missing_time |

Object projection runs query selection, sorting, limit, then grouping and field selection. A projection sort overrides query.sort; when neither is declared, order by ascending ID. Sort semantics follow Presentation (code point or instant, missing last, ties by ID). Limit is global before grouping, 1–10000 if declared; it does not imply completeness. Default selection is title/type/status/revision. Each returned item always has id; selected missing fields are null except classifications, which is [] for no recorded assignments. The supported select fields are the schema whitelist, with shelf denoting work.data.shelf only. Do not use arbitrary JSON paths as expressions. Group_by is type, status, shelf or category. Groups contain key (string or null) and the ordered IDs of their members; group keys are code-point ascending, null last. Do not duplicate objects in items. Category groups may overlap as specified in [Taxonomy](taxonomy.md). Output includes kind, source (collection ID and revision), matched (before limit), returned, items, stale_ids and optional groups. stale_ids labels returned objects whose derivation is stale; a derived collection itself must be current. Output is scoped to the authorized snapshot, not merely the collection revision. A partial authorized result must disclose coverage; counts must not expose forbidden items.

Metric and rollup use the exact [Aggregate queries](query/aggregates.md) arithmetic, units, declared timezone rules, limits and missingness contract. Independent output kind is metric or rollup; source identifies the canonical dataset and revision. This draft supports one aggregate per definition; multiple definitions may reuse the same dataset bytes.

## Views and materialization

list/summary/bookshelf views may reference an objects projection instead of independently grouping or ordering it; a bookshelf renders only work items. The selected IDs and their order/grouping constrain the view. The projection select controls structured result fields, not authorization: a renderer may load additional authorized display metadata for those IDs. metric and rollup-chart may reference a compatible metric/rollup projection instead of specifying dataset/field/aggregate inline. Do not supply both. Existing inline definitions remain valid. A referenced projection does not impose visual styling. An unsupported projection/view must disclose that it is unsupported, and may fall back to an ordinary authorized collection list (not present that list as the projection result).

For heavy computations, publish an explicit derived dataset with [Derivation](derivation.md) provenance and retained coverage, or cache the ephemeral result in the adapter. Any reusable cached result requires identity of the exact projection definition, its full dependency and query membership snapshot (including additions/removals), and authorized scope. Collection revision alone is insufficient. Never silently substitute a precomputed result whose equivalence, dependencies or coverage are unknown. Typed precomputed datasets remain usable directly; a generic automatic materialization/cache substitution protocol, arbitrary pipeline and joins are deferred. No schedule, executable function, HTTP endpoint or viewer-specific configuration is introduced.

The reference resolver supports standalone named object/metric/rollup projections, and expansion of projection-backed list/summary/bookshelf (data result only) and metric/rollup-chart views. It does not render or implement production authorization.

[Taxonomy](taxonomy.md) adds category predicates, descendant selection, classification field projection and overlapping category groups. Other group kinds retain their disjoint semantics.

An objects projection can be published as an optional [catalog](index.md#optional-projection-catalogs) even if no view references it. Views consuming the same projection share its result. A view filter applies after the projection limit and MUST preserve the original coverage disclosure.

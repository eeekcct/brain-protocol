# Classification and taxonomy — 0.1.0-draft

## 1. Separate dimensions

Core object type describes the nature of knowledge, not its subject. Profiles add structured semantics, media types describe encoding, tags are free labels, relations describe connections, and collections define query membership. None requires a fixed global ontology. A subject or purpose classification is optional and brain-owned. Do not create a core type for each domain; do not force arbitrary knowledge into a predetermined taxonomy.

A category is an ordinary concept object with `profiles["brain:taxonomy"] = {"version":1,"data":{"kind":"category"}}`. Use its stable object ID, title, aliases, summary and provenance. Empty legacy taxonomy profiles on concepts or collections remain descriptive and do not define categories. A category marker on any non-concept is invalid. Categories may have the same titles or aliases; neither is an identity or proof of equivalence. Keep classification meaning distinct from physical paths and from UI icons, colors or navigation.

## 2. Hierarchy and direct assignments

A category's existing `part_of` relations describe broader categories, with zero or multiple parents. Resolve redirects first. All such parent targets must be category concepts. The graph is a directed acyclic graph, not a mandatory tree; roots need no parent. Self-links and cycles are invalid. Other relation kinds retain their original meanings.

An ordinary non-redirect, non-category object MAY declare `classifications`, a nonempty list of up to 100 unique category IDs. Omission means no recorded direct assignments, not evidence that no category could apply. Resolve through direct redirects and deduplicate canonical category IDs; unknown, tombstoned or non-category targets are invalid. A category itself uses the hierarchy rather than classifications. No automatic assignment to an ancestor is stored. A reader may display one object in multiple category groups without duplicating canonical content.

A category's status is independent of membership. Archived/superseded categories remain valid explicit references; disclose status, do not silently remove members or replace categories. Ordinary active-only object filtering still applies to result objects. Use a stable ID redirect only for a genuinely equivalent merged category. A category can be renamed, moved in the hierarchy or reclassified without changing its ID. A merged category redirect retains category identity in later snapshots, even if no current object refers to it. Flatten it to the final canonical category after subsequent equivalent merges; never reuse the alias as an unrelated object or resurrect it as a separate category in ordinary maintenance. Ambiguous splits require review and explicit member/query reassignment rather than a multi-target redirect.

## 3. Query and projection

A collection query MAY add `categories_all`, `categories_any`, and `categories_none`. All/any require nonempty lists; none may be empty. Each is a unique list of at most 100 category IDs, normalized to canonical IDs. All predicates intersect with the existing type, ID, tags and status predicates. For each category, matching means the object has that direct assignment; if `include_descendants=true`, a direct assignment to that category or any reachable descendant matches. The default is false; the option requires at least one category predicate. Negation excludes only recorded matching assignments, not all conceivable subject matter. Do not infer membership from text, labels, folder names, aliases, or an object's general part_of relation.

A named objects projection may select `classifications` (sorted deduplicated canonical direct IDs, or [] when none recorded). It may group by `category`: group each returned object under each recorded direct category, or under null if there are no recorded assignments. This grouping is independent of ancestor query expansion; it does not fabricate assignments. Items and matched/returned counts remain unique; an object can occur in multiple groups. The sum of group sizes may exceed returned. Group keys are canonical IDs, code-point sorted with null last; members preserve result order. Use authorized titles/status only at display time.

Unsupported, inaccessible or incomplete category metadata must not be interpreted as a negative match or a complete unclassified group. Never disclose unauthorized categories or memberships/counts. A reader that cannot establish complete authorized query scope must report partial/unavailable results, following Compatibility. This is not a cross-brain taxonomy or a description of permissions.

## 4. Capability and index

Any snapshot using explicit category nodes, classifications, category query options or category projection options MUST declare `brain:taxonomy-v1` in manifest required_features. Older readers must not silently ignore membership predicates. Implementations supporting this feature understand category semantics for queries/projections or explicitly decline the affected result; writers without support must refuse semantic writes. Legacy descriptive taxonomy profiles alone do not require the feature.

The existing optional index contains classifications and only the explicit category profile marker. Derive hierarchy from indexed part_of relations and existing object metadata. No new path, per-category fetch, recursive tree listing or persistent transitive closure is required. Preserve authorization boundaries. The reference resolver builds an adjacency graph and direct-member map once per resolution and computes candidate IDs once per category query; it does not recursively fetch object bodies or materialize every ancestor pair. Resource limits still apply. Reference validation is local and may scan canonical metadata; it is not a production network client.

## 5. Maintenance

Classification is an evolving interpretation. Preserve original records/assets and stable IDs, permit no recorded classification, and distinguish an uncertain assignment from verified facts. A maintainer may use provenance and rationale in ordinary knowledge/plan records, must reconcile references to category IDs, queries, entry points, and regenerated indexes together before atomic publication. Do not delete knowledge because a label, category or collection becomes obsolete. The conservative comparator refuses removal or conversion of an existing category identity unless it remains a category or redirects to a category; existing category redirects must remain category redirects. An explicitly reviewed migration/erasure is separate. A merge still needs semantic review, particularly for ambiguous labels and inherited membership. No automatic classification algorithm or mandatory review cadence beyond Maintenance is specified.

See [Compatibility](compatibility.md), [Profiles](profiles.md), [Projections](projections.md) and [Index](index.md).

# Semantic profiles — 0.1.0-draft

Object type identifies the primary meaning; semantic profiles describe additional structured meaning, media types describe bytes, and views describe presentation. These dimensions MUST NOT be conflated. A record of a trip and its geographic dataset need not use the same object type. Profiles do not authorize collection, deletion or access.

An optional object `profiles` maps namespaced IDs to {version, data}. IDs use the namespace:name grammar in the schema. The brain namespace is reserved. Known profiles use version 1 except `brain:model-3d` which uses version 2; unsupported versions of known profiles require an explicit version upgrade to this draft. Unknown third-party profiles MUST be preserved by writers; readers MAY ignore them and use the core type and safe fallback. Multiple profiles can coexist; the base type still governs required fields. Unknown profile fields are not an execution mechanism.

| Profile (brain namespace) | Allowed type | Data and semantics |
|---|---|---|
| question | record, concept | state open/investigating/resolved; resolved requires resolution object; asking does not prove understanding |
| procedure | concept, work | ordered steps with unique stable IDs, titles and instructions; optional requirements |
| blueprint | concept, project | [Design intent, components, connections, specifications and pinned resources](extensions/blueprint.md) |
| fabrication | concept, project | [Production documents and assembly plan](extensions/fabrication.md) alongside blueprint |
| fabrication-run | record | [Independent reconstruction attempt](extensions/fabrication.md) alongside recipe-run |
| recipe | concept, work | [Reproduction plan](extensions/recipes.md) alongside procedure |
| recipe-run | record | [One attempt and its observations](extensions/recipes.md) |
| model-3d (v2) | asset | [GLB, parts, materials and variants](extensions/scene-3d.md) |
| scene-3d | asset | [Model and scene placements](extensions/scene-3d.md) |
| entity | record, concept | kind (e.g. place or organization), not a claim of verified identity |
| event | record | [Occurrence](entity-graph.md) with kind, optional on or at, and required object provenance |
| properties | record, concept, plus project, work, asset with [entity context](entity-context.md) | typed values belonging to an entity, event or eligible Core subject |
| web-links | any live type | [Web destinations by purpose and optional check times](reference-details.md) |
| property-evidence | record, concept, plus project, work, asset with [entity context](entity-context.md) | [Sources, conditions and verification by property key](reference-details.md) |
| external-links | any live type | [Pinned cross-Brain references](linked-graph.md) |
| mentions | any live type | anchor outgoing relations in the object's own primary text |
| annotation | record | target object, exact revision, declared text path, nonempty exact quote, optional prefix/suffix |
| workflow | project, record, concept | state label; separate from archival status |
| time-series | dataset | time_field must be a datetime column |
| measurement | dataset | value_field must be numeric and have a unit |
| geo-spatial | dataset | numeric latitude and longitude columns in degree, WGS84 |
| activity | record | kind label, not domain-specific storage |
| taxonomy | concept, collection | tags, aliases and part_of relations; do not merge ambiguous terms |

Annotation selectors are anchored to the declared revision and path. Match exact quote and any supplied context without silently selecting one of multiple matches. An absent historical revision, changed text, ambiguous anchor or unavailable authorized body produces an unresolved annotation, not a guessed highlight. Do not send quote or content to external services implicitly. This is a small text-quote subset inspired by Web Annotation; other selector kinds are future work.

An explicit `brain:taxonomy` profile with `data.kind=category` on a concept identifies a category node. Existing empty taxonomy profiles retain their descriptive meaning; see [Taxonomy](taxonomy.md).

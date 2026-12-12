# Presentation — 0.1.0-draft

## 1. Reader contract

Discover objects through the manifest and index metadata first. Bodies and attachments should load on demand. Interpret titles, summaries, types, tags, aliases, states, relations, provenance and timestamps consistently. Basic listing, identity resolution and content/attachment fallback are mandatory. Unauthorized information must not appear in indexes, searches or caches. Ordinary lists include active objects; archived and superseded items require explicit selection. Hide redirects from normal lists and resolve old links to canonical objects. Tombstones indicate deleted objects. Search indexes are derived data, not canonical knowledge.

## 2. Collections

A collection's `data` has `query` and `views`. Query combines type, tags_all, status and ids with AND. Within type/status/ids arrays use OR; tags_all requires all tags. Default status is active. Exclude the collection itself and redirects. Resolve explicit IDs through redirects and deduplicate by canonical ID before intersecting other predicates. Unknown or tombstoned IDs are invalid references. Sort by title, created_at, updated_at, observed_at or valid_from, ascending or descending; break ties by ascending ID and place missing values last. String ordering is Unicode code-point order, timestamps use actual time. An omitted query selects ordinary active objects. Do not execute SQL, JavaScript or arbitrary code.

| View kind | Meaning |
|---|---|
| list | Generic list; mandatory fallback |
| graph | Selected objects and authorized relations |
| timeline | Objects with the specified time field |
| bookshelf | Works only; preserve edition and chapter order |
| table | Typed dataset rows and columns |
| chart | Dataset x/y columns with units |
| map | WGS84 latitude/longitude point coordinates; use route for paths |
| gallery | Image assets and image covers or attachments |

Views are ordered `{kind,label,...}` entries with optional stable `id`, unique within the collection. Table/chart/map specify a dataset ID; chart specifies x/y; map specifies latitude/longitude; the dataset must be included by the collection query. Timeline specifies date_field and optional history_of (subject ID); follow [Compaction](compaction.md) coverage rules. Unsupported views fall back to a list with a reason. Presentation hints do not prescribe layouts, colors, navigation or particular application identifiers.

## 3. Works and reading

Work data contains optional shelf and ordered editions. Editions contain id/title/chapters; each chapter contains id/title/object. Chapters reference text-bearing objects. Edition IDs are unique within a work, chapter IDs within an edition. Never substitute another edition silently. Chapter content of completed editions is immutable. Allocate new edition and changed chapter IDs for revisions; unchanged chapters can be shared. The file binding does not require restoration of previous revisions, so do not depend exclusively on Git history for completed editions. Covers use content role=cover. Reading position is reader-owned user data, not canonical brain content. Suggested key: brain, work, edition, chapter, chapter revision, paragraph hash plus occurrence and heading. Explain fallback when restoration fails; never fabricate unavailable text.

## 4. Datasets

UTF-8 CSV with headers is the initial binding. `data.path` references declared CSV content. Columns have name/type (`string`, `number`, `integer`, `boolean`, `datetime`) and optional unit. Empty cells mean null. Header order matches columns. Booleans use true/false; numbers are finite; datetimes carry offsets. Chart y and map coordinates are numeric; map coordinate units are degree. Missing and out-of-range points are not plotted. Do not execute spreadsheet formulas. Disclose partial loading and limits. Images, PDF, audio and 3D formats can be declared with media_type, but rendering is not standardized in this draft.

## 5. Shared search

Basic search covers title, aliases, tags, summary, type and ID. Full text, heading indexing, morphology and embeddings are extensions. Disclose search coverage; unavailable or unsupported data is not a definitive no-match result. Derive links, backlinks, sources and editions from shared data. Switch indexes atomically with snapshots. MCP and HTTP are future adapters.

## 6. Composite pages

A page has `data.sections` (1–100 ordered entries), each with a unique stable `id`, `label` and either `object` (non-page, non-collection object shown in detail) or `collection` and `view` (stable view ID). Resolve redirects before type checking. Nested pages are not supported. A section references content rather than duplicating it. Optional manifest `home` lists page/collection IDs in order; resolve and deduplicate canonical IDs. When absent, expose active pages/collections alongside ordinary search. Layout is reader-owned. Unsupported sections fall back to safe links/list/metadata with a reason; distinguish empty, unavailable, partial and reduced coverage. Authorization applies to each section.

See [Extended views](views.md) for additional view kinds and deterministic metrics/UTC rollups. [Derivation and projection](derivation.md) describes overview, standard and full access. Precomputed typed datasets remain supported.

[Entry points and projections](projections.md) extends collection queries, named data projections and optional default views and entry points. Presentation remains independent of device navigation.

Distinguish missing, unsupported, invalid, partial and empty results as defined in [Compatibility](compatibility.md); an authorized file browser may expose unlisted files separately.

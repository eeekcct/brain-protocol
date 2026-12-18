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

### Topic lists and directories (informative)

A category answers “what is this about?”. A collection answers “what belongs on this list?”. A field guide, an instrument, and its purchase can all share the same category. Put the guide in the topic list, keep the instrument in a searchable directory, and link the purchase to the instrument. The guide can reference the instrument and a collection of observations. A reader can offer these links beside the guide without recursively expanding them into its parent list.

For example, in a Brain using [taxonomy](taxonomy.md), intersect a category with an explicit selection:

```json
{"categories_all":["fieldwork"],"ids":["guide","survey-project"]}
```

For a growing list use a positive local tag predicate or an appropriate type predicate instead. Keep a separate query for directory members. A concept can be an article or an entity, so type alone may be insufficient. Keep named views, projections, and their catalogs consistent with the query. A reader-side global entity filter would break intentional directories.

Use ordinary direct references for navigation. Preserve direction and qualifications when displaying [typed roles](linked-graph.md). A mention does not establish actual use or ownership. Before publishing, compare the old and new results by canonical ID, check paths from entry points to displaced records and keep original classifications, sources, and links. These are authoring examples using existing fields, with no reserved tag names or new feature flag.

## 3. Works and reading

A work has an optional shelf and ordered editions. Each edition has id, title and ordered chapters. Edition IDs are unique per work and chapter IDs per edition. A chapter MUST have id, title and exactly one target. Both forms may occur in the same edition.

- `object` resolves through redirects to an object declaring primary text. Use it for independently referenced or shared records.
- `path` requires `brain:local-chapters-v1` in manifest `required_features`. Match exactly one content declaration on the work with role `chapter` and a `text/*` media type. Apply [storage](storage.md) path rules and never target `object.json`. Only a work may declare chapter files, and each MUST be used by at least one local chapter. Local chapter files use the byte ranges below.

### Packing local chapters

A local chapter MUST declare `path`, zero-based byte `offset` and positive byte `length`. Its work content descriptor MUST carry exact `size` (1–524288 bytes) and lowercase `sha256` of the entire file. These descriptor fields are specific to role `chapter`. A file can contain several consecutive chapters of one media type. Concatenate their original UTF-8 bytes with no separators, re-encoding or newline normalization. Even a single chapter uses an explicit range. For example, `{"id":"clock","title":"Clock","path":"chapters/dawn.md","offset":61,"length":43}` selects bytes 61 through 103.

Every range MUST be in bounds and separately decodable as UTF-8. Across all editions, distinct ranges for one file MUST cover it exactly once, without gaps or overlaps. An identical range may be shared. The edition array determines reading order. Verify the selected work and the complete file's size and digest before slicing. Render only the selected range. A file may be reused for adjacent reads within the same authorized snapshot. Drop cached bytes on revocation or snapshot change. Never pack material with different access or retention requirements together.

For bulk ingestion prefer bounded multi-chapter files. The reference `pack_chapters` targets 128 KiB and starts a new file before a whole chapter would exceed the target. A larger chapter up to 512 KiB gets its own file. Beyond that, explicitly subdivide before registration or keep an independent record. The helper rejects oversized input and never truncates it. Reuse unchanged ranges when adding an edition and pack new material separately. Repacking a registered edition requires reviewed migration.

Every registered edition is protected. Preserve the relative order of existing editions when adding a new one. Keep its ordered chapter descriptors and bytes unchanged. A new edition may add new chapter files with an increased work revision. Allocate new edition and changed chapter IDs and fresh paths for changed text. Unchanged chapters can share files. Keep all required bytes in the snapshot. Do not rely on repository history or silently substitute another edition. Covers use role `cover`.

Reading positions belong to the reader. Key them by brain, work, edition and chapter IDs plus a paragraph hash, occurrence and heading as appropriate. Check the target object and revision for external chapters or the declared path and verified body identity for local ones. A tag edit alone need not lose a position. Explain failed restoration and unavailable text.

### Example tag vocabulary for works (informative)

The optional work tag convention uses `source-work:<title>` for each original work and `lead:<name>` for each principal character. For example, `["source-work:North Pier","source-work:The Clock","lead:Lin","lead:Rei","short story"]`. Split only at the first ASCII colon. Prefixes are case-sensitive. Empty or whitespace-padded values and other tags remain ordinary tags. Preserve literal tags and order. These are display labels, with no implied object identity, pairing between arrays, or user preference. Omission means unrecorded. Use evidence for each label and leave uncertain roles unset.

Consumers may recognize these labels or treat them as ordinary tags. The protocol reserves no tag prefixes and prescribes no placement. Use indexed tags or select `tags` in an objects projection. Existing exact tag predicates apply unchanged, e.g. `{"type":["work"],"tags_all":["source-work:North Pier","lead:Lin"]}`. No extra chapter reads, category objects or required feature are needed for tags. See the [synthetic example](../examples/bookshelf).

## 4. Datasets

UTF-8 CSV with headers is the initial binding. For a single file, `data.path` references declared CSV content. Columns have name/type (`string`, `number`, `integer`, `boolean`, `datetime`) and optional unit. Empty cells mean null. Header order matches columns. Column names MUST be unique. Integer cells use ASCII `[+-]?[0-9]+`. Number cells use a signed or unsigned decimal with at least one ASCII digit, an optional decimal point and an optional exponent (`[eE][+-]?[0-9]+`). Match the entire cell without trimming or digit separators. Booleans use true/false; numbers are finite; datetimes carry offsets. Chart y and map coordinates are numeric; map coordinate units are degree. Missing and out-of-range points are not plotted. Do not execute spreadsheet formulas. Disclose partial loading and limits. Images, PDF, audio and 3D formats can be declared with media_type, but rendering is not standardized in this draft.

### Appendable datasets

A dataset MUST choose one CSV binding. A single file uses `data.path`. An appendable dataset uses a nonempty ordered `data.parts` array and declares `brain:dataset-parts-v1` in manifest required_features. All parts share the same columns, units, access and retention. Each part has a distinct object-relative path declared as primary text/csv content, exact byte size, lowercase SHA-256 and a count `rows` of logical records excluding its own header. Count quoted multi-line cells using CSV rules. Counts and their sum must be nonnegative safe integers.

Read records in parts order, then in file order. Every part repeats the exact column names in the same order. A file boundary has no effect on sort ties, route breaks, missing values, aggregations or calendar intervals. Repeated measurements remain distinct. Apply [ingestion](ingestion.md) deduplication to input identities before appending. The writer MUST verify every declaration, header, type, size, digest and count before publishing the dataset and ingestion state together.

Ordinary appends preserve the complete old descriptor prefix, files and column definitions. Add new primary CSV files at fresh paths, advance the dataset revision and reconcile indexes. Existing single-file data can become the first part without rewriting the file when its path, primary declaration, bytes and columns remain unchanged. Do not repurpose old attachments. Reordering, rewriting, removing or changing units requires a separate reviewed migration or a new dataset with explicit derivation. Batch related rows by ingestion period or byte budget. Neither a row nor a file boundary requires a new object ID.

### Table windows

Readers MAY use counts from a pinned, publisher-validated snapshot to fetch only parts intersecting a requested window. Check the selected canonical metadata and verify the entire selected parts before returning the result. Never skip a required part on error. An aggregate or route requires its complete input. Offsets are zero-based logical row positions within that snapshot and have no durable meaning across snapshots.

The reference table result contains source ID and revision, columns, offset, total, items and next_offset (null at end). Values preserve CSV text with null for missing cells. The reference default is 100 rows with a maximum request of 10,000. An unindexed bundle still incurs full validation. This window contract does not define a transport or a UI.

## 5. Shared search

Basic search covers title, aliases, tags, summary, type and ID. Full text, heading indexing, morphology and embeddings are extensions. Disclose search coverage; unavailable or unsupported data is not a definitive no-match result. Derive links, backlinks, sources and editions from shared data. Switch indexes atomically with snapshots. MCP and HTTP are future adapters.

## 6. Composite pages

A page has `data.sections` (1–100 ordered entries), each with a unique stable `id`, `label` and either `object` (non-page, non-collection object shown in detail) or `collection` and `view` (stable view ID). Resolve redirects before type checking. Nested pages are not supported. A section references content rather than duplicating it. Optional manifest `home` lists page/collection IDs in order; resolve and deduplicate canonical IDs. When absent, expose active pages/collections alongside ordinary search. Layout is reader-owned. Unsupported sections fall back to safe links/list/metadata with a reason; distinguish empty, unavailable, partial and reduced coverage. Authorization applies to each section.

See [Extended views](views.md) for additional view kinds and deterministic metrics and calendar rollups. [Derivation and projection](derivation.md) describes overview, standard and full access. Precomputed typed datasets remain supported.

[Entry points and projections](projections.md) extends collection queries, named data projections and optional default views and entry points. Presentation remains independent of device navigation.

Distinguish missing, unsupported, invalid, partial and empty results as defined in [Compatibility](compatibility.md); an authorized file browser may expose unlisted files separately.

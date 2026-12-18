# Presentation — 0.1.0-draft

## 1. Reader contract

Discover objects through the manifest and index metadata first. Bodies and attachments should load on demand. Interpret titles, summaries, types, tags, aliases, states, relations, provenance and timestamps consistently. Basic listing, identity resolution and content/attachment fallback are mandatory. Unauthorized information must not appear in indexes, searches or caches. Ordinary lists include active objects; archived and superseded items require explicit selection. Hide redirects from normal lists and resolve old links to canonical objects. Tombstones indicate deleted objects. Search indexes are derived data, not canonical knowledge.

## 2. Collections

A collection's `data` has `query` and `views`. Query combines type, tags_all, status and ids with AND. Within type/status/ids arrays use OR; tags_all requires all tags. Default status is active. Exclude the collection itself and redirects. Resolve explicit IDs through redirects and deduplicate by canonical ID before intersecting other predicates. Unknown or tombstoned IDs are invalid references. Sort by title, created_at, updated_at, observed_at or valid_from, ascending or descending; break ties by ascending ID and place missing values last. String ordering is Unicode code-point order, timestamps use actual time. An omitted query selects ordinary active objects. Do not execute SQL, JavaScript or arbitrary code.

Collections declare ordered views. A basic list is the required fallback. See [optional views](extensions/views.md) for the input contracts.

## 3. Works and reading

See [publishing](extensions/publishing.md) for work, edition and chapter identity and byte ranges.

## 4. Datasets

UTF-8 CSV with headers is the initial binding. For a single file, `data.path` references declared CSV content. Columns have name/type (`string`, `number`, `integer`, `boolean`, `datetime`) and optional unit. Empty cells mean null. Header order matches columns. Column names MUST be unique. Integer cells use ASCII `[+-]?[0-9]+`. Number cells use a signed or unsigned decimal with at least one ASCII digit, an optional decimal point and an optional exponent (`[eE][+-]?[0-9]+`). Match the entire cell without trimming or digit separators. Booleans use true/false; numbers are finite; datetimes carry offsets. Chart y and map coordinates are numeric; map coordinate units are degree. Missing and out-of-range points are not plotted. Do not execute spreadsheet formulas. Disclose partial loading and limits. Images, PDF, audio and 3D formats can be declared with media_type, but rendering is not standardized in this draft.

### Appendable datasets

A dataset MUST choose one CSV binding. A single file uses `data.path`. An appendable dataset uses a nonempty ordered `data.parts` array and declares `brain:dataset-parts-v1` in manifest required_features. All parts share the same columns, units, access and retention. Each part has a distinct object-relative path declared as primary text/csv content, exact byte size, lowercase SHA-256 and a count `rows` of logical records excluding its own header. Count quoted multi-line cells using CSV rules. Counts and their sum must be nonnegative safe integers.

Read records in parts order, then in file order. Every part repeats the exact column names in the same order. A file boundary has no effect on sort ties, route breaks, missing values, aggregations or calendar intervals. Repeated measurements remain distinct. Apply [ingestion](ingestion.md) deduplication to input identities before appending. The writer MUST verify every declaration, header, type, size, digest and count before publishing the dataset and ingestion state together.

Ordinary appends preserve the complete old descriptor prefix, files and column definitions. Add new primary CSV files at fresh paths, advance the dataset revision and reconcile indexes. Existing single-file data can become the first part without rewriting the file when its path, primary declaration, bytes and columns remain unchanged. Do not repurpose old attachments. Reordering, rewriting, removing or changing units requires a separate reviewed migration or a new dataset with explicit derivation. Batch related rows by ingestion period or byte budget. Neither a row nor a file boundary requires a new object ID.

### Table windows

Readers MAY use counts from a pinned, publisher-validated snapshot to fetch only parts intersecting a requested window. Check the selected canonical metadata and verify the entire selected parts before returning the result. Never skip a required part on error. An aggregate or route requires its complete input. Offsets are zero-based logical row positions within that snapshot and have no durable meaning across snapshots.

The reference table result contains source ID and revision, columns, offset, total, items and next_offset (null at end). Values preserve CSV text with null for missing cells.

## 5. Shared search

Basic search covers title, aliases, tags, summary, type and ID. Full text, heading indexing, morphology and embeddings are extensions. Disclose search coverage; unavailable or unsupported data is not a definitive no-match result. Derive links, backlinks, sources and editions from shared data. Switch indexes atomically with snapshots. MCP and HTTP are future adapters.

## 6. Composite pages

A page has `data.sections` (1–100 ordered entries), each with a unique stable `id`, `label` and either `object` (non-page, non-collection object shown in detail) or `collection` and `view` (stable view ID). Resolve redirects before type checking. Nested pages are not supported. A section references content rather than duplicating it. Optional manifest `home` lists page/collection IDs in order; resolve and deduplicate canonical IDs. When absent, expose active pages/collections alongside ordinary search. Layout is reader-owned. Unsupported sections fall back to safe links/list/metadata with a reason; distinguish empty, unavailable, partial and reduced coverage. Authorization applies to each section.

See [Extended views](extensions/views.md) for additional view kinds and [aggregates](query/aggregates.md) for metrics and calendar rollups. [Derivation and projection](derivation.md) describes overview, standard and full access. Precomputed typed datasets remain supported.

[Entry points and projections](projections.md) extends collection queries, named data projections and optional default views and entry points. Presentation remains independent of device navigation.

Distinguish missing, unsupported, invalid, partial and empty results as defined in [Compatibility](compatibility.md); an authorized file browser may expose unlisted files separately.

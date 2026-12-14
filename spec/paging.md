# Paged storage — 0.1.0-draft

## Scope and discovery

This optional file binding addresses growth along four independent axes. It keeps IDs, query semantics, content files, provenance and retention rules unchanged. Choose it when the cost of rewriting or transferring flat metadata matters. Small bundles MAY keep the flat binding.

A paged manifest MUST declare `brain:paging-v1` in `required_features` and a `pages` object with exactly two root references, `members` and `catalogs`. The manifest schema forbids inline objects, tombstones, object_roots and index in this mode. Other fields retain their meaning. A reader lacking the feature reports unsupported coverage. It MUST NOT interpret an absent inline list as an empty Brain. Existing required features still apply.

Use one authorized, immutable snapshot. Verify the raw bytes of every page accessed, before consuming records. Full publication validation traverses every reachable reference, expands the logical flat form and applies all ordinary schema, path, feature, reference, retention, dataset and ingestion checks. It also recomputes the complete catalogs. A point or range read on a validated publication checks the visited path only. A missing, malformed, out-of-order, misrouted or mismatched page is an error. Never infer absence from a failed read. A digest establishes byte identity only. Visibility, authenticity and freshness of the snapshot are external.

## Shared tree format

A reference has exactly `sha256` (64 lowercase hex digits), `size` (1–524288 bytes) and `count` (0–9007199254740991). Use integer tokens for size and count. The page lives at `_pages/<first two hex digits>/<sha256>.json`. Reserve this namespace for pages. Paths and JSON follow [Storage](storage.md). Hash the complete UTF-8 file including any newline. No serializer-specific canonicalization is needed to verify a page.

A page has exactly `kind` and one of `items` (array of 0–128 records) or `children`. Every descendant has the expected kind. Depth is at most 64 edges. Count is the sum of child counts or leaf record weights. Each record weighs one except a CSV part, which weighs its logical row count. Empty trees have an empty leaf root. Full traversal MUST include zero-row parts.

| Kind | Record and key |
|---|---|
| members | Member keyed by object ID |
| catalogs | Header keyed by collection ID, slash, projection ID |
| retry, settled | Original receipt keyed by opaque key followed directly by its fixed 64-character digest |
| rows | Ordered catalog rows |
| parts | CSV descriptors in dataset order |

The first four kinds are maps. Children form a nonempty object from single lowercase hexadecimal digits to references. Route by successive digits of SHA-256 of the exact UTF-8 key, with no normalization. Each key MUST occur once in its matching prefix, in ascending Unicode scalar order within a leaf. An absent branch or a verified leaf without the key proves absence in that map. Ordered trees have 1–64 child references in an array. Visit in order, skipping subtrees outside a half-open window by their counts. An indivisible record that exceeds the budget requires an explicit failure or another supported binding. Never truncate it.

## Logical reconstruction

1. A member follows `member.schema.json`. Retired entries contain only id and retired=true. Every other member supplies id, byte size and SHA-256 of the physical object.json, and optionally root. Resolve with the ordinary root rules. Reconstruct live IDs, tombstones and overrides as sets and a map. Read redirects through this same directory. A pure repacking leaves revisions unchanged.
2. In a multipart dataset replace data.parts with data.part_tree, a parts reference. Each record is the original descriptor plus position, the zero-based index of its declaration in the original content array. Remove those declarations from content, retaining an array even when empty. Restore unique in-range positions as primary text/csv declarations with the same path, fill remaining positions in order, and remove position from the logical parts. Other object fields are unchanged. Verify every accessed CSV in full, including its row count. Keep the existing dataset-parts feature, append and exact-content rules.
3. When ingestion is present, its file follows `paged-ingestion.schema.json`. Keep source IDs and opaque cursors. Replace each items array by two roots. Pending and failed go in retry, handled and ignored in settled. Both roots are required even if empty. Their union is an unordered receipt set, unique by original identity across both trees. Moving a receipt, updating knowledge and advancing a cursor follow the same atomic [ingestion](ingestion.md) rules.
4. Include exactly one header for each objects projection on an active, current collection. Apply the [catalog](index.md) semantics, including defaults, ordering, global limit, classifications and stale dependencies. The flat single-file size and array packaging rules are replaced here. Retain version, collection, revision, projection, select, matched, limited and optional group_by. Replace items, stale_ids and groups with a rows reference. Each record contains exactly row (the ordinary catalog item with physical object size and hash), stale (boolean), groups (ordered list of matching group descriptors with ids removed, empty for ungrouped results). Groups preserve category titles and status. Reassemble groups by key in projection order, null last, preserving row order within each group. Never duplicate a row due to multiple memberships.

Resolve a redirected collection ID to its canonical ID before declaring a catalog unavailable. Window and full results use the same canonical source. A projection window uses zero-based offset and limit 1–10000. Return the ordinary projection fields with items, returned, groups and stale_ids scoped to this slice, omitting groups without rows. Keep matched before the projection limit. Add total after the projection limit, offset and next_offset (offset + limit if less than total, otherwise null). A window beyond the end is empty. Missing catalog coverage does not establish an empty result. Full reads must agree with ordinary resolution. Table windows retain their existing contract.

## Publication and costs

Stage changed leaves, their ancestors and canonical files before atomically publishing the snapshot. Reuse verified immutable bytes only within the authorized scope. Keep older roots usable for pinned readers. Reclaim unreachable pages only after accounting for every retained snapshot, outstanding reader and preservation policy. Directory enumeration is never the source of membership.

The reference unpacker preserves unreferenced files. The packer permits an existing page namespace only when it contains intact pages at their expected paths. Before reusing a page it verifies the existing bytes. Unrelated files or damaged pages block repacking without modifying the source.

Tree shape is a writer choice. The reference uses radix splitting, a 32 KiB target, content-dependent sequence boundaries based on stable IDs or paths, and 64-way sequence branches. The staged map update helper rewrites affected paths. Full pack, validation, comparison and general search can still require a complete pass. An uncached aggregate can require every row of its selected dataset. Reading a published aggregate input does not require revalidating unrelated datasets or ingestion history. Paging limits transfer and rewrite scope. It does not cap total history, size of a single object or receipt, home links, extension values, cursors or the cost of a global reorder.

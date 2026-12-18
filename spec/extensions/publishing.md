# Publishing and editions

Every `work` requires `brain:publishing-v1`. Readers may decline bookshelf rendering. A work reference or a query that might select works does not itself declare a work.

A work has an optional shelf and ordered editions. Each edition has id, title and ordered chapters. Edition IDs are unique per work and chapter IDs per edition. A chapter MUST have id, title and exactly one target. Both forms may occur in the same edition.

- `object` resolves through redirects to an object declaring primary text. Use it for independently referenced or shared records.
- `path` requires `brain:local-chapters-v1` in manifest `required_features`. Match exactly one content declaration on the work with role `chapter` and a `text/*` media type. Apply [storage](../storage.md) path rules and never target `object.json`. Only a work may declare chapter files, and each MUST be used by at least one local chapter. Local chapter files use the byte ranges below.

## Packing local chapters

A local chapter MUST declare `path`, zero-based byte `offset` and positive byte `length`. Its work content descriptor MUST carry exact `size` (1–524288 bytes) and lowercase `sha256` of the entire file. These descriptor fields are specific to role `chapter`. A file can contain several consecutive chapters of one media type. Concatenate their original UTF-8 bytes with no separators, re-encoding or newline normalization. Even a single chapter uses an explicit range. For example, `{"id":"clock","title":"Clock","path":"chapters/dawn.md","offset":61,"length":43}` selects bytes 61 through 103.

Every range MUST be in bounds and separately decodable as UTF-8. Across all editions, distinct ranges for one file MUST cover it exactly once, without gaps or overlaps. An identical range may be shared. The edition array determines reading order. Verify the selected work and the complete file's size and digest before slicing. Render only the selected range. A file may be reused for adjacent reads within the same authorized snapshot. Drop cached bytes on revocation or snapshot change. Never pack material with different access or retention requirements together.

Every registered edition is protected. Preserve the relative order of existing editions when adding a new one. Keep its ordered chapter descriptors and bytes unchanged. A new edition may add new chapter files with an increased work revision. Allocate new edition and changed chapter IDs and fresh paths for changed text. Unchanged chapters can share files. Keep all required bytes in the snapshot. Do not rely on repository history or silently substitute another edition. Covers use role `cover`.

Repacking a registered edition requires reviewed migration. Saved positions are local reader state.

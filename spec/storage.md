# Storage — 0.1.0-draft

These are the common and flat binding rules. When [paged storage](paging.md) is declared, its physical representation of membership, projections, CSV parts and receipts takes precedence. Writers MUST preserve opaque JSON numbers without rounding and decline a rewrite if exact handling is unavailable.

The exchange bundle MUST contain UTF-8 `brain.json`, optional referenced maintenance policy and [ingestion state](ingestion.md), and one `object.json` for each manifest ID, by default at `objects/<id>/object.json`. Content and attachments reside below their object directory. The manifest enumerates each live object or redirect exactly once, disjoint from tombstones. Unlisted files are not canonical objects. `home` optionally orders page/collection IDs. Identity is independent of paths and storage services.

JSON MUST reject duplicate keys and non-finite numbers. File paths MUST be relative, slash-separated, with no empty/dot/parent components, backslash, colon, control characters or symlinks. Never access outside the bundle or execute repository data. Publish all changes atomically at a snapshot boundary; a Git commit is one implementation. Revisions are logical and do not promise availability of old bytes. A storage adapter MUST preserve IDs, revisions, redirects, tombstones, declared content, policy, ingestion state and unknown optional profiles/extensions. Authorization, backup and verifiable erasure are storage responsibilities. Removing a file is not evidence of erasure. Readers SHOULD load bodies lazily with resource limits, disclose partial coverage and treat indexes as derived data.

[Index and synchronization](index.md) defines optional portable metadata shards and snapshot-scoped reuse. Index paths are reserved; do not store policies or ingestion state there.

Unlisted files are not canonical members, not implicitly disposable. See [Compatibility](compatibility.md); ordinary readers need not enumerate them.

## Optional object roots

A nonempty `brain.json` map `"object_roots": {"harbor": "works"}` requires `brain:object-roots-v1` in `required_features`. Each key MUST be in `objects` (including redirects). Values are one ID-shaped directory name excluding `index` and `objects`. An override resolves to `<root>/<id>/object.json`, here `works/harbor/object.json`. Unmapped IDs use the default. Content paths, including protected files and local chapters, are relative to that object's directory. Mapped directories MUST NOT overlap policy or ingestion files.

Resolve at the pinned manifest, even without an index. Never scan, infer a root from type or category, or fall back to a stale directory when a mapped file is missing. An index is derived and cannot override the mapping. Preserve unrelated legacy files and refuse conflicting destinations. A pure relocation preserves identity and revision. Publish the map, files and any updated index atomically. Readers and writers lacking this required feature follow [Compatibility](compatibility.md).

Reserve object.json for metadata within each object directory. Content MUST NOT refer to that file. Maintenance and ingestion files must be distinct from each other, the manifest, all object directories (default or mapped) and the index namespace. An index writer MUST refuse to overwrite a path already occupied by a file outside the previous index descriptors.

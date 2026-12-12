# Storage — 0.1.0-draft

The exchange bundle MUST contain UTF-8 `brain.json`, optional referenced maintenance policy and [ingestion state](ingestion.md), and `objects/<id>/object.json` for each manifest ID. Content and attachments reside below their object directory. The manifest enumerates each live object or redirect exactly once, disjoint from tombstones. Unlisted files are not canonical objects. `home` optionally orders page/collection IDs. Identity is independent of paths and storage services.

JSON MUST reject duplicate keys and non-finite numbers. File paths MUST be relative, slash-separated, with no empty/dot/parent components, backslash, colon, control characters or symlinks. Never access outside the bundle or execute repository data. Publish all changes atomically at a snapshot boundary; a Git commit is one implementation. Revisions are logical and do not promise availability of old bytes. A storage adapter MUST preserve IDs, revisions, redirects, tombstones, declared content, policy, ingestion state and unknown optional profiles/extensions. Authorization, backup and verifiable erasure are storage responsibilities. Removing a file is not evidence of erasure. Readers SHOULD load bodies lazily with resource limits, disclose partial coverage and treat indexes as derived data.

[Index and synchronization](index.md) defines optional portable metadata shards and snapshot-scoped reuse. Index paths are reserved; do not store policies or ingestion state there.

Unlisted files are not canonical members, not implicitly disposable. See [Compatibility](compatibility.md); ordinary readers need not enumerate them.

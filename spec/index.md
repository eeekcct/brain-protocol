# Index and synchronization — 0.1.0-draft

## Snapshot identity

A reader consumes one immutable, authorized snapshot at a time. An adapter supplies a snapshot identity and stable repository identity; their representation is storage-specific. The manifest, indexes, object metadata, bodies and attachments MUST be resolved at that snapshot. Do not combine data from different snapshots merely because their paths or object revisions match. A Git commit is an example, not a required backend.

Check the latest snapshot at a reader-defined cadence (startup, explicit refresh or a bounded background interval). A tab switch or local search need not request a new snapshot. Coalesce concurrent requests, bound retries/concurrency, honor rate limits and disclose stale or incomplete results. Authorization checks take precedence over cache reuse; snapshot and hash equality are not grants of access.

## Portable metadata index

A manifest MAY declare `index: {version:1, shards:[{path,sha256,count}]}`. Paths are unique under the reserved `index/<id>.json` namespace. The manifest, maintenance policy, ingestion state and canonical object files MUST NOT occupy that namespace. Each nonempty shard is UTF-8 JSON conforming to index-shard.schema.json: `{version:1,entries:[{sha256,metadata}]}`. Descriptors hash the exact bytes of the shard (lowercase SHA-256, not a storage-provider blob ID) and count its entries. Each entry hashes the exact bytes of the canonical object.json. Neither hash authenticates the publisher.

Within each shard, sort entries by ascending object ID; partition membership and shard ordering are writer-selected. Stable partitions are recommended to minimize changed bytes. IDs across shards MUST equal the manifest's objects exactly, with no duplicates or tombstones. An empty brain may have zero shards.

For live objects, metadata is an exact projection of the present canonical fields id, type, title, revision, status, created_at, updated_at, language, summary, tags, aliases, scope, temporal, content, relations, history, lifecycle and derivation. Omit absent optional fields. Include complete data for collections, pages and datasets; for works include only data.shelf if present (otherwise empty data object). Omit data for other types, and omit provenance, retention, profiles and extensions. Redirect metadata is the complete redirect object. Content declarations do not contain file bytes. Full editions, other profile data and evidence can load on demand. Index entries MUST NOT be treated as independently writable canonical objects.

The reference writer partitions by SHA-256 of ASCII object ID: one shard by default, or one/two hexadecimal prefix characters for stable partitioning. This is a tool choice, not a normative partition algorithm. Writers MAY select shard size and count differently. Readers MUST disclose resource limits; splitting a shard or omitting the optional index is preferable to silently truncating records. The schema bounds shards to 4096 and entries per shard to 100000; implementations may impose smaller documented byte/count limits.

## Refresh algorithm

1. Resolve an authorized snapshot and read its manifest. If it is unchanged and access remains valid, reuse current verified data.
2. For each index descriptor reuse exact cached shard bytes only if their digest matches and repository/brain/access scope permits it; otherwise fetch that shard at the new snapshot. A storage adapter MAY use a provider's diff, ETag or blob identity to locate changes, but a missing, truncated, non-ancestor or unavailable diff must fall back to the manifest and verified descriptors. A commit diff is an optimization, not evidence of complete coverage.
3. Verify hashes, counts, order, membership and redirects. Switch the index and manifest together after verification. Never interpret an incomplete shard set as a complete search result. When fetching canonical object.json, verify its entry hash and indexed projection; mismatch invalidates the index.
4. Load full object metadata, bodies and attachments lazily as needed. Reuse content bytes across snapshots only with a verified unchanged byte identity (e.g. a trusted adapter's blob identity) within the authorized cache scope. Logical revision alone is insufficient to establish byte identity.
5. Evict removed or changed entries from the active index. Apply authorization and erasure policy to cached bytes, local derived indexes and navigation references. Keep old snapshots separately labeled if policy allows; never show removed or unauthorized knowledge from a stale index as current.

If the index is absent, unsupported or invalid, resolve canonical objects within explicit resource budgets, or report the snapshot unavailable/partial. Do not silently merge stale shards with the new snapshot. Do not eagerly refetch all object metadata merely to revalidate a valid index; writers validate the complete indexed projection before publishing it, and readers verify individual canonical objects on demand. A reader does not establish full semantic correctness by checking digests.

## Publication and local reference tools

Writers MUST generate or reconcile the complete index from canonical metadata in the staged snapshot, verify exact metadata and hashes, then publish the manifest and referenced shards atomically with the knowledge changes. Never update a live bundle in place while readers are using it. Remove obsolete generated shards from the published file set; history/cache erasure is separate. Metadata copies, including summaries and paths, inherit the same authorization and retention constraints as the source. Do not expose an all-object shard to a reader lacking access to all entries; use an authorized snapshot or no shared index. Shard hashes are not privacy protection.

`tools/build_index.py ROOT [--prefix-length 0|1|2]` generates shards in a local **staging** directory, not a network transaction. The validator verifies generated entries against canonical files; the reference shard planner identifies candidate reuse/fetch paths and requires an explicit same-repository assertion plus matching brain ID/version. Callers still verify access and cached bytes; it is not network synchronization. Network transport, API limits, conditional requests, batching, archive download and commit-diff APIs remain adapter choices.

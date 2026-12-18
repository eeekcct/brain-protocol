# Index and synchronization — 0.1.0-draft

The index field and single-file limits here apply to flat bundles. [Paged storage](paging.md) shares catalog semantics and uses separate trees for membership and projection results.

## Snapshot identity

A reader consumes one immutable, authorized snapshot at a time. An adapter supplies a snapshot identity and stable repository identity; their representation is storage-specific. The manifest, indexes, object metadata, bodies and attachments MUST be resolved at that snapshot. Do not combine data from different snapshots merely because their paths or object revisions match. A Git commit is an example, not a required backend.

Disclose stale or incomplete results. Authorization takes precedence over cache reuse. Refresh timing and transport are local decisions.

## Portable metadata index

A manifest MAY declare `index: {version:1, shards:[{path,sha256,size,count}]}`. Paths are unique under the reserved `index/<id>.json` namespace. The manifest, maintenance policy, ingestion state and canonical object files MUST NOT occupy that namespace. Each nonempty shard is UTF-8 JSON conforming to index-shard.schema.json: `{version:1,entries:[{sha256,size,metadata}]}`. Descriptors hash the exact bytes of the shard (lowercase SHA-256, not a storage-provider blob ID) declare their exact byte size and count their entries. Each entry hashes and declares the exact byte size of canonical object.json. Size is a positive safe integer, measured before decoding or JSON reserialization; enforce an independent byte budget even if the declared size is small. Neither hash authenticates the publisher.

Within each shard, sort entries by ascending object ID; partition membership and shard ordering are writer-selected. Stable partitions are recommended to minimize changed bytes. IDs across shards MUST equal the manifest's objects exactly, with no duplicates or tombstones. An empty brain may have zero shards.

For live objects, metadata is an exact projection of the present canonical fields id, type, title, revision, status, created_at, updated_at, language, summary, tags, aliases, scope, temporal, content, relations, history, lifecycle, derivation and classifications. Omit absent optional fields. For works with local chapters, remove only role `chapter` entries from the projected content array, retaining its order and the array even when empty. The entry digest still covers the entire canonical object.json. Work tags, covers and other declarations stay available for discovery. Resolve canonical files through the same manifest's [object roots](storage.md#optional-object-roots). Include complete data for collections, pages and datasets; for works include only data.shelf if present (otherwise empty data object). Omit data for other types, and omit provenance, retention, extensions and all profiles except the explicit category marker (`brain:taxonomy` with `data.kind=category`, copied exactly) and, only with the [entity graph feature](entity-graph.md), exact copies of `brain:entity` and `brain:event` when present. Omit empty profiles. Redirect metadata is the complete redirect object. Content declarations do not contain file bytes. Full editions, other profile data and evidence can load on demand. Index entries MUST NOT be treated as independently writable canonical objects. For [qualified relations](linked-graph.md), replace each edge’s entire evidence field with `"qualified":true` in metadata. Omit the marker otherwise. Preserve an explicit [quantity](entity-context.md) exactly on both qualified and unqualified relations.

The schema allows up to 4096 shards and 100000 entries per shard. Readers MUST disclose smaller resource limits. Never silently truncate records.

## Optional projection catalogs

A catalog materializes one named `objects` projection for tools that know its collection and projection IDs. It can serve any number of consumers, including a client without a view. The collection query and projection remain authoritative. A writer MAY publish any subset of eligible catalogs or none. An absent catalog has no effect on the result. An unsupported or invalid catalog requires ordinary resolution from the same authorized snapshot or an explicit unavailable result.

### File binding

- `index.catalogs` contains at most one descriptor for each pair of canonical `collection` and `projection` IDs. The collection MUST be active and current. The descriptor gives an index path unique across catalogs and shards, exact byte size, lowercase SHA-256 and row count. Each catalog conforms to catalog.schema.json and fits 512 KiB. Omit oversized files entirely.
- Compute the [projection](projections.md) over the complete authorized snapshot, including redirects, ordering, global limit, overlapping categories and stale members. Never apply a view's type filter during materialization. Copy the collection ID and revision, projection ID, effective select array (including defaults), matched count, ordered items and stale IDs. `limited` is true exactly when matched exceeds the item count. Empty and unavailable are distinct.
- Each row carries id, type, title, status, revision, size and SHA-256 of the canonical object.json. Include tags, summary, aliases and work shelf when present. Copy additional selected fields when present. Selected classifications MUST be the sorted, distinct resolved IDs, including an empty array for no assignments. Include image cover declarations as `covers` in content order with path and media_type, omitting the array if empty. Never include body bytes. Verify the canonical object, path, declared media and authorization before fetching content.
- If grouped, include `group_by` and `groups` with projection order and membership. Every item belongs to a group. Only non-null category groups may overlap. Each non-null category key also carries the resolved title and status. Other groups omit these fields.
- To reconstruct the projection, use the collection ID and revision as source, set kind to objects and returned to the row count. Keep matched and stale_ids. Return only id and the selected fields in each item, using null for missing fields. Keep only key and ids in each group. This result MUST equal ordinary projection resolution. Local filters or presentation choices apply afterwards and cannot establish global coverage.

### Verification and reuse

Writers MUST verify all published catalogs against recomputed results, including the extra metadata, and publish them atomically with the snapshot. A change in membership, source revision or authorization can invalidate a result even if the collection revision remains unchanged. Catalogs inherit the visibility rules of every included field. A select list is not an access boundary.

Given a pinned manifest, readers can fetch one catalog. Verify descriptor uniqueness, resource budget, size, digest, schema, IDs, count, membership in the manifest, group and stale references and coverage. Check the exact canonical object bytes and matching metadata when opening a row. Reject mismatches. No other projection or global search is verified by this operation.

Local search does not change exact query predicates or establish coverage.

## Optional preview before full verification

Writers MAY place frequently displayed metadata in the first shards. A reader MAY show a clearly provisional list of authorized active titles and tags from a prefix of the descriptors at one pinned snapshot. Check supported features, descriptor uniqueness, and each loaded shard's size, digest, schema, count, order, unique IDs and manifest membership first. Never infer coverage from a path or order. Keep this preview separate from the verified active index. It MUST NOT establish a complete search, collection membership, link resolution or absence. Discard it on verification failure, snapshot change or loss of authorization. Full verification below is unchanged.

## Refresh algorithm

1. Resolve an authorized snapshot and read its manifest. If it is unchanged and access remains valid, reuse current verified data.
2. For each index descriptor reuse exact cached shard bytes only if their byte size and digest match and repository/brain/access scope permits it; otherwise fetch that shard at the new snapshot. A storage adapter MAY use a provider's diff, ETag or blob identity to locate changes, but a missing, truncated, non-ancestor or unavailable diff must fall back to the manifest and verified descriptors. A commit diff is an optimization, not evidence of complete coverage.
3. Verify byte sizes, hashes, counts, order, membership and redirects. Switch the index and manifest together after verification. Never interpret an incomplete shard set as a complete search result. When fetching canonical object.json, verify its entry size, hash and indexed projection; mismatch invalidates the index.
4. Reuse content bytes across snapshots only with a verified unchanged byte identity (e.g. a trusted adapter's blob identity) within the authorized cache scope. Logical revision alone is insufficient to establish byte identity.
5. Evict removed or changed entries from the active index. Apply authorization and erasure policy to cached bytes, local derived indexes and navigation references. Keep old snapshots separately labeled if policy allows; never show removed or unauthorized knowledge from a stale index as current.

If the index is absent, unsupported or invalid, resolve canonical objects within explicit resource budgets, or report the snapshot unavailable/partial. Do not silently merge stale shards with the new snapshot. Writers validate the complete indexed projection before publishing it, and readers verify individual canonical objects on demand. A reader does not establish full semantic correctness by checking digests.

## Publication

Writers MUST generate or reconcile the complete index from canonical metadata in the staged snapshot, verify exact metadata and hashes, then publish the manifest and referenced shards atomically with the knowledge changes. Never update a live bundle in place while readers are using it. Remove obsolete generated shards from the published file set; history/cache erasure is separate. Metadata copies, including summaries and paths, inherit the same authorization and retention constraints as the source. Do not expose an all-object shard to a reader lacking access to all entries; use an authorized snapshot or no shared index. Shard hashes are not privacy protection.

For [appendable datasets](presentation.md#appendable-datasets), include all part descriptors in dataset metadata. Reuse a part only within authorized scope after confirming its exact digest and size. Declared counts permit row selection within one verified snapshot. Checking a window never verifies skipped files or proves a global aggregate.

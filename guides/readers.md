# Reader and adapter examples

Informative. These choices are local to an author, reader or adapter.

## Reading positions and chapter packing

Reading positions belong to the reader. Key them by brain, work, edition and chapter IDs plus a paragraph hash, occurrence and heading as appropriate. Check the target object and revision for external chapters or the declared path and verified body identity for local ones. A tag edit alone need not lose a position. Explain failed restoration and unavailable text.

For bulk ingestion prefer bounded multi-chapter files. The reference `pack_chapters` targets 128 KiB and starts a new file before a whole chapter would exceed the target. A larger chapter up to 512 KiB gets its own file. Beyond that, explicitly subdivide before registration or keep an independent record. The helper rejects oversized input and never truncates it. Reuse unchanged ranges when adding an edition and pack new material separately. Repacking a registered edition requires reviewed migration.

## Local search and work labels

The sample functions in `tools/recipes/local_search.py` operate on the returned subset only. Their normalization, matching and label conventions do not change a collection query or establish full coverage.

## Index and cache choices

Check the latest snapshot at a reader-defined cadence (startup, explicit refresh or a bounded background interval). A tab switch or local search need not request a new snapshot. Coalesce concurrent requests, bound retries/concurrency, honor rate limits and disclose stale or incomplete results. Authorization checks take precedence over cache reuse; snapshot and hash equality are not grants of access.

The reference writer partitions by SHA-256 of ASCII object ID: one initial shard by default, or one/two hexadecimal prefix characters. Split oversized partitions recursively on the next hash character, retaining previously generated split boundaries so ordinary deletion does not merge unaffected shards. Default shard budget is 512 KiB; reject a single oversized entry instead of truncating it. This is a tool choice, not a normative partition algorithm. Writers MAY select shard size and count differently. Readers MUST disclose resource limits; splitting a shard or omitting the optional index is preferable to silently truncating records. The schema bounds shards to 4096 and entries per shard to 100000; implementations may impose smaller documented byte/count limits.

The reference writer tries every eligible named object projection by default. Use `--no-catalogs` to build only global shards. `resolve_projection` uses a declared catalog directly. `read_catalog` exposes its extra metadata and `read_object` opens a current row. `filter_catalog` illustrates local search and narrowing to types. Tokenization, normalization, ranking, pagination and rendering are implementation choices. Exact query predicates retain their protocol meaning.

The reference writer's optional `--split-inactive` puts active objects and redirects before archived and superseded objects. It splits oversized groups by successive SHA-256 bits and retains existing boundaries within that strategy. Use it with prefix length zero. Changing strategy may repartition existing shards. This uses ordinary v1 descriptors. The reference `read_preview` returns a partial result even when the selected prefix happens to include all entries. The tools do not measure network latency or implement a viewer.

`tools/build_index.py ROOT [--prefix-length 0|1|2] [--max-shard-bytes N]` generates shards in a local **staging** directory, not a network transaction. The validator verifies generated entries against canonical files; the reference shard planner identifies candidate reuse/fetch paths and requires an explicit same-repository assertion plus matching brain ID/version. Callers still verify access and cached bytes; it is not network synchronization. Network transport, API limits, conditional requests, batching, archive download and commit-diff APIs remain adapter choices.

## Adapter design notes (informative)

- [OCI content descriptors](https://github.com/opencontainers/image-spec/blob/main/descriptor.md) use byte size and digest to describe content. This draft adopts the size/digest principle, not OCI packaging.
- [HTTP caching (RFC 9111)](https://www.rfc-editor.org/rfc/rfc9111.html) distinguishes validation from freshness. Conditional requests are useful but do not authorize cross-scope reuse.
- [GitHub API best practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api) recommend bounded requests, conditional validation and respecting rate limits. An adapter need not enumerate a repository tree before reading the manifest and its known index paths; it must still enforce regular-file/path safety at the pinned snapshot. Tree enumeration for ordinary file browsing can be deferred. On Git backends, use the commit identity for snapshot consistency, not as a substitute for the declared content hash. Exact-byte transport must not discard a BOM, normalize newlines or reserialize JSON before checking digests.

Keep content fetch, local cache, parsing and view resolution separate. Index metadata suffices for basic search, entry points, collection membership and object projection; full work editions and omitted fields require lazy canonical reads. A reader can queue and deduplicate these reads and avoid downloading a dataset until a selected projection needs it. Do not make optional background prefetch a prerequisite for navigation.

Category memberships and the category marker are available from the index; derive hierarchy and query membership locally using authorized metadata. No extra per-category files or content requests are required.

For a pinned, authorized snapshot already checked by the publisher, the reference view resolver verifies the complete metadata index for object projections. It checks dependency cycles and freshness using metadata. For dataset views it also checks collection membership and columns, verifies the selected canonical object against its index entry and parses the declared CSV with the writer's rules. The object digest covers object.json only. CSV bytes must come from the same pinned snapshot. A broken index fails explicitly. Without an index the reference resolver runs full validation. Publishing always requires full validation.

## Graph tools

The local [reference reader](../tools/neighborhood.py) expects a fully authorized, publisher-validated immutable bundle. The caller supplies access isolation. It builds adjacency once from the checked flat index or by reading object headers in flat or paged storage. Missing required data raises an error. Edge inspection and [subject details](../spec/reference-details.md) read canonical information beyond indexed metadata. It implements no automatic identity matching, authorization, ownership inference or interface. See the [synthetic example](../examples/entity-graph) and [tests](../conformance/tests/test_entity_graph.py).

`python tools/neighborhood.py examples/linked-graph editor --edge brain:uses language --at 2025-06-01T00:00:00Z` returns the recorded evidence and an interval test. The test evaluates only time. Reject an invalid RFC 3339 instant supplied to `--at`.

The resolver below validates entire directories supplied by the caller with full read access. It performs no network discovery. The temporary index demonstrates local pin creation and verification. Distribute the pin separately to readers.

```sh
python tools/graph.py search examples/linked-graph studio --goal lin
python tools/neighborhood.py examples/linked-graph editor --edge brain:uses language --at 2025-06-01T00:00:00Z
python tools/external_links.py examples/linked-graph manual --mount linked-catalog examples/linked-catalog
tmp=$(mktemp -d)
cp -R examples/linked-graph "$tmp/source"
python tools/build_index.py "$tmp/source"
pin=$(python tools/graph.py build "$tmp/source" --index "$tmp/derived")
python tools/graph.py verify "$tmp/source" --index "$tmp/derived" --digest "$pin"
python tools/graph.py window "$tmp/source" tide --index "$tmp/derived" --digest "$pin"
```

The [synthetic example](../examples/reference-details/objects/clock/object.json) shows a watch with a conditional mass, a local handbook citation and an unsourced individual property. The reference graph reader returns primary file declarations, links and values paired with available evidence. It reads no remote pages.

```sh
python tools/validate.py examples/reference-details
python tools/neighborhood.py examples/reference-details clock --details
```

## Reference read limits

Tables default to 100 rows per request with a maximum of 10000. The reference resolver limits aggregates and geographic reads to 100000 rows. Route results include `rows`, `missing_time`, `missing_coordinates`, `segments`. Count missing coordinates only among time-eligible rows. Points contain zero-based CSV data row number `row`, `lat` and `lon`. Maps use singleton segments in CSV order without a time filter.

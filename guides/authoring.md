# Authoring and maintenance examples

Informative. These choices are local to an author, reader or adapter.

## Topic lists and directories (informative)

A category answers “what is this about?”. A collection answers “what belongs on this list?”. A field guide, an instrument, and its purchase can all share the same category. Put the guide in the topic list, keep the instrument in a searchable directory, and link the purchase to the instrument. The guide can reference the instrument and a collection of observations. A reader can offer these links beside the guide without recursively expanding them into its parent list.

For example, in a Brain using [taxonomy](../spec/taxonomy.md), intersect a category with an explicit selection:

```json
{"categories_all":["fieldwork"],"ids":["guide","survey-project"]}
```

For a growing list use a positive local tag predicate or an appropriate type predicate instead. Keep a separate query for directory members. A concept can be an article or an entity, so type alone may be insufficient. Keep named views, projections, and their catalogs consistent with the query. A reader-side global entity filter would break intentional directories.

Use ordinary direct references for navigation. Preserve direction and qualifications when displaying [typed roles](../spec/linked-graph.md). A mention does not establish actual use or ownership. Before publishing, compare the old and new results by canonical ID, check paths from entry points to displaced records and keep original classifications, sources, and links. These are authoring examples using existing fields, with no reserved tag names or new feature flag.

## Example tag vocabulary for works (informative)

The optional work tag convention uses `source-work:<title>` for each original work and `lead:<name>` for each principal character. For example, `["source-work:North Pier","source-work:The Clock","lead:Lin","lead:Rei","short story"]`. Split only at the first ASCII colon. Prefixes are case-sensitive. Empty or whitespace-padded values and other tags remain ordinary tags. Preserve literal tags and order. These are display labels, with no implied object identity, pairing between arrays, or user preference. Omission means unrecorded. Use evidence for each label and leave uncertain roles unset.

Consumers may recognize these labels or treat them as ordinary tags. The protocol reserves no tag prefixes and prescribes no placement. Use indexed tags or select `tags` in an objects projection. Existing exact tag predicates apply unchanged, e.g. `{"type":["work"],"tags_all":["source-work:North Pier","lead:Lin"]}`. No extra chapter reads, category objects or required feature are needed for tags. See the [synthetic example](../examples/bookshelf).

## Scheduling reviews

Daily: review new inputs and related objects plus a bounded slice of existing knowledge. Weekly-equivalent: review potential duplicates, isolated objects, stale state and broken references across domains. Monthly-equivalent: reconsider taxonomy, granularity and collections. Cadence is configurable. Age, isolation or low access counts alone are not deletion grounds.

## Importing a Markdown repository

Migrate an existing Markdown repository gradually, on a separate branch or copy, without destructive changes.

1. Read its README, agent instructions and retention, publication and access policies. Existing restrictions take precedence. Do not replicate conversations or secrets without authorization.
2. Scan existing indexes and files; distinguish canonical knowledge, originals, works and derived data. Assign stable IDs to meaningful units. Keep the path-to-ID migration map private.
3. Move Markdown unchanged as content. Transfer recorded sources, dates and certainty without inventing unknown values. If required storage timestamps are unavailable, use migration registration time, distinct from observation time. For unknown underlying provenance, cite the legacy document locator and mark unreviewed.
4. Map profile to preference/concept, learning to concept/claim, development to project/decision, recipes to concept/work, creative material to work/record, and measurements to dataset as appropriate. Collections can reproduce useful directory organization.
5. Map books to works, editions and chapters. Compare hashes of completed manuscripts. Treat indexes and listings as rebuildable derivatives.
6. Run mechanical validation and semantic review; verify unique information, provenance, links and edition resolution. Dry-run the maintainer and compare old/new reader output.
7. Switch only after approval. Preserve rollback unless it would conflict with an explicit erasure request.

## Subject history

A record can say “I bought a black watch.” A later run can identify the same watch. The purchase owns the price and the run owns the distance. Both point to the same individual. A second watch of the same model gets another ID. The first watch's revision need not change as its history grows.

The [synthetic example](../examples/entity-context) includes two buyers, a shop, a venue, products, software, a service, a project and a natural phenomenon. Its inventory and receipt differ intentionally.

```sh
python tools/validate.py examples/entity-context
python tools/neighborhood.py examples/entity-context board --details --section subject
python tools/neighborhood.py examples/entity-context board --direction in --role brain:item --event-kind purchase --actor jo
python tools/neighborhood.py examples/entity-context board --section configuration
python tools/neighborhood.py examples/entity-context setup --role brain:component
python tools/neighborhood.py examples/entity-context service --actor jo --role brain:instrument
python tools/neighborhood.py examples/entity-context port --section subject
```

# Graph queries

Optional operations over the [entity graph](../entity-graph.md). Implement each claimed operation consistently across storage bindings.

## One-hop read

`neighborhood` is a logical operation over one pinned, authorized snapshot. It imposes no transport, layout, rendering or collection membership. Accept an ID, direction `in`, `out` or `both` (default), optional role and event-kind sets, display zone (default UTC), limit 1–100 (default 20) and an optional cursor.

1. Resolve the focus and report unavailable or stale targets explicitly. Return id, type, title, status and any available summary and entity data. Only active current neighbors participate. Apply authorization at every step, including counts.
2. Group edges by direction and canonical neighbor ID, retain distinct roles in ascending order, and require any requested role and any requested neighbor event kind if specified. An empty filter does not constrain. Return one row per group with id, title, status, direction, roles and optional event data. Do not follow additional hops implicitly.
3. Sort by descending local calendar day, timed events before date-only events that day, then timed events by descending exact instant. Do not shift date-only values. Undated results come last. Break ties by ascending ID then direction. Display order is not evidence of causality.
4. Page after grouping. Bind cursors to snapshot, repository, brain, visibility scope, focus, filters, zone and last position. Reject a mismatch. Return `target`, `items`, `next_cursor` (null at end) and `coverage`. `complete` describes coverage within scope, independent of pagination. Incomplete or unavailable reads must report `partial`, `unavailable` or an explicit error. Never expose inaccessible neighbors or infer absence from a failed read.

## Contextual one-hop reads

With context enabled, [one-hop reads](../entity-context.md) add `section` to the target and each row. Classify an event as `event`, an entity of kind `item` as `individual`, other entities and Core projects, works and assets as `subject`, a configuration record as `configuration`, and remaining neighbors as `other`. Rows include the neighbor's entity data when present. Include `quantities` only for explicitly counted roles, keyed by role in either direction. A directed edge lookup retains the original `quantity`. Show qualifications with counts. A structural match cannot establish a confirmed fact.

Optional filters `section` and `actor` intersect with direction, role and event kind before pagination. Bind both to cursors. Resolve the actor to an active, current person or organization. Match only neighboring events with a direct `brain:actor` edge to that ID. Include `actor_qualified: true` when this edge has evidence. Inspect that evidence before interpreting the match. For personal purchase history of a product, also require an incoming `brain:item` and event kind `purchase`. A generic reference, a candidate, a seller or a model's individual does not satisfy this query. Never infer a personal connection from the existence of an entry in a private Brain.

## Traversal

This optional operation is independent of the chronological one-hop query. Use one immutable, authorized graph snapshot. Resolve the start and optional goal to active current IDs or return an error. No external link is followed.

Walk breadth first, marking each canonical ID when first discovered. Choose out, in or both (default, out first). Within each direction, group by canonical neighbor ID in ascending ASCII order. Use only active, current endpoints. A nonempty role filter must intersect the group's roles. Report all sorted roles, including qualification markers, the preceding ID (`via`), direction relative to that ID and depth. Each row describes one stored edge group, not a new transitive assertion.

Limit depth to 0–32 (default 2), distinct visited nodes including the start to 1–100000 (default 1000) and examined groups including filtered and repeated ones to 1–1000000 (default 10000). Stop before exceeding a budget. Return `start`, `scanned`, and `coverage` plus:

- No goal: `items` in discovery order excluding the start.
- Goal: `path` in walk order for the first shortest match, empty for the start itself. Return null only for a completed miss within the requested depth and filters.
- Budget exhaustion before completion: `partial`, retaining discovered items or omitting path. Otherwise `complete` within the requested scope. Missing data or a failed check is an error.

# Optional view semantics

These are optional reader capabilities using the existing collection/page model. They specify input meaning, not layout, scripts or external fetches. Unsupported view or media falls back to list, metadata or safe links with a reason. Apply authorization, lifecycle and reduced history before resolution. Unknown, partial, empty and stale differ. Readers MUST NOT substitute storage modification times for missing event dates.

| View kind | Meaning |
|---|---|
| list | Generic list; mandatory fallback |
| graph | Selected objects and authorized relations |
| timeline | Objects with the specified time field |
| bookshelf | Works only; preserve edition and chapter order |
| table | Typed dataset rows and columns |
| chart | Dataset x/y columns with units |
| map | WGS84 latitude/longitude point coordinates; use route for paths |
| gallery | Image assets and image covers or attachments |

Views are ordered `{kind,label,...}` entries with optional stable `id`, unique within the collection. Table/chart/map specify a dataset ID; chart specifies x/y; map specifies latitude/longitude; the dataset must be included by the collection query. Timeline specifies date_field and optional history_of (subject ID); follow [Compaction](../compaction.md) coverage rules. Unsupported views fall back to a list with a reason. Presentation hints do not prescribe layouts, colors, navigation or particular application identifiers.

| kind | Source and contract |
|---|---|
| document | Selected primary content in declared order |
| summary | Selected titles and summaries; missing is not generated silently |
| tree | Selected part_of edges (child to parent); multiple parents allowed, repeat links not duplicate objects; roots have no selected parent |
| calendar | date_field and optional history_of, same temporal and compaction semantics as timeline; group by reader-disclosed timezone; absent dates omitted with coverage |
| route | Dataset latitude/longitude numeric degree columns, order_by datetime column; WGS84; omit rows with missing order_by and disclose count; ascending instant, ties CSV order; break paths at missing/invalid coordinates; no routing interpolation |
| metric | Dataset, field and operation; one scalar with unit and input coverage |
| comparison | Typed dataset rows and columns; preserve units, nulls and headers |
| procedure | brain:procedure steps in declared order |
| diagram | Directed relation graph of selected authorized objects; no execution |
| kanban | brain:workflow.state or brain:question.state (workflow takes precedence); declared states in order, separate unknown/other group |
| model | Declared model media on selected assets, otherwise metadata |
| media | Declared audio/video attachments, no automatic remote fetch |
| annotation | brain:annotation records; resolve text-quote anchors per Profiles |
| diff | left/right object and revision references in selected set; compare available authorized primary content, otherwise explicit unavailable; never substitute current revision |
| rollup-chart | Dataset with aggregate declaration, calendar bucket and aggregation field (numeric except count) |

Metrics and rollups follow [aggregate queries](../query/aggregates.md).

## Maps and route boundaries

Map, route and brain:geo-spatial latitude and longitude MUST reference distinct numeric degree columns. Keep zero. Valid WGS84 ranges are −90 to 90 and −180 to 180 inclusive. A missing or out-of-range coordinate omits the point and breaks a route. Malformed typed CSV fails validation.

A route MAY specify a string column in `segment_by`. Readers unable to honor this field MUST decline connected paths for this view. They may offer separate points with a reason. After excluding rows without an order timestamp and sorting by instant with CSV order for ties, connect adjacent valid rows only if their segment values are equal and nonempty. A missing label isolates that point. Never reconnect a previous segment across a break. Omit the field for a single continuous recording.

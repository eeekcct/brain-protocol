# Extended views — 0.1.0-draft

These are optional reader capabilities using the existing collection/page model. They specify input meaning, not layout, scripts or external fetches. Unsupported view or media falls back to list, metadata or safe links with a reason. Apply authorization, lifecycle and reduced history before resolution. Unknown, partial, empty and stale differ. Readers MUST NOT substitute storage modification times for missing event dates.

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

## Deterministic metrics and rollups

metric uses count (non-null values), sum, min, max or mean. Except count, field MUST be numeric; sum/min/max/mean over no non-null values yield null. Count yields 0 and unit 1, other results inherit field unit. Do not average averages or combine different units. Mean is sum divided by count, not an independently weighted mean. Output includes count (non-null) and rows (all input rows). Arithmetic uses finite binary64 in CSV order; reject non-finite intermediate or final values, normalize negative zero. Integers outside the safe binary64 integer range (absolute value > 9007199254740991) are unsupported for numeric aggregation; preserve raw data. The reference resolver imposes a 100,000 row limit and fails explicitly beyond it; readers may use different disclosed limits.

rollup-chart.aggregate has time_field (datetime column), interval (day/month/year), timezone, field, operation. The timezone MUST be `UTC` or a supported region-style IANA identifier such as `Asia/Tokyo`. Timezone rules are a capability of the specific rollup. Publication validates identifiers. A reader without the relevant rules MUST decline that computation and can still resolve independent results. Convert each instant to that zone before computing the calendar key. Report the zone. Reject unavailable zones without substituting device time or UTC. Include the timezone database version in cache identity when its rules affect results. Output bucket keys YYYY-MM-DD, YYYY-MM or YYYY, sorted ascending; missing timestamps excluded and counted separately. Do not invent empty buckets or infer completeness from dates. Each bucket uses the metric rules. The output is ephemeral unless explicitly stored as derived data with source revision and recipe. The reference resolver computes data results. Rendering is outside its scope. GeoJSON, UCUM, glTF, Web Annotation and Vega-Lite are useful future format integrations; this draft does not claim full compatibility.

## Maps and route boundaries

Map, route and brain:geo-spatial latitude and longitude MUST reference distinct numeric degree columns. Keep zero. Valid WGS84 ranges are −90 to 90 and −180 to 180 inclusive. A missing or out-of-range coordinate omits the point and breaks a route. Malformed typed CSV fails validation.

A route MAY specify a string column in `segment_by`. Readers unable to honor this field MUST decline connected paths for this view. They may offer separate points with a reason. After excluding rows without an order timestamp and sorting by instant with CSV order for ties, connect adjacent valid rows only if their segment values are equal and nonempty. A missing label isolates that point. Never reconnect a previous segment across a break. Omit the field for a single continuous recording.

The reference resolver returns `rows`, `missing_time`, `missing_coordinates` (among time-eligible rows) and `segments`. Points contain zero-based CSV data row number `row`, `lat` and `lon`. Maps use singleton segments in CSV order without a time filter. The reference row limit also applies here.

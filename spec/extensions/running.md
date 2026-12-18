# Running and equipment usage

Declare `brain:running-v1` with `brain:entity-graph-v1` for a `run` event. No role is required. Never infer the instrument. The [distance property](../entity-graph.md) is shared with other events.

## Optional metric

Optional usage metrics use the entire authorized active, current neighborhood. Count distinct `run` and `use` IDs directly referencing the focus as `brain:instrument`. Only `confirmed` observations and statements qualify. Report unconfirmed records separately. Sum only measured runs in exact metres, applying any [property evidence](../reference-details.md) on the distance. Report measured and total runs, and null distance when none are measured. A missing value is not zero. Never claim ownership from usage.

A usage metric also requires any instrument qualification to be a confirmed observation/statement without conditions. If bounded, require an exact event instant in range. Otherwise count as unconfirmed.

For usage metrics with evidence on `brain:distance`, include the distance only for a confirmed observation or statement without a condition. Otherwise omit it from both the sum and measured count. This restriction leaves the event and instrument checks and eligible run count intact. Values without individual evidence retain the existing metric rules.

Return `uses` (confirmed use and run events), `runs`, `measured_runs`, `meters` (decimal string or null) and `unconfirmed` (excluded events). Page filters do not change this scope.

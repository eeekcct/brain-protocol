# Transactions and ownership

Declare `brain:transactions-v1` with `brain:entity-graph-v1` for `purchase`, `sale`, `transfer` and the ownership roles below. Each such event requires one or more `brain:item` targets. Optional `brain:price` is a nonnegative monetary transaction total only on a purchase or sale. A seller or explicit item quantity additionally requires [entity context](../entity-context.md).

| role | source → target |
|---|---|
| `brain:from`, `brain:to` | purchase, sale or transfer → former or new owner, each at most one person or organization |

For either ownership role require exactly one individual `item` via `brain:item`. Parties must differ. Use them only for evidenced changes of ownership. A buyer, user or delivery address does not establish ownership. Record a later handover separately. Preserve a single occurrence for a transaction seen from two perspectives. Ordinary `references` and comparisons never imply use or purchase. Never attribute a model-level event to one of its individuals automatically.

| Role | Source → target | Meaning |
|---|---|---|
| `brain:seller` | purchase or sale → organization or person | At most one seller for the transaction |

A purchase can point directly to models, services or individual units via `brain:item`. Use `brain:actor` for the buyer on a purchase, `brain:seller` for a known merchant and `brain:place` for the venue. The merchant, marketplace, manufacturer and physical branch can differ. A seller applies to the entire event. Never extend one line's source to unrelated lines or combine purchases merely reported together. When the transaction boundary is unclear, retain the original report and record only supported facts. Use `brain:instrument` for actual use. Keep comparisons, orders, cancellation, delivery, use and ownership distinct. No implicit “me” or transfer follows from any new role.

Only report the last evidenced transfer. Partial, contradictory or unordered evidence cannot establish current ownership.

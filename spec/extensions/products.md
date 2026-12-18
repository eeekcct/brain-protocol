# Products and configurations

Declare `brain:products-v1` with `brain:entity-graph-v1` for a `failure` event or either role below. A failure requires one or more `brain:item` targets. Open kind labels alone do not activate this extension.

| role | source → target |
|---|---|
| `brain:instance-of` | individual `item` → at most one `product-model` |
| `brain:manufacturer` | `product-model` → `organization` |

Configuration roles additionally require [entity context](../entity-context.md). Its canonical uniqueness and quantity rules apply.

| Role | Source → target | Meaning |
|---|---|---|
| `brain:configuration-of` | configuration record → subject or individual | System being described |
| `brain:component` | configuration record → subject or individual | Part of that observed configuration |

A configuration is a Core `record` with provenance, exactly one `brain:configuration-of`, one or more `brain:component` targets different from the system, and neither entity nor event profile. Either role invokes all these requirements. Use `temporal.observed_at` for a known observation instant. Preserve a different historical setup as a separate snapshot. Multiple snapshots do not establish simultaneous use, a complete inventory or continued ownership. A planned configuration belongs with a decision and candidates.

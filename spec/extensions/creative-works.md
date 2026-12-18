# Creative works and attribution

Declare `brain:creative-works-v1` with `brain:relation-types-v1` and `brain:entity-graph-v1` on the source for these [typed roles](../linked-graph.md), including cross-Brain uses. The same endpoint rules apply.

Here *title* means a work or an entity of kind `media-title` or `book`. Kinds refer to entity profiles. Other type names refer to Core types.

| Role | Source → target | Meaning |
|---|---|---|
| `brain:based-on` | work → title | creative source, not merely a mention |
| `brain:lead` | work → character or person | principal character or subject |
| `brain:character-of` | character → title | belongs to that fictional work, independent of appearances elsewhere |
| `brain:lists` | organization or collection → title | listed title, without implying authorship, production or consumption |

Do not infer a role from co-occurrence, names, display tags or a path. Multiple leads and originals do not establish pairs. Keep plain references for uncertain roles. No automatic change to collection membership or usage totals.

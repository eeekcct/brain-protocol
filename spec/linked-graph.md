# Linked graph — 0.1.0-draft

## Typed relations

Declare `brain:relation-types-v1` together with `brain:entity-graph-v1` to use these directed roles. Without opt-in, matching names remain opaque. Writers MUST review existing collisions before activation. The conservative comparator refuses silent reinterpretation or feature removal. The Core relation shape, reverse lookup, redirect resolution and filters apply. Each role can repeat with distinct targets. Resolve endpoints before validation and reject self-links.

Here *title* means a work or an entity of kind `media-title` or `book`. Kinds refer to entity profiles. Other type names refer to Core types.

| Role | Source → target | Meaning |
|---|---|---|
| `brain:based-on` | work → title | creative source, not merely a mention |
| `brain:lead` | work → character or person | principal character or subject |
| `brain:character-of` | character → title | belongs to that fictional work, independent of appearances elsewhere |
| `brain:about` | work, concept, record, claim, experience or project → live object | substantive subject |
| `brain:uses` | project → technology, service, tool, project or asset | actual project use, not a candidate or an individual use event |
| `brain:lists` | organization or collection → title | listed title, without implying authorship, production or consumption |

Do not infer a role from co-occurrence, names, display tags or a path. Multiple leads and originals do not establish pairs. Keep plain references for uncertain roles. No automatic change to collection membership or usage totals.

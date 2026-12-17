# Subjects, configurations and personal history — 0.1.0-draft

## Identity across domains

A subject is anything worth identifying again. Use one stable ID for the same subject across purchases, activities, knowledge, projects and creative work. A dictionary entry describes the subject. A record says what happened, to whom, or what a particular system contained. A reader may bring these together without writing copies back to the subject.

The existing [entity graph](entity-graph.md) supports open-ended `brain:entity.data.kind` values. Reuse `person`, `organization`, `place`, `product-model`, `item`, `service`, `tool`, `software`, `technology`, `language`, `book`, `media-title` or `character` where appropriate. Kinds such as `food`, `qualification` or `ocean:phenomenon` are equally valid. Use `place` for an identifiable venue and `organization` for its operator. Keep the distinction between a recurring subject and an occurrence, e.g. a festival and a visit to it. A shared name, a mention or a category does not establish identity.

Use the existing project, work or asset ID directly. Other subjects usually have a concept ID and an entity profile. Describe what the subject is in its summary. Add useful [properties, evidence and Web links](reference-details.md) where supported. Personal use, purchase price, preferences, quantities in a particular setup and computed totals do not belong to the reusable definition. Avoid empty duplicates for subjects already represented by another Core type.

## Optional context feature

Declare `brain:entity-context-v1` with `brain:entity-graph-v1` for the rules below. No feature is needed merely to add a kind to the open vocabulary. Existing graph rules, including transaction totals and transfer of individual ownership, remain in force. With context enabled:

- An object MUST NOT carry both `brain:entity` and `brain:event`. An `item` identifies one independently tracked individual. Use a separate individual only when identity matters, e.g. repairs, assignment, replacement, or a distinct history. Use `brain:instance-of` only with a known model. Never create three individual IDs just to express a count of three.
- Projects, works and assets MAY carry `brain:properties` directly, including per-key evidence under its own feature. No extra entity profile is required or permitted on those types.
- Apply the following local roles to canonical IDs after redirect resolution. Reject self-links and repeated (role, canonical target) pairs for these roles and `brain:item` within each source. These roles do not extend the cross-Brain vocabulary. [Edge evidence](linked-graph.md) is independently optional.

| Role | Source → target | Meaning |
|---|---|---|
| `brain:provider` | service, tool, software or project → organization or person | Provides the subject |
| `brain:implemented-in` | service, tool, software or project → language or technology | Implementation language or technology |
| `brain:located-in` | place or organization → place | Location of the subject |
| `brain:seller` | purchase or sale → organization or person | At most one seller for the transaction |
| `brain:configuration-of` | configuration record → subject or individual | System being described |
| `brain:component` | configuration record → subject or individual | Part of that observed configuration |

A configuration is a Core `record` with provenance, exactly one `brain:configuration-of`, one or more `brain:component` targets different from the system, and neither entity nor event profile. Either role invokes all these requirements. Use `temporal.observed_at` for a known observation instant. Preserve a different historical setup as a separate snapshot. Multiple snapshots do not establish simultaneous use, a complete inventory or continued ownership. A planned configuration belongs with a decision and candidates.

A purchase can point directly to models, services or individual units via `brain:item`. Use `brain:actor` for the buyer on a purchase, `brain:seller` for a known merchant and `brain:place` for the venue. The merchant, marketplace, manufacturer and physical branch can differ. A seller applies to the entire event. Never extend one line's source to unrelated lines or combine purchases merely reported together. When the transaction boundary is unclear, retain the original report and record only supported facts. Use `brain:instrument` for actual use. Keep comparisons, orders, cancellation, delivery, use and ownership distinct. No implicit “me” or transfer follows from any new role.

## Counts

A local relation MAY include `quantity`, a JSON integer from 1 through 9007199254740991, only on a `brain:component` or a purchase, sale or transfer's `brain:item`. A target of entity kind `item` allows only 1 when specified. Absence means unspecified. Never default to 1, infer a count from duplicate roles, sum counts across snapshots or copy a transaction total to every line. These counts describe whole units. Use measured properties or datasets for other units.

For example, two different records may contain these edges to the same product:

```json
{"type":"brain:item","target":"board","quantity":2}
```
```json
{"type":"brain:component","target":"board","quantity":3}
```

The purchased quantity and installed quantity are independent. A change to either revises its source record. The [portable index](index.md) retains the count even when it replaces evidence with `qualified: true`. Treat that metadata as sensitive to the same extent as the source. Traversal and the optional adjacency index remain structural. Retrieve counts from the source or its verified metadata.

## Contextual one-hop reads

With context enabled, [one-hop reads](entity-graph.md) add `section` to the target and each row. Classify an event as `event`, an entity of kind `item` as `individual`, other entities and Core projects, works and assets as `subject`, a configuration record as `configuration`, and remaining neighbors as `other`. Rows include the neighbor's entity data when present. Include `quantities` only for explicitly counted roles, keyed by role in either direction. A directed edge lookup retains the original `quantity`. Show qualifications with counts. A structural match cannot establish a confirmed fact.

Optional filters `section` and `actor` intersect with direction, role and event kind before pagination. Bind both to cursors. Resolve the actor to an active, current person or organization. Match only neighboring events with a direct `brain:actor` edge to that ID. Include `actor_qualified: true` when this edge has evidence. Inspect that evidence before interpreting the match. For personal purchase history of a product, also require an incoming `brain:item` and event kind `purchase`. A generic reference, a candidate, a seller or a model's individual does not satisfy this query. Never infer a personal connection from the existence of an entry in a private Brain. Optional usage metrics (`--usage`) remain independent of row filters and cover the full neighborhood.

## Adoption and examples

Without opt-in the role spellings remain opaque and the new quantity field is invalid. Review existing collisions, dual-purpose records and redirected duplicates before activation. The reference comparator rejects silent role reinterpretation and feature removal. Preserve original records, revisions, evidence and individual identities. A missing product reference, date, seller or quantity must remain unknown until supported. Do not infer purchases from an equipment list.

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

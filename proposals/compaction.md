# Knowledge compaction — proposal

**Historical proposal:** the core retention/page binding is now normative in [Compaction](../spec/compaction.md). Remaining ideas are non-normative; old field examples are not current contracts.


Status: exploratory; not a validated v0.1 field or operation. The goal is to reduce redundant storage, context and display volume without losing protected information.

## Separate independent dimensions

- Fidelity: `exact` (byte-preserving or reversible only), `semantic` (unique facts, meaning and evidence retained), `aggregate` (explicitly permitted statistical loss), `replaceable` (current state replaces prior state), `disposable` (authorized removal after purpose ends).
- History: `none`, `snapshot`, `milestones`, `rollup`, `full`. History is independent from fidelity; an exact current manuscript need not keep every work-in-progress edit.
- Protection: explicit object, field, attachment or source restrictions override defaults. Unknown classification defers loss. A user's erasure request is a separate authorized process, not ordinary compaction.

Define policy at repository/type/object level with more specific restrictions taking precedence; an agent cannot loosen protection merely to meet a budget. A transition to weaker fidelity or history needs explicit policy authorization, not just an inferred importance score. Time and completion trigger review rather than unconditional deletion.

## Transformations

| Kind | Example | Preservation requirement |
|---|---|---|
| Temporal | Detailed project log → milestones → current state | Material changes, reasons, dates and unresolved issues |
| Semantic | Duplicate explanations → canonical concept | Unique claims, conditions, uncertainty, citations |
| Structural | Fragmented notes → coherent document | Stable IDs or redirects, content coverage |
| Relational | Redundant inferred reverse links → derived index | Distinct edge meanings and evidence |
| Statistical | Daily measurements → monthly rollup | Declared counts, units, time bounds, missingness and sufficient statistics |
| State | Repeated configuration snapshots → current state | Relevant decisions, constraints, still-needed prior states |
| Presentation | Repeated summaries, indexes, thumbnails → rebuildable caches | Canonical content and regeneration recipe |
| Audit | Verbose run logs → bounded outcomes | Unresolved failures, material authorized loss and required audit evidence |

Exact sources and completed works are never overwritten by rollups. Statistical summaries must state what was lost; weighted means need the original weights or sufficient statistics. Do not infer full temporal coverage from partial input. Never invent past details after a lossy transition.

## Review and transaction

Before a change, enumerate protected units, source/revision references, applicable rules, proposed retained or transferred units, and explicit losses. Classify each unit as retained, transferred, reproducible, authorized loss or unknown. Unknowns block destructive application. Compare hashes for exact material, check links and destinations for transferred material, and verify the regeneration inputs for derivatives. Semantic coverage requires review beyond schema validation. Use the maintenance change-set and snapshot rules. Record actual outcome, not only the plan. Audit records themselves may compact only if necessary evidence remains.

## Proposed shape (illustrative only)

```json
{
  "fidelity": "semantic",
  "history": "milestones",
  "preserve": ["rationale", "constraints", "evidence", "unresolved_issues"],
  "review_on": ["completion", "stale_state", "duplicate_found"],
  "transition": {"from": "full", "to": "milestones", "requires": "semantic_review"}
}
```

The eventual schema must define machine-checkable selectors for protected units, inheritance, transition authorization and loss reports. A field name alone cannot prove meaning preservation. Until implemented, use current maintenance policies and do not treat this proposal as permission to discard originals.

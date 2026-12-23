# Compaction — 0.1.0-draft

## Policy and coverage

Compaction reduces redundancy or detail, never a deletion quota. An optional object `retention` defines independent `fidelity` and `history` restrictions, optional `protect` selectors and `review_on` triggers. Retention is a constraint, not authorization: operation policy, protected types, selected originals and completed editions still apply. Absent retention permits no lossy compaction; preserve originals and primary datasets/assets exactly, and unique meaning elsewhere. Absent history policy does not require creating a timeline. An agent MUST NOT weaken or remove any retention restriction during ordinary maintenance. A separate explicit owner-authorized policy migration is required. Time, completion or size trigger review, not automatic loss.

| Fidelity | Meaning |
|---|---|
| exact | Preserve original bytes (or independently verified reversible representation) |
| semantic | Preserve unique assertions, evidence, uncertainty, scope and rationale |
| aggregate | Only explicitly permitted statistical loss |
| replaceable | Old state may be replaced; preserve material rationale and evidence |
| disposable | May remove after purpose ends under policy |

Actual `history` is independent of policy: `mode` is none (no retained sequence), snapshot (current state), milestones (material events), rollup (aggregated periods), full (all collected events in scope); `reduced` indicates intentional reduction; optional `from`/`until` bound represented time. Missing means unknown, not full or empty. Bounds do not imply uninterrupted coverage. From must not exceed until. A reduction MUST set reduced=true, and retain it unless restoration is evidenced. Do not invent intermediate events. Full is never a claim to cover all real-world events. A timeline with history_of pointing to a none/snapshot subject MUST fall back to current state or be omitted; milestones/rollup MUST disclose granularity and available coverage. Unknown coverage must be labeled unknown; unrelated event collections remain valid.

## Protected units

`protect` units have `kind` (pointer or file) and `selector`. A pointer is a nonempty RFC 6901 JSON Pointer into the object's JSON; a file is an exact declared content path. Resolve selectors in the pre-change object, without scripts or wildcards. Protected JSON values and file bytes MUST remain equal at the same selector and ID in ordinary maintenance. Moving protection requires a separately authorized policy migration. Missing/unresolvable protection blocks destructive changes. Protect prose as a file when exact bytes matter; semantic preservation of passages requires review. Completed chapter bodies and selected originals remain protected; purge is separate. In this draft every edition registered as a work is treated as protected. For protected_types, ordinary maintenance MUST NOT remove the object, change its type or modify declared content bytes. Other metadata can change subject to policy and protected selectors. The reference comparison conservatively protects all records, datasets and assets; it does not implement authorized lossy transformations of those types.

For [model editions](extensions/scene-3d.md), new GLBs and part maps may be appended under the model binding rules. This never permits changes to prior files, their removal or weakening protections.

## Transformations

Temporal, semantic, structural, relational, statistical, state, presentation and audit compaction are allowed within policy. Retain unique facts, dates, constraints, decisions, sources and unresolved issues. Statistical rollups MUST document inputs, time bounds, grouping, timezone when applicable, units, counts/denominators, weighting, missingness and loss. Derived data are reproducible only if inputs and recipe remain; a summary of discarded input is not reversible. Audit compaction must retain material loss, unresolved errors and required evidence.

## Change contract

A compact ChangeSet MUST enumerate affected units with object, selector, reason and disposition: retained, transferred, reproducible, authorized_loss or unknown. Transferred requires destination; reproducible requires retained inputs and recipe in reason. Authorized loss needs explicit applicable policy and review. Unknown blocks application. No conflicting or duplicate unit dispositions. Check base/expected revisions, protection, actual coverage and destinations; stage, verify, publish atomically, and record actual outcome separately. A plan is not an execution report. Schema/fixture checks cannot prove completeness, authorization or meaning preservation. Reference comparison checks a subset of the contract and does not permit policy migration or erasure. A maintainer MUST enforce retention history and fidelity independently of that comparison. History modes are not a total ordering: changing milestones to rollup can lose different information. Review each lost unit rather than comparing enum ranks.

Moving a recorded history start forward, moving its end backward or dropping a known bound requires disclosure even when history.mode is unchanged. Compare instants across offsets. The conservative comparator requires reduced=true in these cases and rejects dropping the history declaration. This flag alone does not authorize loss.

Identify a unit by object ID, selector kind and literal selector across the entire plan. Declare it once. A transfer destination must be among that change's targets and remain canonical in the staged result. The reference comparator checks retained units at the original selector for equality. Transfer semantics, reproducibility and permitted loss remain review responsibilities.

For protected content preserve the relative declaration order of existing primary files as well as their bytes. A reader can consume those files in sequence. When comparing a staged snapshot against a plan, the reference comparator requires a compact operation with an affected unit for the same object if existing history changes mode, first reports reduction, loses a known bound or narrows its interval. This applies even if a previous reduction was disclosed. Extending a bound alone does not require compaction.

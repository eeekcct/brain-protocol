# Maintenance — 0.1.0-draft

## 1. Purpose

Distillation maintains canonical, useful knowledge, not an ever-growing collection of notes. Every run includes maintenance, even with no new records. File or change counts are not targets; a no-op is valid. Respect repository retention policies. Defer destructive changes when authorization is unclear.

## 2. Execution contract

1. Read the current snapshot, policy, ingestion cursor and pending queue; select a bounded scope. Lack of source access is not evidence that there is no new input.
2. Search existing IDs, aliases, tags, relations and equivalent concepts before creating objects. Match meaning, subject and scope. Update a canonical object when possible.
3. Review a rotating portion of existing knowledge independently of new inputs: duplication, stale state, splitting, consolidation, broken links and inconsistent structure. Record incomplete work and a continuation point when the budget is exhausted.
4. Plan a change set with reasons, target IDs, expected revisions, evidence, destinations and potential loss. Check policy; do not apply pending approvals.
5. Stage changes and validate structure, references, policy, original hashes and differences. Review whether unique meaning, evidence, dates, certainty and applicability survive consolidation or pruning. Mechanical validation alone cannot prove this.
6. Commit atomically only if the base snapshot and expected revisions match. Reconcile on conflict. Git may use one commit and compare-and-swap on the expected HEAD. Do not describe partial success as full success.
7. Read back remote state when applicable. Advance ingestion cursors under [Ingestion](ingestion.md), with durable accounting of successful, excluded and retryable input. Use stable source keys and content hashes to avoid duplicate imports. Report actual changes, deferred work, errors and the next review scope.

## 3. Operation semantics

| Operation | Required meaning |
|---|---|
| create | Allocate a new ID and explain why an existing canonical object is insufficient |
| enrich | Integrate new knowledge into the same ID |
| revise | Correct or update current state without conflating old and current decisions |
| merge | Consolidate overlapping knowledge into one canonical object; redirect old IDs and transfer evidence and links |
| split | Keep original ID as parent, overview or canonical object; no ambiguous multi-target redirect |
| refactor | Improve structure, taxonomy or text while preserving meaning |
| archive | Exclude from ordinary search/listing while retaining history and unique information |
| supersede | Link distinct replacement knowledge; mark old knowledge superseded |
| prune | Remove unnecessary content with no unique meaning; retain a tombstone for retired IDs and handle incoming links |
| compact | Reduce redundancy or detail under authorized retention constraints; enumerate dispositions |
| conflict | Record unresolved contradictions as unreviewed or disputed |
| purge | Request erasure including originals, caches and history; separately authorized, implemented and verified |

Preserve IDs wherever possible. Merge into the best existing canonical object and flatten redirects. Preserving history does not require displaying every historical detail in current views.

## 4. Policy

The manifest references `maintenance.json`. Policy may declare per-operation `allow`, `conditional` or `deny`, protected types and review budgets. Unspecified operations are denied; purge always requires explicit authorization. Conditional operations require human approval or an explicitly configured condition. The standard `no_unique_information` condition requires semantic review. Originals selected for preservation and completed works are protected by default. Exclude prohibited inputs first; secrecy, erasure requests, consent and rights take precedence.

- Records selected as originals are immutable; temporary inputs follow retention policy.
- Concepts and claims are updated in place, not extended forever with obsolete explanations.
- Preferences and projects distinguish current state, scope and material historical evidence.
- Decisions and experiences preserve important rationale and lessons.
- Completed works are immutable; revisions are distinct editions. Draft collection follows policy.
- Primary datasets and assets are not replaced by lossy summaries.

## 5. Recurring review

Daily: review new inputs and related objects plus a bounded slice of existing knowledge. Weekly-equivalent: review potential duplicates, isolated objects, stale state and broken references across domains. Monthly-equivalent: reconsider taxonomy, granularity and collections. Cadence is configurable. Age, isolation or low access counts alone are not deletion grounds.

Change sets follow `schema/changeset.schema.json` and include base, operation, reason, target and expected revision. Record results separately after validation; distinguish plans from actual success. Report measurable counts (broken links, duplicate IDs, pending candidates, unreviewed provenance and coverage) separately from human or AI semantic judgments. Do not invent quality scores or require deletion quotas.

[Compaction](compaction.md) defines retention, actual history and loss reports. The no_unique_information condition may also apply to compact; it does not permit unique loss.

Maintain entry points, collection projections and default views alongside content. Reconcile references, regenerate any declared index in staging and validate exact metadata before atomic publication. Do not turn navigation changes into a reason to prune canonical knowledge. See [Entry points and projections](projections.md) and [Index and synchronization](index.md).

[Compatibility](compatibility.md) distinguishes deferred interpretation from loss. Preserve opaque optional values and unknown relation pairs, defer destructive changes affecting them, and do not prune unlisted material merely for being outside the manifest.

Review category meaning, multiple assignments, ambiguous aliases, hierarchy and collection predicates as part of ordinary maintenance. Reclassify only with evidence; retain stable identity, reconcile references before publishing and do not prune merely because classification is absent. See [Taxonomy](taxonomy.md).

Include deferred classification/interpretation in bounded recurring review. Apply admission scope and idempotent source reconciliation before adding opaque originals; keep recoverable reasons and continuation references rather than endlessly importing copies. See [Compatibility](compatibility.md).

## Plan and staged snapshot checks

Expected revisions refer to the same immutable base, including repeated targets across operations. Use null for a new ID. Internal evidence references must exist in the base and cannot claim future revisions. Each changed object must be covered by the plan. Use create or split for new objects, prune for retired identities, merge for redirects, archive for archival and supersede for replacement. A merge names an existing canonical destination among at least two targets. All other merge targets resolve directly to it after the change. A supersede operation keeps the original IDs with status superseded and names a distinct canonical destination whose supersedes relations point to the replaced IDs. A policy denial or unspecified operation blocks ordinary application. Purge remains separate.

The reference tool checks plan shape without a base. With `--before BASE --changeset PLAN` it compares the staged objects with base revisions, operation policy, declared targets, selected outcomes and protected units. Supply `--base-id ID` from the storage adapter to compare the independently obtained snapshot identifier against plan.base. Otherwise the identifier is explicitly unchecked. A caller must still verify the actual base at atomic publication. Conditional operations and authorized losses require separate evidence and review. Neither the plan nor a passing comparison grants approval, proves completeness or checks the semantics of every operation. Manifest-only changes and external side effects need independent review.

During [entity graph maintenance](entity-graph.md), distinguish corrections from new occurrences. Preserve independent sources and invalidate derived neighborhoods on both sides of a changed reference.

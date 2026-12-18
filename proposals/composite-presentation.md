# Composite presentation — proposal

**Historical proposal:** the core retention/page binding is now normative in [Presentation](../spec/presentation.md). See [Extended views](../spec/extensions/views.md) for the now-defined view and aggregation subset. The text below is historical and non-normative; it is not a current contract.


Status: exploratory. A viewer should construct useful experiences from portable semantic definitions, not application-specific screen layouts or executable code.

## Proposed page composition

A page groups ordered, labeled sections. Each section references a collection, a single object, or a declared dataset projection and selects a supported view. Readers choose responsive layout, navigation, typography and platform behavior. Core identity, access, provenance and retention rules apply to every section independently. Unsupported views fall back to a list or metadata; empty, partial, archived and unavailable are different states. Avoid hiding unknown values or fabricating data.

Candidate new views: tree (acyclic hierarchy), calendar (time intervals), route (ordered geographic points, explicit CRS and units), model (declared media and capability), comparison (shared typed attributes), kanban (declared state), diff (available revisions), recipe (ordered steps and typed quantities), dashboard (composition of sections). These are not mandatory reader features yet.

## Data and compaction

Queries remain declarative and bounded; never evaluate repository-supplied scripts. Aggregation definitions must identify source snapshots, grouping, time zone, units, missing data, weighting and whether the result is derived or canonical. Do not execute arbitrary expressions. Timeline sections use retained events, not fabricated intermediate history; after a snapshot-only transition they may be omitted or show the limited coverage. A reader must not depend on discarded history for its basic display. Preserve optional view definitions across writers even when unsupported.

Example: a fictional activity page includes a monthly chart, recent-record list and route preview; an engineering project page includes current state, rationale, related documents and material milestones. The same datasets and objects remain usable in other viewers.

The next revision must define a bounded page schema, projection and aggregation semantics, supported-capability declaration and fixtures for fallback. No new field is accepted as normative in v0.1 yet.

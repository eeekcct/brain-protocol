# Migration — 0.1.0-draft

Migrate an existing Markdown repository gradually, on a separate branch or copy, without destructive changes.

1. Read its README, agent instructions and retention, publication and access policies. Existing restrictions take precedence. Do not replicate conversations or secrets without authorization.
2. Scan existing indexes and files; distinguish canonical knowledge, originals, works and derived data. Assign stable IDs to meaningful units. Keep the path-to-ID migration map private.
3. Move Markdown unchanged as content. Transfer recorded sources, dates and certainty without inventing unknown values. If required storage timestamps are unavailable, use migration registration time, distinct from observation time. For unknown underlying provenance, cite the legacy document locator and mark unreviewed.
4. Map profile to preference/concept, learning to concept/claim, development to project/decision, recipes to concept/work, creative material to work/record, and measurements to dataset as appropriate. Collections can reproduce useful directory organization.
5. Map books to works, editions and chapters. Compare hashes of completed manuscripts. Treat indexes and listings as rebuildable derivatives.
6. Run mechanical validation and semantic review; verify unique information, provenance, links and edition resolution. Dry-run the maintainer and compare old/new reader output.
7. Switch only after approval. Preserve rollback unless it would conflict with an explicit erasure request.

No particular repository, viewer or scheduled task is modified by this draft.

Apply [Compatibility](compatibility.md) to material without a reliable type or binding. Retain authorized originals as records/assets or leave them untouched with recoverable migration accounting; do not force classification.

Do not mechanically promote all directory names, tags or aliases to categories. Create stable category concepts only where the distinction is useful and supported by evidence; unclassified material may remain unassigned. See [Taxonomy](taxonomy.md).

Adopt [object roots](storage.md) and [local chapters](presentation.md) independently, only when consumers support each required feature. Tags alone can be added to existing works without either feature. For an existing chapter with independent references, provenance or retention, preserve the object form. Folding a registered chapter into a work is a separate reviewed migration, outside ordinary snapshot comparison. Account for every old ID and inbound reference, protected selector, chapter order, byte hash and saved position. Keep an explicit old-to-new mapping and test restoration. A redirect to a work alone cannot identify an individual chapter. Defer the conversion if these guarantees cannot be met.

Before enabling [entity graph](entity-graph.md), review legacy role collisions and upgrade readers and writers. Preserve ordinary references unless evidence establishes a more specific role. Rebuild declared indexes before publication.

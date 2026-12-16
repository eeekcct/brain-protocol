# Compatibility, unclassified and unavailable data — 0.1.0-draft

The ability to preserve knowledge is independent of the ability to interpret, classify, transform or render it. A reader's missing capability is not a defect in otherwise valid data. A missing or invalid input is not permission to invent, discard or silently convert it. Apply collection scope, authorization, secrecy, consent, retention and erasure policy first; preservation is not an instruction to copy prohibited data.

## 1. Classify only as far as the evidence permits

Use an existing core type where its primary meaning fits. For authorized material that cannot yet be reliably classified, use a record for an original observation, text or source record, or an asset for an opaque file or media artifact. Declare the original bytes as primary content or attachment, with the actual media type if known, otherwise application/octet-stream. These are ordinary canonical objects, not a new unknown type. Do not claim a decoded meaning merely because the bytes have been retained.

When classification or conversion is deferred, a writer SHOULD provide a truthful title and, if useful, a summary of what is known and why it is deferred. Use existing tags or the ingestion queue for discovery/review; no reserved tag, automatic deletion deadline or extra lifecycle state is introduced. Preserve the original under exact retention where possible, e.g. fidelity=exact, history=snapshot for a retained current source; history must describe actual coverage independently. Ordinary maintenance MUST NOT discard or modify unknown original bytes on the assumption they contain no useful information.

A structured format not supported by the dataset binding (for example an unconverted JSON or Parquet source) may be retained as a record or asset. Do not label it a conforming dataset until its typed binding is valid. If a safe conversion is possible, retain authorized original bytes and register a separate derived object with exact source ID/revision and provenance, or perform a reviewed migration preserving identity and content as appropriate. Do not silently round, flatten, reinterpret units or replace unknown fields. Unknown values are not empty data.

For extra structured semantics on a valid core object use namespaced extensions or third-party profiles, not arbitrary core fields or invented type discriminators. Preserve their JSON values without requiring byte-identical JSON serialization. A namespace must not impersonate the reserved brain profile namespace. A capability essential to correct interpretation belongs in required_features; do not hide it in an optional extension. This draft introduces no executable extension or arbitrary type registry.

Admission to the Brain is a separate decision from classification. The Maintainer MUST apply collection scope, expected lasting usefulness, duplication, rights and retention policy before importing opaque material. Reconcile with existing originals and ingestion receipts; do not create another fallback object merely because a retry cannot interpret the same source. Use a bounded admission/review budget. If that budget is exhausted, defer recoverable inputs under the ingestion contract rather than accumulating unlimited copies or marking them handled without preserving them.

For an admitted item with deferred interpretation, the Maintainer MUST keep a recoverable review reference to its stable object ID or source identity, the unresolved reason and the continuation scope, using existing maintenance records, tags/collections or ingestion accounting as appropriate. Include a rotating portion of this backlog in recurring maintenance, and reconsider when relevant classification, reader or conversion capabilities change. A review may resolve classification, preserve an original intentionally, consolidate duplicates or defer again with a reason. No mandatory universal tag, new status, queue file, automatic expiration or deletion quota is introduced. Lack of classification alone is neither an admission criterion nor a reason for loss.

## 2. Compatibility and failure states

The following distinctions are semantic outcomes, not new object status values or a required wire enum.

| Condition | Reader | Writer / Maintainer |
|---|---|---|
| Valid core object, unsupported media | Authorized metadata, media type, and reason; safe explicit export where supported | Preserve declared bytes and metadata; no forced conversion |
| Valid core object, unknown optional profile/extension | Core fallback; no invented semantics | Preserve unknown values; defer destructive transformations affecting them |
| Known view/projection, unsupported implementation | Authorized list/link fallback with reason; never label it the requested computed result | Preserve definition; do not remove it merely because a reader lacks support |
| Unknown relation vocabulary | Display literal relation type where authorized, no inferred semantics | Preserve relation and reference; reconcile only with justified knowledge |
| Unknown protocol version or required feature | Explicitly unsupported; at most authorized uninterpreted file/metadata inspection or independently safe supported subset, not a conforming interpretation | Refuse semantic writes; obtain a compatible implementation or explicit migration |
| Unknown core type, unknown top-level field or unknown core view kind in this version | Invalid for this draft; do not guess a type or execute unknown data | Do not publish as conforming; retain source separately if authorized, diagnose and repair through explicit migration |
| Malformed JSON, missing required field, unsafe path, missing declared file or broken required reference | Invalid or unavailable, with reason; do not present as valid empty content | Reject publication; stage repair from evidence, never invent a replacement |
| Optional field absent | Unknown or unspecified unless the field has an explicit normative default | Preserve absence; do not synthesize facts |
| Present null in a typed dataset | Missing measurement/value, not numeric zero, false or empty string | Preserve missingness and applicable denominator/count semantics |
| Authorized data not retrieved, truncated, resource-limited or unsupported | Unavailable or partial; disclose coverage, not definitive no-match or zero | Defer affected operations until adequate evidence is available |
| Permission denied or access revoked | Do not reveal protected metadata, content or counts | Respect authorization and erasure; not an import success |
| Authorized complete result contains no matches | Empty | No invented items |

An unknown type or malformed object is different from a well-formed record/asset whose content is opaque. An unfamiliar future version may be valid under its own contract but is not valid under this draft. Raw inspection must remain subject to path safety, limits and authorization; never execute input or implicitly fetch external resources. Stale derived results and reduced history retain their existing disclosure requirements.

## 3. Existing repositories and ingestion

An unlisted regular file is outside canonical object membership, not necessarily unnecessary or invalid. A file browser MAY expose authorized unlisted files separately without treating them as protocol objects. Do not include them in canonical search counts, collection membership, projections or indexes; disclose the scope of search. Do not fetch an entire repository merely to discover unlisted files during ordinary indexed reading.

Migration inventories authorized legacy material in scope. Classify when possible, retain eligible unclassified material as above, or leave it untouched outside canonical membership with a recoverable migration record. Files intentionally out of scope (configuration, build artifacts, secrets, etc.) need not be imported. Ordinary protocol maintenance MUST NOT remove unlisted source files merely because they are absent from the manifest. Explicit owner-approved cleanup and erasure are separate. Do not copy secrets or inaccessible content into an object or error report.

Ingestion uses existing pending/failed for unresolved retryable inputs with a reason and recoverable locator as applicable. An original successfully retained as a record/asset can be handled without claiming successful semantic extraction; separately track deferred interpretation in maintenance review. Use ignored only for deliberate policy exclusion, not for parse errors or missing capability. Advance cursors only under the existing ingestion accounting/recoverability contract. No new receipt status or queue format is defined.

## 4. Preservation and conformance

Preserve unknown optional manifest extensions and object extensions/profiles in an ordinary rewrite at the same stable identity. Preserve unknown relation pairs. Removing or changing an opaque value, deleting its containing object or converting it to a redirect is not justified by inability to interpret it. If a proposed merge, split, relocation or pruning could change opaque semantics or references, defer it unless a compatible implementation and explicit review establish preservation or applicable authorized loss. Authorized erasure overrides preservation, through its separate contract.

The reference snapshot comparator is conservative: it preserves existing manifest extensions, object extensions, non-brain profiles and unknown relation pairs at their existing identity, rejects removal or redirection that would lose them, and permits additions. It treats all third-party values as opaque; it is not a migration or extension-aware transformation engine. The comparator also keeps the existing exact-byte protection for records and assets. It cannot prove preservation of hidden references, access rights, arbitrary unlisted files, or actual semantic equivalence; maintainers must account for these separately. No whole-tree scan is added to reader startup or index generation. The metadata index remains a derived projection and intentionally omits extensions and profile payloads except the explicit [category marker](taxonomy.md) and, with the [entity graph feature](entity-graph.md), entity and event profiles.

See [Core](core.md), [Profiles](profiles.md), [Migration](migration.md), [Ingestion](ingestion.md), [Compaction](compaction.md), [Presentation](presentation.md) and [Index](index.md).

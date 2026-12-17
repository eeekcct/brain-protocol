# Reference details — 0.1.0-draft

## Describe the subject

Use the existing subject ID. A useful `summary` describes what the subject is. Put longer explanations in declared primary content and stable, typed facts in [properties](entity-graph.md). Keep a model's specifications on the model, a particular unit's configuration on the individual and its purchase price on the transaction. Do not copy a model's default configuration to an individual without evidence. A technology can have documentation and a book can have a publisher page. A project can link to its repository directly.

The following version 1 [profiles](profiles.md) are independent options. Declare each used feature in `required_features`. Existing objects need no migration. Preserve the original sources, conflicting accounts and relevant edition or measurement conditions. Respect collection scope, rights and visibility. No enrichment, external lookup or complete set of properties is required.

## Web links

Declare `brain:web-links-v1` for `brain:web-links` on any live object. It works independently of the entity graph. Its ordered `data.links` contains 1–64 entries. Each requires:

- `rel` describes the destination's purpose. Use `homepage` for the subject's main page, `specifications` for a data sheet, `manual` for operating instructions, `documentation` for documentation, `repository` for a source repository, `support` for help or `reference` for other references. Namespaced roles are allowed. Preserve unfamiliar roles without guessing their meaning.
- `url` is an absolute URI of at most 4096 characters starting with `https://` or `http://`, with a nonempty host. Use ASCII URI syntax and percent-encode non-ASCII path or query data. Forbid user information and percent escapes in the authority. An explicit port must be 1–65535. Do not store secrets or temporary access tokens.

Each exact (rel, url) pair MUST be unique within the object. The same URL can serve two purposes. A nonblank plain text `label` and `verified_at` are optional. A role or label cannot authenticate a destination. Treat URLs as untrusted. Show the actual destination before opening, require an explicit user action and apply local navigation policy. Validation, indexing and reading MUST NOT implicitly fetch links, load previews or transmit Brain data.

Use `relations` for local objects and [external-links](linked-graph.md) for pinned objects in other Brains. Web links create no graph edges and supply no implicit evidence. If a linked page supports a fact, cite its exact URL separately as a Core source `locator`, with a `selector` where useful. Moving or removing a navigation link MUST NOT silently rewrite historical citations.

## Evidence for individual properties

Declare `brain:property-evidence-v1` and `brain:entity-graph-v1` for `brain:property-evidence`. Its `data.by_key` maps 1–64 keys to evidence. Every key MUST exist verbatim in the same object's `brain:properties.data.values`. A value has one canonical representation. Missing evidence leaves its individual review and check time unknown. Do not infer them from the object or a related subject.

Each entry requires [Core provenance](core.md), including assertion, review and one or more sources. Apply the same reference and revision checks as for object sources. Keep object-level provenance wherever required. Optional nonblank `label` describes the property and `condition` states its applicability, such as the band fitted during weighing. Show the condition and any dispute with the value. Preserve distinct stable variants with separate keys. Use separate claims for independently changing or contested accounts.

For [usage metrics](entity-graph.md) with evidence on `brain:distance`, include the distance only for a confirmed observation or statement without a condition. Otherwise omit it from both the sum and measured count. This restriction leaves the event and instrument checks and eligible run count intact. Values without individual evidence retain the existing metric rules.

## Verification and maintenance

Optional `verified_at` is an RFC 3339 instant with offset, no later than the owner's `updated_at`. On a link it records checking the destination for that purpose. On a property it records checking that value under the stated conditions against its sources. Neither implies confirmation, current validity or a check of the whole object. Omit unknown times. Never substitute import or formatting time.

Reassess evidence when a value, condition or source changes. A changed value or condition under the same key MUST drop its old verification time or record a later substantive check. Preserve independent evidence according to retention policy. Revise the owner and rebuild affected indexes. The reference comparator checks consecutive snapshots for reused or earlier verification times on changed values or conditions and rejects removal of either feature without separate migration review. It cannot verify truth, link availability or whether a check took place.

## Reading and testing

Keep both profile payloads out of [index metadata](index.md). Retrieve the authorized canonical object for details. A missing canonical read is unavailable. Never infer an empty property list from an index. Do not inherit properties via graph traversal.

The [synthetic example](../examples/reference-details/objects/clock/object.json) shows a watch with a conditional mass, a local handbook citation and an unsourced individual property. The reference graph reader returns primary file declarations, links and values paired with available evidence. It reads no remote pages.

```sh
python tools/validate.py examples/reference-details
python tools/neighborhood.py examples/reference-details clock --details
```

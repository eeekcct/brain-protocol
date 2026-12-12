# Conformance — 0.1.0-draft

Declare exact spec revision, profiles, supported features/media/views and evidence. Profiles are independent.

| Profile | Required contract |
|---|---|
| Reader | Version, stable ID resolution, active listing, basic search, visibility boundary, text or safe metadata fallback, report unsupported/partial/reduced coverage |
| Writer | Preserve IDs, revisions, unknown optional extensions and canonical content; validate paths/references; reject unknown required features; atomic publication |
| Maintainer | Writer plus policy, reconciliation, rotating review, staged changes, expected revision/protection checks, defer unknown loss, actual outcome evidence |

Graph, timeline, bookshelf, table, chart, map, gallery and page rendering are optional capabilities; list them and implement fallback when unsupported. A page can fall back to an ordered list of section links. No AI algorithm or UI layout is prescribed. Shared cases in conformance/cases.json describe language-neutral mutations of the synthetic fixture and expected validation outcomes. Python is a limited reference runner, not a profile certificate. Authorization, semantic preservation, factual correctness and actual atomicity need separate evidence.

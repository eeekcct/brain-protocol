# Brain Protocol

An open draft specification for maintaining, distilling, and presenting personal knowledge across human and AI tools. It is independent of any particular viewer, Git host, model, or storage service.

**Status:** 0.1.0-draft; experimental and subject to incompatible changes. English is authoritative. [日本語版](docs/ja/README.md).

## Specification

- [Core](spec/core.md): identity, objects, provenance, relations, file binding.
- [Maintenance](spec/maintenance.md): distillation, consolidation, pruning, transactions, review.
- [Presentation](spec/presentation.md): discovery, collections, search, books, charts, maps.
- [Migration](spec/migration.md): non-destructive adoption of existing repositories.
- [Compaction proposal](proposals/compaction.md): retention, semantic and temporal compaction, protection and verification.
- [Composite presentation proposal](proposals/composite-presentation.md): reusable pages and additional views.

The proposals are not normative yet. Their fields are not accepted by the current core schemas outside namespaced extensions. The reference validator covers the existing draft file binding, not automated semantic review or the proposals.

## Try it

Python 3.10+ and jsonschema are required.

```sh
python -m pip install -r requirements.txt
python tools/validate.py examples/demo
python -m unittest discover -s tests -v
```

`schema/` contains JSON Schema 2020-12 definitions. `examples/demo/` is synthetic. `tools/validate.py` checks structure, references, local paths, books and datasets. It cannot establish factual correctness, semantic equivalence, consent, authorization, encryption, or verified erasure. A network API, synchronization, a full viewer and a distillation engine are out of scope for this draft.

Do not publish real personal knowledge, private identifiers, credentials or logs in this repository.

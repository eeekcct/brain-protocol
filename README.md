# Brain Protocol

An open draft specification for maintaining, distilling, and presenting personal knowledge across human and AI tools. It is independent of any particular viewer, Git host, model, or storage service.

**Status:** 0.1.0-draft; experimental and subject to incompatible changes. English is authoritative. [日本語版](docs/ja/README.md).

## Specification

- [Core](spec/core.md): identity, objects, provenance, relations.
- [Maintenance](spec/maintenance.md): distillation, consolidation, pruning, transactions, review.
- [Presentation](spec/presentation.md): discovery, collections, search, books, charts, maps.
- [Migration](spec/migration.md): non-destructive adoption of existing repositories.
- [Storage](spec/storage.md): portable file binding.
- [Compaction](spec/compaction.md): retention, protected units and coverage.
- [Conformance](spec/conformance.md): profiles and shared cases.
- [Specification index](SPEC.md), [release policy](RELEASES.md), [implementations](implementations.md).

Compaction and composite pages are normative draft fields; computed aggregations and additional views remain proposals. The validator is not a semantic reviewer or authorization engine.

## Try it

Python 3.10+ and jsonschema are required.

```sh
python -m pip install -r requirements.txt
python tools/validate.py examples/demo --changeset examples/changeset.json
python -m unittest discover -s conformance/tests -v
```

`schema/` contains JSON Schema 2020-12 definitions. `examples/demo/` is synthetic. `tools/validate.py` checks structure, references, local paths, books and datasets. Use `--before BASE` for conservative snapshot comparison; this is not a transaction executor or authorization check. It cannot establish factual correctness, semantic equivalence, consent, authorization, encryption, or verified erasure. A network API, synchronization, a full viewer and a distillation engine are out of scope for this draft.

Do not publish real personal knowledge, private identifiers, credentials or logs in this repository.

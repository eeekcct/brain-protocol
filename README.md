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

- [Profiles](spec/profiles.md)
- [Lifecycle](spec/lifecycle.md)
- [Ingestion](spec/ingestion.md)
- [Paged storage](spec/paging.md)
- [Derivation and projection](spec/derivation.md)
- [Extended views](spec/views.md)
- [Entry points and projections](spec/projections.md)
- [Index and synchronization](spec/index.md)
- [Compatibility and unavailable data](spec/compatibility.md)
- [Classification and taxonomy](spec/taxonomy.md)
- [Entities, events and neighborhoods](spec/entity-graph.md)
- [Subjects, configurations and personal history](spec/entity-context.md)
- [Subject descriptions, web links and property evidence](spec/reference-details.md)
- [Typed relations, evidence, traversal and cross-Brain references](spec/linked-graph.md)

Compaction, composite pages, profiles, lifecycle, ingestion, derivation and extended views are normative draft contracts. The reference resolver implements object projections, metrics, calendar rollups, map points and route segments; it is not a renderer. The validator is not a semantic reviewer or authorization engine.

For efficient reading, the writer builds optional [projection catalogs](spec/index.md#optional-projection-catalogs) and can [pack consecutive chapters](spec/presentation.md#packing-local-chapters) into verified UTF-8 files. The draft adds required byte ranges for local chapters. Pin the matching revision for readers and writers.

## Try it

Use Python 3.10+ with the dependencies in requirements.txt. The interoperability test also uses Node.js 18 or later.

```sh
python -m pip install -r requirements.txt
python tools/validate.py examples/demo --changeset examples/changeset.json
python tools/validate.py examples/entity-graph
python tools/neighborhood.py examples/entity-graph watch-1 --usage
python tools/validate.py examples/entity-context
python tools/neighborhood.py examples/entity-context board --direction in --role brain:item --event-kind purchase --actor jo
python tools/neighborhood.py examples/entity-context setup --role brain:component
python tools/validate.py examples/reference-details
python tools/neighborhood.py examples/reference-details clock --details
python -m unittest discover -s conformance/tests -v
python tools/view_resolver.py examples/demo activity monthly
python tools/view_resolver.py examples/measurements activity table --offset 1 --limit 1
python tools/view_resolver.py examples/views activity monthly
python tools/view_resolver.py examples/views activity route
python tools/view_resolver.py examples/bookshelf library by-shelf --projection
python tools/paged.py pack examples/bookshelf /tmp/brain-paged
python tools/view_resolver.py /tmp/brain-paged library by-shelf --projection --limit 1
python tools/paged.py unpack /tmp/brain-paged /tmp/brain-flat
python conformance/paging_scale.py
```

The [bookshelf fixture](examples/bookshelf) demonstrates source and lead tags, optional [object roots](spec/storage.md) and [local chapters](spec/presentation.md). The two storage features require explicit reader support. Tags and [index preview](spec/index.md) work with the existing layout.

`schema/` contains JSON Schema 2020-12 definitions. `examples/demo/` is synthetic. `tools/validate.py` checks structure, references, local paths, books and datasets. Use `--before BASE` for conservative snapshot comparison; this is not a transaction executor or authorization check. It cannot establish factual correctness, semantic equivalence, consent, authorization, encryption, or verified erasure. Portable snapshot/index synchronization semantics are specified; network APIs, transport implementation, a full viewer and a distillation engine are out of scope.

Do not publish real personal knowledge, private identifiers, credentials or logs in this repository.

The [measurement fixture](examples/measurements) demonstrates immutable CSV parts and bounded table reads. See [dataset bindings](spec/presentation.md#appendable-datasets) and [staged plan checks](spec/maintenance.md#plan-and-staged-snapshot-checks).

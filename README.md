# Brain Protocol

An open draft specification for maintaining, distilling, and presenting personal knowledge across human and AI tools. It is independent of any particular viewer, Git host, model, or storage service.

**Status:** 0.1.0-draft; experimental and subject to incompatible changes. English is authoritative. [日本語版](docs/ja/README.md).

## Specification and guides

- [Specification map](SPEC.md) covers shared data, storage, maintenance and queries.
- [Extension registry](spec/extensions/README.md) lists publishing, products, transactions, creative works and running.
- [Blueprints](spec/extensions/blueprint.md), [recipes and runs](spec/extensions/recipes.md) and [3D models and scenes](spec/extensions/scene-3d.md) are optional profiles.
- [Fabrication from drawings](spec/extensions/fabrication.md) adds a bill of materials and records which design revision was tested without a model or generator.
- **Breaking draft change.** Pin reader and writer revisions and follow the [migration guide](guides/migration.md).
- [Authoring](guides/authoring.md) and [reader examples](guides/readers.md) illustrate local choices.
- [Release policy](RELEASES.md) and [implementation status](implementations.md).

## Try it

Use Python 3.10+ with the dependencies in requirements.txt. The interoperability test also uses Node.js 18 or later.

```sh
python -m pip install -r requirements.txt
python tools/validate.py examples/demo --changeset examples/changeset.json
python tools/validate.py examples/blueprint
python tools/validate.py examples/fabrication
python tools/validate.py examples/recipe
python tools/validate.py examples/scene
python tools/validate.py examples/entity-graph
python tools/neighborhood.py examples/entity-graph watch-1
python tools/running.py examples/entity-graph watch-1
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

The [bookshelf fixture](examples/bookshelf) demonstrates source and lead tags, optional [object roots](spec/storage.md) and [local chapters](spec/extensions/publishing.md). Works require the publishing extension. The two storage features require explicit reader support. Tags and [index preview](spec/index.md) work with the existing layout.

`schema/` contains JSON Schema 2020-12 definitions. `examples/demo/` is synthetic. `tools/validate.py` checks structure, references, local paths, books and datasets. Use `--before BASE` for conservative snapshot comparison; this is not a transaction executor or authorization check. It cannot establish factual correctness, semantic equivalence, consent, authorization, encryption, or verified erasure. Portable snapshot/index synchronization semantics are specified; network APIs, transport implementation, a full viewer and a distillation engine are out of scope.

Do not publish real personal knowledge, private identifiers, credentials or logs in this repository.

The [measurement fixture](examples/measurements) demonstrates immutable CSV parts and bounded table reads. See [dataset bindings](spec/presentation.md#appendable-datasets) and [staged plan checks](spec/maintenance.md#plan-and-staged-snapshot-checks).

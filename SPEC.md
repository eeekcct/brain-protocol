# Brain Protocol specification

0.1.0-draft. English is authoritative. Pin the exact revision. [日本語版](docs/ja/SPEC.md)

## Normative contracts

Start with [conformance](spec/conformance.md) and [compatibility](spec/compatibility.md). Reader, Writer and Maintainer are independent roles. Apply the contracts for the data and operations you support. A client can read a record without supporting a graph query or rendering a bookshelf.

| Area | Contracts |
|---|---|
| Core | [Identity, content and provenance](spec/core.md) · [Profiles](spec/profiles.md) · [Lifecycle](spec/lifecycle.md) · [Classification](spec/taxonomy.md) |
| Graph data | [Entities and events](spec/entity-graph.md) · [Context](spec/entity-context.md) · [Evidence and links](spec/reference-details.md) · [Typed and cross-Brain relations](spec/linked-graph.md) |
| Storage | [File binding](spec/storage.md) · [Index and snapshots](spec/index.md) · [Paging](spec/paging.md) · [Adjacency index](spec/adjacency.md) |
| Maintenance | [Operations and policies](spec/maintenance.md) · [Ingestion](spec/ingestion.md) · [Compaction](spec/compaction.md) · [Migration](spec/migration.md) |
| Query | [Discovery, collections and datasets](spec/presentation.md) · [Entry points and projections](spec/projections.md) · [Derivation](spec/derivation.md) · [Aggregates](spec/query/aggregates.md) · [Graph queries](spec/query/graph.md) |
| Extensions | [Declaration rules and domain registry](spec/extensions/README.md) · [Optional views](spec/extensions/views.md) |
| Profiles | [Blueprints](spec/extensions/blueprint.md) · [Fabrication from drawings](spec/extensions/fabrication.md) · [Recipes and runs](spec/extensions/recipes.md) · [3D models and scenes](spec/extensions/scene-3d.md) |

The written specification defines semantics. [JSON Schema](schema) defines shape. A discrepancy is a defect. A required feature must be understood before semantic writes. An optional capability must meet its contract when claimed. Missing capability never establishes empty data.

## Informative resources

[Authoring](guides/authoring.md), [reader examples](guides/readers.md), [draft migration](guides/migration.md), [proposals](proposals), [tools](tools) and [fixtures](examples) do not add conformance requirements. Implementation notes and examples within the contracts illustrate choices. Test results provide evidence for the cases exercised.

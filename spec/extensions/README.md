# Extension registry

Declare these exact IDs in the manifest’s `required_features` when using their features. Declarations are cumulative. Unknown required features block semantic writes and require an explicit unsupported result. See [compatibility](../compatibility.md).

| ID | Trigger | Also required |
|---|---|---|
| [`brain:publishing-v1`](publishing.md) | Any work | `brain:local-chapters-v1` for chapter paths |
| [`brain:products-v1`](products.md) | Failure event, model or manufacturer role, configuration roles | Graph, plus context for configuration |
| [`brain:transactions-v1`](transactions.md) | Purchase, sale, transfer, ownership or seller role | Graph, plus context for seller or quantity |
| [`brain:creative-works-v1`](creative-works.md) | Creative roles, including external uses | Graph and `brain:relation-types-v1` |
| [`brain:running-v1`](running.md) | Run event | Graph |

Graph means `brain:entity-graph-v1`, context means `brain:entity-context-v1`. The graph, context and typed-role flags still determine whether their respective role spellings have defined semantics. Without the parent feature a local spelling stays opaque. With the parent enabled, using a listed role without its domain is invalid. Review collisions before activation. Never remove a declared domain during ordinary maintenance.

An open entity kind alone requires no domain. [Views](views.md) are negotiated as optional reader capabilities without new manifest flags. Basic list fallback remains mandatory. The same validation applies to logical objects reconstructed from pages. An index only verifies fields that it carries.

Before returning a preview, point read or catalog window, reject missing domain declarations detectable from the metadata read. A catalog row identifies a work by type even when the projection omits that field. This check requires no additional object fetches and cannot establish validity outside the retrieved scope.

[Blueprints](blueprint.md), [Fabrication from drawings](fabrication.md), [recipes and runs](recipes.md) and [3D models and scenes](scene-3d.md) are optional profiles with no additional manifest flags.

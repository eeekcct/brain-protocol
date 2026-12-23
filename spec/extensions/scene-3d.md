# 3D scenes and part links

A plain model can use ordinary Core media. Optional `brain:scene-3d` v1 on an asset adds an interoperable GLB binding. No new manifest flag is required. The retired `brain:model-3d` marker remains invalid. Never reinterpret it automatically. Recipes and scenes can be used independently.

## Binding

- `model` selects a declared primary `model/gltf-binary` path. `sha256` is the lowercase SHA-256 of the complete file. A cover, editing sources and supporting material may use Core content or separately managed assets. Use `derived_from` for actual derivation, with exact sources in [derivation](../derivation.md) where applicable.
- Use [glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) GLB with a default scene, JSON and optionally a BIN chunk. Buffer and image URIs are prohibited in this binding. Never fetch external resources implicitly. Other media and multi-file originals may still be preserved under Core.
- Optional `subject` identifies the represented object through an outgoing `references` edge. Only this designation distinguishes the subject from other references. Optional `parts` selects a declared `application/json` attachment matching [the part map schema](../../schema/model-parts.schema.json). Its `version` is 1 and `modelSha256` MUST match the model. Apply normal JSON and path rules.

## Selection and graph

Each part has an asset-local stable `id` using Core ID syntax and a display `label`. Address a part by Brain, asset and part IDs. Pin the asset revision for historical views. Never reuse retired IDs. An optional `parent` names a part in this map. Parents form an acyclic forest. Each leaf MUST bind at least one node.

Use `extras.brainNodeId` on mesh nodes reachable in the default scene. Each such key uses Core ID syntax and is unique there. A part's `nodes` list selects these node instances, each directly owned at most once. Shared meshes are allowed. Names, array offsets and coordinates are unsuitable as stable keys. Unassigned geometry can still render. Selecting a parent includes its own nodes and all descendant parts. The hierarchy alone asserts no physical composition or Entity identity.

Optional `links` select existing outgoing `{type,target}` relations of the asset after redirect resolution. Reuse a single edge across parts. Reverse lookup starts from authorized incoming edges and then consults the owning maps. Distinguish a part's own links from those of ancestors. The map never grants access. Unknown or unread maps give incomplete coverage.

A link may pair `revision` and `quote` for an exact position. Reject future revisions. At the exact current identity and revision require one primary UTF-8 text/plain or text/markdown body and one exact occurrence in its raw text, counting overlaps. If historical, unavailable or ambiguous, suppress the position and keep independently authorized navigation. Never guess another match.

## Reader behavior

Discover via ordinary metadata and relations. Load the selected model on demand. Verify the model before rendering and the map before selection. A bad map disables mapped interaction without invalidating independently verified geometry. An unsupported or invalid model falls back to authorized metadata, cover or links with a reason. Preserve unknown capabilities without executing stored HTML or scripts. Viewpoint, gestures, resource limits, visibility controls and specialized tools belong to readers.

The [tile fixture](../../examples/scene) uses two instances of one mesh. The reference checks GLB framing, default-scene node bindings, file integrity, hierarchy and link anchors. It does not validate full glTF semantics, geometry, visual fidelity or rendering.

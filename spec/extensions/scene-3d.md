# 3D models, parts and scenes

Core media can store a plain model. Optional `brain:model-3d` v2 binds a single GLB. Optional `brain:scene-3d` v1 composes models and scenes. An asset may carry at most one of these two profiles. No new manifest flag is required. The retired `brain:model-3d` v1 marker remains invalid. Never infer a conversion. Recipes remain independent of both.

## Model binding

- `model` selects a declared primary `model/gltf-binary` path. `sha256` is the lowercase SHA-256 of the complete file. A cover, editing sources and supporting material may use Core content or separately managed assets. Use `derived_from` for actual derivation, with exact sources in [derivation](../derivation.md) where applicable.
- Use [glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) GLB with a default scene, JSON and optionally a BIN chunk. Buffer and image URIs are prohibited in this binding. Never fetch external resources implicitly. Other media and multi-file originals may still be preserved under Core.
- Optional `subject` identifies the represented object through an outgoing `references` edge. Only this designation distinguishes the subject from other references. Optional `parts` selects a declared `application/json` attachment matching [the part map schema](../../schema/model-parts.schema.json). Its `version` is 1 and `modelSha256` MUST match the model. Apply normal JSON and path rules.

## Selection and graph

Each part has an asset-local stable `id` using Core ID syntax and a display `label`. Address a part by Brain, asset and part IDs. Pin the asset revision for historical views. Never reuse retired IDs. An optional `parent` names a part in this map. Parents form an acyclic forest. Each leaf MUST bind at least one node.

Use `extras.brainNodeId` on mesh nodes reachable in the default scene. Each such key uses Core ID syntax and is unique there. A part's `nodes` list selects these node instances, each directly owned at most once. Shared meshes are allowed. Names, array offsets and coordinates are unsuitable as stable keys. Unassigned geometry can still render. Selecting a parent includes its own nodes and all descendant parts. The hierarchy alone asserts no physical composition or Entity identity.

Optional `links` select existing outgoing `{type,target}` relations of the asset after redirect resolution. Reuse a single edge across parts. Reverse lookup starts from authorized incoming edges and then consults the owning maps. Distinguish a part's own links from those of ancestors. The map never grants access. Unknown or unread maps give incomplete coverage.

A link may pair `revision` and `quote` for an exact position. Reject future revisions. At the exact current identity and revision require one primary UTF-8 text/plain or text/markdown body and one exact occurrence in its raw text, counting overlaps. If historical, unavailable or ambiguous, suppress the position and keep independently authorized navigation. Never guess another match.

## Materials, variants and animation

Keep shading, textures, UVs, animation samples and defaults in the GLB. A model MAY expose stable IDs via `materials`, `variants` and `animations`. Each array maps a local `id` to a zero-based `index` in the matching GLB array (root materials, root [KHR_materials_variants](https://github.com/KhronosGroup/glTF/tree/main/extensions/2.0/Khronos/KHR_materials_variants) variants, or root animations). Both IDs and indices MUST be unique within each array. Use Core ID syntax. Reconcile indices on re-export, retaining IDs only for continuing identities. Never use an index outside the hash-bound model.

A material binding MAY specify a `target` through an outgoing `references` edge, for example a shared finish specification or a decision about an estimated color. This link alone establishes neither chemical composition nor historical authenticity. A reader uses the embedded material even when supporting knowledge is unavailable. Independent source textures and editing files can be Core assets. No separate shader language or material object per surface is required.

Each exposed material MUST be used as a base or mapped material on a mesh reachable from the default scene. A named variant MUST be mapped by at least one primitive on such a mesh using the declared extension. Mapping material and variant indices MUST exist. A variant may occur at most once per primitive. Unmapped primitives retain their base materials. A variant changes an instance's appearance without modifying the shared model.

## Retaining model editions

A model edition is addressed by Brain, asset ID and exact object revision. Optional `previous` is an ordered array of `{revision, binding}`. Each binding is the complete model data at that revision, excluding `previous`. Revisions strictly increase below the current revision. Each retained binding must validate against the owner's declared files and outgoing edges. Keep historical references available. Use the selected binding's paths, never the first primary file, a newer array index or a redirected identity. An absent revision remains unavailable. This history covers model bindings and their files, not a backup of every object or linked document.

On a revision increase, append the former binding to the earlier sequence without rewriting it. Keep the original paths, roles, primary order among existing files and exact bytes. Reuse unchanged files. For changed bytes, add a fresh primary GLB and/or a fresh part-map attachment. For a metadata-only revision, the same file paths can be referenced again. Publish files, bindings and relations atomically. The [comparison](../compaction.md) permits only these additions and checks the whole old sequence as a prefix, even across multiple updates. Protected selectors still apply. Keep independently changing editable sources in separate assets.

## Stable IDs on export

Keep the identity on the source instance across renames and reorderings. For example, store `brainNodeId` as a Blender object custom property, export custom properties, and inspect the GLB. When duplicating an object, assign a fresh ID even when it shares a mesh. Reconcile the new node set before updating the map digest. Reject missing or duplicate identities rather than guessing a match. Recheck the animation and material index mappings separately.

A continuing assigned node MUST keep its direct part. If a split, merge or replacement changes that identity, assign fresh IDs to replacements. Each binding lists exactly the node and part IDs removed since its predecessor in `retired.nodes` and `retired.parts` respectively. Omit empty lists. Retirements describe one transition. Never reintroduce a retired node, part, group, material, variant, animation or control ID in the same asset. Review links and evidence for replacements. A validator cannot determine whether the author attached the right ID to a physical shape.

## Independent controls and display groups

Optional model `controls` define stable local IDs with a label, unit, inclusive `min` and `max`, `default`, a declared `animation` ID and a sampling interval in seconds. Require min < max, a default in range and 0 ≤ start < end. Bake each independently driven motion into an ordinary clip. Every channel must target a node in the default scene and a translation, rotation, scale or weights property. Each (node, property) may be driven only once across these controls. Reject conflicts. Do not execute source drivers.

A model placement can supply a `controls` map from ID to in-range value. Sample each clip independently at `start + (value - min) / (max - min) × (end - start)` seconds, holding endpoint samples outside channel ranges. Missing values use defaults. A single explicit `pose` bypasses all controls and cannot coexist with a controls map. No playback is implied. In the tile example a height of 0.1 m samples the lift at 0.2 s while 75% separation samples the offset at 0.75 s.

The part map may include `groups` with unique stable IDs, labels, a nonempty list of existing part IDs and optional `visible` (default true). Membership includes descendants, can overlap and never changes parentage or ownership. A placement's optional `visibility` map overrides individual group defaults with booleans. A node is hidden if any group containing it is disabled. Ungrouped geometry is unaffected. Unknown IDs are invalid. Nested scene placements cannot override model controls or visibility. Interactive overrides are local to the placement unless explicitly authored into a new scene revision.

## Scene composition

`brain:scene-3d` data has a nonempty `instances` array. Each placement has a unique stable local `id`, an optional `label` and a pinned `object` and `revision` of a model or scene. Require a `depends_on` edge from scene to each distinct target. Reuse one edge for multiple placements. The directed graph of scene dependencies after redirect resolution MUST be acyclic, including when older revisions are selected. Reject unknown or future pins. Never replace an unavailable historical target with a current one. Report incomplete coverage and disable only the affected placements. Apply authorization at each hop. Bound expansion of large repeated subscenes and report partial results.

A placement is addressed by the root scene and the ordered path of instance IDs. Append a model-local part ID for a selection. Placements are independent of real-world individual identities. In the example, `top/raised` and `bottom/raised` share the same tile but have distinct paths.

- Follow glTF's right-handed, Y-up coordinates. Use metres for `translation`, unit quaternions in XYZW order for `rotation` (absolute squared-norm error at most 0.00001), and strictly positive factors for `scale`. Defaults are [0,0,0], [0,0,0,1] and [1,1,1]. Compose parent × translation × rotation × scale acting on column vectors, outside the target's local transforms.
- Only a model placement can specify one `variant` ID and/or a static `pose` with an `animation` ID and nonnegative `seconds`. Use that model's declared IDs. Sample from clip time zero, holding endpoint values outside each channel's key range. Without selectors use the base appearance and control defaults, or the default pose when there are no controls. Never start playback automatically. Disclose unsupported selectors when falling back to defaults.
- Optional root presentation hints are a perspective `camera` with position (`translation`), `rotation` and vertical field of view `yfov` in radians between 0 and π, and directional `lights` with `rotation`, nonnegative illuminance `lux` and optional linear RGB `color` in [0,1] (default white). Cameras look and light travels along rotated local −Z, with local +Y up. Nested scene hints apply only when opened as roots. Omitted hints leave framing and lighting to the reader.

## Reader behavior

Discover via ordinary metadata and relations. Load the selected model on demand. Verify the model before rendering and the map before selection. A bad map disables mapped interaction without invalidating independently verified geometry. An unsupported or invalid model falls back to authorized metadata, cover or links with a reason. Preserve unknown capabilities without executing stored HTML or scripts. Viewpoint, gestures, resource limits, visibility controls and specialized tools belong to readers.

The [tile fixture](../../examples/scene) reuses a model with two finishes and poses, placing the pair twice. The reference checks GLB framing, default-scene node bindings, file integrity, hierarchy, link anchors, material and variant bindings, placements and cycles. It does not validate full glTF semantics, geometry, visual fidelity or rendering.

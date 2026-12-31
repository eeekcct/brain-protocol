# Blueprints

A blueprint is the entry point for a design. It describes the intended structure or specifications of a system, object or process. A network topology, a circuit and a software service can all use the same contract. A [recipe](recipes.md) describes how to produce a result. A record describes what happened. Keep these roles distinct even when they concern the same subject.

For designs built from drawings, [fabrication](fabrication.md) adds part dimensions, materials, joints, an assembly plan and checks. Ordinary blueprints remain valid on their own.

## Identity and discovery

`brain:blueprint` v1 is an optional [profile](../profiles.md) on a concept or project. Core provenance applies. It adds no required feature, media type or directory. No entity, recipe, drawing or 3D resource is required. A subject may have several designs. Revise a continuing design under its existing ID and give independently maintained alternatives separate IDs.

Use the blueprint owner's title and summary or primary content for a useful Core fallback. A manifest entry point can target the owner directly. For a library of designs, an ordinary collection can list owners and serve as a home or entry point. Related drawings, inputs and records need not appear as separate entries in that list. [Index](../index.md) metadata omits the profile. Read the canonical object on demand. A tag, filename or outgoing edge alone does not identify a blueprint.

## Design data

`intent` is nonblank text stating the design goal. Include at least one component or specification. Omit unused arrays. Components, connections, specifications and resources each have their own local ID space. Each entry requires a stable Core-syntax `id` unique in its array and a nonblank `label`. Resolve local references within this owner revision. Preserve continuing IDs across edits and never repurpose a retired ID. Array position and labels do not establish identity.

- Optional `subject` names the represented Core object by ID, for example an Entity. This identifies the subject independently of its revision.
- `components` describe physical or logical parts. Optional `parent` names a component. Parents MUST form an acyclic forest. A component may have a `description` and a list of distinct local resource IDs in `resources`. Containment here makes no claim about ownership, a deployed configuration or a model's mesh hierarchy.
- `connections` name existing components in `from` and `to`. Read the label in that order, with an optional `description` for interfaces or conditions. Parallel links and feedback loops are allowed. Connections are local design statements and imply no Core edge or execution order.
- `specifications` apply to the whole design or one existing `component`. Give a scalar `value` (number, boolean or nonblank text) and a `basis` from the table below. A nonblank `unit` is allowed only with a number. Include units for dimensional quantities. Optional `rationale` explains a choice or uncertainty. Optional `evidence` lists distinct local resource IDs. Preserve independently meaningful claims and decisions in Core with their provenance.

| Basis | Meaning |
|---|---|
| `requirement` | A condition the design should satisfy |
| `reported` | A value attributed to a source |
| `observed` | An observation under stated conditions |
| `estimated` | An inference or approximation |
| `adopted` | A value chosen for this design |

Use separate entries when several bases apply. Choosing an estimate does not make it a measurement. Keep unknowns explicit in the text. Never infer that a design was built or verified from its specifications.

A minimal design inside a Core object’s `profiles` map could look like this.

```json
{
  "brain:blueprint": {
    "version": 1,
    "data": {
      "intent": "Keep pending notifications in arrival order.",
      "specifications": [
        {"id": "order", "label": "Queue discipline", "basis": "requirement", "value": "FIFO"}
      ]
    }
  }
}
```

## Resources and selection

Each optional `resources` entry adds a `role`, same-Brain `object` and positive `revision` to its ID and label. Optional `primary` selects one resource ID with role `drawing`, `diagram`, `model` or `scene` as the preferred representation. The blueprint remains the entry point. Without a selection there is no implicit first resource. A selection never authorizes automatic loading.

| Role | Meaning and target at the exact revision |
|---|---|
| `drawing`, `diagram` | Drawing or schematic in any medium |
| `model`, `scene` | Asset with [model-3d v2 or scene-3d v1](scene-3d.md), respectively |
| `material` | Material description, independent of renderer settings |
| `recipe` | Object carrying [brain:recipe](recipes.md) |
| `record`, `decision` | Corresponding Core type. A record may describe a recipe run |
| `source`, `reference` | Original or supporting information |
| `blueprint` | Another design carrying this profile |

For `drawing`, `diagram`, `source` or `reference`, a pair of `path` and `sha256` MAY select a declared content file. Apply the [file pin](recipes.md#file-pins-and-graph) path and exact-byte rules. Without a selector the resource denotes the object. Roles without a target type restriction accept any live Core object.

Require an outgoing Core `references` edge for the subject and each resource owner. Compare endpoints after redirect resolution, reject references back to the blueprint itself and reuse one edge for repeated targets. Preserve other independent relationships. A role does not imply derivation or that a run tested this design. Related blueprints may cross-reference each other. Readers MUST bound navigation and avoid recursive expansion.

Unknown, tombstoned or future pins are invalid. Compare revisions against the named identity. Check role and any selected content at the exact identity and revision. For a model include exact editions retained in `previous`. A retained model edition cannot serve as a scene, recipe, blueprint, record or decision. If history is unavailable or the identity redirected, preserve the pin and report that scope as unverified. Never substitute the new target or its local IDs. Continue checking independently available references.

Only a `model` resource may include `parts`, a list of distinct pairs of blueprint `component` and model-local `part` IDs. Both MUST exist in their respective editions when available. The mapping is many-to-many. A reader may navigate either way. Do not infer matches from names, node positions, ancestors or another placement. A scene may contain repeated instances, so a model mapping alone does not identify a particular scene placement.

## Reader and implementation scope

Check authorization at each hop. Disclose an unavailable or unsupported representation and keep independent authorized design information accessible. Never execute linked content, fetch external references implicitly or treat a label as a command. Preserve the profile during unsupported rewrites. Earlier draft validators may reject this reserved name. Upgrade tools before authoring it. The retired architecture marker has no automatic mapping.

The [service example](../../examples/blueprint) has a diagram, a retry loop and distinct estimated and adopted values. The [tile example](../../examples/scene) binds two design components to selectable parts. The reference validator checks structure, graph edges, available pins and part IDs. It cannot establish engineering validity, historical completeness or visual accuracy.

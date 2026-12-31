# Fabrication from drawings

These optional v1 [profiles](../profiles.md) describe how to make a physical object or a digital reconstruction from a specified set of documents. A paper pattern, a cabinet and a moving assembly can use the same contract. They introduce no required feature, directory, renderer or change to an ordinary [blueprint](blueprint.md). Upgrade validators before writing the new reserved names.

## Authority and scope

Use `brain:fabrication` on the same concept or project as `brain:blueprint`. The authoritative package consists of that design revision, its selected documents and the pinned [procedure and recipe](recipes.md). A reader SHOULD begin with the primary drawing and offer each part's drawings and dimensions together. The plan MUST be usable with those materials alone, without a specimen, generator, existing model, scene, external design reference or hidden input in the environment or instructions.

Other blueprint resources can include a generator, another recipe, a model, a scene or a convenient archive. They MUST remain optional for this plan. Keep a separate recipe for automatic regeneration. For a derived model, identify the exact input revisions under [derivation](../derivation.md). Never promote measurements from an output to authoritative dimensions silently. Resolve conflicting instructions by revising the design and affected pins before claiming reproduction.

`scope` names the intended result, level of detail, exclusions and known limitations. A scale replica and a load-bearing product can have different scopes. Document unresolved details. If the declared scope still needs missing information, keep an ordinary blueprint or narrow the scope explicitly. Structural validity alone makes no claim of buildability, safety or fidelity to an original.

## Production data

Resolve IDs within the companion blueprint at this revision. Use nonblank text for descriptions and omit unused arrays.

| Field | Required meaning |
|---|---|
| `datum` | `origin`, positive `axes` including viewing direction where relevant, default length `unit`, drawing `scale` and general `tolerances`. State local overrides on the affected drawing. A flat pattern can use two axes. Specify whether to measure a print or use written values. |
| `parts` | One row per leaf `component`, none for grouping components. `quantity` is the total positive integer count for this scope. Separate variants that require different instructions. |
| `parts[].drawings` | One or more distinct resource IDs of role `drawing` or `diagram`, also listed on that component. A shared sheet can cover many components. |
| `parts[].dimensions` | One or more distinct blueprint specification IDs for this component or the whole design. Each MUST have a numeric value, a unit and `basis: adopted`. Preserve observations, requirements and estimates as distinct specifications with their evidence. |
| `parts[].geometry` | Describe how to read or construct the shape from the sheets. Include locating features, profiles, sections and interpolation rules as needed. Identify views or table rows when a document serves multiple parts. |
| `parts[].material` and `finish` | Specify stock or material properties and the intended surface treatment. State explicitly when unfinished or inapplicable. |
| `joints` | One row per blueprint `connection`, omitted if there are none. `fit` gives placement, fastening, interfaces and local clearances. `motion` specifies a fixed relationship or the axis, neutral position, limits and coupling as applicable. |
| `documents` | Optional distinct resource IDs for other required sheets, tables, parts lists or notes of role `drawing`, `diagram`, `source` or `reference`. Exclude IDs already used in `parts[].drawings`. |
| `plan` | The local resource ID of the `recipe` for this build. |

The union of part drawings and additional documents MUST include the blueprint's `primary`, a drawing or diagram. Each selected resource MUST pin a declared local file by object, revision, path and SHA-256. Different selected IDs MUST NOT alias the same file pin. Include enough information to locate, dimension, shape and assemble every instance within tolerance. Large ordinate tables and section drawings can carry detailed values without duplicating every point as a specification.

All selected documents MUST be nonempty and directly readable. Drawings and diagrams use `image/*`, `application/pdf`, `application/dxf` or `application/x-dxf`. Other documents can also use `application/json`, `text/plain`, `text/markdown`, `text/csv` or `text/tab-separated-values`. Compare media types case-insensitively. Only the declared data or 2D content may be required. Embedded code, 3D content and external dependencies MUST NOT supply required information. An archive alone does not expose its members as pinned documents. Apply authorization and [storage](../storage.md) rules at each hop. Never execute content, expand an archive or fetch dependencies implicitly.

## Plan and independent trial

The plan MUST declare exactly one required file input per distinct document pin and no other inputs, including optional ones. Its `depends_on` targets MUST be exactly the file owners after redirect resolution. Match all four pin fields, independent of the recipe's local IDs and order. Describe stock, general tools and conditions in the design and environment. Give the order of operations, alignment and assembly in the procedure. Specify at least one check for each output. Define the reference, method, acceptance criteria and applicable tolerances, including fit and travel where relevant.

An untried design needs no trial. For each independent attempt use a new record with `brain:recipe-run` and `brain:fabrication-run`. The latter has two fields:

- `design` pins the blueprint owner by `object` and `revision`. The record MUST have a `references` edge to that owner. The recipe run MUST pin the exact plan selected by this design. Discover trials through incoming references and check both bindings. Adding a trial requires no change to the design.
- `isolation` describes the conditions of the attempt, which sources were withheld and how the work was kept independent. Compare with optional outputs only after finishing the independent work. An attempt using substitutes, extra design inputs or an original model belongs in an ordinary recipe run.

Keep the actual inputs, observations and per-check results in the recipe run. Each supplied input MUST use its exact file pin once, without `substitution`. An output MUST NOT reuse an input document pin. Preserve blocked, incomplete and failed attempts without inventing results. A reported pass requires all planned inputs and a pass on every step and check. Do not add, remove or retarget the fabrication binding or change the isolation statement on an existing recipe run. Use a new record for corrections.

## Verification limits

Apply blueprint and recipe pin rules. Reject unknown, future or incompatible targets. For a redirected identity or unavailable historical revision keep the pin and report affected checks as unverified. Never rebind a trial to a newer design, even if the recipe is unchanged. Check independently available evidence. Unsupported readers can still show authorized blueprint data and ordinary recipe steps.

Run `python tools/validate.py examples/fabrication` for a [synthetic plywood bookend](../../examples/fabrication) with a [dimensioned sheet](../../examples/fabrication/objects/sheets/bookend.svg), cut list and hypothetical observations. The reference tool checks coverage, declarations, available file bytes and revision bindings. It distinguishes a checked plan from a trial's reported pass, reported failure, incomplete results or unavailable evidence. These diagnostics are not stored statuses. It does not interpret arbitrary file contents or criteria, operate machinery, verify isolation or prove that the drawings suffice. A real independent build and inspection provide that evidence.

# Recipes and runs

These optional v1 [profiles](../profiles.md) use Core objects and relations. No new manifest flag, renderer, programming language or file format is required. A procedure alone remains valid. A reader without recipe support can present the ordinary steps and content. Instructions, checks, logs and attachments are inert data. Readers MUST NOT execute them or fetch dependencies implicitly.

For a build using only specified documents, [fabrication](fabrication.md) restricts the plan inputs and binds an independent attempt to the exact design revision.

## Plan

A `brain:recipe` on a concept or work MUST accompany `brain:procedure` on that object. Publishing rules for works still apply. Put human instructions in the procedure once. The recipe describes what counts as reproducing a result. It can cover a manual process, a configuration, a data transformation or an artwork.

- `goal` describes the intended scope. `environment` lists relevant conditions, versions and known gaps. An empty list makes no claim about the environment.
- `inputs`, `outputs` and `checks` have separate local ID spaces using Core ID syntax. IDs MUST be unique per space and stable across edits. An input has a boolean `required` and a `description`, a pinned `file`, or both. Zero inputs are allowed. Each output has a description. Specifying `media_type` requires a file for that output when produced. At least one output and one check are required.
- `steps` names every procedure step exactly once in procedure order via `step`. Optional `after` lists earlier prerequisites. Step `inputs` refer to declared inputs. Every input MUST be used. Each output MUST have exactly one producing step. Each check MUST be assigned once, at or after its output's step. No duplicate IDs within a step list. Optional `decisions` are IDs of decision objects reached by outgoing `references` edges. Record alternatives, uncertainty, sources and reasons there or in the instructions.
- A check names one output, a method and a criterion. Optional nonnegative `tolerance` and `unit` qualify the criterion. Define the comparison and reference in the criterion. Distinguish exact bytes, measured equivalence, behavior and visual review. A check covers only its stated scope.

## Observations

A `brain:recipe-run` on a record describes one actual attempt. `recipe` pins the plan by object ID and revision. Record the attempt instant `at`, observed `environment`, actual `inputs` and `outputs`, ordered `steps` and check `results`. Use a new record for each attempt. Preserve prior observations. Corrections may use a separate record with a superseding relation.

- Identify actual inputs and outputs by plan ID, at most once each. Give a description and/or file. Document a different or omitted planned file for a supplied input with `substitution`. A substituted run cannot establish success with the original input. Do not invent a missing input or output for an interrupted attempt.
- Include each step in plan order and a result for each check, keyed by `step` and `check` respectively. Status is `pass`, `fail`, `blocked` or `not-run`. Step status describes execution. A successfully executed measurement may yield a failing check.
- A passed step requires passed prerequisites, its required inputs, its produced outputs and completed checks. Blocked or unexecuted steps cannot produce outputs or completed checks. A completed check (pass or fail) requires the output and an observation, numeric value or evidence. Measured values use the check's unit when declared. A step may have a `note` for manual actions or deviations.
- Step `log`, result `evidence` and run `snapshot` refer to declared attachment paths on the record. A snapshot can inventory preserved files by original ID, revision, path, digest and retained location. To claim recoverability, preserve the exact plan, inputs and necessary intermediate states and verify retrieval before compaction. A reference or a successful run alone cannot establish future availability.

## File pins and graph

A file pin contains `object`, `revision`, `path` relative to that object, and lowercase SHA-256 of the entire file. Apply [storage](../storage.md) rules. A plan MUST have an outgoing `depends_on` for each pinned input owner. A run MUST have outgoing `references` for the recipe and each actual file owner. Reuse one edge for repeated uses. Compare edge endpoints after redirect resolution. Ordinary references to background material do not imply actual use.

An unknown, tombstoned or future pin is invalid. For the exact current identity and revision verify the declared path, bytes and any required media type. Validate a run against its exact plan, including the profile and local IDs. For an older or redirected pin keep the historical record. If the pinned revision is unavailable, report that scope as unverified and never bind to a replacement. Structural checks and independently verifiable pins still apply. Do not transfer a previous result to a changed plan. [Derivation](../derivation.md), retention and access rules remain independent.

The [text fixture](../../examples/recipe) demonstrates a plan and run. The reference validator checks structure and available bindings. It does not run the procedure, evaluate arbitrary criteria or prove snapshot completeness.

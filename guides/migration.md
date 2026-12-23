# Migrating from the draft at 5b0d93d

This is a breaking draft revision. Both revisions use `0.1.0-draft`. Pin the old revision for the source and the new one for staging. Upgrade readers and writers before publishing. See [migration safeguards](../spec/migration.md).

## Inspect a copy

Validate the authorized source with its original tools first. From this checkout run `python tools/inspect_migration.py PATH` on the copy. The command reads declared object metadata and the policy, including paged membership. It reports missing domain IDs, counts of retired profiles and the presence of a local review budget. It writes nothing and cannot validate the old publication or decide which labels are equivalent.

## Stage the changes

1. Add the reported IDs to `required_features` without dropping other entries. Follow the [registry](../spec/extensions/README.md). Keep all existing graph, context, local chapter and typed-role dependencies. Review any old opaque role before opting in to its parent. Keep existing event names and decimal values. A walk can now use `brain:distance` without the running extension.
2. Transfer `review_budget` from the referenced policy file to the operator configuration, verify its value there and remove the field from the policy. Preserve all operation permissions, conditions and protected types. Scheduling has no portable default.
3. Move the retired markers `brain:architecture`, `brain:book`, `brain:model-3d` v1, `brain:comparison` and `brain:learning-path` to an owner-controlled profile namespace if present. Preserve the complete version and payload. For example, the fixture uses `example:architecture`. Stop on key collisions. Check dependent selectors, references and protection rules. Increase revisions and update timestamps for changed objects. Keep IDs, editions and content bytes intact. Review any protected change separately.
4. Rebuild indexes, catalogs, pages and external pins as applicable. Validate with `python tools/validate.py PATH`. Compare identity sets, protected bytes, queries, links, evidence and retry state with the source. An ordinary `--before` comparison expects two valid snapshots of the current draft and cannot authorize this migration. Switch atomically after review.

## Tool changes

Use `python tools/running.py examples/entity-graph watch-1` for the independent usage result. The old `neighborhood.py --usage` option and `Neighborhood.usage` method are gone. Use `running.running_usage(graph, ident)` with the tools directory on the Python path. Local `filter_catalog` and `work_labels` examples now live in `recipes.local_search`. Rendering, bookmarks, tag labels and scheduling stay local.

Opt into `brain:model-3d` v2 after verifying the GLB. Never bump a legacy marker in place. If an intermediate draft stored a single model and sha256 under `brain:scene-3d`, verify and move that binding to the model profile. Reserve the scene profile for placements.

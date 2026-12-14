# Synthetic examples

`demo/` is a synthetic post-merge snapshot (`pv-note` → `storage`). `changeset.json` is a fictional plan, not an execution report. Without --before the validator checks plan shape and selected internal constraints only. The fictional plan is not applicable to the post-merge demo.

Readers discover `object.json` files through `brain.json` and interpret the dashboard page and `learning`, `library` and `activity` collections. No live data or login is needed.

The demo contains portable entry points and named projections. Try resolving them without a renderer:

```sh
python tools/view_resolver.py examples/demo library by-shelf --projection
python tools/view_resolver.py examples/demo activity monthly-distance --projection
```

To generate an indexed example without modifying the checked-in source fixture, copy examples/demo to a local staging directory and run `python tools/build_index.py STAGE --prefix-length 1`, then `python tools/validate.py STAGE`. The generator and tests create the exact-byte hashes from the fixture; no hand-written checksums. Never run the generator against a live mutable bundle.

The independent `taxonomy/` fixture demonstrates a multi-parent category graph, stable redirects, overlapping groups, unclassified records and the required feature declaration. Try `python tools/validate.py examples/taxonomy` and `python tools/view_resolver.py examples/taxonomy library by-category --projection`. It does not change the compact legacy demo.

The synthetic [bookshelf](bookshelf) stores two chapters as byte ranges of one file under `works/` and links a separate record for the third. The shelf selects ordinary tags for two source works and two leads. Run `python tools/view_resolver.py examples/bookshelf library by-shelf --projection`. To exercise the optional preview, copy the fixture into a staging directory and use `python tools/build_index.py STAGE --split-inactive`.

The synthetic [views](views) fixture crosses midnight in Tokyo and includes distinct sessions, tied timestamps and gaps. Run `python tools/view_resolver.py examples/views activity monthly` for January and February totals of 1 and 9 km, or replace `monthly` with `route` for five separate segments.

The measurements fixture represents the same two logical rows as the demo using two immutable CSV parts. Run `python tools/view_resolver.py examples/measurements activity table --offset 1 --limit 1` to request the second row. Use a staged copy with a generated index to exercise selective reads. Part sizes in this fixture are deliberately tiny.

The synthetic archive-plan.json applies to a staged copy of demo with learning archived at revision 2. For that copy, use `python tools/validate.py STAGE --before examples/demo --changeset examples/archive-plan.json --base-id synthetic-base-1`. The identifier here is a fixture value. Use an independently obtained storage snapshot ID in real comparisons.

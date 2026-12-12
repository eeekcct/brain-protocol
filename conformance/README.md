# Shared conformance cases

Copy examples/demo for each case in cases.json independently, replace the JSON value at each listed file/pointer in order, and validate the result. All pointers use simple RFC 6901 components; the last object property may be added. The valid boolean is expected acceptance, not a certification. view-cases.json provides language-neutral expected metric and UTC rollup output; compare JSON values, not formatting. Run `python -m unittest discover -s conformance/tests -v`. The resolver does not render, enforce production access control, or prove semantic maintenance.

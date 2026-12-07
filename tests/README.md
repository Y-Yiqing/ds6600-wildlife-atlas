# Tests

Pandera checks the data and pytest checks the code. Every test runs on `data/sample/` without a network, and each one can fail. The planted-bug check in the review guide shows which test catches which mistake.

- `test_validation.py` checks types and ranges with Pandera, foreign keys, the label vocabulary, unique keys, frame ranges, genus-level taxa and a known walking count.
- `test_transforms.py` feeds broken copies of the real sample files to the pipeline (a changed flag list, an unknown flag value, a duplicate frame, a GBIF name or rank change) and expects it to stop. It also checks hand-copied source records and that only `True` flags become labels.
- `test_dashboard_queries.py` runs the dashboard's own SQL from `src/queries.py` on the sample through DuckDB and compares every answer with counts taken straight from the CSV and JSON files.

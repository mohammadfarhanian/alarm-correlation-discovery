# Legacy regression tests

Reference commit: `b2196b49cc1fdccadbac37c1fc2fddf37f8a457f`.
The original sample and example configuration must remain unchanged.

## Reference fixture provenance

The owner executed the original pipeline on Python 3.14.8 and Python 3.11.17
on 2026-12-14. The full baseline JSON snapshots compared equal. The fixture
`tests/fixtures/legacy_baseline.json` must be copied from the verified Python
3.11 capture; do not generate it from modified source. The environment JSON
is separate and documents dependency versions and timing (2.075 seconds
on that run, not a controlled benchmark).

The capture script is intentionally restricted to the original commit and
original tracked inputs and source. It is not a tool for updating expected
values when tests fail. The golden regression test runs the current pipeline
and compares decoded graph, supports, component memberships, report cells,
config and input hashes with the original snapshot. Cluster enumeration and
workbook filenames are not treated as semantic differences.

## Running checks

Use the pinned Python version and the existing development extra:

```bash
uv sync --locked --extra dev
uv run --locked --extra dev python -m pytest -ra
uv run --locked --extra dev ruff check .
uv run --locked --extra dev ruff format --check .
```

Phase B was verified locally: 44 passed and one expected Excel export failure.
Phase C removes the expected-failure marker and checks that formulas (including
array formulas), URL-like text and numeric-looking strings remain literal in
alarm and configuration worksheets. The complete suite must pass before the
engineering patch is accepted. Golden expectations must remain unchanged.

Tests characterize the historical interval-boundary mismatch, duration-based
edge accumulation, per-column rarity filtering, spectral search, event gap
threshold and exclusion of unassigned nodes. A seeded synthetic clustering
case verifies partition invariants, not operational customer effectiveness.
The full sample fixture only exercises small communities.

The test suite does not establish publication rights or operational accuracy.
Do not commit operational data or generated Excel workbooks and logs.

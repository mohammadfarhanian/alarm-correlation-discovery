# Reproducibility and continuous integration

The reference interpreter is Python 3.11, pinned in `.python-version`. The
original metadata allows Python 3.10+, but only the recorded Python 3.11
locked environment is the cleanup acceptance target. The original fixture
also ran on Python 3.14 before cleanup; that is not a supported-version matrix.
The original Python 3.11 baseline ran on 3.11.17. CI checks the minor version
and exact baseline package versions; the patch release and uv version can
vary and are printed. The project dependencies are installed from `uv.lock`.
Do not use `uv lock --upgrade` during the preservation exercise.

```bash
uv sync --locked --python 3.11 --extra dev
uv lock --check
uv run --locked --extra dev python scripts/verify_ci.py --environment-only
uv run --locked --extra dev ruff check .
uv run --locked --extra dev ruff format --check .
uv run --locked --extra dev python -m pytest -ra
uv run --locked --extra dev python scripts/verify_ci.py
```

The `tests/fixtures/legacy_environment.json` is copied from the original
Python 3.11 capture; its `packages` mapping is the reference used by the
verification script. The separately preserved `legacy_baseline.json` is the
algorithm-output reference. Neither is regenerated from modified source.

The CI workflow runs on Ubuntu on pushes and pull requests. It checks the
frozen core modules and inputs against the original commit, locked install,
reference dependency versions, Ruff, full pytest suite, and public CLI smoke
runs. The smoke script writes into a temporary directory, verifies both
Excel report sets and the synthetic evaluation SVG and metrics, and removes
its outputs on exit. No external data or services are required at runtime.
The full performance benchmark is intentionally not part of CI: runtime
measurements on shared CI runners would not be comparable to the laptop.

## Supported file formats

CSV and `.xlsx` inputs are covered by automated tests; reports are `.xlsx`.
The historical loader recognizes `.xls`, but the locked dependencies do not
include `xlrd`. Legacy `.xls` inputs are therefore not supported or verified
by the reference installation. Convert them to `.xlsx` or CSV before using
this environment. The historical loader's suffix handling is unchanged.
Any future `.xls` support must include a locked engine and real format tests.

## Evidence and publication

Keep raw baseline capture directories, runtime logs, generated scenarios and
workbooks local. Publish only reviewed, small, fictional-data artifacts and
reference fixtures. CI passing does not establish operational accuracy or
publication rights. Do not push new files before the owner's confidentiality
and rights review. Remote CI is pending until the approved branch is pushed.

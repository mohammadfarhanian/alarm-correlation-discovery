# Alarm Correlation Discovery

Offline telecom alarm association and grouping using temporal graphs, Louvain community detection and spectral clustering.

[![quality](https://github.com/mohammadfarhanian/alarm-correlation-discovery/actions/workflows/quality.yml/badge.svg?branch=master)](https://github.com/mohammadfarhanian/alarm-correlation-discovery/actions/workflows/quality.yml)

## Problem and approach

Network monitoring systems can produce repeated floods of alarms. This exploratory batch pipeline finds alarm identifiers that repeatedly overlap in time and groups them for subsequent human investigation. It does not infer causation, identify root causes, or perform real-time alert suppression.

The historical discovery methodology is preserved from commit `b2196b4`. The portfolio cleanup adds regression tests, reproducible dependencies, validation, safe Excel export, synthetic data generation and measured evaluation. Public examples use fictional data only; operational effectiveness is not independently established by these examples.

```mermaid
flowchart TD
    A[CSV / XLSX alarm records] --> B[Filters and preprocessing]
    B --> C[Composite identifier encoding]
    C --> D[Fixed time windows and support]
    D --> E[Weighted temporal association graph]
    E --> F[Positive connected components]
    F --> G[Louvain resolution search and modularity fallback]
    G --> H[Connected partitions]
    H --> I[Spectral embedding and clustering search]
    I --> J[Final connected partitions]
    J --> K[Excel reports]
    J --> L[Synthetic evaluation and graph visualization]
```

### Temporal association methodology

The default identifier is the tuple `(Alert Name, Root Object Class, Root Object Name)`. Preprocessing normalizes timestamps to UTC, removes duplicates, fills missing clear times, caps durations, and applies the configured duration, lookback and rarity filters. The default 30-second intervals contain alarms that overlap the window. Support is the fraction of all intervals containing an identifier, including empty intervals in the denominator.

For supported identifiers active together, the graph accumulates a weight for each interval using the gap between their latest creation timestamps. A gap of at most 30 seconds contributes 2; between 30 and 60 seconds the contribution decreases linearly to zero; at 60 seconds or more it is zero. This duration-sensitive heuristic is not a calibrated probability. Positive connected components undergo a Louvain resolution search, a modularity-based fallback, then spectral embedding/clustering selection using silhouette scores where applicable. Final groups are connected partitions; identifiers without qualifying positive relationships can remain unassigned.

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11 for the verified environment. Run from the repository root.

```bash
uv sync --locked --python 3.11 --extra dev
uv run --locked --extra dev python -m corr_discovery --no-progress
```

The included example generates two Excel workbooks under a timestamped `outputs/` directory. Each contains `alarms` (identifiers and occurrence counts), `events` (start/end timestamps and pattern coverage) and `config` (run settings). Logs are written to `logs/`.

To use a different input:

```bash
uv run --locked --extra dev python -m corr_discovery \
  --data-path path/to/alarms.csv --config-path configs/example.yml \
  --output-path outputs/my_run --logs-path logs --no-progress
```

CSV and XLSX files (or directories containing supported files) are tested. Legacy `.xls` is recognized by the historical loader but is not supported by the locked environment; convert it to XLSX or CSV. The default input columns are `Alert`, `Created`, `Updated`, `Clear Time`, `Alert Name`, `Root Object Class`, `Root Object Name`, `Amo Class`, and `Amo Name`. Report columns must exist when requested. See [example configuration](configs/example.yml) and [engineering notes](docs/engineering_cleanup.md).

## Measured demonstration

The original fictional fixture contains 72 rows, six identifiers and two disconnected groups. The pipeline recovered two groups of three identifiers each, with 24 reported events and 100% pattern coverage on this fixture. The original golden snapshot checks exact weights (192, 192, 264 in each component), support and workbook cells. Pattern coverage is not a real-world accuracy measure.

![Actual weighted graph of the original sample](evidence/public/original/graph.svg)

Two seeded scenarios with separate planted labels were evaluated using the unchanged discovery configuration:

| Metric | Clean (seed 42) | Challenge (seed 43) |
|---|---:|---:|
| Input records | 72 | 212 |
| Observed identifiers | 6 | 18 |
| Discovered group sizes | 3, 3 | 2, 2, 12 |
| Adjusted Rand index | 1.000 | 0.286 |
| Adjusted mutual information | 1.000 | 0.501 |
| Pairwise precision | 1.000 | 0.265 |
| Pairwise recall | 1.000 | 1.000 |
| Pairwise F1 | 1.000 | 0.419 |
| Observed assignment coverage | 100% | 88.9% |

The challenge includes overlapping incidents, timing jitter, omitted alarms, missing clear times and noise. All 18 planted positive pairs were recovered, but 50 false-positive pairs were introduced and four of six noise identifiers were assigned. This is substantial over-grouping, despite the matching number of planted and discovered groups. The metrics include unassigned identifiers as distinct singletons; independent noise also has singleton truth labels. See the [evaluation evidence](docs/results.md) for definitions and caveats.

![Actual graph of the challenging scenario](evidence/public/challenge/graph.svg)

### Runtime benchmark

Three executions per workload, Python 3.11.17 on an Intel Core Ultra 7 155H (16 cores, 22 logical CPUs, 30 GiB reported RAM), Linux. Medians include preparation, discovery and Excel writing; diagnostic interval recomputation and visualization are excluded.

| Records | Intervals | Median total runtime |
|---:|---:|---:|
| 96 | 192 | 0.185 s |
| 996 | 1,992 | 1.632 s |
| 9,996 | 19,992 | 15.985 s |

![Measured runtime benchmark](evidence/public/benchmark/runtime.svg)

Graph size stays fixed at six nodes and six edges. These results do not establish general scaling complexity, memory requirements or production throughput.

## Reproduce the synthetic evaluation

Use fresh output directories for each invocation (the tools refuse overwrites).

```bash
uv run --locked --extra dev python -m corr_discovery.synthetic \
  --output outputs/demo_clean --seed 42
uv run --locked --extra dev python -m corr_discovery.evaluation evaluate \
  --data outputs/demo_clean/alarms.csv \
  --truth outputs/demo_clean/ground_truth.json --output outputs/demo_eval
uv run --locked --extra dev python -m corr_discovery.evaluation benchmark \
  --output outputs/demo_benchmark --large --repeats 3
```

See [synthetic data](docs/synthetic_data.md), [evaluation](docs/evaluation.md) and [measured results](docs/results.md) for the challenge command and limitations. Ground truth is used only for scoring, never as a discovery feature.

## Quality checks

```bash
uv lock --check
uv run --locked --extra dev ruff check .
uv run --locked --extra dev ruff format --check .
uv run --locked --extra dev python -m pytest -q -ra
uv run --locked --extra dev python scripts/verify_ci.py
```

The cleanup passed 95 local tests, including a clean-install run, golden snapshot regression, edge-boundary characterization, seeded clustering, input validation, Excel export safety, synthetic generation and evaluation. Hosted CI status is shown by the workflow badge; local results are not a substitute for hosted CI.

## Repository guide

| Path | Purpose |
|---|---|
| `src/corr_discovery/` | Discovery modules, CLI, synthetic generator and evaluation |
| `configs/example.yml` | Historical reference configuration |
| `data/raw/sample_alarms.csv` | Unchanged fictional regression sample |
| `tests/fixtures/` | Reference outputs and environment |
| `tests/` | Unit, characterization and integration tests |
| `scripts/` | Baseline capture, CI verification and evidence collection |
| `evidence/public/` | Selected measured synthetic results and graphs |
| `docs/` | Methodology, reproducibility, results and cleanup decisions |

## Limitations

- Temporal co-occurrence is not causation. Shared timing and independent noise can create false associations.
- The historical algorithm is intentionally preserved, including exact boundary differences, duration-sensitive accumulation, column-wise rarity filtering and the spectral subdivision search.
- Fixed interval processing repeatedly scans records; dense spectral clustering can be costly for large communities.
- Event grouping separates consecutive creation timestamps only when the gap exceeds 30 minutes. This is not an incident ground-truth detector.
- Synthetic examples are controlled tests, not representative operational datasets. Customer-specific validation and alternative algorithms are outside the current cleanup scope.

See [methodology and limitations](docs/legacy_methodology.md) and [reproducibility](docs/reproducibility.md).

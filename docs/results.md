# Measured synthetic evaluation and performance

Local evidence collected on 14 December 2026 using Python 3.11.17. These are measurements from the portfolio cleanup, not real customer data. Original algorithm source: `b2196b4`. All three evaluations used the unchanged `configs/example.yml`.

## Scenario results

| Metric | Original fixture | Clean | Challenge |
|---|---:|---:|---:|
| Records / prepared | 72 / 72 | 72 / 72 | 212 / 212 |
| Identifiers | 6 | 6 | 18 |
| Intervals / empty | 9733 / 9421 | 465 / 324 | 401 / 158 |
| Graph nodes / edges | 6 / 6 | 6 / 6 | 16 / 85 |
| Positive components | 2 | 2 | 1 |
| Final groups | 2 | 2 | 3 |
| Unassigned identifiers | 0 | 0 | 2 |
| Observation span (seconds) | 291984 | 13944 | 12023 |
| Measured total (seconds) | 2.056 | 0.229 | 1.104 |

The original fixture has no independent ground-truth label file, so no ARI or AMI is reported for it. It has two groups of three identifiers, 12 reported events per group and 100% pattern coverage on each reported event.

The clean scenario has 6 true-positive pairs and no false-positive or false-negative pairs. The challenge has 18 true-positive, 50 false-positive and zero false-negative pairs: precision 18/68, recall 18/18 and F1 36/86. All 12 planted identifiers were assigned; 4 of 6 independent noise identifiers were also assigned. ARI is 0.285714 and AMI 0.500926. Matching group counts does not establish correct memberships.

Unassigned predictions are singleton labels and independent noise has singleton truth labels; the scoring universe includes all planned and observed identifiers. Pairwise metrics count co-membership pairs rather than record-level predictions. Missing planned identifiers are not silently excluded. Scores are scenario-specific; no tuning was performed to improve them.

## Reproduction

Run from the root with the locked environment; choose new output directories if they exist.

```bash
uv run --locked --extra dev python -m corr_discovery.evaluation evaluate \
  --data data/raw/sample_alarms.csv --output outputs/repro_original
uv run --locked --extra dev python -m corr_discovery.synthetic \
  --output outputs/repro_clean --seed 42
uv run --locked --extra dev python -m corr_discovery.evaluation evaluate \
  --data outputs/repro_clean/alarms.csv \
  --truth outputs/repro_clean/ground_truth.json --output outputs/repro_clean_eval
uv run --locked --extra dev python -m corr_discovery.synthetic \
  --output outputs/repro_challenge --seed 43 --groups 3 \
  --types-per-group 4 --incidents 20 --objects 2 --overlap \
  --jitter-seconds 45 --missing-probability 0.2 \
  --missing-clear-probability 0.1 --noise-alarms 30 --noise-types 3 \
  --exact-boundaries
uv run --locked --extra dev python -m corr_discovery.evaluation evaluate \
  --data outputs/repro_challenge/alarms.csv \
  --truth outputs/repro_challenge/ground_truth.json --output outputs/repro_challenge_eval
uv run --locked --extra dev python -m corr_discovery.evaluation benchmark \
  --output outputs/repro_benchmark --large --repeats 3
```

## Benchmark

Hardware: Intel Core Ultra 7 155H, 16 physical cores, 22 logical CPUs, 30 GiB reported RAM, Linux. This is a laptop workload, not a production service. No process memory measurement was performed.

| Records | Intervals | Individual total runtimes (s, rounded) | Median total (s) | Median discovery (s) |
|---:|---:|---|---:|---:|
| 96 | 192 | 0.237, 0.185, 0.182 | 0.185 | 0.155 |
| 996 | 1992 | 1.632, 1.557, 1.634 | 1.632 | 1.543 |
| 9996 | 19992 | 15.985, 15.611, 17.382 | 15.985 | 15.332 |

The benchmark uses six identifiers, six graph edges, seed 42 and 180-second incident spacing. Record and interval counts increase jointly. It measures the pipeline stages including report writing, not dataset generation, the extra diagnostic interval pass or SVG creation. It does not establish asymptotic complexity, large-graph scalability or concurrent throughput.

## Retained evidence

The selected JSON, CSV and SVG outputs are copied from the actual local execution, not reconstructed from the rounded tables. The evidence collection script validates known input/config hashes, scenario statistics and the benchmark summary before copying. The generated inputs and Excel files are kept local; their generation is reproducible from the commands above. See [public evidence](../evidence/public/README.md).

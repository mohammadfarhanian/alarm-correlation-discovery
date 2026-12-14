# Synthetic evaluation and scaling evidence

The evaluation command calls the existing preprocessing, discovery and reporting
functions unchanged. Ground truth is loaded only **after** discovery. Use fictional
or explicitly authorized inputs only; these results are not customer validation.

## Run the evaluation

```bash
uv run --locked --extra dev python -m corr_discovery.evaluation evaluate \
  --data outputs/synthetic_clean/alarms.csv \
  --truth outputs/synthetic_clean/ground_truth.json \
  --output outputs/evaluation_clean
```

Run the same command with the challenging scenario and a distinct output directory.
The original sample may be evaluated without `--truth`; it will have no quality
scores. Each output directory must be new (no overwrite). `evaluation.json`
contains input/config checksums, graph statistics, group memberships, weights,
coverage and timings. `environment.json` records package and interpreter versions.
`graph.svg` draws the actual positive graph, with weighted edges and final group
colors, not a reconstruction from planted labels. Node numbers and the key link
to the original composite identifiers. Unassigned identifiers absent from the
positive graph are listed separately in the JSON. Colors repeat beyond six groups.

## Metric definitions

The unit is the composite alarm identifier, not the occurrence or incident. The
universe is the union of **all planned identifiers and all observed raw input
identifiers**, including noise, identifiers never emitted by the generator,
identifiers dropped by preprocessing and identifiers omitted by the graph or
clustering. Truth groups are the generator's planted identifier memberships.
Each independent noise identifier receives its own singleton truth label. Each
identifier lacking a discovered group gets its own singleton prediction label.
These are evaluation labels only; they do not alter the algorithm's output.

ARI and AMI use the full universe under that convention. Pairwise precision is
TP / (TP + FP), recall is TP / (TP + FN), and F1 is 2TP / (2TP + FP + FN).
A true positive is a pair of different identifiers in the same planted group and
same predicted group. Undefined metrics are JSON null. Assignment coverage is
reported separately for planted and observed identifiers. Singleton agreements
can influence ARI/AMI; do not interpret a high score without coverage, pairwise
metrics and counts. Noise and unassigned IDs are not discarded from evaluation.
This does not measure event reconstruction, causal relationships, operational
alarm reduction, or real-world accuracy. An equal number of groups is not
necessarily an equal partition.

## Scaling benchmark

```bash
uv run --locked --extra dev python -m corr_discovery.evaluation benchmark \
  --output outputs/benchmark --large --repeats 3
```

The workloads contain 96, 996 and (with `--large`) 9,996 rows, using seed 42,
2 groups, 3 types per group and 180-second spacing. No thresholds are changed.
Each run includes loading, preparation, discovery and Excel writing to a fresh
temporary directory. The diagnostic interval recount is done outside the timed
region once per workload; generation, metrics, and drawing are also excluded.
All individual times are retained; the chart uses medians. These are warm/mixed
runs in one process, not isolated cold starts. Record and interval counts grow
together, while identifier cardinality stays fixed; this is not a general
complexity proof or a dense-graph scalability claim. Memory is not measured.
If the largest workload is too slow, interrupt and retain the smaller workload
results in `benchmark.json`, or omit `--large` and choose a new output directory.
The benchmark output includes generated fictional inputs and is ignored by Git.

Document the laptop CPU, RAM, thread settings if relevant, and software versions
when publishing the actual benchmark results. Do not copy entire output trees to
Git; select small reports and figures after reviewing the content.

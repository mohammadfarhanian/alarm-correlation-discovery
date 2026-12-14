# Reproducible fictional alarm scenarios

The original `data/raw/sample_alarms.csv` is unchanged. The generator is an
independent standard-library module and does not change discovery, preprocessing,
clustering or reporting. All generated identifiers and dates are fictional.

From the repository root, using the locked Python 3.11 environment:

```bash
uv run --locked --extra dev python -m corr_discovery.synthetic --help
uv run --locked --extra dev python -m corr_discovery.synthetic \
  --output outputs/synthetic_clean --seed 42
uv run --locked --extra dev python -m corr_discovery \
  --data-path outputs/synthetic_clean/alarms.csv --no-progress
uv run --locked --extra dev python -m corr_discovery.synthetic \
  --output outputs/synthetic_challenge --seed 43 --groups 3 \
  --types-per-group 4 --incidents 20 --objects 2 --overlap \
  --jitter-seconds 45 --missing-probability 0.2 --missing-clear-probability 0.1 \
  --noise-alarms 30 --noise-types 3 --exact-boundaries
uv run --locked --extra dev python -m corr_discovery \
  --data-path outputs/synthetic_challenge/alarms.csv --no-progress
```

Choose a new output directory for each run; the generator refuses to overwrite
an existing directory. Both generated files are reproducible for a fixed seed,
settings and Python reference environment. `alarms.csv` is the input only;
`ground_truth.json` is separate and must not enter the discovery pipeline.

## Scenario semantics

- `groups`, `types_per_group`, `incidents`: planted groups, distinct alarm types
  per group and attempted repeated incidents per group.
- `objects`: number of available fictional network object names, allocated
  round-robin to planted groups and sampled for noise; if larger than the group
  count, not every object is necessarily used.
- `spacing_seconds`: anchor spacing; by default groups are scheduled in separate
  slots, while `--overlap` gives all groups the same anchor for each incident.
  Long durations or jitter can also create overlap in non-overlap mode.
- `jitter_seconds`: nonnegative creation offset sampled uniformly in whole seconds.
- Duration bounds are inclusive, and `Updated` is the generated clear timestamp
  even when the clear field is missing.
- Missing occurrences and missing clear times are independently sampled Bernoulli
  decisions, not exact quotas. Missing records are absent, not placeholders.
- Noise alarms have randomly sampled start times, types and network objects.
  Noise labels are null; random coincidence is possible.
- `--exact-boundaries` rounds incident anchors down to a 30-second grid and places
  the first type of each incident exactly on that anchor unless it is omitted.

Ground truth records planned group membership (including identifiers that were
never emitted) and emitted occurrence labels keyed by unique alert ID. It uses
complete default identifier tuples, not only alarm names. Labels are hypotheses
planted by the generator, not evidence of causal relationships or customer data.
For evaluation, distinguish planned identifiers, observed identifiers, identifiers
retained by preprocessing and identifiers assigned to groups; account explicitly
for unassigned identifiers and noise. The default 10-day lookback and minimum
support may remove alarms from long or sparse scenarios. Do not silently tune
these thresholds to improve scores.

The clean example deliberately exercises simple separated groups. Challenging
scenarios can produce cross-group edges, spectral subdivision and unassigned
identifiers; imperfect recovery is an informative outcome, not a generator bug.
No claim is made that generated alarms reproduce actual telecom distributions.

The default incident spacing is 10 minutes per slot; the legacy report groups
consecutive creation timestamps separated by at most 30 minutes. Therefore
reported events need not correspond one-to-one to planted incidents.

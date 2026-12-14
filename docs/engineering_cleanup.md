# Engineering cleanup — Phase C1

Original source commit: `b2196b49cc1fdccadbac37c1fc2fddf37f8a457f`.

## Changes

- Excel export treats text as literal data. XlsxWriter automatic formula and
  URL conversion are disabled, and an explicit string write handler also
  prevents array-formula syntax from being interpreted. Blank cells follow the
  existing writer behavior. Numeric counts and timestamp cells remain typed.
- Configuration loading rejects malformed YAML, non-mapping sections,
  invalid identifier/output column list types, non-finite numeric thresholds,
  non-positive or non-fixed interval frequencies, invalid resolution search
  direction/step, and non-integer spectral search bounds and random seeds.
  Existing valid settings are returned without normalization. Unknown keys,
  null optional sections and legacy no-candidate spectral settings are kept.
  This is not a comprehensive schema validator; further strict restrictions
  could change legacy behavior and are deferred.
- CLI logs filter/preprocessing row counts, unassigned identifier count and
  stage runtimes. No raw alarm content is added to logs.

## Scope and acceptance

Graph, preprocessing, community detection, clustering, pipeline, input data
and example configuration are unchanged. Report grouping, event boundaries,
coverage and worksheet structure are unchanged by design. Only interpretation
of potentially active text in Excel intentionally changes.

No dependency upgrade or algorithm optimization is included. Legacy `.xls`
compatibility is still unverified and will be resolved during dependency and CI
work. Repeated scans, dense matrices and duration capping optimizations remain
deferred unless measured equivalent. Customer-specific algorithmic limitations
remain in the tracker.

Acceptance requires the original golden fixture to be unchanged, all tests to
pass, Ruff checks to pass, and the CLI to produce two valid reports from the
original example. The owner must separately review publication rights and
confidentiality before publishing any additional repository material.

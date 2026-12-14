# Alarm Correlation Discovery — cleanup tracker

Baseline source: `b2196b49cc1fdccadbac37c1fc2fddf37f8a457f` (`master`).

The original implementation is frozen. No algorithmic changes without explicit approval. The supplied audit names AC-01–05, AC-12 and AC-13 explicitly; the remaining IDs below are provisional assignments for the cleanup tasks, not recovered audit findings. Current status is recorded below.

| ID | Priority | Classification | Task | Acceptance evidence |
|---|---|---|---|---|
| AC-01 | P0 | Preserve existing behavior | Exact interval boundary mismatch | Characterization test of membership vs latest occurrence |
| AC-02 | P0 | Preserve existing behavior | Duration-sensitive repeated edge accumulation | Exact weights regression |
| AC-03 | P0 | Preserve existing behavior | Per-column rare identifier filtering | Composite identifier characterization |
| AC-04 | P0 | Preserve existing behavior | Spectral search and subdivision | Larger community tests, deterministic environment, documented limitations |
| AC-05 | P0 | Preserve existing behavior | Temporal weighting thresholds | Boundary and interpolation tests |
| AC-06 | P0 | Mandatory engineering improvement | Original baseline | Commit, config/input hashes, all support, weighted graph, groups, workbook cells, runtime, versions |
| AC-07 | P0 | Mandatory engineering improvement | Data and preprocessing regression | CSV/XLSX, filters, invalid input, UTC, duplicates, duration and lookback tests |
| AC-08 | P0 | Mandatory engineering improvement | Graph and community regression | Intervals, positive components, Louvain, spectral and fallback tests |
| AC-09 | P0 | Mandatory engineering improvement | Excel report and CLI regression | Workbook sheet contents, empty result, CLI smoke and export safety |
| AC-10 | P0 | Mandatory engineering improvement | Lock dependencies and CI | uv lock, pytest, Ruff, clean install, Actions success |
| AC-11 | P1 | Mandatory engineering improvement | Input/config validation and logs | Clear errors for malformed configs, no changed valid-data semantics |
| AC-12 | P0 | Preserve existing behavior | Event grouping at gaps greater than 30 minutes | Exact threshold and coverage tests |
| AC-13 | P0 | Preserve existing behavior | Unassigned identifiers excluded | Explicit count and no forced cluster membership |
| AC-14 | P1 | Optional behavior-preserving optimization | Repeated scans, duration apply, pair operations and dense graph | Equivalent output and measured before/after, otherwise defer |
| AC-15 | P1 | Mandatory engineering improvement | Synthetic generator and scenarios | Seeded repeatability, missing/noise/overlap/boundary fixtures, unchanged original sample |
| AC-16 | P1 | Documentation requirement | Measured synthetic evaluation and scaling | Actual results with coverage, runtime, hardware, observation span and limitations |
| AC-17 | P1 | Documentation requirement | README, diagrams, genuine graph figures and metadata | Reproducible example, no causal or deployment claims |
| AC-18 | P0 | Mandatory engineering improvement | Confidentiality and publication review | Review tracked content and history, owner confirmation of rights; no license/visibility change |
| AC-19 | P1 | Documentation requirement | Final verification and interview notes | Actual checks, unresolved issues, methodology and design rationale |
| AC-20 | P2 | Deferred algorithmic improvement | Alternative scoring/clustering, streaming, root cause, deployment | Explicitly out of scope unless separately approved |

## Gates
1. Baseline AC-06 and initial confidentiality review AC-18 before implementation changes.
2. Characterization and regression tests (AC-01–05, AC-07–09, AC-12–13), lock environment (AC-10).
3. Engineering improvements (AC-11, AC-14 only if verified), CI and regression verification.
4. Synthetic examples and honest evaluation (AC-15–16).
5. Presentation and final evidence (AC-17–19); owner reviews before merging to master.

The reported sample counts and edge weights in the audit are hypotheses until the actual original Python pipeline runs. Never rewrite a baseline merely to accommodate a change. Do not commit generated workbooks/logs or real operational data by default.

## Status after local Phase F verification (14 December 2026)

- AC-01–09, AC-11–13, AC-15–16: local tests, baseline and evaluation evidence passed; retained documentation and evidence prepared in Phase G.
- AC-10: lockfile and clean install passed; hosted CI pending.
- AC-14: deferred; no performance refactor adopted.
- AC-17: presentation prepared; evidence collection and metadata review pending.
- AC-18: owner confidentiality/publication clearance pending.
- AC-19: local verification and interview notes prepared; final commit and hosted CI evidence pending.
- AC-20: deferred by scope.

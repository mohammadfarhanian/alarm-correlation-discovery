# Release review (local evidence, 14 December 2026)

Historical source: `b2196b49cc1fdccadbac37c1fc2fddf37f8a457f`.

| Gate | State |
|---|---|
| Original baseline on Python 3.11 and 3.14 | Passed; complete JSON comparison identical |
| Core modules, original config and sample | Passed local Git comparison |
| Golden regression and characterization | Passed |
| Ruff and formatting | Passed |
| Automated tests | 95 passed, 0 failed; clean environment 9.00 s |
| Excel export safety and workbook checks | Passed |
| Locked dependencies and fresh install | Passed |
| Synthetic generation, evaluation and nine benchmark runs | Passed |
| Selected evidence and final presentation | Pending final local collection and review |
| Publication rights and confidentiality | Pending owner approval |
| GitHub-hosted CI on final commit | Pending |
| GitHub metadata and merge | Pending |

The legacy `.xls` format is recognized by the loader but not supported by the locked dependency environment. No performance refactor, alternative discovery algorithm, real customer evaluation, memory measurement or production deployment is claimed.

## Before publishing

Review the complete staged diff, tracked file list, original history and sample/config contents. Check for private identifiers, paths, credentials, operational records and proprietary material. Automated scans and filename checks cannot prove permission to publish. The repository already being public does not establish rights to redistribute the code. If a concern is found, stop before pushing and resolve it with the relevant rights holder. Do not change visibility or add a license without approval.

Review the actual SVGs and retained JSON/CSV files. The repository retains only selected fictional-data evidence, not generated workbooks, logs or raw scenario directories. After publication is approved, push the cleanup branch, verify the hosted workflow for the actual head SHA and review the PR against `master` before merging. Record the CI result and commit separately; do not mark remote checks passed based on local execution.

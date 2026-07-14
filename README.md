# Alarm Correlation Discovery

This project finds alarm types that repeatedly occur together within short time windows. It was built as an offline discovery step for reducing large alarm streams into smaller, recurring alarm groups.

The repository uses synthetic data. Operational datasets, generated reports, and company-specific configuration are not included.

## How it works

1. Load one or more CSV or Excel files.
2. Clean timestamps, remove duplicate alarm records, and encode alarm identifiers.
3. Split the timeline into fixed intervals and measure how often alarm types are active together.
4. Build a weighted graph where nodes are alarm types and edge weights reflect repeated temporal proximity.
5. Separate the graph with Louvain community detection and spectral clustering.
6. Write one Excel report per discovered alarm group.

## Project layout

```text
configs/                 Example pipeline configuration
data/raw/                 Synthetic input data
src/corr_discovery/       Pipeline source code
outputs/                  Generated Excel reports
logs/                     Runtime logs
```

## Installation

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

On Windows, activate the environment with:

```powershell
.venv\Scripts\activate
```

## Run the example

```bash
corr-discovery \
  --data-path data/raw/sample_alarms.csv \
  --config-path configs/example.yml
```

The same command can be run without installing the console script:

```bash
python -m corr_discovery --no-progress
```

Each run creates a timestamped directory under `outputs/`. Every workbook contains:

- `alarms`: alarm identifiers and occurrence counts
- `events`: start/end timestamps and pattern coverage
- `config`: the configuration used for that run

## Input columns

The default configuration expects these columns:

| Column | Purpose |
| --- | --- |
| `Alert` | Unique alarm record ID |
| `Created` | Alarm start time |
| `Updated` | Last update time |
| `Clear Time` | Alarm clear time |
| `Alert Name` | Alarm type |
| `Root Object Class` | Object category |
| `Root Object Name` | Object identifier |
| `Amo Class` | Optional report field |
| `Amo Name` | Optional report field |

Identifier columns, filters, thresholds, and output columns can be changed in `configs/example.yml`.

## Notes

This is an exploratory offline pipeline, not a streaming correlation engine. The clustering quality depends on interval size, support threshold, alarm duration quality, and the chosen identifier fields. For a real dataset, tune those values before interpreting the discovered groups.

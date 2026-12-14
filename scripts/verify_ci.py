"""Verify the reference environment and public CLI smoke tests."""

import argparse
import json
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path
from xml.etree import ElementTree

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "tests/fixtures/legacy_environment.json"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def verify_environment() -> None:
    require(sys.version_info[:2] == (3, 11), "Expected Python 3.11")
    reference = json.loads(REFERENCE.read_text(encoding="utf-8"))
    for name, expected in reference["packages"].items():
        actual = version(name)
        require(actual == expected, f"{name}: expected {expected}, found {actual}")
    print(f"PASS: Python {sys.version.split()[0]} and baseline dependency versions")


def run_module(module: str, *args: str) -> None:
    subprocess.run(
        [sys.executable, "-m", module, *args],
        cwd=ROOT,
        check=True,
        timeout=120,
    )


def verify_workbooks(directory: Path) -> None:
    paths = sorted(directory.rglob("*.xlsx"))
    require(len(paths) == 2, f"Expected two workbooks, found {len(paths)}")
    for path in paths:
        book = load_workbook(path, read_only=True, data_only=False)
        try:
            require(
                book.sheetnames == ["alarms", "events", "config"],
                f"Unexpected sheets: {path.name}",
            )
            for sheet in book.worksheets:
                rows = list(sheet.values)
                require(len(rows) >= 2, f"Empty worksheet: {sheet.title}")
            require(book["alarms"].max_row == 4, "Expected three alarm types")
        finally:
            book.close()


def verify_smoke() -> None:
    with tempfile.TemporaryDirectory(prefix="alarm-correlation-ci-") as temp:
        directory = Path(temp)
        run_module(
            "corr_discovery",
            "--no-progress",
            "--data-path",
            str(ROOT / "data/raw/sample_alarms.csv"),
            "--config-path",
            str(ROOT / "configs/example.yml"),
            "--output-path",
            str(directory / "original"),
            "--logs-path",
            str(directory / "logs"),
        )
        verify_workbooks(directory / "original")
        print("PASS: Original CLI and Excel workbooks")
        scenario = directory / "synthetic"
        run_module(
            "corr_discovery.synthetic", "--output", str(scenario), "--seed", "42"
        )
        result_dir = directory / "evaluation"
        run_module(
            "corr_discovery.evaluation",
            "evaluate",
            "--data",
            str(scenario / "alarms.csv"),
            "--truth",
            str(scenario / "ground_truth.json"),
            "--output",
            str(result_dir),
        )
        result = json.loads(
            (result_dir / "evaluation.json").read_text(encoding="utf-8")
        )
        require(result["raw_rows"] == 72, "Unexpected synthetic row count")
        require(result["discovered_groups"] == 2, "Unexpected synthetic group count")
        require(result["quality"]["pairwise_f1"] == 1, "Synthetic smoke F1 changed")
        graph = ElementTree.parse(result_dir / "graph.svg").getroot()
        require(graph.tag == "{http://www.w3.org/2000/svg}svg", "Invalid graph SVG")
        verify_workbooks(result_dir / "reports")
        print("PASS: Synthetic generator, evaluation CLI, graph and Excel reports")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment-only", action="store_true")
    args = parser.parse_args()
    verify_environment()
    if not args.environment_only:
        verify_smoke()


if __name__ == "__main__":
    main()

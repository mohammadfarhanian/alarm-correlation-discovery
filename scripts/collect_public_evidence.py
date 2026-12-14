"""Copy reviewed synthetic evidence from the recorded local evaluation runs."""

import hashlib
import json
import shutil
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
CONFIG_HASH = "49d3b27b7e5af6ecd089dafd9eaedfc0bea758acbe7e364523ad5e6e5cba796f"
CASES = {
    "original": (
        "ee020860872edf73cba6a775d62791d95aaf1dac2f278ef4765d8b05a9f6816d",
        None,
        (72, 9733, 6, 6, [3, 3]),
    ),
    "clean": (
        "25c77089dda54e7df822642cc415f6483a58e0f7037402615d596d7424ad5a71",
        "aa5d5d73ea26e7aaae7dcf93a1edef5428abc0d8ee7deb5aaa58e408797bd7f4",
        (72, 465, 6, 6, [3, 3]),
    ),
    "challenge": (
        "254ea2127f4cf16ce0f665d66f5df532771932cb817b997ea2eb5c93d748888b",
        "2802586118b62859e66aedfd9266859228c3e1ffa8bdf91a91eb8495a6d592c5",
        (212, 401, 16, 85, [2, 2, 12]),
    ),
}


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_svg(path):
    root = ElementTree.parse(path).getroot()
    require(root.tag == "{http://www.w3.org/2000/svg}svg", f"Invalid SVG: {path}")
    allowed = {"svg", "rect", "g", "text", "line", "title", "circle"}
    for node in root.iter():
        require(node.tag.rsplit("}", 1)[-1] in allowed, f"Unexpected SVG tag: {path}")
        for attribute in node.attrib:
            name = attribute.rsplit("}", 1)[-1].lower()
            require(not name.startswith("on") and name != "href", f"Active SVG: {path}")


def main():
    output = ROOT / "outputs"
    target = ROOT / "evidence/public"
    require(
        not target.exists(), "evidence/public already exists; review before replacing"
    )
    require(digest(ROOT / "configs/example.yml") == CONFIG_HASH, "Config changed")
    files = []
    for name, (input_hash, truth_hash, expected) in CASES.items():
        source = output / f"evaluation_{name}"
        stats = read_json(source / "evaluation.json")
        input_path = (
            ROOT / "data/raw/sample_alarms.csv"
            if name == "original"
            else output / f"synthetic_{name}/alarms.csv"
        )
        require(digest(input_path) == input_hash, f"Unexpected input: {name}")
        require(stats["input_sha256"] == input_hash, f"Input hash mismatch: {name}")
        require(stats["config_sha256"] == CONFIG_HASH, f"Config mismatch: {name}")
        if truth_hash:
            truth_path = output / f"synthetic_{name}/ground_truth.json"
            require(digest(truth_path) == truth_hash, f"Truth file mismatch: {name}")
            require(stats["truth_sha256"] == truth_hash, f"Truth hash mismatch: {name}")
        actual = (
            stats["raw_rows"],
            stats["interval_count"],
            stats["graph_nodes"],
            stats["graph_edges"],
            stats["group_sizes"],
        )
        require(actual == expected, f"Unexpected scenario results: {name}")
        quality = stats["quality"]
        if name == "original":
            require(quality is None, "Original fixture has no independent ground truth")
        else:
            keys = (
                "true_positive_pairs",
                "false_positive_pairs",
                "false_negative_pairs",
            )
            pairs = tuple(quality[key] for key in keys)
            require(pairs == ((6, 0, 0) if name == "clean" else (18, 50, 0)), name)
        validate_svg(source / "graph.svg")
        for filename in ("evaluation.json", "environment.json", "graph.svg"):
            files.append((source / filename, Path(name) / filename))
    bench = output / "benchmark"
    stats = read_json(bench / "benchmark.json")
    require(stats["config_sha256"] == CONFIG_HASH, "Benchmark configuration changed")
    workloads = stats["workloads"]
    require(len(workloads) == 3, "Expected three benchmark workloads")
    for row, n, intervals, median in zip(
        workloads,
        (96, 996, 9996),
        (192, 1992, 19992),
        (0.18533943900183658, 1.6317706529989664, 15.984775091001211),
        strict=True,
    ):
        require(row["raw_rows"] == n and row["interval_count"] == intervals, "Workload")
        require(row["repeats"] == 3 and row["graph_nodes"] == 6, "Benchmark shape")
        require(
            abs(row["median_total_seconds"] - median) < 1e-8, "Different benchmark run"
        )
    validate_svg(bench / "runtime.svg")
    for filename in (
        "benchmark.json",
        "benchmark.csv",
        "environment.json",
        "runtime.svg",
    ):
        files.append((bench / filename, Path("benchmark") / filename))
    for source, _ in files:
        require(
            source.is_file() and not source.is_symlink(), f"Missing or linked: {source}"
        )
    target.mkdir(parents=True, exist_ok=False)
    manifest = {}
    for source, relative in files:
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        manifest[str(relative)] = digest(destination)
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (target / "README.md").write_text(
        "# Selected local synthetic evidence\n\n"
        "Collected from the recorded 14 December 2026 runs. JSON/CSV/SVG files "
        "are copied unchanged; SHA-256 checksums are in manifest.json. "
        "No raw workbooks, logs or operational data are included. "
        "See [results](../../docs/results.md) for reproduction and limitations. "
        "Owner publication review is required before pushing.\n",
        encoding="utf-8",
    )
    print(f"PASS: Collected {len(files)} measured evidence files.")
    print(
        "Review every file before publication; this is not a confidentiality clearance."
    )


if __name__ == "__main__":
    main()

import argparse
import logging
import time
from datetime import datetime
from pathlib import Path

from corr_discovery.config import load_config
from corr_discovery.data import apply_filters, load_alarm_data
from corr_discovery.pipeline import discover_correlations
from corr_discovery.preprocessing import prepare_alarm_data
from corr_discovery.reporting import save_reports


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Discover recurring alarm groups from CSV or Excel data"
    )
    parser.add_argument("--data-path", default="data/raw/sample_alarms.csv")
    parser.add_argument("--config-path", default="configs/example.yml")
    parser.add_argument("--output-path", default="outputs")
    parser.add_argument("--logs-path", default="logs")
    parser.add_argument("--no-progress", action="store_true")
    return parser


def configure_logging(logs_path: str | Path) -> Path:
    directory = Path(logs_path)
    directory.mkdir(parents=True, exist_ok=True)
    log_path = directory / f"{datetime.now():%Y%m%d-%H%M%S}.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[logging.FileHandler(log_path), logging.StreamHandler()],
        force=True,
    )
    return log_path


def main() -> None:
    args = build_parser().parse_args()
    log_path = configure_logging(args.logs_path)
    logger = logging.getLogger(__name__)
    started = time.perf_counter()

    config = load_config(args.config_path)
    data = load_alarm_data(args.data_path)
    loaded = len(data)
    logger.info("Loaded %d rows", loaded)

    data = apply_filters(data, config.get("filters"))
    filtered = len(data)
    logger.info(
        "Retained %d rows after filters (%d removed)", filtered, loaded - filtered
    )
    if data.empty:
        raise ValueError("No rows matched the configured filters")

    data, encoder = prepare_alarm_data(
        data,
        identifiers=config["identifiers"],
        settings=config.get("preprocessing"),
    )
    logger.info("Preprocessing removed %d rows", filtered - len(data))
    prepared_at = time.perf_counter()
    clusters, _ = discover_correlations(
        data,
        config,
        show_progress=not args.no_progress,
    )
    assigned = set().union(*clusters) if clusters else set()
    logger.info("Unassigned alarm identifiers: %d", len(encoder) - len(assigned))
    discovered_at = time.perf_counter()

    run_directory = Path(args.output_path) / datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_reports = save_reports(data, clusters, config, run_directory)
    reported_at = time.perf_counter()

    logger.info("Saved %d reports to %s", len(saved_reports), run_directory)
    logger.info(
        "Runtime: prepare %.3fs | discovery %.3fs | reports %.3fs | total %.3fs",
        prepared_at - started,
        discovered_at - prepared_at,
        reported_at - discovered_at,
        reported_at - started,
    )
    logger.info("Run log: %s", log_path)


if __name__ == "__main__":
    main()

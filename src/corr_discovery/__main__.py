import argparse
import logging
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

    config = load_config(args.config_path)
    data = load_alarm_data(args.data_path)
    logger.info("Loaded %d rows", len(data))

    data = apply_filters(data, config.get("filters"))
    if data.empty:
        raise ValueError("No rows matched the configured filters")

    data, _ = prepare_alarm_data(
        data,
        identifiers=config["identifiers"],
        settings=config.get("preprocessing"),
    )
    clusters, _ = discover_correlations(
        data,
        config,
        show_progress=not args.no_progress,
    )

    run_directory = Path(args.output_path) / datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_reports = save_reports(data, clusters, config, run_directory)

    logger.info("Saved %d reports to %s", len(saved_reports), run_directory)
    logger.info("Run log: %s", log_path)


if __name__ == "__main__":
    main()

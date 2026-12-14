from pathlib import Path

import pandas as pd
import pytest

from corr_discovery.schema import CLEARED_AT, CREATED_AT, ENCODED_ID

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def root():
    return ROOT


@pytest.fixture
def alarm_rows():
    def make(specs):
        start = pd.Timestamp("2025-01-01T00:00:00Z")
        return pd.DataFrame(
            [
                {
                    CREATED_AT: start + pd.Timedelta(seconds=created),
                    CLEARED_AT: start + pd.Timedelta(seconds=cleared),
                    ENCODED_ID: code,
                }
                for code, created, cleared in specs
            ]
        )

    return make

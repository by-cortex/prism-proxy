import pytest

from src.stats import Metrics


@pytest.mark.parametrize(
    "raw_bytes, expected",
    [
        (500, "500 B"),
        (1024, "1.0 KB"),
        (1048576, "1.0 MB"),
        (1073741824, "1.0 GB"),
    ],
)
def test_format_bytes(raw_bytes, expected):
    m = Metrics()
    assert m._format_bytes(raw_bytes) == expected


@pytest.mark.parametrize(
    "seconds, expected",
    [(0, "00:00:00"), (59, "00:00:59"), (65, "00:01:05"), (3665, "01:01:05")],
)
def test_format_seconds(seconds, expected):
    m = Metrics()
    assert m._format_time(seconds) == expected


def test_progress_bar_full():
    m = Metrics()
    assert m._format_progress_bar(100, 100, 10) == "█" * 10


def test_progress_bar_empty():
    m = Metrics()
    assert m._format_progress_bar(0, 100, 10) == "░" * 10


def test_progress_bar_zero_division():
    m = Metrics()
    assert m._format_progress_bar(0, 0, 10) == "░" * 10

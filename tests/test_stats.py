from __future__ import annotations

import pytest

from observatory.stats import format_share, wilson_interval


def test_wilson_interval_matches_a_known_value():
    low, high = wilson_interval(27, 78)
    assert low == pytest.approx(0.250, abs=0.001)
    assert high == pytest.approx(0.457, abs=0.001)


def test_wilson_interval_stays_inside_zero_and_one():
    low, high = wilson_interval(0, 8)
    assert low == 0.0
    assert 0.0 < high < 1.0

    low, high = wilson_interval(8, 8)
    assert 0.0 < low < 1.0
    assert high == 1.0


def test_wilson_interval_handles_an_empty_denominator():
    assert wilson_interval(0, 0) == (0.0, 0.0)


def test_wilson_interval_rejects_impossible_counts():
    with pytest.raises(ValueError):
        wilson_interval(2, 1)
    with pytest.raises(ValueError):
        wilson_interval(-1, 5)
    with pytest.raises(ValueError):
        wilson_interval(1, -5)


def test_format_share_includes_count_share_and_interval():
    assert format_share(27, 78) == "27/78 (35%; 95% CI 25\u201346%)"
    assert format_share(0, 0) == "0/0"

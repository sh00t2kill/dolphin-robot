"""The vacuum offers the clean modes the features API lists for the robot."""

from __future__ import annotations

from custom_components.mydolphin_plus.common.clean_modes import (
    CleanModes,
    supported_clean_modes,
)


def _features(*ids: str) -> list[dict]:
    return [
        {"id": "20", "description": "Pickup"},
        {
            "id": "2",
            "description": "Cleaning mode",
            "subFeatures": [{"id": feature_id} for feature_id in ids],
        },
    ]


def test_m600_clean_modes() -> None:
    """A Dolphin M600 lists Waterline as 24 and Ultra clean as 25."""
    assert supported_clean_modes(_features("291", "23", "22", "25", "24")) == [
        CleanModes.REGULAR,
        CleanModes.FLOOR_ONLY,
        CleanModes.FAST_MODE,
        CleanModes.ULTRA_CLEAN,
        CleanModes.WATER_LINE,
    ]


def test_hidden_mode_left_out() -> None:
    """A mode the app hides (292, Tic tac) is not offered."""
    assert supported_clean_modes(_features("291", "292", "211")) == [
        CleanModes.REGULAR,
        CleanModes.FULL_COVERAGE,
    ]


def test_unknown_mode_offers_all(caplog) -> None:
    """An unknown mode ID falls back to every mode and is logged."""
    assert supported_clean_modes(_features("291", "99")) is None
    assert "['99']" in caplog.text


def test_no_clean_modes() -> None:
    """No clean mode feature falls back to every mode."""
    assert supported_clean_modes([{"id": "20"}]) is None
    assert supported_clean_modes(None) is None

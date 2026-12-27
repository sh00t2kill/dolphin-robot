from enum import StrEnum
import logging

from homeassistant.util import slugify

_LOGGER = logging.getLogger(__name__)


class CleanModes(StrEnum):
    REGULAR = "all"
    FAST_MODE = "short"
    FLOOR_ONLY = "floor"
    WATER_LINE = "water"
    ULTRA_CLEAN = "ultra"
    FULL_COVERAGE = "stairs"
    PICKUP = "pickup"


# ID of the features API entry that lists the clean modes
CLEANING_MODE_FEATURE = "2"

# Clean modes by the ID the features API gives them. The app shows these
# names, while the robot uses the values of CleanModes. None marks a mode the
# app hides, so Home Assistant leaves it out too.
CLEAN_MODE_FEATURES = {
    "291": CleanModes.REGULAR,
    "22": CleanModes.FAST_MODE,
    "23": CleanModes.FLOOR_ONLY,
    "24": CleanModes.WATER_LINE,
    "25": CleanModes.ULTRA_CLEAN,
    "211": CleanModes.FULL_COVERAGE,
    "292": None,  # Tic tac
}

# Minutes used until the user stores a duration for that mode
CLEAN_MODES_CYCLE_TIME = {
    CleanModes.REGULAR: 120,
    CleanModes.FAST_MODE: 60,
    CleanModes.FLOOR_ONLY: 120,
    CleanModes.WATER_LINE: 120,
    CleanModes.ULTRA_CLEAN: 120,
    CleanModes.FULL_COVERAGE: 150,
    CleanModes.PICKUP: 5,
}


def get_clean_mode_cycle_time_name(clean_mode: CleanModes):
    return f"Cycle Time {clean_mode}"


def get_clean_mode_cycle_time_key(clean_mode: CleanModes):
    return slugify(get_clean_mode_cycle_time_name(clean_mode))


def supported_clean_modes(features: object) -> list[CleanModes] | None:
    """
    Return the clean modes the features API lists.

    Return None when the API lists no clean modes, or one this integration
    doesn't know, so the caller can offer every mode instead.
    """
    if not isinstance(features, list):
        return None

    by_id = {
        feature.get("id"): feature for feature in features if isinstance(feature, dict)
    }
    subs = (by_id.get(CLEANING_MODE_FEATURE) or {}).get("subFeatures")
    if not isinstance(subs, list):
        return None

    ids = [sub.get("id") for sub in subs if isinstance(sub, dict)]
    unknown = [
        feature_id for feature_id in ids if feature_id not in CLEAN_MODE_FEATURES
    ]
    if unknown:
        _LOGGER.warning(
            "Robot lists unknown clean modes, offering all of them, IDs: %s", unknown
        )
        return None

    modes = [mode for feature_id in ids if (mode := CLEAN_MODE_FEATURES[feature_id])]
    return modes or None

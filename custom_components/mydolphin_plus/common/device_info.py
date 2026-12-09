"""Read device infos and find devices the same way on every supported Home Assistant.

Home Assistant 2026.11 turned `DeviceInfo` from a TypedDict into a dataclass. Reading
it like a dict (`device_info["identifiers"]`, `.get()`, `**device_info`) is deprecated
and stops working in 2027.12. `DeviceRegistry.async_get_device` is deprecated as well
(stops working in 2027.8), and so is the `via_device` key, replaced by `via_device_id`
(2027.8, available since 2026.8).
"""

from __future__ import annotations

from typing import Any

from homeassistant.const import MAJOR_VERSION, MINOR_VERSION
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.entity import DeviceInfo

# `via_device_id` is accepted in a device info from Home Assistant 2026.8
SUPPORTS_VIA_DEVICE_ID = (MAJOR_VERSION, MINOR_VERSION) >= (2026, 8)


def device_info_as_dict(device_info: DeviceInfo) -> dict[str, Any]:
    """Return the fields set in a device info, as a plain dict.

    A dataclass from Home Assistant 2026.11 (`as_dict()` leaves out the unset
    fields), a TypedDict, so already a dict, before.
    """
    as_dict = getattr(device_info, "as_dict", None)

    if as_dict is not None:
        return as_dict()

    return dict(device_info)


def find_device(
    device_registry: dr.DeviceRegistry,
    config_entry_id: str,
    identifiers: set[tuple[str, str]] | None,
) -> dr.DeviceEntry | None:
    """Return the device of the config entry that has one of the identifiers."""
    if not identifiers:
        return None

    for device in dr.async_entries_for_config_entry(device_registry, config_entry_id):
        if device.identifiers & identifiers:
            return device

    return None

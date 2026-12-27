"""Device info and device registry access across Home Assistant versions.

Newer Home Assistant makes DeviceInfo a dataclass. Reading it like a mapping is
deprecated and stops working in Home Assistant 2027.12.0, and
DeviceRegistry.async_get_device stops working in 2027.8.0. Home Assistant
2026.1.0, the oldest version this integration supports, has neither as_dict()
nor async_get_device_by_identifier, so both shapes are handled here.
"""

from __future__ import annotations

from typing import Any

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.entity import DeviceInfo


def device_info_as_dict(device_info: DeviceInfo) -> dict[str, Any]:
    """Return the fields the device info has set, as a plain dict."""
    as_dict = getattr(device_info, "as_dict", None)
    if as_dict is not None:
        return as_dict()

    return dict(device_info)


def async_get_entry_device(
    device_registry: dr.DeviceRegistry,
    identifiers: set[tuple[str, str]] | None,
    config_entry_id: str,
) -> dr.DeviceEntry | None:
    """Return the config entry's device that has one of the identifiers."""
    if not identifiers:
        return None

    get_by_identifier = getattr(device_registry, "async_get_device_by_identifier", None)
    if get_by_identifier is None:
        return device_registry.async_get_device(identifiers=identifiers)

    for identifier in identifiers:
        device = get_by_identifier(identifier, config_entry_id)
        if device is not None:
            return device

    return None

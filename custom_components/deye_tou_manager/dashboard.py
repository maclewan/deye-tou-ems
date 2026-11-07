"""Lovelace resource registration for the bundled dashboard cards."""

import logging
from urllib.parse import urlsplit

from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import CARD_RESOURCE_URL, CARD_URL, DOMAIN, OLD_CARD_URL

_LOGGER = logging.getLogger(__name__)


def _card_resource_path(url: object) -> str | None:
    """Recognize only this card's local resource URLs."""
    if not isinstance(url, str):
        return None
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme or parts.netloc:
        return None
    return parts.path if parts.path in (OLD_CARD_URL, CARD_URL) else None


async def async_register_dashboard_resource(hass: HomeAssistant) -> None:
    """Install or migrate this card's storage-mode Lovelace resource."""
    lovelace = hass.data.get(LOVELACE_DATA)
    if lovelace is None:
        _LOGGER.warning("Lovelace is not ready; add the Deye TOU EMS card resource manually")
        return
    if getattr(lovelace, "resource_mode", None) != "storage":
        _LOGGER.info("Lovelace resources use YAML; configure the Deye TOU EMS card URL in YAML")
        return

    try:
        resources = lovelace.resources
        await resources.async_get_info()
        if not resources.loaded:
            raise HomeAssistantError("Lovelace resources were not loaded")
        matches = [
            item for item in resources.async_items()
            if _card_resource_path(item.get("url")) is not None
        ]
        keep = next(
            (item for item in matches if _card_resource_path(item["url"]) == CARD_URL),
            matches[0] if matches else None,
        )
        if keep is None:
            await resources.async_create_item({"url": CARD_RESOURCE_URL, "res_type": "module"})
        else:
            if keep["url"] != CARD_RESOURCE_URL or keep.get("type") != "module":
                await resources.async_update_item(
                    keep["id"], {"url": CARD_RESOURCE_URL, "res_type": "module"}
                )
            for item in matches:
                if item is not keep:
                    await resources.async_delete_item(item["id"])
    except Exception:
        _LOGGER.exception("Could not register the Deye TOU EMS card; check dashboard resources")

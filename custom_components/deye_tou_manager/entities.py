"""Entity discovery, validation, and Deye entity-ID helpers."""

import logging
import math
import re

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from .const import (
    DAYS, LEGACY_WORK_MODE_ENTITY, RCE_PRICE_UNIQUE_IDS, SELLING_DEFAULTS,
    WORK_MODE_SUFFIX,
)

_LOGGER = logging.getLogger(__name__)


def work_mode_candidates(hass: HomeAssistant) -> list[str]:
    """Find Work Mode selects, including registered but offline ESPHome entities."""
    registry = er.async_get(hass)
    candidates = {
        entry.entity_id for entry in registry.entities.values()
        if entry.platform == "esphome" and entry.disabled_by is None
        and entry.entity_id.startswith("select.")
        and entry.entity_id.endswith(WORK_MODE_SUFFIX)
    }
    for entity_id in hass.states.async_entity_ids("select"):
        if not entity_id.endswith(WORK_MODE_SUFFIX):
            continue
        entry = registry.async_get(entity_id)
        if entry is None or (entry.platform == "esphome" and entry.disabled_by is None):
            candidates.add(entity_id)
    return sorted(candidates)


def rce_price_entities(hass: HomeAssistant) -> dict[str, str]:
    """Resolve RCE PSE sensors by stable registry IDs, not translated names."""
    found = {}
    for entry in er.async_get(hass).entities.values():
        if entry.platform != "rce_pse" or entry.disabled_by is not None:
            continue
        for day, unique_id in RCE_PRICE_UNIQUE_IDS.items():
            if entry.unique_id == unique_id:
                found[day] = entry.entity_id
    return found


def default_battery_soc_entity(work_mode_entity: str) -> str:
    """Return the BMS SOC sensor that shares the inverter prefix."""
    return f"sensor.{prefix_from_work_mode(work_mode_entity)}_battery_bms_soc"


def energy_meter_candidates(hass: HomeAssistant) -> list[str]:
    """Find cumulative energy sensors suitable for import/export accounting."""
    candidates = []
    for entity_id in hass.states.async_entity_ids("sensor"):
        state = hass.states.get(entity_id)
        attributes = state.attributes if state is not None else {}
        if (attributes.get("device_class") == "energy"
                and attributes.get("state_class") == "total_increasing"
                and attributes.get("unit_of_measurement") in ("Wh", "kWh", "MWh")):
            candidates.append(entity_id)
    return sorted(candidates)


def validate_selling_settings(data: dict, previous: dict | None = None) -> dict:
    """Validate and merge planning settings; never authorize inverter writes."""
    data = dict(data)
    previous = previous or {}
    settings = {
        **SELLING_DEFAULTS,
        **{key: value for key, value in previous.items() if key in SELLING_DEFAULTS},
    }
    if "dry_run" not in previous and isinstance(previous.get("control_enabled"), bool):
        settings["dry_run"] = not previous["control_enabled"]
    legacy_control = data.pop("control_enabled", None)
    unknown = set(data) - set(SELLING_DEFAULTS)
    if unknown:
        raise HomeAssistantError(f"Unknown selling settings: {', '.join(sorted(unknown))}")
    if legacy_control is not None:
        if not isinstance(legacy_control, bool):
            raise HomeAssistantError("Invalid control_enabled")
        data.setdefault("dry_run", not legacy_control)
    settings.update(data)
    if settings["mode"] not in ("off", "semi", "automatic"):
        raise HomeAssistantError("Selling mode must be off, semi, or automatic")
    if settings["time_of_day"] not in ("morning", "afternoon", "evening", "any"):
        raise HomeAssistantError("Selling time must be morning, afternoon, evening, or any")
    for key in ("threshold", "min_soc"):
        try:
            value = float(settings[key])
        except (TypeError, ValueError) as err:
            raise HomeAssistantError(f"Invalid {key}") from err
        if not math.isfinite(value) or not 0 <= value <= (100 if key == "min_soc" else 1000):
            raise HomeAssistantError(f"Invalid {key}")
        settings[key] = value
    count = settings["max_ranges"]
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 6:
        raise HomeAssistantError("Range count must be 1–6")
    power = settings["power_override"]
    if power in ("", None):
        settings["power_override"] = None
    else:
        try:
            power = float(power)
        except (TypeError, ValueError) as err:
            raise HomeAssistantError("Invalid discharge power") from err
        if not math.isfinite(power) or not 0 < power <= 12000:
            raise HomeAssistantError("Discharge power must be 1–12000 W")
        settings["power_override"] = power
    for key in ("today_price_entity", "tomorrow_price_entity", "battery_soc_entity"):
        value = settings[key]
        if not isinstance(value, str) or (value and not re.fullmatch(r"sensor\.[a-z0-9_]+", value)):
            raise HomeAssistantError(f"Invalid {key}")
    if not isinstance(settings["dry_run"], bool):
        raise HomeAssistantError("Invalid dry_run")
    return settings


def prefix_from_work_mode(entity_id: str) -> str:
    """Derive the shared entity prefix from the selected Work Mode entity."""
    if not isinstance(entity_id, str) or not entity_id.startswith("select."):
        raise HomeAssistantError("Choose a Work Mode select entity")
    object_id = entity_id.removeprefix("select.")
    prefix = object_id.removesuffix(WORK_MODE_SUFFIX)
    if not re.fullmatch(r"[a-z0-9_]+", prefix) or object_id != f"{prefix}{WORK_MODE_SUFFIX}":
        raise HomeAssistantError("The selected entity must end in _system_work_mode")
    return prefix


def resolve_work_mode_entity(hass: HomeAssistant, configured: str | None) -> str:
    """Keep old installations working but never guess between new devices."""
    if configured:
        prefix_from_work_mode(configured)
        return configured
    candidates = work_mode_candidates(hass)
    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        _LOGGER.warning("No Deye Work Mode entity found yet; using the legacy entity ID")
        return LEGACY_WORK_MODE_ENTITY
    raise HomeAssistantError(
        "Multiple Work Mode entities found; choose work_mode_entity in Deye TOU EMS options"
    )


def eid(prefix: str, kind: str, suffix: str) -> str:
    """Build a Deye ESPHome entity ID from an inverter prefix."""
    return f"{kind}.{prefix}_{suffix}"


def slot_id(prefix: str, kind: str, slot: int, key: str) -> str:
    """Build a Deye TOU-slot entity ID."""
    return eid(prefix, kind, f"time_of_use_{slot}_{key}")

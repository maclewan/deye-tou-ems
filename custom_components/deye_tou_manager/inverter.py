"""Validated reads from Deye ESPHome entities."""

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import DAYS
from .entities import eid, slot_id
from .preset import PresetError, validate_preset as validate_preset_data


def validate_preset(data: dict) -> dict:
    """Convert storage validation errors to Home Assistant service errors."""
    try:
        return validate_preset_data(data)
    except PresetError as err:
        raise HomeAssistantError(str(err)) from err


def snapshot(hass: HomeAssistant, prefix: str) -> dict:
    """Read every inverter input before saving; reject partial snapshots."""
    def value(entity: str) -> str:
        state = hass.states.get(entity)
        if state is None or state.state in ("unknown", "unavailable", ""):
            raise HomeAssistantError(f"Entity has no data: {entity}")
        return state.state

    def switch_value(entity: str) -> bool:
        state = value(entity)
        if state not in ("on", "off"):
            raise HomeAssistantError(f"Invalid switch state: {entity} = {state}")
        return state == "on"

    result = {
        "work_mode": value(eid(prefix, "select", "system_work_mode")),
        "solar_sell": switch_value(eid(prefix, "switch", "solar_sell")),
        "slots": [],
    }
    for number in range(1, 7):
        result["slots"].append({
            "start": value(slot_id(prefix, "time", number, "start")),
            "soc": float(value(slot_id(prefix, "number", number, "soc"))),
            "power": float(value(slot_id(prefix, "number", number, "out_power"))),
            "grid_charge": switch_value(slot_id(prefix, "switch", number, "grid_charge")),
            "gen": switch_value(slot_id(prefix, "switch", number, "gen")),
        })
    return validate_preset(result)


def control_states(hass: HomeAssistant, prefix: str) -> tuple[bool, bool]:
    """Require the main TOU switch and all seven day switches to be readable."""
    entities = [eid(prefix, "switch", "time_of_use")]
    entities.extend(eid(prefix, "switch", f"time_of_use_{day}") for day in DAYS)
    states = []
    for entity in entities:
        state = hass.states.get(entity)
        if state is None or state.state not in ("on", "off"):
            raise HomeAssistantError(f"Invalid or missing control state: {entity}")
        states.append(state.state == "on")
    return states[0], all(states[1:])

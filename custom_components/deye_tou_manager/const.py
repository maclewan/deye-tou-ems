"""Shared constants and persisted defaults for Deye TOU EMS."""

from pathlib import Path

DOMAIN = "deye_tou_manager"
ENTITY = "sensor.deye_tou_preset_manager"
REVENUE_ENTITY = "sensor.deye_tou_selling_revenue_total"
NET_EXPORT_ENTITY = "sensor.deye_tou_selling_net_export_total"

CONF_WORK_MODE_ENTITY = "work_mode_entity"
CONF_WORKDAY_ENTITY = "workday_entity"
CONF_TODAY_PRICE_ENTITY = "today_price_entity"
CONF_TOMORROW_PRICE_ENTITY = "tomorrow_price_entity"
CONF_BATTERY_SOC_ENTITY = "battery_soc_entity"
CONF_EXPORT_ENERGY_ENTITY = "export_energy_entity"
CONF_IMPORT_ENERGY_ENTITY = "import_energy_entity"

WORK_MODE_SUFFIX = "_system_work_mode"
LEGACY_WORK_MODE_ENTITY = "select.deye_inverter_esp32_system_work_mode"
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
HOLIDAY = "holiday"
ASSIGNMENT_DAYS = (*DAYS, HOLIDAY)

CARD_URL = "/api/deye_tou_manager/deye-tou-manager-card.js"
CARD_VERSION = "1.0.5"
CARD_RESOURCE_URL = f"{CARD_URL}?v={CARD_VERSION}"
CARD_PATH = Path(__file__).parent / "frontend" / "deye-tou-manager-card.js"
CARD_TRANSLATION_URL = "/api/deye_tou_manager/card-{language}.json"
CARD_TRANSLATION_PATH = Path(__file__).parent / "frontend" / "card-{language}.json"
OLD_CARD_URL = "/local/deye-tou-manager-card.js"

SELLING_DEFAULTS = {
    "mode": "off", "threshold": 0.5, "max_ranges": 2,
    "time_of_day": "afternoon", "min_soc": 30,
    "power_override": None, "today_price_entity": "", "tomorrow_price_entity": "",
    "battery_soc_entity": "", "dry_run": True,
}
REVENUE_DEFAULTS = {CONF_EXPORT_ENERGY_ENTITY: "", CONF_IMPORT_ENERGY_ENTITY: ""}
RCE_PRICE_UNIQUE_IDS = {
    "today": "rce_pse_today_price", "tomorrow": "rce_pse_tomorrow_price",
}

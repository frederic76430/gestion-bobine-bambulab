"""Sensors: filament per slot, stock, low colours, last print."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import UnitOfMass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import FilamentConfigEntry
from .entity import FilamentEntity, slot_key
from .logic import num


async def async_setup_entry(
    hass: HomeAssistant, entry: FilamentConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    mgr = entry.runtime_data
    entities: list[SensorEntity] = [SlotSensor(mgr, slot) for slot in mgr.slots]
    if mgr.is_primary:
        # the inventory is shared by all printers, its sensors exist once
        entities += [StockSensor(mgr), LowSensor(mgr), BambuSyncSensor(mgr)]
    entities += [LastPrintSensor(mgr), PrintCountSensor(mgr), UnassignedSensor(mgr)]
    entities += [PrintCostSensor(mgr), MonthUsageSensor(mgr), MonthCostSensor(mgr)]
    async_add_entities(entities)


def _slot_placeholder(slot: str) -> dict[str, str]:
    return {"slot": slot}


class SlotSensor(FilamentEntity, SensorEntity):
    """Grams left on the spool assigned to an AMS slot."""

    _attr_native_unit_of_measurement = UnitOfMass.GRAMS
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:printer-3d-nozzle"

    def __init__(self, manager, slot: str) -> None:
        super().__init__(manager, f"slot_{slot}", f"filament_slot_{slot_key(slot)}")
        self.slot = slot
        if slot.startswith("ext"):
            self._attr_translation_key = "slot_ext"
            self._attr_translation_placeholders = {"n": f" {slot[3:]}" if slot[3:] else ""}
        else:
            self._attr_translation_key = "slot"
            self._attr_translation_placeholders = _slot_placeholder(slot)
        self.entity_id = self.eid(f"sensor.filament_slot_{slot_key(slot)}")

    @property
    def native_value(self) -> float | None:
        spool = self.manager.spool_in_slot(self.slot)
        return num(spool.get("remaining_g")) if spool else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        spool = self.manager.spool_in_slot(self.slot) or {}
        tray = self.manager.tray_info(self.slot) or {}
        net = num(spool.get("net_g")) or 1000
        rem = num(spool.get("remaining_g"))
        return {
            "slot": self.slot,
            "spool_id": spool.get("id"),
            "code": spool.get("code"),
            "material": spool.get("material"),
            "color_name": spool.get("color_name"),
            "color": spool.get("color"),
            "brand": spool.get("brand"),
            "finish": spool.get("finish"),
            "colors": spool.get("colors") or None,
            "percent": round(rem / net * 100) if rem is not None else None,
            "estimate": spool.get("estimate"),
            "ams_type": tray.get("type"),
            "ams_color": tray.get("color"),
            "ams_empty": tray.get("empty"),
            "printing": tray.get("active"),
            "mismatch": bool((self.manager.mismatch.get(self.slot) or {}).get("problem")),
            "not_in_stock": self.slot in self.manager.mismatch and self.manager.spool_in_slot(self.slot) is None,
        }


class StockSensor(FilamentEntity, SensorEntity):
    """Total grams in stock; all spools are in the attributes."""

    _attr_translation_key = "stock"
    _attr_native_unit_of_measurement = UnitOfMass.GRAMS
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:warehouse"

    def __init__(self, manager) -> None:
        super().__init__(manager, "stock", "filament_stock")
        self.entity_id = self.eid("sensor.filament_stock")

    @property
    def native_value(self) -> float:
        return self.manager.summary()["total_g"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        s = self.manager.summary()
        return {
            "spool_count": s["spools"],
            "value": s["value"],
            "spools": [
                {
                    "code": sp.get("code"),
                    "material": sp.get("material"),
                    "color_name": sp.get("color_name"),
                    "color": sp.get("color"),
                    "brand": sp.get("brand"),
                    "remaining_g": sp.get("remaining_g"),
                    "slot": self.manager.slot_of(sp["id"]),
                }
                for sp in self.manager.spools()
                if not sp.get("empty")
            ],
        }


class LowSensor(FilamentEntity, SensorEntity):
    """Number of colours at or under the warning limit."""

    _attr_translation_key = "low"
    _attr_icon = "mdi:alert-circle-outline"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, manager) -> None:
        super().__init__(manager, "low", "filament_low")
        self.entity_id = self.eid("sensor.filament_low")

    @property
    def native_value(self) -> int:
        return len(self.manager.low())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "limit_g": self.manager.threshold,
            "colors": [
                {k: g[k] for k in ("code", "material", "color_name", "color", "total_g", "limit_g", "spools")}
                for g in self.manager.low()
            ],
        }


class LastPrintSensor(FilamentEntity, SensorEntity):
    """Grams used by the last recorded print."""

    _attr_translation_key = "last_print"
    _attr_native_unit_of_measurement = UnitOfMass.GRAMS
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_suggested_display_precision = 1
    _attr_icon = "mdi:history"

    def __init__(self, manager) -> None:
        super().__init__(manager, "last_print", "filament_last_print")
        self.entity_id = self.eid("sensor.filament_last_print")

    def _last(self) -> dict | None:
        return next((p for p in self.manager.data["prints"] if not p.get("reverted")), None)

    @property
    def native_value(self) -> float | None:
        last = self._last()
        return last["total_g"] if last else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        last = self._last() or {}
        job = self.manager.data.get("job")
        return {
            "print_id": last.get("id"),
            "name": last.get("name"),
            "result": last.get("state"),
            "parts": last.get("parts"),
            "unassigned_g": last.get("unassigned_g"),
            "cost": last.get("cost"),
            "tracking": job is not None,
            "tracking_name": (job or {}).get("name"),
        }


class PrintCountSensor(FilamentEntity, SensorEntity):
    _attr_translation_key = "print_count"
    _attr_icon = "mdi:counter"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, manager) -> None:
        super().__init__(manager, "print_count", "filament_print_count")
        self.entity_id = self.eid("sensor.filament_print_count")

    @property
    def native_value(self) -> int:
        return int(self.manager.data.get("print_count") or 0)


class UnassignedSensor(FilamentEntity, SensorEntity):
    _attr_translation_key = "unassigned"
    _attr_icon = "mdi:help-circle-outline"
    _attr_native_unit_of_measurement = UnitOfMass.GRAMS
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_state_class = SensorStateClass.TOTAL
    _attr_suggested_display_precision = 0

    def __init__(self, manager) -> None:
        super().__init__(manager, "unassigned", "filament_unassigned")
        self.entity_id = self.eid("sensor.filament_unassigned")

    @property
    def native_value(self) -> float:
        return float(self.manager.data.get("unassigned_g") or 0)


class PrintCostSensor(FilamentEntity, SensorEntity):
    """Cost of the running print (expected), or of the last print: filament plus energy."""

    _attr_translation_key = "print_cost"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:cash"

    def __init__(self, manager) -> None:
        super().__init__(manager, "print_cost", "filament_print_cost")
        self.entity_id = self.eid("sensor.filament_print_cost")

    def _cost(self) -> tuple[dict | None, dict]:
        live = self.manager.job_cost()
        if live is not None:
            return live, self.manager.data.get("job") or {}
        last = next((p for p in self.manager.data["prints"] if not p.get("reverted") and p.get("cost")), None)
        return (last or {}).get("cost"), last or {}

    @property
    def native_unit_of_measurement(self) -> str:
        return self.manager.currency

    @property
    def native_value(self) -> float | None:
        cost, _src = self._cost()
        return cost["total"] if cost else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        cost, src = self._cost()
        cost = cost or {}
        return {
            "printing": self.manager.data.get("job") is not None,
            "name": src.get("name"),
            "material": cost.get("material"),
            "energy": cost.get("energy"),
            "energy_kwh": cost.get("kwh"),
            "energy_source": cost.get("energy_source"),
            "energy_price_avg": cost.get("energy_price_avg"),
            "energy_price_source": cost.get("energy_price_source"),
            "price_guessed": cost.get("price_guessed"),
        }


def _month_start() -> datetime:
    return dt_util.start_of_local_day(dt_util.now().replace(day=1))


class MonthUsageSensor(FilamentEntity, SensorEntity):
    """Filament used by prints this month; the attributes hold the last 12 months."""

    _attr_translation_key = "month_usage"
    _attr_native_unit_of_measurement = UnitOfMass.GRAMS
    _attr_device_class = SensorDeviceClass.WEIGHT
    _attr_state_class = SensorStateClass.TOTAL
    _attr_suggested_display_precision = 0
    _attr_icon = "mdi:calendar-month"

    def __init__(self, manager) -> None:
        super().__init__(manager, "month_usage", "filament_month_usage")
        self.entity_id = self.eid("sensor.filament_month_usage")

    @property
    def last_reset(self) -> datetime:
        return _month_start()

    @property
    def native_value(self) -> float:
        return self.manager.month_stats(1)[0]["grams"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        months = self.manager.month_stats()
        return {
            "prints": months[0]["prints"],
            "months": [{"month": m["month"], "grams": m["grams"], "prints": m["prints"], "cost": m["cost"]} for m in months],
        }


class MonthCostSensor(FilamentEntity, SensorEntity):
    """Cost of the prints this month: filament plus energy."""

    _attr_translation_key = "month_cost"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_state_class = SensorStateClass.TOTAL
    _attr_suggested_display_precision = 2
    _attr_icon = "mdi:cash-multiple"

    def __init__(self, manager) -> None:
        super().__init__(manager, "month_cost", "filament_month_cost")
        self.entity_id = self.eid("sensor.filament_month_cost")

    @property
    def native_unit_of_measurement(self) -> str:
        return self.manager.currency

    @property
    def last_reset(self) -> datetime:
        return _month_start()

    @property
    def native_value(self) -> float:
        return self.manager.month_stats(1)[0]["cost"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        m = self.manager.month_stats(1)[0]
        return {"material": m["material"], "energy": m["energy"], "energy_kwh": m["kwh"], "prints": m["prints"]}


class BambuSyncSensor(FilamentEntity, SensorEntity):
    """Last two-way sync with Bambu Studio: its time, and in the attributes whether it worked and what it did."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_translation_key = "bambu_sync"
    _attr_icon = "mdi:cloud-sync"

    def __init__(self, manager) -> None:
        super().__init__(manager, "bambu_sync", "filament_bambu_studio_sync")
        self.entity_id = "sensor.filament_bambu_studio_sync"

    @property
    def _last(self) -> dict[str, Any]:
        return self.manager.data.get("fm_sync_last") or {}

    @property
    def native_value(self) -> datetime | None:
        at = num(self._last.get("at"))
        return dt_util.utc_from_timestamp(at) if at else None

    @property
    def icon(self) -> str:
        last = self._last
        if not last:
            return "mdi:cloud-sync"
        return "mdi:cloud-check" if last.get("ok") else "mdi:cloud-alert"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        last = self._last
        return {
            "result": ("ok" if last.get("ok") else "error") if last else None,
            "error": last.get("error"),
            "imported": last.get("imported", 0),
            "sent": last.get("sent", 0),
            "archived": last.get("archived", 0),
            "emptied": last.get("emptied", 0),
            "weights": last.get("weights", 0),
            "login_refused": bool(self.manager.data.get("cloud_auth_warned")),
        }

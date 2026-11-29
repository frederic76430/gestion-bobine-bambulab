"""Inventory, print tracking and notifications."""

from __future__ import annotations

import asyncio
from copy import deepcopy
from datetime import timedelta
import logging
import re
import time
from typing import Any
import uuid

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, State, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from . import logic
from .bambu_cloud import CloudAuthError, CloudClient, CloudError
from .const import (
    BAMBU_DOMAIN,
    BRANDS,
    CONF_AUTO_ASSIGN,
    CONF_BAMBU_ENTRY,
    CONF_CHECK_PRINT,
    CONF_COUNT_FAILED,
    CONF_ENERGY_PRICE,
    CONF_ENERGY_SENSOR,
    CONF_ENERGY_PRICE_ENTITY,
    CONF_FM_DAILY,
    CONF_FM_SYNC,
    DEFAULT_FM_SYNC,
    CONF_DRY_DAYS,
    CONF_HUMIDITY_SENSOR,
    CONF_HUMIDITY_MAX,
    DEFAULT_FM_DAILY,
    DEFAULT_DRY_DAYS,
    DEFAULT_HUMIDITY_MAX,
    FM_DAILY_HOUR,
    CONF_ENTITIES,
    CONF_LOW_THRESHOLD,
    CONF_NOTIFY_TARGETS,
    CONF_PERSISTENT,
    CONF_PRINTER_POWER,
    DEFAULT_AUTO_ASSIGN,
    DEFAULT_CHECK_PRINT,
    DEFAULT_COUNT_FAILED,
    DEFAULT_ENERGY_PRICE,
    DEFAULT_LOW_THRESHOLD,
    DEFAULT_PERSISTENT,
    DEFAULT_PRINTER_POWER,
    DISPLAY_ROLES,
    DOMAIN,
    DONE_STATES,
    EXT,
    FINISHES,
    MATERIAL_GROUPS,
    MATERIALS,
    ROLE_ACTIVE_TRAY,
    ROLE_PROGRESS,
    ROLE_STATUS,
    ROLE_TASK,
    ROLE_WEIGHT,
    RUNNING_STATES,
    SIGNAL_UPDATE,
    STORAGE_KEY,
    STORAGE_VERSION,
    TRAY_PREFIX,
    UNASSIGNED,
)
from .discovery import rack_number
from .messages import slot_label, text

TAG_PREFIX = "bfo-"
TAG_ACTION = "BFO"
FM_ACTION = "BFOFM"
TAG_MAX_ACTIONS = 6

_LOGGER = logging.getLogger(__name__)

MAX_PRINTS = 300
# 2: spool codes contain the brand abbreviation
CODES_VERSION = 2
EVENT_PRINT_RECORDED = f"{DOMAIN}_print_recorded"
EVENT_LOW = f"{DOMAIN}_low_filament"
EVENT_NOT_ENOUGH = f"{DOMAIN}_not_enough_filament"

SPOOL_FIELDS = {
    "code": str,
    "brand": str,
    "material": str,
    "color_name": str,
    "color": str,
    "finish": str,
    "colors": str,
    "net_g": float,
    "remaining_g": float,
    "tare_g": float,
    "price": float,
    "location": str,
    "low_g": float,
    "note": str,
    "dried": str,
    "estimate": bool,
    "empty": bool,
    "archived": bool,
}


def _empty_data() -> dict[str, Any]:
    return {
        "spools": {},
        "slots": {},
        "prints": [],
        "tares": {},
        "low_notified": [],
        "notices": {},
        "job": None,
        "unassigned_g": 0.0,
        "print_count": 0,
        "brands": {},
        "materials": {},
        "codes_v": CODES_VERSION,
        "months": {},
    }


# kept once for all printers; everything else (slots, job, prints, months …) belongs to one printer
SHARED_KEYS = ("spools", "tares", "low_notified", "brands", "materials", "codes_v", "fm_last", "fm_seen", "fm_offer")


class PrinterData(dict):
    """The data of one printer; the shared keys read and write the one inventory of all printers."""

    def __init__(self, shared: dict[str, Any], own: dict[str, Any] | None = None) -> None:
        super().__init__({k: v for k, v in (own or {}).items() if k not in SHARED_KEYS})
        self.shared = shared

    def own(self) -> dict[str, Any]:
        return dict(super().items())

    def __getitem__(self, key: str) -> Any:
        return self.shared[key] if key in SHARED_KEYS else super().__getitem__(key)

    def __setitem__(self, key: str, value: Any) -> None:
        if key in SHARED_KEYS:
            self.shared[key] = value
        else:
            super().__setitem__(key, value)

    def __contains__(self, key: object) -> bool:
        return key in self.shared if key in SHARED_KEYS else super().__contains__(key)

    def get(self, key: str, default: Any = None) -> Any:
        return self.shared.get(key, default) if key in SHARED_KEYS else super().get(key, default)

    def pop(self, key: str, *default: Any) -> Any:
        return self.shared.pop(key, *default) if key in SHARED_KEYS else super().pop(key, *default)

    def setdefault(self, key: str, default: Any = None) -> Any:
        return self.shared.setdefault(key, default) if key in SHARED_KEYS else super().setdefault(key, default)


def _created(entry: ConfigEntry) -> tuple:
    created = getattr(entry, "created_at", None)
    return (created.timestamp() if created else 0, entry.entry_id)


class Inventory:
    """The spools, brands and materials shared by every printer, plus what concerns all printers at once."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store: Store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.data: dict[str, Any] | None = None
        self.legacy: dict[str, Any] | None = None  # printer data stored by 0.6 and older, taken by the first printer
        self.managers: dict[str, FilamentManager] = {}
        self._lock = asyncio.Lock()
        self._unsubs: list = []

    async def async_load(self) -> None:
        async with self._lock:
            if self.data is not None:
                return
            stored = await self.store.async_load()
            base = _empty_data()
            data = {k: base[k] for k in SHARED_KEYS if k in base}
            data.setdefault("fm_last", {})
            data.setdefault("fm_seen", [])
            data.setdefault("fm_offer", [])
            if isinstance(stored, dict):
                data.update({k: v for k, v in stored.items() if k in SHARED_KEYS})
                if "codes_v" not in stored:  # stored by 0.3 or older
                    data["codes_v"] = 1
                rest = {k: v for k, v in stored.items() if k not in SHARED_KEYS}
                self.legacy = rest or None
            self.data = data

    def save(self) -> None:
        self.store.async_delay_save(lambda: self.data, 1)

    # ---- printers

    def printers(self) -> list[FilamentManager]:
        return sorted(self.managers.values(), key=lambda m: _created(m.entry))

    def primary_id(self) -> str | None:
        entries = self.hass.config_entries.async_entries(DOMAIN)
        return min(entries, key=_created).entry_id if entries else None

    def add(self, manager: FilamentManager) -> None:
        self.managers[manager.entry.entry_id] = manager
        if not self._unsubs:
            # NFC/QR spool labels: a scan asks on the phone which slot the spool went into
            self._unsubs.append(self.hass.bus.async_listen("tag_scanned", self._on_tag))
            self._unsubs.append(self.hass.bus.async_listen("mobile_app_notification_action", self._on_tag_action))
            # optional: once a day, new spools in the Bambu Filament Manager are offered, never added on their own
            self._unsubs.append(async_track_time_change(self.hass, self._fm_daily, hour=FM_DAILY_HOUR, minute=0, second=20))

    def remove(self, manager: FilamentManager) -> None:
        self.managers.pop(manager.entry.entry_id, None)
        if not self.managers:
            for unsub in self._unsubs:
                unsub()
            self._unsubs.clear()

    def where(self, spool_id: str) -> tuple[FilamentManager, str] | None:
        """The printer and slot a spool is in."""
        for m in self.printers():
            slot = m.slot_of(spool_id)
            if slot:
                return m, slot
        return None

    def release(self, spool_id: str, keep: tuple[FilamentManager, str] | None = None) -> None:
        """Take a spool out of every slot of every printer (except keep)."""
        for m in self.printers():
            for slot, sid in list(m.data["slots"].items()):
                if sid == spool_id and (m, slot) != keep:
                    m._set_slot(slot, None, release=False)
                    m._save_own()

    def taken(self, skip: tuple[FilamentManager, str] | None = None) -> set[str]:
        return {sid for m in self.printers() for s, sid in m.data["slots"].items() if sid and (m, s) != skip}

    def used_spools(self) -> set[str]:
        return {p.get("spool_id") for m in self.printers() for r in m.data["prints"] for p in r.get("parts", [])}

    def changed(self, origin: FilamentManager) -> None:
        """The inventory changed: recheck the slots of every printer, warn when low, save and update."""
        for m in self.printers():
            for slot in m.slots:
                if slot in m.mismatch or slot in m.data["slots"]:
                    m._check_tray(slot, notify=False)
            m._save_own()
        origin._check_low()
        self.save()
        origin._update()

    # ---- NFC / QR labels

    def spool_for_tag(self, tag_id: Any) -> dict | None:
        tag = str(tag_id or "").strip()
        if not tag or self.data is None:
            return None
        if tag.lower().startswith(TAG_PREFIX):
            return self.data["spools"].get(tag[len(TAG_PREFIX):])
        printers = self.printers()
        return printers[0].find(tag) if printers else None

    def tag_slots(self, spool: dict) -> list[tuple[FilamentManager, str]]:
        """Slots to offer for a scanned spool: the AMS reports its material and nothing is assigned, then empty, then the rest."""
        here = self.where(spool["id"])
        base = logic.mat_base(spool.get("material"))
        out = []
        for n, m in enumerate(self.printers()):
            for i, slot in enumerate(m.slots):
                if here == (m, slot):
                    continue
                info = m.tray_info(slot) or {}
                free = not m.data["slots"].get(slot)
                same = bool(info.get("type")) and logic.mat_base(info["type"]) == base
                empty = bool(info.get("empty")) or not info.get("type")
                out.append(((not (same and free), not (free and empty), not free, n, i), m, slot))
        out.sort(key=lambda x: x[0])
        return [(m, slot) for _k, m, slot in out]

    @callback
    def _on_tag(self, event: Event) -> None:
        spool = self.spool_for_tag(event.data.get("tag_id"))
        printers = self.printers()
        if spool is None or not printers:
            return
        lang = printers[0].language
        many = len(printers) > 1
        actions = [
            {
                "action": f"{TAG_ACTION}|{spool['id']}|{slot}|{m.entry.entry_id}",
                "title": f"{m.printer_name} · {slot_label(lang, slot)}" if many else slot_label(lang, slot),
            }
            for m, slot in self.tag_slots(spool)[: TAG_MAX_ACTIONS - 1]
        ]
        if self.where(spool["id"]):
            actions.append({"action": f"{TAG_ACTION}|{spool['id']}|-", "title": text(lang, "tag_out")})
        title = text(lang, "tag_title")
        message = text(lang, "tag_body", spool=_spool_name(spool))
        data = {"title": title, "message": message, "data": {"actions": actions, "tag": f"{DOMAIN}_tag"}}
        for service in self._tag_targets(event.data.get("device_id")):
            self.hass.async_create_task(self.hass.services.async_call("notify", service, data, blocking=False))

    def _tag_targets(self, device_id: str | None) -> list[str]:
        """The phone that scanned the tag, otherwise the configured notify targets."""
        if device_id:
            device = dr.async_get(self.hass).async_get(device_id)
            if device is not None:
                service = "mobile_app_" + slugify(device.name_by_user or device.name or "")
                if self.hass.services.has_service("notify", service):
                    return [service]
        out: list[str] = []
        for m in self.printers():
            for target in m.options.get(CONF_NOTIFY_TARGETS, []) or []:
                service = target.split(".", 1)[-1]
                if service not in out and self.hass.services.has_service("notify", service):
                    out.append(service)
        return out

    async def _fm_daily(self, _now: Any = None) -> None:
        printers = self.printers()
        if not printers or not printers[0].options.get(CONF_FM_DAILY, DEFAULT_FM_DAILY) or self.data is None:
            return
        m = printers[0]
        try:
            plan = await m.async_fm_preview()
        except ServiceValidationError:
            return
        seen = set(self.data.get("fm_seen") or [])
        fresh = [r for r in plan["add"] if r["fm_id"] not in seen]
        if not fresh:
            return
        self.data["fm_seen"] = sorted(seen | {r["fm_id"] for r in fresh})
        self.data["fm_offer"] = [r["fm_id"] for r in fresh]
        self.save()
        lang = m.language
        names = ", ".join(f"{r.get('brand') or ''} {r.get('material') or ''} {r.get('color') or ''}".strip() for r in fresh[:5])
        if len(fresh) > 5:
            names += " …"
        title = text(lang, "fm_new_title")
        body = text(lang, "fm_new_body", n=str(len(fresh)), list=names)
        m.notify_action("fm_new", title, body, [{"action": f"{FM_ACTION}|add", "title": text(lang, "fm_add")}])

    async def _on_tag_action(self, event: Event) -> None:
        parts = str(event.data.get("action") or "").split("|")
        if parts == [FM_ACTION, "add"] and self.data is not None and self.printers():
            m = self.printers()[0]
            offer = list(self.data.get("fm_offer") or [])
            if offer:
                try:
                    res = await m.async_fm_import(offer, {})
                except ServiceValidationError:
                    return
                self.data["fm_offer"] = []
                m.notify_action("fm_new", text(m.language, "fm_new_title"), text(m.language, "fm_added", n=str(res["added"])), [])
            return
        if len(parts) not in (3, 4) or parts[0] != TAG_ACTION or self.data is None:
            return
        spool = self.data["spools"].get(parts[1])
        printers = self.printers()
        if spool is None or not printers:
            return
        if parts[2] == "-":
            here = self.where(spool["id"])
            if here:
                m, slot = here
                m._set_slot(slot, None)
                m._after_inventory_change()
            return
        m = self.managers.get(parts[3]) if len(parts) == 4 else printers[0]
        if m is None or parts[2] not in m.slots:
            return
        await m.async_assign(parts[2], spool["id"])


def get_inventory(hass: HomeAssistant) -> Inventory:
    data = hass.data.setdefault(DOMAIN, {})
    if "inventory" not in data:
        data["inventory"] = Inventory(hass)
    return data["inventory"]


def _usable(state: State | None) -> bool:
    return state is not None and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)


class FilamentManager:
    """Holds the inventory and turns printer events into grams per spool."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.inv = get_inventory(hass)
        self._store: Store = Store(hass, STORAGE_VERSION, f"{STORAGE_KEY}.{entry.entry_id}")
        self.data: PrinterData = PrinterData({}, _empty_data())
        self.mismatch: dict[str, dict] = {}
        self._unsubs: list = []
        entities: dict[str, str] = dict(entry.data.get(CONF_ENTITIES, {}))
        self.display = {k: v for k, v in entities.items() if k in DISPLAY_ROLES and v}
        self.entities = {
            k: v for k, v in entities.items() if not k.startswith(TRAY_PREFIX) and k not in DISPLAY_ROLES and v
        }
        self.trays: dict[str, str] = {
            k[len(TRAY_PREFIX):]: v for k, v in entities.items() if k.startswith(TRAY_PREFIX) and v
        }
        self.rack: int | None = None  # AMS number of a rack AMS (AMS 3H, AMS 3P), set on setup

    # ------------------------------------------------------------ setup

    @property
    def options(self) -> dict[str, Any]:
        return self.entry.options

    @property
    def threshold(self) -> float:
        return float(self.options.get(CONF_LOW_THRESHOLD, DEFAULT_LOW_THRESHOLD))

    @property
    def language(self) -> str:
        return self.hass.config.language or "en"

    @property
    def printer_name(self) -> str:
        """Name shown on the card: the printer's own name, not its serial number."""
        name = str(self.entry.data.get("printer_name") or "").strip()
        if name and not re.fullmatch(r"[0-9A-F]{10,}", name, re.I):
            return name
        ent_reg, dev_reg = er.async_get(self.hass), dr.async_get(self.hass)
        for entity_id in self.entities.values():
            entry = ent_reg.async_get(entity_id) if entity_id else None
            device = dev_reg.async_get(entry.device_id) if entry and entry.device_id else None
            if device is None:
                continue
            if device.name_by_user:
                return device.name_by_user
            if device.model:
                maker = device.manufacturer or "Bambu Lab"
                return device.model if device.model.startswith(maker) else f"{maker} {device.model}"
        return name or "Bambu Lab"

    @property
    def currency(self) -> str:
        return self.hass.config.currency or "EUR"

    @property
    def energy_price(self) -> float:
        return float(self.options.get(CONF_ENERGY_PRICE, DEFAULT_ENERGY_PRICE) or 0)

    def price_now(self) -> tuple[float, str]:
        """Electricity price per kWh now: from the price entity when it has a number, else the fixed price."""
        entity_id = self.options.get(CONF_ENERGY_PRICE_ENTITY)
        state = self.hass.states.get(entity_id) if entity_id else None
        if _usable(state):
            price = logic.to_per_kwh(state.state, state.attributes.get("unit_of_measurement"))
            if price is not None:
                return price, "entity"
        return self.energy_price, "fixed"

    def _energy_tick(self) -> None:
        """One slice of the running print: the energy since the last slice at the price of this moment."""
        job = self.data["job"]
        if job is None:
            return
        now = time.time()
        price, src = self.price_now()
        reading = self._energy_reading()
        if "e_t" not in job:  # a print started before 0.9: begin summing now
            job.update({"e_t": now, "e_last": reading, "e_kwh": 0.0, "e_cost": 0.0})
            return
        kwh = 0.0
        if self.options.get(CONF_ENERGY_SENSOR):
            last = job.get("e_last")
            if reading is not None:
                if last is not None and reading >= last:
                    kwh = reading - last
                job["e_last"] = reading
        else:
            kwh = max(0.0, now - (job.get("e_t") or now)) / 3600 * max(0.0, self.printer_power) / 1000
        job["e_t"] = now
        if kwh > 0:
            logic.price_slice(kwh, price, job)
            job["e_src"] = "entity" if src == "entity" or job.get("e_src") == "entity" else "fixed"

    @callback
    def _on_minute(self, _now: Any) -> None:
        if self.data["job"] is None:
            return
        self._energy_tick()
        self._ticks = getattr(self, "_ticks", 0) + 1
        if self._ticks % 5 == 0:
            self._save_own()

    @property
    def printer_power(self) -> float:
        return float(self.options.get(CONF_PRINTER_POWER, DEFAULT_PRINTER_POWER) or 0)

    def _energy_reading(self) -> float | None:
        """Energy meter of the printer's plug in kWh, when one is set in the options."""
        entity_id = self.options.get(CONF_ENERGY_SENSOR)
        state = self.hass.states.get(entity_id) if entity_id else None
        if not _usable(state):
            return None
        return logic.to_kwh(state.state, state.attributes.get("unit_of_measurement"))

    def _remaining_hours(self) -> float | None:
        entity_id = self.display.get("remaining_time")
        state = self.hass.states.get(entity_id) if entity_id else None
        if not _usable(state):
            return None
        return logic.to_hours(state.state, state.attributes.get("unit_of_measurement"))

    def _cost(self, material: float, kwh: float, source: str, guessed: bool, used: float | None = None, job: dict | None = None) -> dict[str, Any]:
        price, psrc = self.price_now()
        energy, avg = logic.energy_cost(kwh if used is None else used, kwh, job or {}, price)
        if job and job.get("e_src"):
            psrc = job["e_src"]
        return {
            "material": round(material, 2),
            "energy": round(energy, 2),
            "kwh": round(kwh, 3),
            "total": round(material + energy, 2),
            "energy_source": source,
            "energy_price_avg": round(avg, 4),
            "energy_price_source": psrc,
            "price_guessed": guessed,
            "currency": self.currency,
        }

    def job_cost(self) -> dict[str, Any] | None:
        """Expected cost of the running print: all its filament plus the energy until it ends."""
        job = self.data["job"]
        if job is None:
            return None
        split = logic.split_print(job.get("total"), job.get("weights") or {}, job.get("mapping"), job.get("active"), 1.0, self.trays, self.rack)
        pairs = [(None if slot == UNASSIGNED else self.spool_in_slot(slot), g) for slot, g in split.items()]
        material, guessed, _each = logic.material_cost(pairs, self.spools())
        used, kwh, source = logic.energy_use(
            job.get("started") or time.time(),
            time.time(),
            self.printer_power,
            job.get("energy_start"),
            self._energy_reading(),
            self._remaining_hours(),
        )
        return self._cost(material, kwh, source, guessed, used, job)

    @property
    def slots(self) -> list[str]:
        """Slots in display order: AMS 1 trays, other AMS units, external spools."""
        def order(s: str) -> tuple:
            if s.startswith(EXT):
                return (9, s)
            if "-" in s:
                a, t = s.split("-", 1)
                return (int(a), int(t))
            return (1, int(s)) if s.isdigit() else (8, s)

        return sorted(self.trays, key=order)

    @property
    def is_primary(self) -> bool:
        """The first printer set up: it keeps the entity ids without a printer name and the inventory sensors."""
        return self.inv.primary_id() in (None, self.entry.entry_id)

    @property
    def prefix(self) -> str:
        """Printer name put into the entity ids of the second and later printers."""
        return "" if self.is_primary else slugify(self.printer_name) or self.entry.entry_id[:6]

    async def async_load(self) -> None:
        await self.inv.async_load()
        assert self.inv.data is not None
        stored = await self._store.async_load()
        migrated = False
        if not isinstance(stored, dict) and self.inv.legacy is not None:
            # 0.6 and older kept everything in one file: this printer takes the slots, job and prints
            stored, self.inv.legacy, migrated = self.inv.legacy, None, True
        data = _empty_data()
        if isinstance(stored, dict):
            data.update({k: v for k, v in stored.items() if k not in SHARED_KEYS})
        self.data = PrinterData(self.inv.data, data)
        self.inv.add(self)
        if self.data["codes_v"] < CODES_VERSION:
            self._migrate_codes()
        if migrated:
            self._save()
        if isinstance(stored, dict) and "months" not in stored:  # monthly totals came in 0.5
            for record in self.data["prints"]:
                if not record.get("reverted") and record.get("ended"):
                    logic.add_to_month(self.data["months"], self._month(record["ended"]), record)

    @staticmethod
    def _month(ts: float | None = None) -> str:
        when = dt_util.utc_from_timestamp(ts) if ts else dt_util.utcnow()
        return dt_util.as_local(when).strftime("%Y-%m")

    def stats(self) -> list[dict[str, Any]]:
        """Monthly totals of every printer, for the statistics (per material, brand, printer, month and year)."""
        return [{"printer": m.printer_name, "entry_id": m.entry.entry_id, "months": m.data["months"]} for m in self.inv.printers()]

    def month_stats(self, count: int = 12) -> list[dict[str, Any]]:
        """Monthly filament use and cost, newest first, the current month always included."""
        months = dict(self.data["months"])
        months.setdefault(self._month(), {"grams": 0.0, "prints": 0, "cost": 0.0, "material": 0.0, "energy": 0.0, "kwh": 0.0})
        return [{"month": k, **months[k]} for k in sorted(months, reverse=True)[:count]]

    def _migrate_codes(self) -> None:
        """Codes made by 0.3 and older get the brand: 'A-CIE' -> 'A-CIE-ALZ'. Old codes keep working."""
        renamed: dict[str, str] = {}
        for spool, code in logic.migrate_codes(list(self.data["spools"].values()), self.data["brands"]):
            old = spool["code"]
            spool["old_codes"] = [c for c in spool.get("old_codes", []) if c != old] + [old]
            spool["code"] = code
            renamed[spool["id"]] = code
        for record in self.data["prints"]:
            for part in record.get("parts", []):
                if part.get("spool_id") in renamed:
                    part["code"] = renamed[part["spool_id"]]
        self.data["codes_v"] = CODES_VERSION
        if renamed:
            _LOGGER.info("Added the brand to %s spool codes", len(renamed))
        self._save()

    async def async_start(self) -> None:
        self.rack = rack_number(self.hass, self.trays)
        watched = [e for e in self.entities.values() if e] + list(self.trays.values())
        self._unsubs.append(async_track_state_change_event(self.hass, watched, self._on_change))
        # a new month starts the monthly sensors from zero; a new day may need a drying reminder
        self._unsubs.append(async_track_time_change(self.hass, self._on_midnight, hour=0, minute=0, second=5))
        # the energy of a running print is summed minute by minute at the price of that minute
        self._unsubs.append(async_track_time_interval(self.hass, self._on_minute, timedelta(minutes=1)))
        hum = self.options.get(CONF_HUMIDITY_SENSOR)
        if hum:
            self._unsubs.append(async_track_state_change_event(self.hass, [hum], self._on_humidity))
        if not self.data.get("stats_v"):
            logic.backfill_breakdown(self.data["months"], self.data["prints"], self.data["spools"], self._month)
            self.data["stats_v"] = 1
            self._save_own()
        # catch up with what happened while Home Assistant was off
        status = self.hass.states.get(self.entities.get(ROLE_STATUS, ""))
        if _usable(status):
            state = status.state.lower()
            if state in RUNNING_STATES and self.data["job"] is None:
                self._start_job()
            elif state in DONE_STATES and self.data["job"] is not None:
                await self._finish_job(state)
            elif state == "idle" and self.data["job"] is not None:
                # the end of the print was missed while Home Assistant was off
                await self._finish_job(self._missed_end_state())
        for slot in self.slots:
            self._check_tray(slot, notify=False)
        self._update()

    @callback
    def _on_midnight(self, _now: Any) -> None:
        self._check_dry()
        self._update()

    def dry_due(self) -> list[tuple[str, dict, int]]:
        """Spools in this printer's slots that were dried at least the set number of days ago: (slot, spool, days)."""
        limit = int(self.options.get(CONF_DRY_DAYS, DEFAULT_DRY_DAYS) or 0)
        if limit <= 0:
            return []
        today = dt_util.now().date()
        out = []
        for slot in self.slots:
            sp = self.spool_in_slot(slot)
            days = logic.days_since(sp.get("dried"), today) if sp and sp.get("dried") else None
            if days is not None and days >= limit:
                out.append((slot, sp, days))
        return out

    def _check_dry(self) -> None:
        """One reminder per drying: when a spool in the AMS was dried too long ago."""
        due = [(slot, sp, d) for slot, sp, d in self.dry_due() if sp.get("dry_note") != sp.get("dried")]
        if not due:
            return
        lines = [text(self.language, "dry_line", slot=slot_label(self.language, slot), spool=_spool_name(sp), days=str(d)) for slot, sp, d in due]
        for _slot, sp, _d in due:
            sp["dry_note"] = sp.get("dried")
        self._save()
        self._notify("dry", text(self.language, "dry_title"), "\n".join(lines))

    def humidity(self) -> dict[str, Any] | None:
        entity_id = self.options.get(CONF_HUMIDITY_SENSOR)
        state = self.hass.states.get(entity_id) if entity_id else None
        if not _usable(state):
            return None
        value = logic.num(state.state)
        if value is None:
            return None
        limit = float(self.options.get(CONF_HUMIDITY_MAX, DEFAULT_HUMIDITY_MAX) or DEFAULT_HUMIDITY_MAX)
        return {"value": round(value, 1), "max": limit, "high": value > limit}

    @callback
    def _on_humidity(self, _event: Event) -> None:
        hum = self.humidity()
        if hum is None:
            return
        if hum["high"] and not self.data.get("hum_warned"):
            self.data["hum_warned"] = True
            self._notify("humidity", text(self.language, "hum_title"), text(self.language, "hum_body", value=f"{hum['value']:.0f}", limit=f"{hum['max']:.0f}"))
        elif not hum["high"] and self.data.get("hum_warned") and hum["value"] <= hum["max"] - 5:
            self.data["hum_warned"] = False
        self._update()

    async def async_unload(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        self.inv.remove(self)
        await self._store.async_save(self.data.own())
        await self.inv.store.async_save(self.inv.data)

    def _save_own(self) -> None:
        self._store.async_delay_save(self.data.own, 1)

    def _save(self) -> None:
        self._save_own()
        self.inv.save()

    @callback
    def _update(self) -> None:
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)

    # ------------------------------------------------------------ state changes

    async def _on_change(self, event: Event[EventStateChangedData]) -> None:
        entity_id = event.data["entity_id"]
        new: State | None = event.data["new_state"]
        old: State | None = event.data["old_state"]
        role = next((r for r, e in self.entities.items() if e == entity_id), None)

        if role == ROLE_STATUS:
            await self._on_status(old, new)
        elif role in (ROLE_WEIGHT, ROLE_PROGRESS, ROLE_TASK, ROLE_ACTIVE_TRAY):
            self._snapshot()
        slot = next((s for s, e in self.trays.items() if e == entity_id), None)
        if slot is not None:
            if self.data["job"] is not None:
                self._snapshot()
            if not (_usable(old) and _usable(new) and old.state == new.state and old.attributes == new.attributes):
                self._check_tray(slot, notify=True)
                self._update()

    async def _on_status(self, old: State | None, new: State | None) -> None:
        if not _usable(new):
            return
        state = new.state.lower()
        if state in RUNNING_STATES:
            if self.data["job"] is None:
                self._start_job()
            self._snapshot()
        elif state in DONE_STATES and self.data["job"] is not None:
            await self._finish_job(state)
        elif state == "idle" and self.data["job"] is not None:
            # stopped without passing through finish/failed (cancelled, or the printer was
            # switched off and came back idle): count what was printed
            await self._finish_job(self._missed_end_state())

    def _missed_end_state(self) -> str:
        """Final state of a print whose finish/failed state was never seen."""
        job = self.data["job"] or {}
        return "finish" if (job.get("progress") or 0) >= 100 else "failed"

    def _start_job(self) -> None:
        self.data["job"] = {
            "started": time.time(),
            "name": None,
            "total": 0.0,
            "weights": {},
            "mapping": [],
            "progress": 0.0,
            "active": [],
            "swaps": [],
            "energy_start": self._energy_reading(),
            "e_t": time.time(),
            "e_last": self._energy_reading(),
            "e_kwh": 0.0,
            "e_cost": 0.0,
        }
        self._snapshot()
        self._save()
        self._update()

    def _state(self, role: str) -> State | None:
        entity_id = self.entities.get(role)
        return self.hass.states.get(entity_id) if entity_id else None

    def _snapshot(self) -> None:
        """Keep the last useful values of the running job; they are often reset at the end."""
        job = self.data["job"]
        if job is None:
            return
        changed = False
        weight = self._state(ROLE_WEIGHT)
        if _usable(weight):
            total = logic.num(weight.state) or 0.0
            breakdown = logic.weights_by_slot(dict(weight.attributes))
            if total > 0 and total != job["total"]:
                job["total"], changed = total, True
            if breakdown and breakdown != job["weights"]:
                job["weights"], changed = breakdown, True
        progress = self._state(ROLE_PROGRESS)
        if _usable(progress):
            p = logic.num(progress.state)
            if p is not None and p > job["progress"]:
                job["progress"], changed = min(100.0, p), True
        task = self._state(ROLE_TASK)
        if _usable(task):
            if task.state and task.state != job["name"]:
                job["name"], changed = task.state, True
            mapping = task.attributes.get("ams_mapping")
            if isinstance(mapping, list) and mapping and mapping != job["mapping"]:
                job["mapping"], changed = list(mapping), True
        active = set(job["active"])
        for slot, entity_id in self.trays.items():
            st = self.hass.states.get(entity_id)
            if _usable(st) and st.attributes.get("active") is True:
                active.add(slot)
        tray = self._state(ROLE_ACTIVE_TRAY)
        if _usable(tray) and tray.state != "none":
            ams, idx = logic.num(tray.attributes.get("ams_index")), logic.num(tray.attributes.get("tray_index"))
            if ams is not None:
                s = logic.slot_from_unit(ams, idx, self.trays, self.rack)
                if s in self.trays:
                    active.add(s)
        if active != set(job["active"]):
            job["active"], changed = sorted(active), True
        if not job.get("checked") and job["total"] > 0 and self._check_enough(job):
            changed = True
        if changed:
            self._save()
            self._update()

    def _check_enough(self, job: dict) -> bool:
        """At the start of a print: warn when a spool has less filament than the print needs."""
        split = logic.split_print(job.get("total"), job.get("weights") or {}, job.get("mapping"), job.get("active"), 1.0, self.trays, self.rack)
        if not split or set(split) == {UNASSIGNED}:
            return False  # not known yet which slots print
        job["checked"] = True
        remaining = {}
        for slot in split:
            spool = self.spool_in_slot(slot) if slot != UNASSIGNED else None
            remaining[slot] = logic.num(spool.get("remaining_g")) if spool else None
        short = logic.shortfalls(split, remaining)
        if not short:
            return True
        lang = self.language
        lines = [
            text(
                lang,
                "short_line",
                slot=slot_label(lang, slot),
                spool=_spool_name(self.spool_in_slot(slot)),
                need=_g(need),
                left=_g(left),
                miss=_g(need - left),
            )
            for slot, need, left in short
        ]
        self.hass.bus.async_fire(
            EVENT_NOT_ENOUGH,
            {"job": job.get("name"), "slots": [{"slot": s, "needed_g": n, "left_g": l} for s, n, l in short]},
        )
        if self.options.get(CONF_CHECK_PRINT, DEFAULT_CHECK_PRINT):
            self._notify(
                "not_enough",
                text(lang, "short_title"),
                text(lang, "short_body", job=job.get("name") or "?") + "\n" + "\n".join(lines),
            )
        return True

    async def _finish_job(self, final_state: str) -> None:
        self._snapshot()
        job = self.data["job"]
        if job is not None:
            self._energy_tick()
        self.data["job"] = None
        if job is None:
            return
        if final_state == "finish":
            factor = 1.0
        elif self.options.get(CONF_COUNT_FAILED, DEFAULT_COUNT_FAILED):
            factor = max(0.0, min(1.0, (job.get("progress") or 0) / 100))
        else:
            factor = 0.0
        split = logic.split_print(job.get("total"), job.get("weights") or {}, job.get("mapping"), job.get("active"), factor, self.trays, self.rack)
        record = self._apply_usage(split, job.get("swaps") or [])
        ended = time.time()
        pairs = [(self.data["spools"].get(p["spool_id"]) if p["spool_id"] else None, p["grams"]) for p in record["parts"]]
        if split.get(UNASSIGNED):
            pairs.append((None, split[UNASSIGNED]))
        material, guessed, each = logic.material_cost(pairs, self.spools())
        for part, cost in zip(record["parts"], each, strict=False):
            part["cost"] = cost
        kwh, _total_kwh, source = logic.energy_use(
            job.get("started") or ended, ended, self.printer_power, job.get("energy_start"), self._energy_reading()
        )
        record["cost"] = self._cost(material, kwh, source, guessed, kwh, job)
        for part in record["parts"]:
            sp = self.data["spools"].get(part.get("spool_id") or "") or {}
            part["material"], part["brand"] = sp.get("material") or "", sp.get("brand") or ""
        record.update(
            {
                "id": uuid.uuid4().hex[:10],
                "name": job.get("name") or "",
                "started": job.get("started"),
                "ended": ended,
                "state": final_state,
                "factor": round(factor, 3),
                "total_g": round(sum(split.values()), 2),
            }
        )
        if record["total_g"] > 0:
            logic.add_to_month(self.data["months"], self._month(record["ended"]), record)
            self.data["prints"].insert(0, record)
            del self.data["prints"][MAX_PRINTS:]
            self.data["print_count"] += 1
            self.hass.bus.async_fire(EVENT_PRINT_RECORDED, deepcopy(record))
            if record["unassigned_g"] > 0:
                self._notify(
                    "unassigned",
                    text(self.language, "unassigned_title"),
                    text(self.language, "unassigned_body", job=record["name"] or "?", grams=_g(record["unassigned_g"])),
                )
            self._check_low()
            self.cloud_sync([p["spool_id"] for p in record["parts"] if p.get("spool_id")])
        self._save()
        self._update()

    def _apply_usage(self, split: dict[str, float], swaps: list[dict]) -> dict[str, Any]:
        parts: list[dict] = []
        unassigned = 0.0
        for slot, grams in split.items():
            if slot == UNASSIGNED:
                unassigned += grams
                continue
            slot_swaps = [s for s in swaps if s.get("slot") == slot]
            for spool_id, g in logic.split_by_swaps(grams, slot_swaps, self.data["slots"].get(slot)):
                spool = self.data["spools"].get(spool_id) if spool_id else None
                if spool is None:
                    unassigned += g
                    parts.append({"slot": slot, "spool_id": None, "code": None, "grams": g})
                    continue
                before = logic.num(spool.get("remaining_g")) or 0.0
                spool["remaining_g"] = round(max(0.0, before - g), 1)
                parts.append({"slot": slot, "spool_id": spool_id, "code": spool.get("code"), "grams": g})
                if before > 0 and spool["remaining_g"] <= 0:
                    self._notify(
                        f"empty_{spool_id}",
                        text(self.language, "empty_title"),
                        text(self.language, "empty_body", spool=_spool_name(spool), slot=slot_label(self.language, slot)),
                    )
        self.data["unassigned_g"] = round(self.data.get("unassigned_g", 0.0) + unassigned, 2)
        return {"parts": parts, "unassigned_g": round(unassigned, 2)}

    # ------------------------------------------------------------ AMS checks

    def tray_info(self, slot: str) -> dict[str, Any] | None:
        st = self.hass.states.get(self.trays.get(slot, ""))
        if not _usable(st):
            return None
        a = st.attributes
        return {
            "type": a.get("type") or None,
            "color": logic.hex_color(a.get("color")),
            "name": st.state,
            "empty": bool(a.get("empty")),
            "active": bool(a.get("active")),
            "remain": a.get("remain"),
            "color_name": str(a.get("color_name") or "").strip() or None,
            "tag": logic.rfid_id(a.get("tray_uuid"), a.get("tag_uid")),
        }

    def _check_tray(self, slot: str, notify: bool) -> None:
        info = self.tray_info(slot)
        if info is None:
            return
        assigned_id = self.data["slots"].get(slot)
        spool = self.data["spools"].get(assigned_id) if assigned_id else None
        if info["empty"]:
            self.mismatch.pop(slot, None)
            self.data["notices"].pop(slot, None)
            if spool is not None:
                self._set_slot(slot, None)
                self._save()
            return
        if not info["type"]:
            return
        if slot.startswith(EXT) and not info["active"] and spool is None:
            # the external spool setting is often stale, only care while it is used
            self.mismatch.pop(slot, None)
            return
        taken = self.inv.taken(skip=(self, slot))
        exact = logic.exact_matches(list(self.data["spools"].values()), info["type"], info["color"], info.get("tag"), taken)
        remembered = spool is not None and (
            (info.get("tag") and spool.get("ams_tag") == info["tag"])
            or (not info.get("tag") and spool.get("ams_color") == info["color"] and spool in exact)
        )
        if remembered or (logic.tray_matches(spool, info["type"], info["color"]) and not (exact and spool not in exact and info.get("tag"))):
            self.mismatch.pop(slot, None)
            self.data["notices"].pop(slot, None)
            return
        cands = logic.candidates(list(self.data["spools"].values()), info["type"], info["color"], taken)
        # spools remembered for exactly this AMS report come first
        cands = exact + [c for c in cands if c not in exact]
        signature = f"{info['type']}|{info['color']}|{assigned_id}"
        color_txt = info["color"] or ""
        if self.options.get(CONF_AUTO_ASSIGN, DEFAULT_AUTO_ASSIGN):
            pick = exact[0] if len(exact) == 1 else logic.pick_auto(cands, info["color"])
            if pick is not None:
                self._set_slot(slot, pick["id"])
                self.mismatch.pop(slot, None)
                self.data["notices"].pop(slot, None)
                self._save()
                if notify:
                    self._notify(
                        f"slot_{slot}",
                        text(self.language, "auto_title"),
                        text(
                            self.language,
                            "auto_body",
                            slot=slot_label(self.language, slot),
                            type=info["type"],
                            color=color_txt,
                            spool=_spool_name(pick),
                            grams=_g(pick.get("remaining_g")),
                        ),
                    )
                return
        # A slot whose spool is simply not entered yet is no problem (e.g. right after installing).
        # It becomes one when the AMS reports something else than the assigned spool, or when a
        # spool is put into the AMS while the integration is running and it is not in stock.
        problem = spool is not None or notify or self.data["notices"].get(slot) == signature
        self.mismatch[slot] = {
            "type": info["type"],
            "color": info["color"],
            "assigned": spool.get("code") if spool else None,
            "candidates": [c.get("code") for c in cands[:5]],
            "problem": bool(problem),
        }
        if notify and self.data["notices"].get(slot) != signature:
            self.data["notices"][slot] = signature
            self._save()
            key = "changed_body" if spool else "unknown_body"
            body = text(
                self.language,
                key,
                slot=slot_label(self.language, slot),
                type=info["type"],
                color=color_txt,
                spool=_spool_name(spool) if spool else "",
            )
            if cands:
                body += " " + text(self.language, "maybe", list=", ".join(_spool_name(c) for c in cands[:3]))
            self._notify(f"slot_{slot}", text(self.language, "unknown_title"), body)

    def _check_low(self) -> None:
        groups = logic.low_groups(list(self.data["spools"].values()), self.threshold)
        keys = [g["key"] for g in groups]
        before = set(self.data.get("low_notified") or [])
        # colours that have run out completely (no active spool) stay quiet
        for g in groups:
            if g["key"] in before:
                continue
            name = " ".join(x for x in (g.get("color_name"), g.get("material")) if x)
            self._notify(
                f"low_{logic.code_key(g['key'])}",
                text(self.language, "low_title"),
                text(self.language, "low_body", name=name, code=g.get("code") or "-", grams=_g(g["total_g"]), limit=_g(g["limit_g"])),
            )
            self.hass.bus.async_fire(EVENT_LOW, deepcopy(g))
        self.data["low_notified"] = keys

    def low(self) -> list[dict]:
        return logic.low_groups(list(self.data["spools"].values()), self.threshold)

    def notify_action(self, notice_id: str, title: str, message: str, actions: list[dict]) -> None:
        """A notification with buttons on the phones (the persistent notification has no buttons)."""
        if self.options.get(CONF_PERSISTENT, DEFAULT_PERSISTENT):
            persistent_notification.async_create(self.hass, message, title=title, notification_id=f"{DOMAIN}_{notice_id}")
        for target in self.options.get(CONF_NOTIFY_TARGETS, []) or []:
            service = target.split(".", 1)[-1]
            if self.hass.services.has_service("notify", service):
                data = {"title": title, "message": message}
                if actions and service.startswith("mobile_app_"):
                    data["data"] = {"actions": actions, "tag": f"{DOMAIN}_{notice_id}"}
                self.hass.async_create_task(self.hass.services.async_call("notify", service, data, blocking=False))

    def _notify(self, notice_id: str, title: str, message: str) -> None:
        if self.options.get(CONF_PERSISTENT, DEFAULT_PERSISTENT):
            persistent_notification.async_create(
                self.hass, message, title=title, notification_id=f"{DOMAIN}_{notice_id}"
            )
        for target in self.options.get(CONF_NOTIFY_TARGETS, []) or []:
            service = target.split(".", 1)[-1]
            if not self.hass.services.has_service("notify", service):
                _LOGGER.warning("Notify service notify.%s not found", service)
                continue
            self.hass.async_create_task(
                self.hass.services.async_call(
                    "notify", service, {"title": title, "message": message}, blocking=False
                )
            )

    # ------------------------------------------------------------ inventory API

    def spools(self, include_archived: bool = False) -> list[dict]:
        out = [s for s in self.data["spools"].values() if include_archived or not s.get("archived")]
        return sorted(out, key=lambda s: (str(s.get("material")), str(s.get("color_name")), str(s.get("code"))))

    def find(self, ident: str | None) -> dict | None:
        if not ident:
            return None
        if ident in self.data["spools"]:
            return self.data["spools"][ident]
        key = logic.code_key(ident)
        hits = [s for s in self.data["spools"].values() if logic.code_key(s.get("code")) == key]
        hits += [
            s
            for s in self.data["spools"].values()
            if s not in hits and any(logic.code_key(c) == key for c in s.get("old_codes", []))
        ]
        for test in (logic.is_active, lambda s: not s.get("archived"), lambda s: True):
            for s in hits:
                if test(s):
                    return s
        return None

    def _require(self, ident: str | None) -> dict:
        spool = self.find(ident)
        if spool is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="spool_not_found", translation_placeholders={"spool": str(ident)}
            )
        return spool

    def spool_in_slot(self, slot: str) -> dict | None:
        sid = self.data["slots"].get(slot)
        return self.data["spools"].get(sid) if sid else None

    def slot_of(self, spool_id: str) -> str | None:
        return next((s for s, sid in self.data["slots"].items() if sid == spool_id), None)

    def _clean(self, fields: dict[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key, kind in SPOOL_FIELDS.items():
            if key not in fields:
                continue
            value = fields[key]
            if value is None or value == "":
                out[key] = None if kind is float else ("" if kind is str else False)
            elif kind is float:
                v = logic.num(value)
                if v is None or v < 0:
                    raise ServiceValidationError(
                        translation_domain=DOMAIN, translation_key="bad_number", translation_placeholders={"field": key}
                    )
                out[key] = round(v, 1)
            elif kind is bool:
                out[key] = bool(value)
            else:
                out[key] = str(value).strip()
        if "color" in out and out["color"]:
            out["color"] = logic.hex_color(out["color"]) or "#888888"
        if "finish" in out and out["finish"] not in FINISHES:
            out["finish"] = ""
        if "colors" in fields:
            out["colors"] = logic.extra_colors(fields["colors"])
        if out.get("dried"):
            day = out["dried"][:10]
            out["dried"] = day if logic.days_since(day, dt_util.now().date()) is not None else ""
        return out

    async def async_add_spool(self, fields: dict[str, Any]) -> dict:
        clean = self._clean(fields)
        spool: dict[str, Any] = {
            "id": uuid.uuid4().hex[:12],
            "brand": "",
            "material": "PLA",
            "color_name": "",
            "color": "#888888",
            "finish": "",
            "net_g": 1000.0,
            "tare_g": None,
            "price": None,
            "location": "",
            "low_g": None,
            "note": "",
            "estimate": False,
            "empty": False,
            "archived": False,
            "added_at": time.time(),
        }
        spool.update({k: v for k, v in clean.items() if v is not None or k in ("tare_g", "price", "low_g")})
        if spool.get("remaining_g") is None:
            spool["remaining_g"] = spool["net_g"] or 1000.0
        if fields.get("gross_g") not in (None, ""):
            spool["remaining_g"] = self._net_from_gross(spool, fields["gross_g"], None)
        if not spool.get("code"):
            spool["code"] = logic.next_code(
                spool, list(self.data["spools"].values()), custom=self.data["brands"], mats=self.data["materials"]
            )
        self.data["spools"][spool["id"]] = spool
        if fields.get("slot"):
            self._set_slot(self._valid_slot(fields["slot"]), spool["id"])
        self._after_inventory_change()
        return spool

    async def async_update_spool(self, ident: str, fields: dict[str, Any]) -> dict:
        spool = self._require(ident)
        before = dict(spool)
        clean = self._clean(fields)
        for key in ("net_g", "remaining_g"):
            if key in clean and clean[key] is None:
                clean.pop(key)
        spool.update(clean)
        if fields.get("gross_g") not in (None, ""):
            spool["remaining_g"] = self._net_from_gross(spool, fields["gross_g"], fields.get("tare_g"))
            spool["estimate"] = False
            if spool["remaining_g"] > 0:
                spool["empty"] = False
        brands, mats = self.data["brands"], self.data["materials"]
        old_code = before.get("code") or ""
        old_abbr = logic.brand_abbr(before.get("brand"), brands)
        if "code" in clean and not clean["code"]:
            spool["code"] = logic.next_code(spool, list(self.data["spools"].values()), spool["id"], brands, mats)
        elif (
            old_code
            and logic.code_key(clean.get("code", old_code)) == logic.code_key(old_code)
            and logic.brand_abbr(spool.get("brand"), brands) != old_abbr
            and logic.is_auto_code(old_code, before, old_abbr, mats)
        ):
            # a new brand changes an automatic code: A-ORA -> A-ORA-ALZ
            spool["code"] = logic.next_code(spool, list(self.data["spools"].values()), spool["id"], brands, mats)
        if old_code and spool.get("code") and logic.code_key(spool["code"]) != logic.code_key(old_code):
            # the code printed on a label keeps finding the spool
            keep = [c for c in spool.get("old_codes", []) if logic.code_key(c) not in (logic.code_key(old_code), logic.code_key(spool["code"]))]
            spool["old_codes"] = keep + [old_code]
        if spool.get("empty") or spool.get("archived"):
            self.inv.release(spool["id"])
        if "slot" in fields:
            slot = fields["slot"]
            if slot in (None, "", "none"):
                self.inv.release(spool["id"])
            else:
                self._set_slot(self._valid_slot(slot), spool["id"])
        self._after_inventory_change()
        if spool.get("remaining_g") != before.get("remaining_g"):
            self.cloud_sync([spool["id"]])
        return spool

    async def async_remove_spool(self, ident: str, delete: bool = False) -> None:
        spool = self._require(ident)
        self.inv.release(spool["id"])
        if delete:
            self.data["spools"].pop(spool["id"], None)
        else:
            spool["archived"] = True
        self._after_inventory_change()

    async def async_assign(self, slot: str, ident: str | None) -> None:
        slot = self._valid_slot(slot)
        spool = self._require(ident) if ident else None
        self._set_slot(slot, spool["id"] if spool else None)
        if spool:
            self._remember_ams(slot, spool)
        self.data["notices"].pop(slot, None)
        self._check_tray(slot, notify=False)
        self._after_inventory_change()

    def _remember_ams(self, slot: str, spool: dict) -> None:
        """Remember what the AMS reports for this spool, so it is paired exactly next time."""
        info = self.tray_info(slot)
        if not info or info["empty"] or not info["type"]:
            return
        if logic.mat_base(info["type"]) != logic.mat_base(spool.get("material")):
            return
        spool["ams_color"] = info["color"]
        if info.get("tag"):
            for other in self.data["spools"].values():
                if other is not spool and other.get("ams_tag") == info["tag"]:
                    other.pop("ams_tag", None)
            spool["ams_tag"] = info["tag"]

    async def async_set_tare(self, brand: str, grams: float) -> None:
        brand = (brand or "").strip()
        if not brand:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="brand_required")
        self.data["tares"] = {k: v for k, v in self.data["tares"].items() if k.lower() != brand.lower()}
        self.data["tares"][brand] = round(float(grams), 1)
        self._save()
        self._update()

    async def async_import(self, items: list[dict[str, Any]], update_existing: bool = True) -> dict[str, Any]:
        """Add spools from a list (a CSV file read by the card). Spools whose code exists are updated."""
        added = updated = skipped = 0
        errors: list[dict[str, Any]] = []
        for row, item in enumerate(items, 1):
            fields = {k: v for k, v in (item or {}).items() if k in SPOOL_FIELDS}
            for key in ("empty", "archived", "estimate"):
                if key in fields:
                    fields[key] = logic.truthy(fields[key])
            if not any(fields.get(k) for k in ("code", "material", "color_name", "brand")):
                skipped += 1
                continue
            try:
                existing = self.find(str(fields.get("code") or "")) if fields.get("code") else None
                if existing is not None:
                    if not update_existing:
                        skipped += 1
                        continue
                    fields.pop("code", None)
                    await self.async_update_spool(existing["id"], fields)
                    updated += 1
                else:
                    await self.async_add_spool(fields)
                    added += 1
            except ServiceValidationError as err:
                errors.append({"row": row, "error": str(err) or err.translation_key})
        return {"added": added, "updated": updated, "skipped": skipped, "errors": errors}

    async def async_set_brand(self, brand: str, abbreviation: str | None, tare: float | None) -> dict:
        """Add a brand of your own, or change the code abbreviation or empty spool weight of one."""
        name = (brand or "").strip()
        if not name:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="brand_required")
        abbr = logic.valid_abbr(abbreviation) if abbreviation not in (None, "") else logic.brand_abbr(name, self.data["brands"])
        if not abbr:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="bad_abbr", translation_placeholders={"abbr": str(abbreviation)}
            )
        for other in self.brands():
            if other["name"].lower() != name.lower() and other["abbr"] == abbr:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="abbr_taken",
                    translation_placeholders={"abbr": abbr, "brand": other["name"]},
                )
        self.data["brands"] = {k: v for k, v in self.data["brands"].items() if k.lower() != name.lower()}
        self.data["brands"][name] = abbr
        if tare is not None:
            self.data["tares"] = {k: v for k, v in self.data["tares"].items() if k.lower() != name.lower()}
            self.data["tares"][name] = round(float(tare), 1)
        self._save()
        self._update()
        return {"brand": name, "abbreviation": abbr}

    async def async_set_material(self, material: str, prefix: str | None, remove: bool = False) -> dict:
        """Add a material of your own with its code prefix, change the prefix, or remove it."""
        name = (material or "").strip()
        if not name:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="material_required")
        if any(m.lower() == name.lower() for m in MATERIALS):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="material_builtin", translation_placeholders={"material": name}
            )
        mats = {k: v for k, v in self.data["materials"].items() if k.lower() != name.lower()}
        if remove:
            self.data["materials"] = mats
            self._save()
            self._update()
            return {"material": name, "removed": True}
        taken = logic.builtin_prefixes() | set(mats.values())
        if prefix in (None, ""):
            code = logic.own_material_prefix(name, self.data["materials"]) or logic.material_prefix_auto(name, taken)
        else:
            code = logic.valid_abbr(prefix)
            if not code:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="bad_abbr", translation_placeholders={"abbr": str(prefix)}
                )
        if code in taken:
            owner = next((k for k, v in mats.items() if v == code), None) or next(
                (m for m in MATERIALS if logic.code_prefix(m, "") == code), code
            )
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="abbr_taken",
                translation_placeholders={"abbr": code, "brand": owner},
            )
        mats[name] = code
        self.data["materials"] = mats
        self._save()
        self._update()
        return {"material": name, "code_prefix": code}

    def materials(self) -> list[dict[str, Any]]:
        """Built-in materials by group and materials of your own, with the start of their codes."""
        out = [
            {"name": m, "prefix": logic.code_prefix(m, ""), "group": group}
            for group, names in MATERIAL_GROUPS.items()
            for m in names
        ]
        out += [{"name": k, "prefix": v, "group": "own"} for k, v in sorted(self.data["materials"].items(), key=lambda x: x[0].lower())]
        out.append({"name": "Other", "prefix": "X", "group": "other"})
        return out

    def brands(self) -> list[dict[str, Any]]:
        """Known brands, brands of your own and brands of spools in stock, with code abbreviation and empty spool weight."""
        names: dict[str, str] = {}
        for name in list(BRANDS) + list(self.data["brands"]) + [str(s.get("brand") or "").strip() for s in self.data["spools"].values()]:
            if name and name.lower() not in names:
                names[name.lower()] = name
        used: dict[str, int] = {}
        for s in self.data["spools"].values():
            if logic.is_active(s) and s.get("brand"):
                used[str(s["brand"]).strip().lower()] = used.get(str(s["brand"]).strip().lower(), 0) + 1
        out = []
        for low, name in names.items():
            tare, src = logic.tare_for({"brand": name}, self.data["tares"])
            out.append(
                {
                    "name": name,
                    "abbr": logic.brand_abbr(name, self.data["brands"]),
                    "tare": tare,
                    "tare_src": src,
                    "known": any(b.lower() == low for b in BRANDS),
                    "own": any(b.lower() == low for b in self.data["brands"]),
                    "spools": used.get(low, 0),
                }
            )
        return sorted(out, key=lambda b: b["name"].lower())

    async def async_add_from_slot(self, slot: str, remaining_g: float | None, brand: str | None) -> dict:
        slot = self._valid_slot(slot)
        info = self.tray_info(slot)
        if not info or info["empty"] or not info["type"]:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="slot_empty", translation_placeholders={"slot": slot}
            )
        color = info["color"] or "#888888"
        spool = await self.async_add_spool(
            {
                "brand": brand or logic.bambu_brand(info.get("name")),
                "material": logic.material_from_tray(info["type"]),
                "color_name": info.get("color_name") or logic.guess_color_name(color, self.language),
                "color": color,
                "remaining_g": remaining_g if remaining_g is not None else 1000,
                "estimate": remaining_g is None,
                "location": "AMS",
                "slot": slot,
            }
        )
        stored = self.data["spools"].get(spool["id"])
        if stored is not None:
            self._remember_ams(slot, stored)
            self._save()
        return spool


    # ------------------------------------------------------------ export to Bambu Studio (Bambu cloud)

    def _cloud_client(self) -> CloudClient:
        """A client with the Bambu cloud token of ha-bambulab: this printer's entry first, then any other."""
        entries = self.hass.config_entries.async_entries(BAMBU_DOMAIN)
        own = self.entry.data.get(CONF_BAMBU_ENTRY)
        entries.sort(key=lambda e: e.entry_id != own)
        for entry in entries:
            opts = {**entry.data, **entry.options}
            token = str(opts.get("auth_token") or "").strip()
            if token:
                return CloudClient(opts.get("region"), token)
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="cloud_no_token")

    async def _cloud(self, func: Any, *args: Any) -> Any:
        try:
            return await self.hass.async_add_executor_job(func, *args)
        except CloudAuthError as err:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="cloud_auth") from err
        except CloudError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="cloud_error", translation_placeholders={"error": str(err)}
            ) from err

    def cloud_todo(self) -> list[dict]:
        """Spools in stock that Bambu Studio does not know yet."""
        return [s for s in self.spools() if logic.is_active(s) and not s.get("fm_id")]

    async def async_cloud_export(self, idents: list[str] | None = None) -> dict[str, Any]:
        """Create our spools in the Bambu Filament Manager, so Bambu Studio and Bambu Handy show them.

        Each created spool is linked (fm_id): it is never sent twice and the import skips it.
        """
        client = self._cloud_client()
        wanted = {s["id"] for s in (self._require(i) for i in idents)} if idents else None
        todo: list[dict] = []
        created: list[str] = []
        unlinked: list[str] = []
        profiles = weights = 0
        archived: list[str] = []
        error = None
        try:
            try:
                catalog = await self._cloud(client.get_catalog)
            except ServiceValidationError as err:
                if err.translation_key == "cloud_auth":
                    raise
                catalog = []  # without the catalog the spools are created without a slicer profile
            hits = await self._cloud(client.get_spools)
            known = {h.get("id") for h in hits}
            # a spool deleted in Bambu Studio is archived here (not deleted: it can be brought back,
            # its prints stay). An empty answer is not trusted: it would archive every spool.
            there = {str(h.get("id")) for h in hits}
            if hits and wanted is None:
                for spool in self.spools():
                    if logic.is_active(spool) and spool.get("fm_id") and str(spool["fm_id"]) not in there:
                        spool.pop("fm_id", None)
                        spool.pop("fm_g", None)
                        spool["archived"] = True
                        self.inv.release(spool["id"])
                        archived.append(spool.get("code") or spool["id"])
            todo = [s for s in self.cloud_todo() if wanted is None or s["id"] in wanted]
            # spools sent before 0.9.3 have no slicer profile, so Bambu Studio did not offer them for AMS slots
            ours = {str(s.get("fm_id")): s for s in self.data["spools"].values() if s.get("fm_id")}
            for hit in hits:
                spool = ours.get(str(hit.get("id")))
                if spool is None or hit.get("filamentId") or not catalog:
                    continue
                profile = logic.cloud_profile(catalog, logic.cloud_payload(spool))
                if profile:
                    await self._cloud(client.update_spool, {"id": hit["id"], "filamentName": hit.get("filamentName") or "", "filamentId": profile})
                    profiles += 1
            # the weights of Home Assistant win (emptied or changed in Bambu Studio)
            for hit in hits:
                spool = ours.get(str(hit.get("id")))
                if spool is None or not logic.is_active(spool) or (wanted is not None and spool["id"] not in wanted):
                    continue
                grams = max(0, round(logic.num(spool.get("remaining_g")) or 0))
                if logic.num(hit.get("netWeight")) != grams:
                    await self._cloud(client.update_spool, {"id": hit["id"], "filamentName": hit.get("filamentName") or "", "netWeight": grams})
                    weights += 1
                spool["fm_g"] = grams
            for spool in todo:
                payload = logic.cloud_payload(spool)
                payload["filamentId"] = logic.cloud_profile(catalog, payload)
                await self._cloud(client.create_spool, payload)
                hits = await self._cloud(client.get_spools)
                hit = logic.cloud_pick([h for h in hits if h.get("id") not in known], payload)
                known |= {h.get("id") for h in hits}
                if hit is None:
                    unlinked.append(spool.get("code") or spool["id"])
                    continue
                spool["fm_id"] = str(hit["id"])
                spool["fm_g"] = payload["netWeight"]
                created.append(spool["id"])
        except ServiceValidationError as err:
            if not created and not unlinked and not profiles and not weights and not archived:
                raise
            error = str(err) or err.translation_key  # partly done: keep what was created
        finally:
            if created or unlinked or archived or weights:
                self._after_inventory_change()
        return {
            "created": len(created) + len(unlinked),
            "linked": len(created),
            "unlinked": unlinked,
            "profiles": profiles,
            "weights": weights,
            "archived": archived,
            "left": len(todo) - len(created) - len(unlinked),
            "error": error,
        }

    def cloud_sync(self, spool_ids: list[str]) -> None:
        """When set in the options: send the remaining grams of exported spools to Bambu Studio (in the background)."""
        if not self.options.get(CONF_FM_SYNC, DEFAULT_FM_SYNC):
            return
        ids = [i for i in dict.fromkeys(spool_ids) if (self.data["spools"].get(i) or {}).get("fm_id")]
        if ids:
            self.hass.async_create_background_task(self._async_cloud_sync(ids), f"{DOMAIN}_cloud_sync")

    async def _async_cloud_sync(self, spool_ids: list[str]) -> None:
        try:
            client = self._cloud_client()
            names = {str(h.get("id")): h.get("filamentName") or "" for h in await self._cloud(client.get_spools)}
            for sid in spool_ids:
                spool = self.data["spools"].get(sid)
                if not spool or str(spool.get("fm_id")) not in names:
                    continue  # deleted in Bambu Studio meanwhile
                grams = max(0, round(logic.num(spool.get("remaining_g")) or 0))
                if grams == spool.get("fm_g"):
                    continue
                # only the weight: id and the cloud's own filamentName are required, nothing else is touched
                body = {"id": logic.cloud_id(spool["fm_id"]), "filamentName": names[str(spool["fm_id"])], "netWeight": grams}
                await self._cloud(client.update_spool, body)
                spool["fm_g"] = grams
            self.inv.save()
        except ServiceValidationError as err:
            _LOGGER.warning("Bambu Studio not updated: %s", err)

    # ------------------------------------------------------------ Bambu Filament Manager import

    def fm_entity(self) -> str | None:
        """The 'Filament inventory' sensor of ha-bambulab (Bambu Cloud Filament Manager), if it exists."""
        for entry in er.async_get(self.hass).entities.values():
            uid = str(entry.unique_id)
            if entry.platform == BAMBU_DOMAIN and entry.domain == "sensor" and uid.startswith("filament_inventory_") and uid.endswith("_filament_inventory"):
                return entry.entity_id
        return None

    async def _async_fm_items(self) -> tuple[list[dict], str]:
        """The spools of the Filament Manager and where they were read: straight from the Bambu cloud
        with the token of ha-bambulab, else from the 'Filament inventory' sensor of ha-bambulab."""
        try:
            client = self._cloud_client()
        except ServiceValidationError:
            client = None
        if client is not None:
            try:
                hits = await self._cloud(client.get_spools)
            except ServiceValidationError as err:
                if self.fm_entity() is None:
                    raise
                _LOGGER.warning("Bambu cloud not readable, using the Filament inventory sensor: %s", err)
            else:
                return [logic.fm_item_from_cloud(h) for h in hits if logic.cloud_active(h)], "cloud"
        eid = self.fm_entity()
        state = self.hass.states.get(eid) if eid else None
        if state is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="fm_not_found")
        items = state.attributes.get("spools")
        return ([i for i in items if isinstance(i, dict)] if isinstance(items, list) else []), eid or ""

    async def async_fm_preview(self) -> dict[str, Any]:
        items, source = await self._async_fm_items()
        plan = logic.fm_plan(items, list(self.data["spools"].values()))
        last = self.data.get("fm_last") or {}
        return {**plan, "entity_id": source, "can_undo": bool(last.get("added") or last.get("linked"))}

    async def async_fm_import(self, add: list[str] | None, link: dict[str, str] | None) -> dict[str, Any]:
        """Add the chosen Filament Manager spools; link the others to spools we already have. Our spools keep their grams."""
        items, _source = await self._async_fm_items()
        plan = logic.fm_plan(items, list(self.data["spools"].values()))
        rows = {r["fm_id"]: r for k in ("add", "same", "linked") for r in plan[k]}
        wanted = [str(x) for x in (add if add is not None else [r["fm_id"] for r in plan["add"]])]
        if link is None:
            link = {}
        added: list[str] = []
        linked: list[str] = []
        for fid in wanted:
            row = rows.get(fid)
            if row is None or row in plan["linked"]:
                continue
            fields = {k: row[k] for k in ("brand", "material", "finish", "color", "net_g", "remaining_g", "note")}
            fields["color_name"] = logic.guess_color_name(fields["color"], self.language)
            spool = await self.async_add_spool(fields)
            stored = self.data["spools"][spool["id"]]
            stored["fm_id"] = fid
            stored["estimate"] = False
            added.append(spool["id"])
        for fid, spool_id in link.items():
            spool = self.data["spools"].get(str(spool_id))
            if spool is None or spool.get("fm_id") or str(fid) not in rows or str(fid) in wanted:
                continue
            spool["fm_id"] = str(fid)
            linked.append(spool["id"])
        self.data["fm_last"] = {"at": time.time(), "added": added, "linked": linked}
        self._after_inventory_change()
        return {"added": len(added), "linked": len(linked), "diff": len(plan["diff"])}

    async def async_fm_undo(self) -> dict[str, Any]:
        """Take back the last Filament Manager import: remove the spools it added, unless they were used meanwhile."""
        last = self.data.get("fm_last") or {}
        if not (last.get("added") or last.get("linked")):
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="fm_nothing_to_undo")
        used = self.inv.used_spools()
        removed = kept = 0
        for sid in last.get("added", []):
            spool = self.data["spools"].get(sid)
            if spool is None:
                continue
            if sid in used or self.inv.where(sid):
                spool.pop("fm_id", None)
                kept += 1
                continue
            self.data["spools"].pop(sid)
            removed += 1
        for sid in last.get("linked", []):
            spool = self.data["spools"].get(sid)
            if spool is not None:
                spool.pop("fm_id", None)
        self.data["fm_last"] = {}
        self._after_inventory_change()
        return {"removed": removed, "kept": kept, "unlinked": len(last.get("linked", []))}

    async def async_revert_print(self, print_id: str | None) -> dict:
        prints = self.data["prints"]
        rec = next((p for p in prints if (print_id is None or p["id"] == print_id) and not p.get("reverted")), None)
        if rec is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="print_not_found")
        for part in rec.get("parts", []):
            spool = self.data["spools"].get(part.get("spool_id") or "")
            if spool is not None:
                spool["remaining_g"] = round((logic.num(spool.get("remaining_g")) or 0) + part["grams"], 1)
        self.data["unassigned_g"] = round(max(0.0, self.data["unassigned_g"] - (rec.get("unassigned_g") or 0)), 2)
        rec["reverted"] = True
        self.cloud_sync([p["spool_id"] for p in rec.get("parts", []) if p.get("spool_id")])
        if rec.get("ended"):
            logic.add_to_month(self.data["months"], self._month(rec["ended"]), rec, -1)
        self._after_inventory_change()
        return rec

    def _net_from_gross(self, spool: dict, gross: Any, tare: Any) -> float:
        g = logic.num(gross)
        if g is None or g < 0:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="bad_number", translation_placeholders={"field": "gross_g"}
            )
        t = logic.num(tare)
        if t is None:
            t, _src = logic.tare_for(spool, self.data["tares"])
        return round(max(0.0, g - t), 1)

    def _valid_slot(self, slot: Any) -> str:
        s = str(slot).strip().lower()
        if s in ("external", "ext1", "vt"):
            s = EXT
        if s not in self.trays:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_slot",
                translation_placeholders={"slot": str(slot), "slots": ", ".join(self.slots)},
            )
        return s

    def _set_slot(self, slot: str, spool_id: str | None, release: bool = True) -> None:
        old = self.data["slots"].get(slot)
        if old == spool_id:
            return
        # a spool can only sit in one slot, also across printers
        if spool_id and release and len(self.inv.managers) > 1:
            self.inv.release(spool_id, keep=(self, slot))
        if spool_id:
            for s, sid in list(self.data["slots"].items()):
                if sid == spool_id and s != slot:
                    self._record_swap(s, sid, None)
                    self.data["slots"].pop(s, None)
        self._record_swap(slot, old, spool_id)
        if spool_id:
            self.data["slots"][slot] = spool_id
        else:
            self.data["slots"].pop(slot, None)

    def _record_swap(self, slot: str, old: str | None, new: str | None) -> None:
        job = self.data["job"]
        if job is None or old == new:
            return
        self._snapshot()
        job["swaps"].append({"slot": slot, "progress": job.get("progress") or 0, "old": old, "new": new})

    def _after_inventory_change(self) -> None:
        self.inv.changed(self)

    # ------------------------------------------------------------ views

    def summary(self) -> dict[str, Any]:
        active = [s for s in self.data["spools"].values() if logic.is_active(s)]
        value = 0.0
        for s in active:
            price, net = logic.num(s.get("price")), logic.num(s.get("net_g")) or 1000
            if price:
                value += price * (logic.num(s.get("remaining_g")) or 0) / net
        return {
            "spools": len(active),
            "total_g": round(sum(logic.num(s.get("remaining_g")) or 0 for s in active), 1),
            "value": round(value, 2),
        }

    def snapshot_for_panel(self) -> dict[str, Any]:
        spools = []
        for sp in self.spools(include_archived=True):
            tare, src = logic.tare_for(sp, self.data["tares"])
            row = {**sp, "tare_eff": tare, "tare_src": src, "slot": self.slot_of(sp["id"]), "line": logic.line_key(sp)}
            here = None if row["slot"] else self.inv.where(sp["id"])
            if here:
                row["elsewhere"] = f"{here[0].printer_name} · {slot_label(self.language, here[1])}"
            spools.append(row)
        return {
            "spools": spools,
            "slots": {
                slot: {
                    "spool_id": self.data["slots"].get(slot),
                    "tray": self.tray_info(slot),
                    "mismatch": self.mismatch.get(slot),
                    "label": slot_label(self.language, slot),
                }
                for slot in self.slots
            },
            "prints": self.data["prints"][:50],
            "tares": self.data["tares"],
            "brands": self.brands(),
            "materials": self.materials(),
            "low": self.low(),
            "threshold": self.threshold,
            "unassigned_g": self.data["unassigned_g"],
            "print_count": self.data["print_count"],
            "job": self.data["job"],
            "job_cost": self.job_cost(),
            "months": self.month_stats(),
            "stats": self.stats(),
            "dry_days": int(self.options.get(CONF_DRY_DAYS, DEFAULT_DRY_DAYS) or 0),
            "humidity": self.humidity(),
            "currency": self.currency,
            "summary": self.summary(),
            "entry_id": self.entry.entry_id,
            "printers": [{"entry_id": m.entry.entry_id, "name": m.printer_name} for m in self.inv.printers()],
            "printer": {
                "name": self.printer_name,
                "entities": {**self.display, **self.entities},
                "trays": self.trays,
            },
        }


def _g(value: Any) -> str:
    v = logic.num(value) or 0
    return f"{v:.0f}"


def _spool_name(spool: dict | None) -> str:
    if not spool:
        return "-"
    name = " ".join(x for x in (spool.get("color_name"), spool.get("material")) if x)
    return f"{spool.get('code')} {name}".strip()

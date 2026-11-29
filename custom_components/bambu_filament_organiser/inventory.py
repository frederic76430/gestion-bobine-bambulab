"""The spools, brands and materials shared by every printer, and what concerns all printers at once
(NFC/QR labels, the daily look into the Bambu Filament Manager)."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import slugify

from . import logic
from .const import (
    CONF_FM_DAILY,
    CONF_NOTIFY_TARGETS,
    DEFAULT_FM_DAILY,
    DOMAIN,
    FM_DAILY_HOUR,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .messages import slot_label, spool_name, text

if TYPE_CHECKING:
    from .manager import FilamentManager

TAG_PREFIX = "bfo-"
TAG_ACTION = "BFO"
FM_ACTION = "BFOFM"
TAG_MAX_ACTIONS = 6
# 2: spool codes contain the brand abbreviation
CODES_VERSION = 2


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
SHARED_KEYS = ("spools", "tares", "low_notified", "brands", "materials", "codes_v", "fm_last", "fm_seen", "fm_offer", "fm_sync_last", "cloud_auth_warned")


class PrinterData(dict):
    """The data of one printer; the shared keys read and write the one inventory of all printers."""

    def __init__(self, shared: dict[str, Any], own: dict[str, Any] | None = None) -> None:
        super().__init__({k: v for k, v in (own or {}).items() if k not in SHARED_KEYS})
        self.shared = shared

    def own(self) -> dict[str, Any]:
        return dict(dict.items(self))

    # reading the whole dict sees the shared keys too, like a single dict would
    def keys(self):  # type: ignore[override]
        return {**self.shared, **dict(dict.items(self))}.keys()

    def items(self):  # type: ignore[override]
        return {**dict(dict.items(self)), **{k: self.shared[k] for k in SHARED_KEYS if k in self.shared}}.items()

    def values(self):  # type: ignore[override]
        return dict(self.items()).values()

    def __iter__(self):
        return iter(self.keys())

    def __len__(self) -> int:
        return len(self.keys())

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
        message = text(lang, "tag_body", spool=spool_name(spool))
        data = {"title": title, "message": message, "data": {"actions": actions, "tag": f"{DOMAIN}_tag"}}
        for service in self._tag_targets(event.data.get("device_id")):
            self.hass.async_create_task(self.hass.services.async_call("notify", service, data, blocking=False))

    def _tag_targets(self, device_id: str | None) -> list[str]:
        """The phone that scanned the tag, otherwise the configured notify targets."""
        if device_id:
            device = dr.async_get(self.hass).async_get(device_id)
            if device is not None:
                # the notify service keeps the name the phone had when the app was set up:
                # a phone renamed in Home Assistant (name_by_user) still has the old service name
                for name in (device.name, device.name_by_user):
                    service = "mobile_app_" + slugify(name or "")
                    if name and self.hass.services.has_service("notify", service):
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

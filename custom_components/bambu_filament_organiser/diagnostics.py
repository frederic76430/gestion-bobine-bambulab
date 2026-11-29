"""Diagnostics: what the integration sees, to attach to a bug report.

Nothing private: no Bambu token (it is never stored here), serial numbers are masked, spools are
reduced to what helps to find a problem (no notes, prices or locations).
"""

from __future__ import annotations

import re
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import FilamentConfigEntry
from .bambu_sync import _AMS_TRAY
from .const import BAMBU_DOMAIN, CONF_BAMBU_ENTRY

_SPOOL_KEYS = ("id", "code", "brand", "material", "finish", "color", "net_g", "remaining_g", "empty", "archived", "estimate")


def _masker(serials: set[str]):
    """Serial numbers (printer, AMS) out of every text, also inside entity ids and unique ids."""
    found = sorted((x for x in serials if x and len(x) >= 6), key=len, reverse=True)
    pattern = re.compile("|".join(re.escape(x) for x in found), re.I) if found else None

    def mask(value: Any) -> Any:
        if isinstance(value, str):
            return pattern.sub(lambda m: m.group(0)[:3] + "…", value) if pattern else value
        if isinstance(value, dict):
            return {mask(k): mask(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [mask(v) for v in value]
        return value

    return mask


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: FilamentConfigEntry) -> dict[str, Any]:
    mgr = entry.runtime_data
    bambu = hass.config_entries.async_get_entry(entry.data.get(CONF_BAMBU_ENTRY) or "")
    bambu_opts = {**bambu.data, **bambu.options} if bambu else {}
    ent_reg = er.async_get(hass)
    watched = {**mgr.entities, **{f"tray:{s}": e for s, e in mgr.trays.items()}, **mgr.display}
    entities = {}
    for role, entity_id in watched.items():
        state = hass.states.get(entity_id)
        reg = ent_reg.async_get(entity_id)
        entities[role] = {
            "entity_id": entity_id,
            "unique_id": reg.unique_id if reg else None,
            "state": state.state if state else None,
            "attributes": dict(state.attributes) if state else None,
        }
    spools = [{k: s.get(k) for k in _SPOOL_KEYS} | {"in_bambu_studio": bool(s.get("fm_id"))} for s in mgr.spools(include_archived=True)]
    data = {
        "version": getattr(entry, "version", None),
        "integration_version": (await _version(hass)),
        "options": dict(entry.options),
        "printer": {
            "name": mgr.printer_name,
            "primary": mgr.is_primary,
            "printers": len(mgr.inv.printers()),
            "rack_ams": mgr.rack,
            "slots": mgr.slots,
        },
        "bambu_lab": {
            "found": bambu is not None,
            "cloud": bool(str(bambu_opts.get("auth_token") or "").strip()),
            "region": bambu_opts.get("region"),
            "other_bambu_entries": len(hass.config_entries.async_entries(BAMBU_DOMAIN)),
            "filament_inventory_sensor": mgr.fm_entity(),
        },
        "entities": entities,
        "slots": {slot: {"spool": (mgr.spool_in_slot(slot) or {}).get("code"), "check": mgr.mismatch.get(slot)} for slot in mgr.slots},
        "bambu_studio": {
            "last_sync": mgr.data.get("fm_sync_last"),
            "login_refused": bool(mgr.data.get("cloud_auth_warned")),
            "slots_in_bambu_studio": {slot: (mgr.cloud_slot(slot) or (None, None))[1] for slot in mgr.slots},
        },
        "job": mgr.data.get("job"),
        "last_prints": mgr.data.get("prints", [])[:5],
        "spools": spools,
        "summary": mgr.summary(),
    }
    serials = {str(bambu_opts.get("serial") or ""), str(entry.unique_id or "")}
    for info in entities.values():
        match = _AMS_TRAY.match(str(info["unique_id"] or ""))
        if match:
            serials |= {match.group("serial"), match.group("ams")}
    return _masker(serials)(data)


async def _version(hass: HomeAssistant) -> str | None:
    from homeassistant.loader import async_get_integration

    from .const import DOMAIN

    return str((await async_get_integration(hass, DOMAIN)).version)

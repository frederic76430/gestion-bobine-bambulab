"""Exchange with the Bambu Filament Manager (Bambu Studio, Bambu Handy) through the Bambu cloud.

Import, export, the two-way sync, the weights and the AMS slots. Mixed into FilamentManager.
Home Assistant is the reference for the grams; Bambu Studio decides which spools exist.
"""

from __future__ import annotations

import logging
import re
import time
from typing import TYPE_CHECKING, Any

from homeassistant.components import persistent_notification
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er

from . import logic
from .bambu_cloud import CloudAuthError, CloudClient, CloudError
from .const import (
    BAMBU_DOMAIN,
    CONF_BAMBU_ENTRY,
    CONF_FM_SLOTS,
    CONF_FM_SYNC,
    DEFAULT_FM_SLOTS,
    DEFAULT_FM_SYNC,
    DOMAIN,
)
from .messages import text

if TYPE_CHECKING:
    from .manager import FilamentManager

_LOGGER = logging.getLogger(__name__)

# unique id of an AMS tray sensor of ha-bambulab: {model}_{printer serial}_AMS_{AMS serial}_tray_{1..4}
_AMS_TRAY = re.compile(r"^(?P<dev>[^_]+)_(?P<serial>[^_]+)_AMS_(?P<ams>[^_]+)_tray_(?P<n>\d+)$")
_AMS_INDEX = re.compile(r"_AMS_(?P<n>\d+)$")
# AMS model of ha-bambulab -> amsType of the Bambu cloud (same table as ha-bambu-filaments)
_AMS_TYPE = {"AMS": 1, "AMS Lite": 2, "AMS 2 Pro": 3, "AMS HT": 4}


def _err_text(err: ServiceValidationError) -> str:
    """The message of an error, also where no translation is loaded (in the background)."""
    msg = str(err)
    if msg and msg != err.translation_key:
        return msg
    extra = (err.translation_placeholders or {}).get("error")
    return f"{err.translation_key}: {extra}" if extra else str(err.translation_key or "error")


class BambuSync:
    """Bambu Filament Manager import, export and sync for one printer (the spools are shared)."""

    _slot_dirty: set[str]
    _slot_task: Any

    # ------------------------------------------------------------ cloud access

    def _cloud_client(self: FilamentManager) -> CloudClient:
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

    async def _cloud(self: FilamentManager, func: Any, *args: Any) -> Any:
        try:
            return await self.hass.async_add_executor_job(func, *args)
        except CloudAuthError as err:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="cloud_auth") from err
        except CloudError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="cloud_error", translation_placeholders={"error": str(err)}
            ) from err

    async def _catalog(self: FilamentManager, client: CloudClient) -> list[dict]:
        try:
            return await self._cloud(client.get_catalog)
        except ServiceValidationError as err:
            if err.translation_key == "cloud_auth":
                raise
            return []  # without the catalog the spools are created without a slicer profile

    def cloud_todo(self: FilamentManager) -> list[dict]:
        """Spools in stock that Bambu Studio does not know yet."""
        return [s for s in self.spools() if logic.is_active(s) and not s.get("fm_id")]

    # ------------------------------------------------------------ import

    def fm_entity(self: FilamentManager) -> str | None:
        """The 'Filament inventory' sensor of ha-bambulab (Bambu Cloud Filament Manager), if it exists."""
        for entry in er.async_get(self.hass).entities.values():
            uid = str(entry.unique_id)
            if entry.platform == BAMBU_DOMAIN and entry.domain == "sensor" and uid.startswith("filament_inventory_") and uid.endswith("_filament_inventory"):
                return entry.entity_id
        return None

    async def _async_fm_items(self: FilamentManager) -> tuple[list[dict], str]:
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

    async def async_fm_preview(self: FilamentManager) -> dict[str, Any]:
        items, source = await self._async_fm_items()
        plan = logic.fm_plan(items, list(self.data["spools"].values()))
        last = self.data.get("fm_last") or {}
        return {**plan, "entity_id": source, "can_undo": bool(last.get("added") or last.get("linked"))}

    async def async_fm_import(self: FilamentManager, add: list[str] | None, link: dict[str, str] | None) -> dict[str, Any]:
        """Add the chosen Filament Manager spools; link the others to spools we already have. Our spools keep their grams."""
        items, _source = await self._async_fm_items()
        plan = logic.fm_plan(items, list(self.data["spools"].values()))
        added, linked = await self._async_fm_apply(plan, add, link)
        self._after_inventory_change()
        return {"added": len(added), "linked": len(linked), "diff": len(plan["diff"])}

    async def _async_fm_apply(self: FilamentManager, plan: dict, add: list[str] | None, link: dict[str, str] | None) -> tuple[list[str], list[str]]:
        rows = {r["fm_id"]: r for k in ("add", "same", "linked") for r in plan[k]}
        wanted = [str(x) for x in (add if add is not None else [r["fm_id"] for r in plan["add"]])]
        link = link or {}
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
            stored["fm_g"] = max(0, round(logic.num(row.get("remaining_g")) or 0))
            stored["estimate"] = False
            added.append(spool["id"])
        for fid, spool_id in link.items():
            spool = self.data["spools"].get(str(spool_id))
            if spool is None or spool.get("fm_id") or str(fid) not in rows or str(fid) in wanted:
                continue
            spool["fm_id"] = str(fid)
            linked.append(spool["id"])
        if added or linked:
            self.data["fm_last"] = {"at": time.time(), "added": added, "linked": linked}
        return added, linked

    async def async_fm_undo(self: FilamentManager) -> dict[str, Any]:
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

    # ------------------------------------------------------------ export and sync

    async def async_cloud_export(self: FilamentManager, idents: list[str] | None = None) -> dict[str, Any]:
        """Create our spools in the Bambu Filament Manager, so Bambu Studio and Bambu Handy show them.

        Each created spool is linked (fm_id): it is never sent twice and the import skips it.
        """
        client = self._cloud_client()
        wanted = {s["id"] for s in (self._require(i) for i in idents)} if idents else None
        catalog = await self._catalog(client)
        hits = await self._cloud(client.get_spools)
        return await self._async_export(client, catalog, hits, wanted)

    async def async_full_sync(self: FilamentManager) -> dict[str, Any]:
        """The two-way sync, remembered for the 'Bambu Studio sync' sensor (time and result)."""
        try:
            res = await self._async_full_sync()
        except ServiceValidationError as err:
            self._sync_done(None, err)
            raise
        self._sync_done(res, None)
        return res

    def _sync_done(self: FilamentManager, res: dict[str, Any] | None, err: ServiceValidationError | None) -> None:
        error = _err_text(err) if err else (res or {}).get("error")
        self.data["fm_sync_last"] = {
            "at": time.time(),
            "ok": not error,
            "error": error or None,
            "imported": (res or {}).get("imported", 0),
            "sent": (res or {}).get("linked", 0),
            "archived": len((res or {}).get("archived") or []),
            "emptied": len((res or {}).get("emptied") or []),
            "weights": (res or {}).get("weights", 0),
        }
        if err is not None:
            self._cloud_problem(err)
        elif not error and self.data.get("cloud_auth_warned"):
            self.data["cloud_auth_warned"] = False  # working again
            persistent_notification.async_dismiss(self.hass, f"{DOMAIN}_cloud_auth")
        self.inv.save()
        self._update()

    def _cloud_problem(self: FilamentManager, err: ServiceValidationError) -> None:
        """The Bambu account refused the token of ha-bambulab: say so once, nothing works until it is renewed."""
        if err.translation_key != "cloud_auth" or self.data.get("cloud_auth_warned"):
            return
        self.data["cloud_auth_warned"] = True
        self.inv.save()
        self._notify("cloud_auth", text(self.language, "cloud_auth_title"), text(self.language, "cloud_auth_body"))

    async def _async_full_sync(self: FilamentManager) -> dict[str, Any]:
        """Both ways in one go: import the spools created in Bambu Studio (spools that are probably
        ours are only linked), then send ours, archive the ones deleted there, mark the ones emptied
        there, write our weights and, when set in the options, the AMS slots."""
        client = self._cloud_client()
        catalog = await self._catalog(client)
        hits = await self._cloud(client.get_spools)
        items = [logic.fm_item_from_cloud(h) for h in hits if logic.cloud_active(h)]
        plan = logic.fm_plan(items, list(self.data["spools"].values()))
        added, linked = await self._async_fm_apply(
            plan, [r["fm_id"] for r in plan["add"]], {r["fm_id"]: r["spool_id"] for r in plan["same"]}
        )
        res = await self._async_export(client, catalog, hits, None, imported=bool(added or linked))
        res.update(imported=len(added), matched=len(linked))
        if self.options.get(CONF_FM_SLOTS, DEFAULT_FM_SLOTS):
            for m in self.inv.printers():
                m._slot_dirty.update(m.slots)
                await m._async_push_slots()
        return res

    async def _async_export(
        self: FilamentManager, client: CloudClient, catalog: list[dict], hits: list[dict], wanted: set[str] | None, imported: bool = False
    ) -> dict[str, Any]:
        todo: list[dict] = []
        created: list[str] = []
        unlinked: list[str] = []
        profiles = weights = 0
        archived: list[str] = []
        emptied: list[str] = []
        error = None
        try:
            known = {h.get("id") for h in hits}
            by_id = {str(h.get("id")): h for h in hits}
            if hits and wanted is None:
                for spool in self.spools():
                    if not logic.is_active(spool) or not spool.get("fm_id"):
                        continue
                    hit = by_id.get(str(spool["fm_id"]))
                    if hit is None:
                        # deleted in Bambu Studio: archived here (it can be brought back, its prints stay).
                        # An empty answer is not trusted: it would archive every spool.
                        spool.pop("fm_id", None)
                        spool.pop("fm_g", None)
                        spool["archived"] = True
                        self.inv.release(spool["id"])
                        archived.append(spool.get("code") or spool["id"])
                    elif not logic.cloud_active(hit) and logic.cloud_active({"status": spool.get("fm_st")}):
                        # emptied in Bambu Studio since the last sync: empty here too (only once, so a
                        # spool refilled here is not emptied again at the next sync)
                        spool["empty"] = True
                        self.inv.release(spool["id"])
                        emptied.append(spool.get("code") or spool["id"])
            for hit in hits:
                spool = next((s for s in self.data["spools"].values() if s.get("fm_id") and str(s["fm_id"]) == str(hit.get("id"))), None)
                if spool is not None:
                    spool["fm_st"] = hit.get("status") if hit.get("status") is not None else 0
            todo = [s for s in self.cloud_todo() if wanted is None or s["id"] in wanted]
            ours = {str(s.get("fm_id")): s for s in self.data["spools"].values() if s.get("fm_id")}
            # spools sent before 0.9.3 have no slicer profile, so Bambu Studio did not offer them for AMS slots
            for hit in hits:
                spool = ours.get(str(hit.get("id")))
                if spool is None or hit.get("filamentId") or not catalog:
                    continue
                profile = logic.cloud_profile(catalog, logic.cloud_payload(spool))
                if profile:
                    await self._cloud(client.update_spool, {"id": hit["id"], "filamentName": hit.get("filamentName") or "", "filamentId": profile})
                    profiles += 1
            # the weights of Home Assistant win (changed in Bambu Studio)
            for hit in hits:
                spool = ours.get(str(hit.get("id")))
                if spool is None or not logic.is_active(spool) or not logic.cloud_active(hit) or (wanted is not None and spool["id"] not in wanted):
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
                spool["fm_st"] = 0
                created.append(spool["id"])
        except ServiceValidationError as err:
            if not (created or unlinked or profiles or weights or archived or emptied or imported):
                raise
            error = _err_text(err)  # partly done: keep what was done
        finally:
            self._after_inventory_change()
        return {
            "created": len(created) + len(unlinked),
            "linked": len(created),
            "unlinked": unlinked,
            "profiles": profiles,
            "weights": weights,
            "archived": archived,
            "emptied": emptied,
            "left": len(todo) - len(created) - len(unlinked),
            "error": error,
        }

    async def async_auto_sync(self: FilamentManager, _now: Any = None) -> None:
        """The sync set to run every few hours in the options: problems only go to the log."""
        if not self.is_primary:
            return  # the inventory is shared: one printer syncs it
        try:
            res = await self.async_full_sync()
        except ServiceValidationError as err:
            _LOGGER.warning("Bambu Studio sync skipped: %s", _err_text(err))
            return
        if res.get("error"):
            _LOGGER.warning("Bambu Studio sync partly done: %s", res["error"])

    # ------------------------------------------------------------ weights after every change

    def cloud_sync(self: FilamentManager, spool_ids: list[str]) -> None:
        """When set in the options: send the remaining grams of exported spools to Bambu Studio (in the background)."""
        if not self.options.get(CONF_FM_SYNC, DEFAULT_FM_SYNC):
            return
        ids = [i for i in dict.fromkeys(spool_ids) if (self.data["spools"].get(i) or {}).get("fm_id")]
        if ids:
            self.hass.async_create_background_task(self._async_cloud_sync(ids), f"{DOMAIN}_cloud_sync")

    async def _async_cloud_sync(self: FilamentManager, spool_ids: list[str]) -> None:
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
            _LOGGER.warning("Bambu Studio not updated: %s", _err_text(err))
            self._cloud_problem(err)

    # ------------------------------------------------------------ AMS slots in Bambu Studio

    def cloud_slot(self: FilamentManager, slot: str) -> tuple[str, dict[str, Any]] | None:
        """(printer serial, slot position) of an AMS slot as the Bambu cloud keys it, from the
        ha-bambulab tray sensor. External spools and unknown sensors give None."""
        entity_id = self.trays.get(slot)
        entry = er.async_get(self.hass).async_get(entity_id) if entity_id else None
        match = _AMS_TRAY.match(str(entry.unique_id)) if entry else None
        device = dr.async_get(self.hass).async_get(entry.device_id) if entry and entry.device_id else None
        index = _AMS_INDEX.search(device.name or "") if device else None
        if not match or not index:
            return None
        n = int(index.group("n"))
        state = self.hass.states.get(entity_id)
        try:
            tray = int((state.attributes.get("slot") if state else None) or match.group("n"))
        except (TypeError, ValueError):
            tray = int(match.group("n"))
        return match.group("serial"), {
            "amsSn": match.group("ams"),
            "slotId": str(max(0, tray - 1)),
            "amsId": n - 1 if n < 128 else n,
            "amsType": _AMS_TYPE.get(device.model or "", 0),
        }

    def _queue_slot(self: FilamentManager, slot: str) -> None:
        """A slot changed here: show the same spool in that AMS slot in Bambu Studio (option)."""
        if not self.options.get(CONF_FM_SLOTS, DEFAULT_FM_SLOTS):
            return
        self._slot_dirty.add(slot)
        if self._slot_task is None:
            self._slot_task = self.hass.async_create_background_task(self._async_push_slots(), f"{DOMAIN}_cloud_slots")

    async def _async_push_slots(self: FilamentManager) -> None:
        try:
            slots, self._slot_dirty = self._slot_dirty, set()
            by_printer: dict[str, list[dict]] = {}
            for slot in sorted(slots):
                pos = self.cloud_slot(slot)
                if pos is None:
                    continue
                spool = self.spool_in_slot(slot)
                if spool is not None and not spool.get("fm_id"):
                    continue  # not in Bambu Studio: leave what Bambu Studio shows there
                spool_id = logic.cloud_id(spool["fm_id"]) if spool else None
                by_printer.setdefault(pos[0], []).append({**pos[1], "spoolId": spool_id})
            if not by_printer:
                return
            client = self._cloud_client()
            for dev_id, mappings in by_printer.items():
                await self._cloud(client.slot_mappings_sync, dev_id, mappings)
        except ServiceValidationError as err:
            _LOGGER.warning("AMS slots not updated in Bambu Studio: %s", _err_text(err))
            self._cloud_problem(err)
        finally:
            self._slot_task = None
            if self._slot_dirty:
                self._queue_slot(next(iter(self._slot_dirty)))

"""Gestion bobine Bambu Lab: filament inventory that counts down grams after every print."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import (
    CONF_BAMBU_ENTRY,
    CONF_ENTITIES,
    DOMAIN,
    NAME,
    OLD_NAME,
    PANEL_URL,
    PLATFORMS,
    REQUIRED_ROLES,
    SIGNAL_UPDATE,
    STATIC_URL,
)
from .discovery import discover
from .manager import FilamentManager, get_inventory

_LOGGER = logging.getLogger(__name__)
PUSH_INTERVAL = 1.0  # seconds between two inventory updates sent to one card
# name of the side panel in the sidebar, in the language of Home Assistant
SIDEBAR_TITLES = {"fr": "Bobines", "de": "Spulen", "es": "Bobinas", "sk": "Cievky", "cs": "Cívky", "pl": "Szpule", "ru": "Катушки", "zh": "料盘", "ja": "スプール"}
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type FilamentConfigEntry = ConfigEntry[FilamentManager]

_SPOOL_SCHEMA = {
    vol.Optional("code"): cv.string,
    vol.Optional("brand"): cv.string,
    vol.Optional("material"): cv.string,
    vol.Optional("color_name"): cv.string,
    vol.Optional("color"): vol.Any(cv.string, [vol.Coerce(int)]),
    vol.Optional("finish"): cv.string,
    vol.Optional("colors"): vol.Any(None, cv.string, [cv.string]),
    vol.Optional("dried"): vol.Any(None, cv.string),
    vol.Optional("net_g"): vol.Coerce(float),
    vol.Optional("remaining_g"): vol.Coerce(float),
    vol.Optional("gross_g"): vol.Coerce(float),
    vol.Optional("tare_g"): vol.Any(None, vol.Coerce(float)),
    vol.Optional("price"): vol.Any(None, vol.Coerce(float)),
    vol.Optional("location"): cv.string,
    vol.Optional("low_g"): vol.Any(None, vol.Coerce(float)),
    vol.Optional("note"): cv.string,
    vol.Optional("slot"): vol.Any(None, cv.string),
    vol.Optional("empty"): cv.boolean,
    vol.Optional("estimate"): cv.boolean,
    vol.Optional("printer"): cv.string,
}


def _manager(hass: HomeAssistant, printer: str | None = None) -> FilamentManager:
    """The printer named in an action (entry id, name or serial number), else the first printer."""
    printers = get_inventory(hass).printers()
    if not printers:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")
    if not printer:
        return printers[0]
    want = str(printer).strip().lower()
    for m in printers:
        names = {m.entry.entry_id, str(m.entry.unique_id or ""), m.printer_name, m.entry.title, m.prefix}
        if want in {n.lower() for n in names if n}:
            return m
    raise ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="printer_not_found",
        translation_placeholders={"printer": str(printer), "printers": ", ".join(m.printer_name for m in printers)},
    )


def _for(hass: HomeAssistant, call: ServiceCall) -> FilamentManager:
    return _manager(hass, call.data.get("printer"))


_PRINTER = {vol.Optional("printer"): cv.string}


def _rgb_to_hex(value: Any) -> Any:
    if isinstance(value, list) and len(value) >= 3:
        return "#" + "".join(f"{max(0, min(255, int(c))):02X}" for c in value[:3])
    return value


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Services and websocket commands, registered once."""

    async def add_spool(call: ServiceCall) -> ServiceResponse:
        data = dict(call.data)
        data.pop("printer", None)
        data["color"] = _rgb_to_hex(data.get("color"))
        spool = await _for(hass, call).async_add_spool(data)
        return {"spool": spool}

    async def update_spool(call: ServiceCall) -> ServiceResponse:
        data = dict(call.data)
        data.pop("printer", None)
        ident = data.pop("spool")
        if "color" in data:
            data["color"] = _rgb_to_hex(data["color"])
        spool = await _for(hass, call).async_update_spool(ident, data)
        return {"spool": spool}

    async def remove_spool(call: ServiceCall) -> None:
        await _manager(hass).async_remove_spool(call.data["spool"], call.data.get("delete", False))

    async def assign_slot(call: ServiceCall) -> None:
        await _for(hass, call).async_assign(call.data["slot"], call.data.get("spool") or None)

    async def weigh_spool(call: ServiceCall) -> ServiceResponse:
        mgr = _manager(hass)
        data: dict[str, Any] = {"gross_g": call.data["gross_g"]}
        if call.data.get("tare_g") is not None:
            data["tare_g"] = call.data["tare_g"]
        spool = await mgr.async_update_spool(call.data["spool"], data)
        if call.data.get("remember_tare") and call.data.get("tare_g") is not None:
            if spool.get("brand"):
                await mgr.async_set_tare(spool["brand"], call.data["tare_g"])
        return {"spool": spool}

    async def set_tare(call: ServiceCall) -> None:
        await _manager(hass).async_set_tare(call.data["brand"], call.data["tare_g"])

    async def add_from_slot(call: ServiceCall) -> ServiceResponse:
        spool = await _for(hass, call).async_add_from_slot(
            call.data["slot"], call.data.get("remaining_g"), call.data.get("brand")
        )
        return {"spool": spool}

    async def revert_print(call: ServiceCall) -> ServiceResponse:
        print_id = call.data.get("print_id")
        mgr = _for(hass, call)
        if print_id and not call.data.get("printer"):
            # a print id is unique: find the printer that printed it
            mgr = next((m for m in get_inventory(hass).printers() if any(r["id"] == print_id for r in m.data["prints"])), mgr)
        rec = await mgr.async_revert_print(print_id)
        return {"print": rec}

    async def get_inventory_service(call: ServiceCall) -> ServiceResponse:
        return _for(hass, call).snapshot_for_panel()

    ident = vol.All(cv.string, vol.Length(min=1))
    opt = SupportsResponse.OPTIONAL
    reg = hass.services.async_register
    reg(DOMAIN, "add_spool", add_spool, vol.Schema(_SPOOL_SCHEMA), supports_response=opt)
    reg(DOMAIN, "update_spool", update_spool, vol.Schema({vol.Required("spool"): ident, **_SPOOL_SCHEMA, vol.Optional("archived"): cv.boolean}), supports_response=opt)
    reg(DOMAIN, "remove_spool", remove_spool, vol.Schema({vol.Required("spool"): ident, vol.Optional("delete", default=False): cv.boolean}))
    reg(DOMAIN, "assign_slot", assign_slot, vol.Schema({vol.Required("slot"): cv.string, vol.Optional("spool"): vol.Any(None, cv.string), **_PRINTER}))
    reg(
        DOMAIN,
        "weigh_spool",
        weigh_spool,
        vol.Schema(
            {
                vol.Required("spool"): ident,
                vol.Required("gross_g"): vol.Coerce(float),
                vol.Optional("tare_g"): vol.Any(None, vol.Coerce(float)),
                vol.Optional("remember_tare", default=False): cv.boolean,
            }
        ),
        supports_response=opt,
    )
    reg(DOMAIN, "set_empty_spool_weight", set_tare, vol.Schema({vol.Required("brand"): cv.string, vol.Required("tare_g"): vol.Coerce(float)}))

    async def import_spools(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_import(call.data["spools"], call.data["update_existing"])

    reg(
        DOMAIN,
        "import_spools",
        import_spools,
        vol.Schema(
            {
                vol.Required("spools"): vol.All(cv.ensure_list, [dict]),
                vol.Optional("update_existing", default=True): cv.boolean,
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )

    async def fm_preview(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_fm_preview()

    reg(DOMAIN, "filament_manager_preview", fm_preview, vol.Schema({}), supports_response=SupportsResponse.ONLY)

    async def fm_import(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_fm_import(call.data.get("add"), call.data.get("link"))

    reg(
        DOMAIN,
        "filament_manager_import",
        fm_import,
        vol.Schema({vol.Optional("add"): vol.All(cv.ensure_list, [cv.string]), vol.Optional("link"): vol.Schema({cv.string: cv.string})}),
        supports_response=SupportsResponse.OPTIONAL,
    )

    async def fm_undo(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_fm_undo()

    reg(DOMAIN, "filament_manager_undo", fm_undo, vol.Schema({}), supports_response=SupportsResponse.OPTIONAL)

    async def fm_export(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_cloud_export(call.data.get("spools"))

    reg(
        DOMAIN,
        "filament_manager_export",
        fm_export,
        vol.Schema({vol.Optional("spools"): vol.All(cv.ensure_list, [cv.string])}),
        supports_response=SupportsResponse.OPTIONAL,
    )

    async def fm_sync(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_full_sync()

    reg(DOMAIN, "filament_manager_sync", fm_sync, vol.Schema({}), supports_response=SupportsResponse.OPTIONAL)

    async def set_brand(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_set_brand(call.data["brand"], call.data.get("abbreviation"), call.data.get("tare_g"))

    reg(
        DOMAIN,
        "set_brand",
        set_brand,
        vol.Schema(
            {
                vol.Required("brand"): cv.string,
                vol.Optional("abbreviation"): cv.string,
                vol.Optional("tare_g"): vol.Any(None, vol.Coerce(float)),
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
    async def set_material(call: ServiceCall) -> ServiceResponse:
        return await _manager(hass).async_set_material(
            call.data["material"], call.data.get("code_prefix"), call.data.get("remove", False)
        )

    reg(
        DOMAIN,
        "set_material",
        set_material,
        vol.Schema(
            {
                vol.Required("material"): cv.string,
                vol.Optional("code_prefix"): cv.string,
                vol.Optional("remove", default=False): cv.boolean,
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
    reg(
        DOMAIN,
        "add_spool_from_slot",
        add_from_slot,
        vol.Schema({vol.Required("slot"): cv.string, vol.Optional("remaining_g"): vol.Coerce(float), vol.Optional("brand"): cv.string, **_PRINTER}),
        supports_response=opt,
    )
    reg(DOMAIN, "revert_print", revert_print, vol.Schema({vol.Optional("print_id"): cv.string, **_PRINTER}), supports_response=opt)
    reg(DOMAIN, "get_inventory", get_inventory_service, vol.Schema(_PRINTER), supports_response=SupportsResponse.ONLY)

    websocket_api.async_register_command(hass, ws_subscribe)
    return True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe", vol.Optional("printer"): cv.string})
@websocket_api.async_response
async def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Send the inventory and one printer now and again after every change (used by the panel and the card)."""
    try:
        try:
            mgr = _manager(hass, msg.get("printer"))
        except ServiceValidationError:
            mgr = _manager(hass)
    except ServiceValidationError:
        connection.send_error(msg["id"], "not_loaded", "Gestion bobine Bambu Lab is not set up")
        return

    # the whole inventory goes out at most once a second: a running print changes something
    # every few seconds, and every open card would get the whole inventory each time
    timer: dict[str, Any] = {"last": 0.0, "pending": None}

    @callback
    def send(_now: Any = None) -> None:
        timer["pending"] = None
        timer["last"] = time.monotonic()
        connection.send_message(websocket_api.event_message(msg["id"], mgr.snapshot_for_panel()))

    @callback
    def push() -> None:
        if timer["pending"] is not None:
            return
        wait = PUSH_INTERVAL - (time.monotonic() - timer["last"])
        if wait <= 0:
            send()
        else:
            timer["pending"] = async_call_later(hass, wait, send)

    unsub = async_dispatcher_connect(hass, SIGNAL_UPDATE, push)

    @callback
    def stop() -> None:
        unsub()
        if timer["pending"] is not None:
            timer["pending"]()

    connection.subscriptions[msg["id"]] = stop
    connection.send_result(msg["id"])
    send()


async def async_setup_entry(hass: HomeAssistant, entry: FilamentConfigEntry) -> bool:
    # entity ids may have been renamed since set-up: discover again by unique id
    bambu_id = entry.data.get(CONF_BAMBU_ENTRY)
    bambu_entry = hass.config_entries.async_get_entry(bambu_id) if bambu_id else None
    if bambu_entry is not None:
        fresh = discover(hass, bambu_id, bambu_entry.data.get("serial"))
        if all(fresh.get(r) for r in REQUIRED_ROLES):
            merged = {**entry.data.get(CONF_ENTITIES, {}), **fresh}
            if merged != entry.data.get(CONF_ENTITIES):
                hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_ENTITIES: merged})

    manager = FilamentManager(hass, entry)
    await manager.async_load()
    entry.runtime_data = manager
    if entry.title.startswith(OLD_NAME):
        # set up under the old name: the new name, with the printer's name instead of its serial number
        hass.config_entries.async_update_entry(entry, title=f"{NAME} ({manager.printer_name})")

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _register_panel(hass)
    await manager.async_start()
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: FilamentConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: FilamentConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        await entry.runtime_data.async_unload()
        if not get_inventory(hass).managers:
            frontend.async_remove_panel(hass, PANEL_URL, warn_if_unknown=False)
    return ok


async def _register_panel(hass: HomeAssistant) -> None:
    data = hass.data.setdefault(DOMAIN, {})
    if not data.get("static"):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), False)]
        )
        data["static"] = True
    integration = await async_get_integration(hass, DOMAIN)
    if not data.get("card"):
        # the dashboard card is loaded on every page, so it can be added to any dashboard
        frontend.add_extra_js_url(hass, f"{STATIC_URL}/card.js?v={integration.version}")
        data["card"] = True
    if PANEL_URL in hass.data.get(frontend.DATA_PANELS, {}):
        return
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name="bambu-filament-organiser-panel",
        sidebar_title=SIDEBAR_TITLES.get((hass.config.language or "en").split("-")[0].lower(), "Filament"),
        sidebar_icon="mdi:printer-3d-nozzle",
        module_url=f"{STATIC_URL}/panel.js?v={integration.version}",
        require_admin=False,
        config={"domain": DOMAIN},
    )

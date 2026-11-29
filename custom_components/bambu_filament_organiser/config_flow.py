"""Config and options flow for Bambu Auto Filament Organiser."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_AUTO_ASSIGN,
    CONF_BAMBU_ENTRY,
    CONF_CHECK_PRINT,
    CONF_COUNT_FAILED,
    CONF_ENERGY_PRICE,
    CONF_ENERGY_SENSOR,
    CONF_ENERGY_PRICE_ENTITY,
    CONF_FM_DAILY,
    CONF_FM_AUTO,
    CONF_FM_SLOTS,
    CONF_FM_SYNC,
    DEFAULT_FM_AUTO,
    DEFAULT_FM_SLOTS,
    DEFAULT_FM_SYNC,
    CONF_DRY_DAYS,
    CONF_HUMIDITY_SENSOR,
    CONF_HUMIDITY_MAX,
    DEFAULT_FM_DAILY,
    DEFAULT_DRY_DAYS,
    DEFAULT_HUMIDITY_MAX,
    CONF_ENTITIES,
    CONF_LOW_THRESHOLD,
    CONF_NOTIFY_TARGETS,
    CONF_PERSISTENT,
    CONF_PRINTER_NAME,
    CONF_PRINTER_POWER,
    DEFAULT_AUTO_ASSIGN,
    DEFAULT_CHECK_PRINT,
    DEFAULT_COUNT_FAILED,
    DEFAULT_ENERGY_PRICE,
    DEFAULT_LOW_THRESHOLD,
    DEFAULT_PERSISTENT,
    DEFAULT_PRINTER_POWER,
    DOMAIN,
    NAME,
    ROLE_ACTIVE_TRAY,
    ROLE_PROGRESS,
    ROLE_STATUS,
    ROLE_TASK,
    ROLE_WEIGHT,
    TRAY_PREFIX,
)
from .discovery import bambu_printers

MANUAL = "manual"
MANUAL_TRAYS = ["1", "2", "3", "4", "ext"]
_SENSOR = selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))


def _slot_sort(key: str) -> tuple:
    slot = key[len(TRAY_PREFIX):]
    if slot.startswith("ext"):
        return (9, slot)
    if "-" in slot:
        a, t = slot.split("-", 1)
        return (int(a), int(t)) if a.isdigit() and t.isdigit() else (8, slot)
    return (1, int(slot)) if slot.isdigit() else (8, slot)


class FilamentOrganiserConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up the organiser for one Bambu Lab printer."""

    VERSION = 1

    def __init__(self) -> None:
        self._printers: list[dict] = []
        self._chosen: dict | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return FilamentOrganiserOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        done = {e.unique_id for e in self._async_current_entries(include_ignore=False)}
        found = [p for p in bambu_printers(self.hass) if p["complete"]]
        # every printer gets its own entry; they share one inventory
        self._printers = [p for p in found if (p["serial"] or p["entry_id"]) not in done]
        if found and not self._printers:
            return self.async_abort(reason="already_configured")
        if not self._printers:
            return await self.async_step_no_printer()
        if len(self._printers) == 1:
            self._chosen = self._printers[0]
            return await self.async_step_confirm()
        return await self.async_step_pick()

    async def async_step_no_printer(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Bambu Lab integration not found: offer the manual set-up."""
        if user_input is not None:
            return await self.async_step_manual()
        return self.async_show_form(step_id="no_printer", data_schema=vol.Schema({}))

    async def async_step_pick(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            if user_input["printer"] == MANUAL:
                return await self.async_step_manual()
            self._chosen = next(p for p in self._printers if p["entry_id"] == user_input["printer"])
            return await self.async_step_confirm()
        options = [selector.SelectOptionDict(value=p["entry_id"], label=p["title"]) for p in self._printers]
        options.append(selector.SelectOptionDict(value=MANUAL, label="…"))
        return self.async_show_form(
            step_id="pick",
            data_schema=vol.Schema(
                {
                    vol.Required("printer"): selector.SelectSelector(
                        selector.SelectSelectorConfig(options=options, mode=selector.SelectSelectorMode.LIST, translation_key="printer")
                    )
                }
            ),
        )

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        chosen = self._chosen
        assert chosen is not None
        if user_input is not None:
            if user_input.get("use_found", True) is False:
                return await self.async_step_manual()
            await self.async_set_unique_id(chosen["serial"] or chosen["entry_id"])
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"{NAME} ({chosen['title']})",
                data={
                    CONF_BAMBU_ENTRY: chosen["entry_id"],
                    CONF_PRINTER_NAME: chosen["title"],
                    CONF_ENTITIES: chosen["entities"],
                },
                options=_default_options(),
            )
        ents = chosen["entities"]
        slots = sorted((k for k in ents if k.startswith(TRAY_PREFIX)), key=_slot_sort)
        found = "\n".join(f"- `{ents[k]}`" for k in slots) or "-"
        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema({vol.Required("use_found", default=True): selector.BooleanSelector()}),
            description_placeholders={
                "printer": chosen["title"],
                "status": ents.get(ROLE_STATUS, "-"),
                "weight": ents.get(ROLE_WEIGHT, "-"),
                "count": str(len(slots)),
                "trays": found,
            },
        )

    async def async_step_manual(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Pick the entities by hand (backup when discovery does not work)."""
        errors: dict[str, str] = {}
        defaults = (self._chosen or {}).get("entities", {})
        if user_input is not None:
            entities = {k: v for k, v in user_input.items() if v and k != CONF_PRINTER_NAME}
            entities = {(TRAY_PREFIX + k[5:] if k.startswith("tray_") else k): v for k, v in entities.items()}
            if not any(k.startswith(TRAY_PREFIX) for k in entities):
                errors["base"] = "no_trays"
            else:
                await self.async_set_unique_id(f"manual_{entities[ROLE_STATUS]}")
                self._abort_if_unique_id_configured()
                name = user_input.get(CONF_PRINTER_NAME) or "Bambu Lab"
                return self.async_create_entry(
                    title=f"{NAME} ({name})",
                    data={CONF_BAMBU_ENTRY: (self._chosen or {}).get("entry_id"), CONF_PRINTER_NAME: name, CONF_ENTITIES: entities},
                    options=_default_options(),
                )

        def opt(key: str, role: str, required: bool = False):
            default = defaults.get(role)
            marker = vol.Required if required else vol.Optional
            return marker(key, description={"suggested_value": default}) if default else marker(key)

        schema: dict = {
            vol.Optional(CONF_PRINTER_NAME, default=(self._chosen or {}).get("title", "Bambu Lab")): str,
            opt(ROLE_STATUS, ROLE_STATUS, True): _SENSOR,
            opt(ROLE_WEIGHT, ROLE_WEIGHT, True): _SENSOR,
            opt(ROLE_PROGRESS, ROLE_PROGRESS): _SENSOR,
            opt(ROLE_TASK, ROLE_TASK): _SENSOR,
            opt(ROLE_ACTIVE_TRAY, ROLE_ACTIVE_TRAY): _SENSOR,
        }
        for slot in MANUAL_TRAYS:
            schema[opt(f"tray_{slot}", TRAY_PREFIX + slot)] = _SENSOR
        return self.async_show_form(step_id="manual", data_schema=vol.Schema(schema), errors=errors)


def _default_options() -> dict[str, Any]:
    return {
        CONF_LOW_THRESHOLD: DEFAULT_LOW_THRESHOLD,
        CONF_NOTIFY_TARGETS: [],
        CONF_PERSISTENT: DEFAULT_PERSISTENT,
        CONF_AUTO_ASSIGN: DEFAULT_AUTO_ASSIGN,
        CONF_COUNT_FAILED: DEFAULT_COUNT_FAILED,
        CONF_CHECK_PRINT: DEFAULT_CHECK_PRINT,
        CONF_ENERGY_PRICE: DEFAULT_ENERGY_PRICE,
        CONF_PRINTER_POWER: DEFAULT_PRINTER_POWER,
        CONF_FM_DAILY: DEFAULT_FM_DAILY,
        CONF_FM_SYNC: DEFAULT_FM_SYNC,
        CONF_FM_SLOTS: DEFAULT_FM_SLOTS,
        CONF_FM_AUTO: DEFAULT_FM_AUTO,
        CONF_DRY_DAYS: DEFAULT_DRY_DAYS,
        CONF_HUMIDITY_MAX: DEFAULT_HUMIDITY_MAX,
    }


class FilamentOrganiserOptionsFlow(OptionsFlow):
    """Warning limit, notifications and behaviour."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        opts = {**_default_options(), **self.config_entry.options}
        currency = self.hass.config.currency or "EUR"
        services = self.hass.services.async_services().get("notify", {})
        targets = sorted(s for s in services if s not in ("notify", "persistent_notification", "send_message"))
        # mobile app targets first, they are what people want
        targets.sort(key=lambda s: (not s.startswith("mobile_app_"), s))
        current = [t for t in opts[CONF_NOTIFY_TARGETS] if t in targets] + [
            t for t in opts[CONF_NOTIFY_TARGETS] if t not in targets
        ]
        schema = vol.Schema(
            {
                vol.Required(CONF_LOW_THRESHOLD, default=opts[CONF_LOW_THRESHOLD]): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=5000, step=10, unit_of_measurement="g", mode=selector.NumberSelectorMode.BOX)
                ),
                vol.Optional(CONF_NOTIFY_TARGETS, default=current): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=sorted(set(targets) | set(current), key=lambda s: (not s.startswith("mobile_app_"), s)),
                        multiple=True,
                        custom_value=True,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required(CONF_PERSISTENT, default=opts[CONF_PERSISTENT]): selector.BooleanSelector(),
                vol.Required(CONF_AUTO_ASSIGN, default=opts[CONF_AUTO_ASSIGN]): selector.BooleanSelector(),
                vol.Required(CONF_COUNT_FAILED, default=opts[CONF_COUNT_FAILED]): selector.BooleanSelector(),
                vol.Required(CONF_CHECK_PRINT, default=opts[CONF_CHECK_PRINT]): selector.BooleanSelector(),
                vol.Required(CONF_ENERGY_PRICE, default=opts[CONF_ENERGY_PRICE]): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0, max=10, step=0.001, unit_of_measurement=f"{currency}/kWh", mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Optional(
                    CONF_ENERGY_PRICE_ENTITY, description={"suggested_value": opts.get(CONF_ENERGY_PRICE_ENTITY) or None}
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain=["sensor", "input_number", "number"])),
                vol.Required(CONF_PRINTER_POWER, default=opts[CONF_PRINTER_POWER]): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=3000, step=1, unit_of_measurement="W", mode=selector.NumberSelectorMode.BOX)
                ),
                vol.Optional(
                    CONF_ENERGY_SENSOR, description={"suggested_value": opts.get(CONF_ENERGY_SENSOR) or None}
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class="energy")),
                vol.Required(CONF_FM_DAILY, default=opts[CONF_FM_DAILY]): selector.BooleanSelector(),
                vol.Required(CONF_FM_SYNC, default=opts[CONF_FM_SYNC]): selector.BooleanSelector(),
                vol.Required(CONF_FM_SLOTS, default=opts[CONF_FM_SLOTS]): selector.BooleanSelector(),
                vol.Required(CONF_FM_AUTO, default=opts[CONF_FM_AUTO]): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=168, step=1, unit_of_measurement="h", mode=selector.NumberSelectorMode.BOX)
                ),
                vol.Required(CONF_DRY_DAYS, default=opts[CONF_DRY_DAYS]): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=365, step=1, mode=selector.NumberSelectorMode.BOX)
                ),
                vol.Optional(
                    CONF_HUMIDITY_SENSOR, description={"suggested_value": opts.get(CONF_HUMIDITY_SENSOR) or None}
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class="humidity")),
                vol.Required(CONF_HUMIDITY_MAX, default=opts[CONF_HUMIDITY_MAX]): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=100, step=1, unit_of_measurement="%", mode=selector.NumberSelectorMode.BOX)
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)

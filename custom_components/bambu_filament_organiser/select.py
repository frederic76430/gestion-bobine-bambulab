"""Select per AMS slot: which spool from the inventory is in it."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FilamentConfigEntry
from .entity import FilamentEntity, slot_key
from .logic import is_active, num

NONE = "—"


async def async_setup_entry(
    hass: HomeAssistant, entry: FilamentConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    mgr = entry.runtime_data
    async_add_entities(SlotSelect(mgr, slot) for slot in mgr.slots)


def label(spool: dict) -> str:
    parts = [spool.get("code") or "?", " ".join(x for x in (spool.get("color_name"), spool.get("material")) if x)]
    if spool.get("brand"):
        parts.append(spool["brand"])
    parts.append(f"{num(spool.get('remaining_g')) or 0:.0f} g")
    return " · ".join(p for p in parts if p)


class SlotSelect(FilamentEntity, SelectEntity):
    _attr_icon = "mdi:swap-horizontal"

    def __init__(self, manager, slot: str) -> None:
        super().__init__(manager, f"select_{slot}", f"filament_slot_{slot_key(slot)}_spool")
        self.slot = slot
        if slot.startswith("ext"):
            self._attr_translation_key = "spool_ext"
            self._attr_translation_placeholders = {"n": f" {slot[3:]}" if slot[3:] else ""}
        else:
            self._attr_translation_key = "spool"
            self._attr_translation_placeholders = {"slot": slot}
        self.entity_id = self.eid(f"select.filament_slot_{slot_key(slot)}_spool")

    def _choices(self) -> dict[str, str]:
        """label -> spool id; labels are made unique."""
        out: dict[str, str] = {}
        current = self.manager.data["slots"].get(self.slot)
        for sp in self.manager.spools():
            if not is_active(sp) and sp["id"] != current:
                continue
            text = label(sp)
            while text in out:
                text += " *"
            out[text] = sp["id"]
        return out

    @property
    def options(self) -> list[str]:
        return [NONE, *self._choices()]

    @property
    def current_option(self) -> str | None:
        current = self.manager.data["slots"].get(self.slot)
        if not current:
            return NONE
        return next((t for t, sid in self._choices().items() if sid == current), NONE)

    async def async_select_option(self, option: str) -> None:
        spool_id = None if option == NONE else self._choices().get(option)
        await self.manager.async_assign(self.slot, spool_id)

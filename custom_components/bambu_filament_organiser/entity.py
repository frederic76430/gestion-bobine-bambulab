"""Base entity."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import CONF_PRINTER_NAME, DOMAIN, NAME, SIGNAL_UPDATE
from .manager import FilamentManager


class FilamentEntity(Entity):
    """Entity updated whenever the inventory changes."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, manager: FilamentManager, key: str, object_id: str) -> None:
        self.manager = manager
        self._attr_unique_id = f"{manager.entry.entry_id}_{key}"
        # predictable entity ids (independent of the UI language), used by the example cards
        self._object_id = object_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, manager.entry.entry_id)},
            name=NAME if manager.is_primary else f"{NAME} ({manager.printer_name})",
            manufacturer="Bambu Auto Filament Organiser",
            model=manager.entry.data.get(CONF_PRINTER_NAME) or "Bambu Lab",
            entry_type=DeviceEntryType.SERVICE,
        )

    def eid(self, entity_id: str) -> str:
        """sensor.filament_slot_1 for the first printer, sensor.filament_p1s_slot_1 for the others."""
        prefix = self.manager.prefix
        if not prefix:
            return entity_id
        domain, obj = entity_id.split(".", 1)
        return f"{domain}.{obj.replace('filament_', f'filament_{prefix}_', 1)}"

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_UPDATE, self.async_write_ha_state))


def slot_key(slot: str) -> str:
    """'2-1' -> '2_1' for entity ids."""
    return slot.replace("-", "_")

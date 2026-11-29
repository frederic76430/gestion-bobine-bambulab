"""Fixtures: a fake Bambu Lab A1 with AMS lite, registered like ha-bambulab does it."""

from __future__ import annotations

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

SERIAL = "03919C431400319"
AMS_SERIAL = "AMS0001"
P = "sensor.a1_03919c431400319_"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
async def bambu(hass: HomeAssistant) -> MockConfigEntry:
    """Bambu Lab config entry with Slovak entity ids, like Tomas's printer."""
    entry = MockConfigEntry(domain="bambu_lab", title="A1", data={"serial": SERIAL, "device_type": "A1"})
    entry.add_to_hass(hass)
    ent = er.async_get(hass)
    dev = dr.async_get(hass)
    printer = dev.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("bambu_lab", SERIAL)}, name=f"A1_{SERIAL}")
    ams = dev.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("bambu_lab", AMS_SERIAL)}, name=f"A1_{SERIAL}_AMS_1", via_device=("bambu_lab", SERIAL)
    )
    ext = dev.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("bambu_lab", f"{SERIAL}_ExternalSpool")}, name=f"A1_{SERIAL}_ExternalSpool")
    for key, obj in [
        ("print_status", "stav_tlace"),
        ("print_weight", "vaha_tlace"),
        ("print_progress", "priebeh_tlace"),
        ("subtask_name", "nazov_ulohy"),
        ("active_tray", "aktivny_zasobnik"),
    ]:
        ent.async_get_or_create("sensor", "bambu_lab", f"{SERIAL}_{key}", config_entry=entry, device_id=printer.id, suggested_object_id=f"a1_03919c431400319_{obj}")
    for n in range(1, 5):
        ent.async_get_or_create(
            "sensor", "bambu_lab", f"A1_{SERIAL}_AMS_{AMS_SERIAL}_tray_{n}", config_entry=entry, device_id=ams.id,
            suggested_object_id=f"a1_03919c431400319_ams_1_zasobnik_{n}",
        )
    ent.async_get_or_create(
        "sensor", "bambu_lab", f"A1_{SERIAL}_ExternalSpool_external_spool", config_entry=entry, device_id=ext.id,
        suggested_object_id="a1_03919c431400319_externalspool_vonkajsia_cievka",
    )
    hass.states.async_set(P + "stav_tlace", "idle")
    hass.states.async_set(P + "vaha_tlace", "0", {"unit_of_measurement": "g"})
    hass.states.async_set(P + "priebeh_tlace", "0")
    hass.states.async_set(P + "nazov_ulohy", "")
    hass.states.async_set(P + "aktivny_zasobnik", "none")
    for n, (typ, color) in enumerate([("PLA", "#000000FF"), ("PLA", "#FFFFFFFF"), ("PETG", "#FF0000FF"), ("", "#00000000")], start=1):
        set_tray(hass, n, typ, color, empty=(typ == ""))
    hass.states.async_set(P + "externalspool_vonkajsia_cievka", "Generic PLA", {"type": "PLA", "color": "#808080FF", "active": False, "empty": False})
    return entry


def set_tray(hass, n, typ, color, empty=False, active=False):
    hass.states.async_set(
        P + f"ams_1_zasobnik_{n}",
        "Empty" if empty else f"Generic {typ}",
        {"type": typ or None, "color": color, "empty": empty, "active": active, "remain": 100, "slot": n},
    )

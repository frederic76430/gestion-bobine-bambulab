from homeassistant.core import HomeAssistant
from .conftest import P
from .test_integration import setup, svc


async def test_printer_off_at_end_of_print(hass: HomeAssistant, bambu) -> None:
    """Print runs, the printer is switched off (unavailable), comes back idle."""
    await setup(hass, bambu)
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Noir", "color": "#000000", "remaining_g": 800, "slot": "1"})
    hass.states.async_set(P + "stav_tlace", "running")
    hass.states.async_set(P + "vaha_tlace", "50", {"AMS 1 Tray 1": 50})
    hass.states.async_set(P + "priebeh_tlace", "100")
    await hass.async_block_till_done()
    hass.states.async_set(P + "stav_tlace", "unavailable")
    await hass.async_block_till_done()
    hass.states.async_set(P + "stav_tlace", "idle")
    await hass.async_block_till_done()
    mgr = hass.config_entries.async_entries("bambu_filament_organiser")[0].runtime_data
    assert mgr.data["job"] is None
    assert float(hass.states.get("sensor.filament_slot_1").state) == 750.0
    assert hass.states.get("sensor.filament_print_count").state == "1"

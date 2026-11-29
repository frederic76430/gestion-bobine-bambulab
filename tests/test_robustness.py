"""Small fixes: a renamed phone still gets the NFC question, PrinterData reads like one dict."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bambu_filament_organiser.inventory import PrinterData

from .test_integration import setup, svc


def test_printer_data_reads_like_one_dict() -> None:
    shared = {"spools": {"a": 1}, "tares": {}}
    data = PrinterData(shared, {"slots": {"1": "a"}, "spools": "ignored"})
    assert data["spools"] == {"a": 1} and data["slots"] == {"1": "a"}
    assert {"spools", "tares", "slots"} <= set(data.keys()) and "spools" in list(data)
    assert dict(data.items())["spools"] == {"a": 1}
    assert data.own() == {"slots": {"1": "a"}}  # only this printer's data is stored with it


async def test_nfc_scan_from_a_renamed_phone(hass: HomeAssistant, bambu) -> None:
    calls = []

    async def fake_notify(call):
        calls.append(call.data)

    # the service keeps the name the phone had when the app was set up
    hass.services.async_register("notify", "mobile_app_pixel_8", fake_notify)
    entry = await setup(hass, bambu)
    phone_entry = MockConfigEntry(domain="mobile_app")
    phone_entry.add_to_hass(hass)
    reg = dr.async_get(hass)
    phone = reg.async_get_or_create(config_entry_id=phone_entry.entry_id, identifiers={("mobile_app", "p8")}, name="Pixel 8")
    reg.async_update_device(phone.id, name_by_user="Téléphone de Fred")
    await svc(hass, "add_spool", {"material": "PETG", "color_name": "Bleu", "color": "#0000FF", "remaining_g": 900})
    spool = next(s for s in entry.runtime_data.spools() if s["material"] == "PETG")
    hass.bus.async_fire("tag_scanned", {"tag_id": f"bfo-{spool['id']}", "device_id": phone.id})
    await hass.async_block_till_done()
    assert len(calls) == 1


async def test_old_entry_title_gets_the_new_name(hass: HomeAssistant, bambu) -> None:
    entry = await setup(hass, bambu)
    hass.config_entries.async_update_entry(entry, title="Bambu Auto Filament Organiser (03919C431400319)")
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.title.startswith("Gestion bobine Bambu Lab (") and "03919C431400319" not in entry.title


async def test_diagnostics_hide_serial_numbers(hass: HomeAssistant, bambu) -> None:
    import json

    from custom_components.bambu_filament_organiser.diagnostics import async_get_config_entry_diagnostics

    entry = await setup(hass, bambu)
    hass.config_entries.async_update_entry(bambu, options={"region": "Europe", "auth_token": "secret-token"})
    spool = (await svc(hass, "add_spool", {"material": "PLA", "color_name": "Noir", "color": "#000000", "slot": "1", "note": "privé"}, True))["spool"]
    diag = await async_get_config_entry_diagnostics(hass, entry)
    text = json.dumps(diag)
    assert "03919C431400319" not in text.upper() and "AMS0001" not in text
    assert "secret-token" not in text and "privé" not in text
    assert diag["bambu_lab"]["cloud"] is True and diag["slots"]["1"]["spool"] == spool["code"]
    assert diag["entities"]["print_status"]["state"] == "idle"
    assert any(s["id"] == spool["id"] for s in diag["spools"])


async def test_sidebar_name_in_french(hass: HomeAssistant, bambu) -> None:
    hass.config.language = "fr"
    await setup(hass, bambu)
    assert hass.data["frontend_panels"]["filament-organiser"].sidebar_title == "Bobines"

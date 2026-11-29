"""End to end: config flow finds the printer, prints count grams down, AMS checks, notifications."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.bambu_filament_organiser.const import DOMAIN

from .conftest import P, set_tray

D = DOMAIN


async def setup(hass: HomeAssistant, bambu, options=None):
    result = await hass.config_entries.flow.async_init(D, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "confirm", result
    assert result["description_placeholders"]["count"] == "5"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"use_found": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY, result
    entry = result["result"]
    await hass.async_block_till_done()
    if options:
        hass.config_entries.async_update_entry(entry, options={**entry.options, **options})
        await hass.async_block_till_done()
    return entry


async def svc(hass, name, data=None, response=False):
    return await hass.services.async_call(D, name, data or {}, blocking=True, return_response=response)


def notes(hass):
    from homeassistant.components.persistent_notification import _async_get_or_create_notifications

    return _async_get_or_create_notifications(hass)


async def test_discovery_and_entities(hass: HomeAssistant, bambu) -> None:
    entry = await setup(hass, bambu)
    ents = entry.data["entities"]
    assert ents["print_status"] == P + "stav_tlace"
    assert ents["tray:1"] == P + "ams_1_zasobnik_1"
    assert ents["tray:4"] == P + "ams_1_zasobnik_4"
    assert ents["tray:ext"] == P + "externalspool_vonkajsia_cievka"
    for eid in ["sensor.filament_slot_1", "sensor.filament_slot_ext", "select.filament_slot_2_spool",
                "binary_sensor.filament_slot_3_check", "sensor.filament_stock", "sensor.filament_low",
                "sensor.filament_last_print", "sensor.filament_print_count"]:
        assert hass.states.get(eid) is not None, eid
    # second set-up is refused
    result = await hass.config_entries.flow.async_init(D, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT


async def test_print_counts_down(hass: HomeAssistant, bambu) -> None:
    await setup(hass, bambu)
    black = (await svc(hass, "add_spool", {"brand": "Bambu Lab", "material": "PLA", "color_name": "Čierna", "color": [0, 0, 0], "remaining_g": 800, "slot": "1"}, True))["spool"]
    white = (await svc(hass, "add_spool", {"brand": "Sunlu", "material": "PLA", "color_name": "Biela", "color": "#FFFFFF", "remaining_g": 500, "slot": "2"}, True))["spool"]
    assert black["code"] == "A-CIE-BL" and white["code"] == "A-BIE-SUN"
    assert hass.states.get("sensor.filament_slot_1").state == "800.0"
    assert "Čierna" in hass.states.get("select.filament_slot_1_spool").state

    hass.states.async_set(P + "stav_tlace", "prepare")
    await hass.async_block_till_done()
    hass.states.async_set(P + "nazov_ulohy", "Benchy", {"ams_mapping": [{"ams": 0, "tray": 0}, {"ams": 0, "tray": 1}]})
    hass.states.async_set(P + "stav_tlace", "running")
    hass.states.async_set(P + "vaha_tlace", "30.5", {"AMS 1 Tray 1": 20.5, "AMS 1 Tray 2": 10.0, "unit_of_measurement": "g"})
    hass.states.async_set(P + "priebeh_tlace", "57")
    await hass.async_block_till_done()
    # at the end the printer resets weight and progress before finish arrives
    hass.states.async_set(P + "vaha_tlace", "0", {"unit_of_measurement": "g"})
    hass.states.async_set(P + "priebeh_tlace", "100")
    hass.states.async_set(P + "stav_tlace", "finish")
    await hass.async_block_till_done()

    assert float(hass.states.get("sensor.filament_slot_1").state) == 779.5
    assert float(hass.states.get("sensor.filament_slot_2").state) == 490.0
    last = hass.states.get("sensor.filament_last_print")
    assert float(last.state) == 30.5 and last.attributes["name"] == "Benchy"
    assert hass.states.get("sensor.filament_print_count").state == "1"

    # finish -> idle -> finish must not count twice
    hass.states.async_set(P + "stav_tlace", "idle")
    hass.states.async_set(P + "stav_tlace", "finish")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.filament_print_count").state == "1"

    # revert gives the grams back
    await svc(hass, "revert_print")
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.filament_slot_1").state) == 800.0


async def test_failed_print_and_fallback(hass: HomeAssistant, bambu) -> None:
    await setup(hass, bambu)
    await svc(hass, "add_spool", {"material": "PETG", "color_name": "Červená", "color": "#FF0000", "remaining_g": 1000, "slot": "3"})
    hass.states.async_set(P + "stav_tlace", "running")
    # no per slot breakdown, only the mapping says slot 3
    hass.states.async_set(P + "nazov_ulohy", "Box", {"ams_mapping": [{"ams": 0, "tray": 2}]})
    hass.states.async_set(P + "vaha_tlace", "100", {"unit_of_measurement": "g"})
    hass.states.async_set(P + "priebeh_tlace", "40")
    await hass.async_block_till_done()
    hass.states.async_set(P + "stav_tlace", "failed")
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.filament_slot_3").state) == 960.0


async def test_low_warning_and_mobile(hass: HomeAssistant, bambu) -> None:
    calls = []

    async def fake_notify(call):
        calls.append(call.data)

    hass.services.async_register("notify", "mobile_app_iphone", fake_notify)
    await setup(hass, bambu, {"notify_targets": ["mobile_app_iphone"]})
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 230, "slot": "1"})
    hass.states.async_set(P + "stav_tlace", "running")
    hass.states.async_set(P + "vaha_tlace", "40", {"AMS 1 Tray 1": 40})
    await hass.async_block_till_done()
    hass.states.async_set(P + "stav_tlace", "finish")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.filament_low").state == "1"
    assert any("190" in n["message"] for n in notes(hass).values())
    assert any("190" in c["message"] for c in calls)
    n = len(calls)
    # a second print below the limit does not warn again
    hass.states.async_set(P + "stav_tlace", "running")
    hass.states.async_set(P + "vaha_tlace", "5", {"AMS 1 Tray 1": 5})
    await hass.async_block_till_done()
    hass.states.async_set(P + "stav_tlace", "finish")
    await hass.async_block_till_done()
    assert len(calls) == n


async def test_spool_inserted_without_inventory(hass: HomeAssistant, bambu) -> None:
    await setup(hass, bambu)
    # slot 3 reports red PETG and nothing is in stock: problem + notification
    # right after installing, slots without an entered spool are not a problem
    assert hass.states.get("binary_sensor.filament_slot_3_check").state == "off"
    assert hass.states.get("sensor.filament_slot_3").attributes["not_in_stock"] is True
    assert not any("PETG" in n["message"] for n in notes(hass).values())
    set_tray(hass, 3, "PETG", "#FE0101FF")
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.filament_slot_3_check").state == "on"
    assert any("PETG" in n["message"] for n in notes(hass).values())

    # a matching spool is added: inserting it again assigns it automatically
    await svc(hass, "add_spool", {"material": "PETG", "color_name": "Červená", "color": "#FF0000", "remaining_g": 700})
    set_tray(hass, 3, "", "#00000000", empty=True)
    await hass.async_block_till_done()
    set_tray(hass, 3, "PETG", "#FF0000FF")
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.filament_slot_3_check").state == "off"
    assert float(hass.states.get("sensor.filament_slot_3").state) == 700.0

    # wife swaps the black spool for a blue one that is not in stock
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 600, "slot": "1"})
    set_tray(hass, 1, "PLA", "#0000FFFF")
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.filament_slot_1_check").state == "on"


async def test_weigh_and_tare(hass: HomeAssistant, bambu) -> None:
    await setup(hass, bambu)
    sp = (await svc(hass, "add_spool", {"brand": "Bambu Lab", "material": "PLA", "color_name": "Biela", "color": "#FFFFFF"}, True))["spool"]
    out = await svc(hass, "weigh_spool", {"spool": sp["code"], "gross_g": 900}, True)
    assert out["spool"]["remaining_g"] == 650.0  # Bambu empty spool 250 g
    await svc(hass, "set_empty_spool_weight", {"brand": "bambu lab", "tare_g": 240})
    out = await svc(hass, "weigh_spool", {"spool": sp["id"], "gross_g": 900}, True)
    assert out["spool"]["remaining_g"] == 660.0
    inv = await svc(hass, "get_inventory", {}, True)
    assert inv["summary"]["spools"] == 1


async def test_swap_during_print(hass: HomeAssistant, bambu) -> None:
    await setup(hass, bambu)
    a = (await svc(hass, "add_spool", {"material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 100, "slot": "1"}, True))["spool"]
    b = (await svc(hass, "add_spool", {"material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 1000}, True))["spool"]
    assert b["code"] == "A-CIE-2"
    hass.states.async_set(P + "stav_tlace", "running")
    hass.states.async_set(P + "vaha_tlace", "200", {"AMS 1 Tray 1": 200})
    hass.states.async_set(P + "priebeh_tlace", "25")
    await hass.async_block_till_done()
    await svc(hass, "assign_slot", {"slot": "1", "spool": b["id"]})
    hass.states.async_set(P + "stav_tlace", "finish")
    await hass.async_block_till_done()
    inv = await svc(hass, "get_inventory", {}, True)
    by = {s["id"]: s for s in inv["spools"]}
    assert by[a["id"]]["remaining_g"] == 50.0
    assert by[b["id"]]["remaining_g"] == 850.0


async def test_restart_mid_print(hass: HomeAssistant, bambu) -> None:
    entry = await setup(hass, bambu)
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 500, "slot": "1"})
    hass.states.async_set(P + "stav_tlace", "running")
    hass.states.async_set(P + "vaha_tlace", "50", {"AMS 1 Tray 1": 50})
    await hass.async_block_till_done()
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    hass.states.async_set(P + "stav_tlace", "finish")
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.filament_slot_1").state) == 450.0


async def test_manual_flow(hass: HomeAssistant) -> None:
    hass.states.async_set("sensor.x_status", "idle")
    hass.states.async_set("sensor.x_weight", "0")
    hass.states.async_set("sensor.x_tray", "PLA", {"type": "PLA", "color": "#000000FF", "empty": False})
    result = await hass.config_entries.flow.async_init(D, context={"source": config_entries.SOURCE_USER})
    assert result["step_id"] == "no_printer"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["step_id"] == "manual"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"print_status": "sensor.x_status", "print_weight": "sensor.x_weight"})
    assert result["errors"] == {"base": "no_trays"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"print_status": "sensor.x_status", "print_weight": "sensor.x_weight", "tray_1": "sensor.x_tray"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert hass.states.get("sensor.filament_slot_1") is not None


async def test_options_flow(hass: HomeAssistant, bambu) -> None:
    entry = await setup(hass, bambu)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"low_threshold": 300, "notify_targets": [], "persistent_notification": True, "auto_assign": False, "count_failed": True},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert hass.states.get("sensor.filament_low").attributes["limit_g"] == 300


async def test_panel_websocket_and_names(hass: HomeAssistant, bambu, hass_ws_client) -> None:
    await setup(hass, bambu)
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Čierna", "color": "#000000", "slot": "1"})
    assert "filament-organiser" in hass.data["frontend_panels"]
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": f"{D}/subscribe"})
    msg = await client.receive_json()
    assert msg["success"]
    msg = await client.receive_json()
    data = msg["event"]
    assert data["spools"][0]["tare_eff"] == 200
    assert data["slots"]["1"]["tray"]["type"] == "PLA"
    await svc(hass, "update_spool", {"spool": "A-CIE", "remaining_g": 333})
    msg = await client.receive_json()
    assert msg["event"]["spools"][0]["remaining_g"] == 333
    assert hass.states.get("sensor.filament_slot_1").attributes["friendly_name"] == "Bambu Auto Filament Organiser Slot 1"
    assert hass.states.get("sensor.filament_slot_ext").attributes["friendly_name"] == "Bambu Auto Filament Organiser External spool"


async def test_adding_spool_into_slot_clears_check(hass: HomeAssistant, bambu) -> None:
    await setup(hass, bambu)
    set_tray(hass, 1, "PLA", "#FFFFFFFF")
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.filament_slot_1_check").state == "on"
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Biela", "color": "#FFFFFF", "slot": "1"})
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.filament_slot_1_check").state == "off"


async def test_print_cost(hass: HomeAssistant, bambu) -> None:
    hass.config.currency = "EUR"
    hass.states.async_set("sensor.plug_energy", "10.0", {"unit_of_measurement": "kWh", "device_class": "energy"})
    await setup(hass, bambu, {"energy_price": 0.25, "printer_power": 120, "energy_sensor": "sensor.plug_energy"})
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 1000, "price": 20, "slot": "1"})

    hass.states.async_set(P + "stav_tlace", "running")
    hass.states.async_set(P + "vaha_tlace", "50", {"AMS 1 Tray 1": 50.0, "unit_of_measurement": "g"})
    hass.states.async_set(P + "priebeh_tlace", "10")
    await hass.async_block_till_done()
    live = hass.states.get("sensor.filament_print_cost")
    assert live.attributes["printing"] is True and live.attributes["material"] == 1.0
    assert live.attributes["unit_of_measurement"] == "EUR"

    hass.states.async_set("sensor.plug_energy", "10400", {"unit_of_measurement": "Wh"})  # 0.4 kWh used
    hass.states.async_set(P + "stav_tlace", "finish")
    await hass.async_block_till_done()
    cost = hass.states.get("sensor.filament_last_print").attributes["cost"]
    assert cost["material"] == 1.0 and cost["kwh"] == 0.4
    assert cost["energy"] == 0.1 and cost["total"] == 1.1 and cost["energy_source"] == "meter"
    state = hass.states.get("sensor.filament_print_cost")
    assert float(state.state) == 1.1 and state.attributes["printing"] is False


async def test_brands_and_old_codes(hass: HomeAssistant, bambu, hass_storage) -> None:
    hass_storage["bambu_filament_organiser"] = {
        "version": 1,
        "key": "bambu_filament_organiser",
        "data": {
            "spools": {
                "s1": {"id": "s1", "code": "A-CIE", "material": "PLA", "color_name": "Čierna", "brand": "Alzament", "remaining_g": 900, "net_g": 1000},
                "s2": {"id": "s2", "code": "A-CIE-2", "material": "PLA", "color_name": "Čierna", "brand": "Alzament", "remaining_g": 1000, "net_g": 1000},
            },
            "slots": {"1": "s2"},
            "prints": [{"id": "p1", "parts": [{"slot": "1", "spool_id": "s2", "code": "A-CIE-2", "grams": 5}], "total_g": 5}],
            "tares": {},
        },
    }
    await setup(hass, bambu)
    inv = await svc(hass, "get_inventory", {}, True)
    codes = {s["id"]: s["code"] for s in inv["spools"]}
    assert codes == {"s1": "A-CIE-ALZ", "s2": "A-CIE-ALZ-2"}
    assert inv["prints"][0]["parts"][0]["code"] == "A-CIE-ALZ-2"
    # the code on the old label still finds the spool
    await svc(hass, "assign_slot", {"slot": "2", "spool": "A-CIE"})
    await hass.async_block_till_done()
    assert hass.states.get("sensor.filament_slot_2").attributes["code"] == "A-CIE-ALZ"

    res = await svc(hass, "set_brand", {"brand": "Moja Firma", "tare_g": 180}, True)
    assert res == {"brand": "Moja Firma", "abbreviation": "MF"}
    spool = (await svc(hass, "add_spool", {"brand": "Moja Firma", "material": "PETG", "color_name": "Modrá", "color": "#0000FF"}, True))["spool"]
    assert spool["code"] == "G-MOD-MF"
    import pytest
    from homeassistant.exceptions import ServiceValidationError

    with pytest.raises(ServiceValidationError):
        await svc(hass, "set_brand", {"brand": "Iná", "abbreviation": "BL"})


async def test_check_before_print_and_month(hass: HomeAssistant, bambu) -> None:
    calls, events = [], []

    async def fake_notify(call):
        calls.append(call.data)

    hass.services.async_register("notify", "mobile_app_iphone", fake_notify)
    hass.bus.async_listen("bambu_filament_organiser_not_enough_filament", lambda e: events.append(e.data))
    await setup(hass, bambu, {"notify_targets": ["mobile_app_iphone"]})
    await svc(hass, "add_spool", {"brand": "Sunlu", "material": "PLA", "color_name": "Biela", "color": "#FFFFFF", "remaining_g": 30, "price": 15, "slot": "2"})
    hass.states.async_set(P + "stav_tlace", "running")
    hass.states.async_set(P + "vaha_tlace", "45", {"AMS 1 Tray 2": 45})
    await hass.async_block_till_done()
    assert events and events[0]["slots"] == [{"slot": "2", "needed_g": 45.0, "left_g": 30.0}]
    assert any("15 g" in c["message"] and "A-BIE-SUN" in c["message"] for c in calls)
    n = len(calls)
    hass.states.async_set(P + "priebeh_tlace", "50")
    await hass.async_block_till_done()
    assert len(calls) == n  # only once per print

    hass.states.async_set(P + "stav_tlace", "finish")
    await hass.async_block_till_done()
    month = hass.states.get("sensor.filament_month_usage")
    assert float(month.state) == 45 and month.attributes["prints"] == 1
    assert float(hass.states.get("sensor.filament_month_cost").state) >= 0.67
    await svc(hass, "revert_print")
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.filament_month_usage").state) == 0


async def test_import_spools(hass: HomeAssistant, bambu) -> None:
    await setup(hass, bambu)
    first = await svc(hass, "add_spool", {"brand": "Bambu Lab", "material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 500}, True)
    res = await svc(
        hass,
        "import_spools",
        {
            "spools": [
                {"code": first["spool"]["code"], "remaining_g": "321", "location": "Regál"},
                {"brand": "Polymaker", "material": "PETG", "color_name": "Modrá", "color": "#0000ff", "remaining_g": "1000", "price": "22.5", "empty": "nie"},
                {"material": "PLA", "remaining_g": "-5"},
                {"note": "prázdny riadok"},
            ]
        },
        True,
    )
    assert (res["added"], res["updated"], res["skipped"], len(res["errors"])) == (1, 1, 1, 1)
    inv = await svc(hass, "get_inventory", {}, True)
    by_code = {s["code"]: s for s in inv["spools"]}
    assert by_code["A-CIE-BL"]["remaining_g"] == 321 and by_code["A-CIE-BL"]["location"] == "Regál"
    assert by_code["G-MOD-POL"]["price"] == 22.5 and by_code["G-MOD-POL"]["empty"] is False


async def test_brand_change_code_printer_name_and_materials(hass: HomeAssistant, bambu) -> None:
    from homeassistant.helpers import device_registry as dr

    entry = await setup(hass, bambu)
    orange = (await svc(hass, "add_spool", {"material": "PLA", "color_name": "Oranžová", "color": "#FF8800"}, True))["spool"]
    assert orange["code"] == "A-ORA"
    # picking a brand turns an automatic code into one with the brand, the old code still finds the spool
    await svc(hass, "update_spool", {"spool": "A-ORA", "brand": "Alzament", "code": "A-ORA"})
    inv = await svc(hass, "get_inventory", {}, True)
    sp = next(s for s in inv["spools"] if s["id"] == orange["id"])
    assert sp["code"] == "A-ORA-ALZ" and sp["old_codes"] == ["A-ORA"]
    await svc(hass, "assign_slot", {"slot": "2", "spool": "A-ORA"})
    await hass.async_block_till_done()
    assert hass.states.get("sensor.filament_slot_2").attributes["code"] == "A-ORA-ALZ"
    # a hand made code stays
    own = (await svc(hass, "add_spool", {"code": "MOJA-1", "material": "PLA", "color_name": "Modrá", "color": "#0000FF"}, True))["spool"]
    await svc(hass, "update_spool", {"spool": "MOJA-1", "brand": "Sunlu"})
    inv = await svc(hass, "get_inventory", {}, True)
    assert next(s for s in inv["spools"] if s["id"] == own["id"])["code"] == "MOJA-1"

    # technical materials and a material of your own
    pa = (await svc(hass, "add_spool", {"brand": "Bambu Lab", "material": "PA6-CF", "color_name": "Čierna", "color": "#000000"}, True))["spool"]
    assert pa["code"] == "N6K-CIE-BL"
    res = await svc(hass, "set_material", {"material": "PEBA"}, True)
    assert res == {"material": "PEBA", "code_prefix": "PEB"}
    peba = (await svc(hass, "add_spool", {"brand": "Bambu Lab", "material": "PEBA", "color_name": "Biela", "color": "#FFFFFF"}, True))["spool"]
    assert peba["code"] == "PEB-BIE-BL"
    import pytest
    from homeassistant.exceptions import ServiceValidationError

    with pytest.raises(ServiceValidationError):
        await svc(hass, "set_material", {"material": "PETG"})
    with pytest.raises(ServiceValidationError):
        await svc(hass, "set_material", {"material": "Moje", "code_prefix": "AP"})  # PLA+ uses AP
    mats = entry.runtime_data.materials()
    assert {"name": "PEBA", "prefix": "PEB", "group": "own"} in mats
    assert {"name": "PEEK", "prefix": "K", "group": "hot"} in mats
    await svc(hass, "set_material", {"material": "PEBA", "remove": True}, True)
    assert not any(m["name"] == "PEBA" for m in entry.runtime_data.materials())

    # the card shows the printer model instead of a serial number
    hass.config_entries.async_update_entry(entry, data={**entry.data, "printer_name": "03919C431400319"})
    dev = dr.async_get(hass)
    printer = next(d for d in dev.devices.values() if d.name == "A1_03919C431400319")
    dev.async_update_device(printer.id, manufacturer="Bambu Lab", model="A1")
    assert entry.runtime_data.printer_name == "Bambu Lab A1"
    dev.async_update_device(printer.id, name_by_user="Dielňa")
    assert entry.runtime_data.printer_name == "Dielňa"


async def test_discovery_big_printers(hass: HomeAssistant) -> None:
    """Two AMS, an AMS HT, an AMS 3H rack and two external spools are numbered like the printer."""
    from homeassistant.helpers import device_registry as dr, entity_registry as er

    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.bambu_filament_organiser.discovery import discover, rack_number

    serial = "0948BB540200427"
    entry = MockConfigEntry(domain="bambu_lab", title="H3C", data={"serial": serial, "device_type": "H3C"})
    entry.add_to_hass(hass)
    ent, dev = er.async_get(hass), dr.async_get(hass)
    printer = dev.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("bambu_lab", serial)}, name=f"H3C_{serial}")
    for key in ("print_status", "print_weight"):
        ent.async_get_or_create("sensor", "bambu_lab", f"{serial}_{key}", config_entry=entry, device_id=printer.id)
    units = [("AMSB", "AMS_2", 4), ("AMSA", "AMS_1", 4), ("HT01", "AMS_128", 1), ("RACK", "AMS_3H", 9)]
    for ams_serial, suffix, count in units:
        d = dev.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("bambu_lab", ams_serial)}, name=f"H3C_{serial}_{suffix}")
        for n in range(1, count + 1):
            ent.async_get_or_create("sensor", "bambu_lab", f"H3C_{serial}_AMS_{ams_serial}_tray_{n}", config_entry=entry, device_id=d.id)
    for suffix in ("", "2"):
        ent.async_get_or_create("sensor", "bambu_lab", f"H3C_{serial}_ExternalSpool{suffix}_external_spool", config_entry=entry)
    found = discover(hass, entry.entry_id, serial)
    trays = {k[5:]: v for k, v in found.items() if k.startswith("tray:")}
    assert {"1", "4", "2-1", "2-4", "ht1", "3-1", "3-9", "ext", "ext2"} <= set(trays)
    assert len(trays) == 4 + 4 + 1 + 9 + 2
    assert rack_number(hass, trays) == 3


async def test_nfc_qr_label_asks_for_slot(hass: HomeAssistant, bambu) -> None:
    from homeassistant.helpers import device_registry as dr
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    calls = []

    async def fake_notify(call):
        calls.append(call.data)

    hass.services.async_register("notify", "mobile_app_pixel_8", fake_notify)
    entry = await setup(hass, bambu)
    phone_entry = MockConfigEntry(domain="mobile_app")
    phone_entry.add_to_hass(hass)
    phone = dr.async_get(hass).async_get_or_create(config_entry_id=phone_entry.entry_id, identifiers={("mobile_app", "p8")}, name="Pixel 8")
    # empty slot 4 in the AMS, a PETG spool from the shelf
    await svc(hass, "add_spool", {"material": "PETG", "color_name": "Modrá", "color": "#0000FF", "remaining_g": 900})
    mgr = entry.runtime_data
    spool = next(s for s in mgr.spools() if s["material"] == "PETG")
    hass.bus.async_fire("tag_scanned", {"tag_id": f"bfo-{spool['id']}", "device_id": phone.id})
    await hass.async_block_till_done()
    assert len(calls) == 1
    actions = calls[0]["data"]["actions"]
    assert 1 < len(actions) <= 6
    # slot 3 reports PETG and is free, so it comes first; the empty slot 4 next
    assert actions[0]["action"] == f"BFO|{spool['id']}|3|{entry.entry_id}"
    assert actions[1]["action"] == f"BFO|{spool['id']}|4|{entry.entry_id}"
    hass.bus.async_fire("mobile_app_notification_action", {"action": actions[0]["action"]})
    await hass.async_block_till_done()
    assert mgr.slot_of(spool["id"]) == "3"
    assert hass.states.get("select.filament_slot_3_spool").state != "unknown"
    # scan again: now it can be taken out; a code works as tag too
    hass.bus.async_fire("tag_scanned", {"tag_id": spool["code"], "device_id": phone.id})
    await hass.async_block_till_done()
    out = calls[1]["data"]["actions"][-1]["action"]
    assert out == f"BFO|{spool['id']}|-"
    hass.bus.async_fire("mobile_app_notification_action", {"action": out})
    await hass.async_block_till_done()
    assert mgr.slot_of(spool["id"]) is None
    # unknown tags are ignored
    hass.bus.async_fire("tag_scanned", {"tag_id": "something-else", "device_id": phone.id})
    await hass.async_block_till_done()
    assert len(calls) == 2


async def test_manual_pick_is_remembered(hass: HomeAssistant, bambu) -> None:
    entry = await setup(hass, bambu)
    mgr = entry.runtime_data
    # two black PLA spools; the user picks the fuller one by hand in slot 1
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 300})
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 900})
    full = next(s for s in mgr.spools() if s["remaining_g"] == 900)
    await svc(hass, "assign_slot", {"slot": "1", "spool": full["code"]})
    assert full["ams_color"] == "#000000"
    # it is taken out and put back: paired exactly to the remembered spool, not the emptier one
    await svc(hass, "assign_slot", {"slot": "1"})
    set_tray(hass, 1, "", "#00000000", empty=True)
    await hass.async_block_till_done()
    set_tray(hass, 1, "PLA", "#000000FF")
    await hass.async_block_till_done()
    assert mgr.data["slots"].get("1") == full["id"]


async def test_filament_manager_import(hass: HomeAssistant, bambu) -> None:
    from homeassistant.exceptions import ServiceValidationError
    from homeassistant.helpers import entity_registry as er

    import pytest

    entry = await setup(hass, bambu)
    mgr = entry.runtime_data
    with pytest.raises(ServiceValidationError):
        await svc(hass, "filament_manager_preview", response=True)
    er.async_get(hass).async_get_or_create(
        "sensor", "bambu_lab", "filament_inventory_me_filament_inventory", config_entry=bambu, suggested_object_id="filament_inventory"
    )
    await svc(hass, "add_spool", {"brand": "Bambu Lab", "material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 640})
    ours = next(iter(mgr.spools()))
    fm = [
        {"id": "f1", "vendor": "Bambu Lab", "name": "PLA Basic", "type": "PLA", "color": "000000FF", "remaining_g": 500, "total_g": 1000, "rfid": ""},
        {"id": "f2", "vendor": "Bambu Lab", "name": "PETG HF", "type": "PETG", "color": "#2850E0FF", "remaining_g": 1000, "total_g": 1000, "rfid": "ABC123"},
    ]
    hass.states.async_set("sensor.filament_inventory", "2", {"spools": fm})
    plan = await svc(hass, "filament_manager_preview", response=True)
    assert [r["fm_id"] for r in plan["add"]] == ["f2"]
    assert [r["spool_id"] for r in plan["same"]] == [ours["id"]]
    assert [r["fm_id"] for r in plan["diff"]] == ["f1"]
    # import: the new one is added, the same one is only linked and keeps our grams
    res = await svc(hass, "filament_manager_import", {"add": ["f2"], "link": {"f1": ours["id"]}}, response=True)
    assert res == {"added": 1, "linked": 1, "diff": 1}
    assert mgr.find(ours["id"])["remaining_g"] == 640
    new = next(s for s in mgr.spools() if s.get("fm_id") == "f2")
    assert new["material"] == "PETG HF" and new["finish"] == "" and new["remaining_g"] == 1000 and new["brand"] == "Bambu Lab"
    # a second preview has nothing new
    plan = await svc(hass, "filament_manager_preview", response=True)
    assert plan["add"] == [] and plan["same"] == [] and len(plan["linked"]) == 2 and plan["can_undo"]
    # undo removes what was added and the link, our spool stays
    res = await svc(hass, "filament_manager_undo", response=True)
    assert res == {"removed": 1, "kept": 0, "unlinked": 1}
    assert len(mgr.spools()) == 1 and not mgr.find(ours["id"]).get("fm_id")
    with pytest.raises(ServiceValidationError):
        await svc(hass, "filament_manager_undo")


async def test_two_printers_share_the_inventory(hass: HomeAssistant, bambu) -> None:
    from homeassistant.helpers import device_registry as dr, entity_registry as er

    from pytest_homeassistant_custom_component.common import MockConfigEntry

    first = await setup(hass, bambu)
    # a second printer: P1S with one AMS
    serial, q = "01P00A391800123", "sensor.p1s_01p00a391800123_"
    entry = MockConfigEntry(domain="bambu_lab", title="P1S", data={"serial": serial, "device_type": "P1S"})
    entry.add_to_hass(hass)
    ent, dev = er.async_get(hass), dr.async_get(hass)
    printer = dev.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("bambu_lab", serial)}, name=f"P1S_{serial}", model="P1S", manufacturer="Bambu Lab")
    ams = dev.async_get_or_create(config_entry_id=entry.entry_id, identifiers={("bambu_lab", "AMS0002")}, name=f"P1S_{serial}_AMS_1", via_device=("bambu_lab", serial))
    for key in ("print_status", "print_weight", "print_progress", "subtask_name", "active_tray"):
        ent.async_get_or_create("sensor", "bambu_lab", f"{serial}_{key}", config_entry=entry, device_id=printer.id, suggested_object_id=f"p1s_{serial.lower()}_{key}")
    for n in range(1, 5):
        ent.async_get_or_create("sensor", "bambu_lab", f"P1S_{serial}_AMS_AMS0002_tray_{n}", config_entry=entry, device_id=ams.id, suggested_object_id=f"p1s_{serial.lower()}_ams_1_tray_{n}")
        hass.states.async_set(q + f"ams_1_tray_{n}", "Generic PLA", {"type": "PLA", "color": "#000000FF", "empty": False, "active": False, "remain": 100})
    hass.states.async_set(q + "print_status", "idle")
    hass.states.async_set(q + "print_weight", "0")
    hass.states.async_set(q + "print_progress", "0")

    # the flow offers only the printer that is not set up yet
    result = await hass.config_entries.flow.async_init(D, context={"source": config_entries.SOURCE_USER})
    assert result["step_id"] == "confirm" and result["description_placeholders"]["printer"].startswith("P1S")
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"use_found": True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    second = result["result"]
    await hass.async_block_till_done()
    a, b = first.runtime_data, second.runtime_data
    assert a.is_primary and not b.is_primary and b.prefix == "p1s"
    # entities of the second printer carry its name; the inventory sensors exist once
    assert hass.states.get("sensor.filament_p1s_slot_1") is not None
    assert hass.states.get("sensor.filament_slot_1") is not None
    assert hass.states.get("sensor.filament_p1s_stock") is None

    # one shared inventory; a spool moved to the other printer leaves the first one
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 800, "slot": "1"})
    spool = next(iter(a.spools()))
    assert b.find(spool["code"]) is spool
    assert a.slot_of(spool["id"]) == "1"
    await svc(hass, "assign_slot", {"slot": "2", "spool": spool["code"], "printer": "P1S"})
    assert a.slot_of(spool["id"]) is None and b.slot_of(spool["id"]) == "2"
    # a print on the second printer counts down the shared spool
    hass.states.async_set(q + "print_status", "running")
    hass.states.async_set(q + "print_weight", "30", {"AMS 1 Tray 2": 30})
    await hass.async_block_till_done()
    hass.states.async_set(q + "print_status", "finish")
    await hass.async_block_till_done()
    assert a.find(spool["id"])["remaining_g"] == 770
    assert b.data["print_count"] == 1 and a.data["print_count"] == 0
    hass.states.async_set(q + "print_status", "idle")
    # both printers print at the same time, each counts down only its own spools
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Biela", "color": "#FFFFFF", "remaining_g": 500, "slot": "2"})
    white = next(s for s in a.spools() if s["color_name"] == "Biela")
    hass.states.async_set(P + "stav_tlace", "running")
    hass.states.async_set(P + "vaha_tlace", "12", {"AMS 1 Tray 2": 12})
    hass.states.async_set(q + "print_status", "running")
    hass.states.async_set(q + "print_weight", "50", {"AMS 1 Tray 2": 50})
    await hass.async_block_till_done()
    assert a.data["job"] is not None and b.data["job"] is not None
    hass.states.async_set(q + "print_progress", "40")
    hass.states.async_set(q + "print_status", "failed")  # the P1S print fails at 40 %
    hass.states.async_set(P + "priebeh_tlace", "100")
    hass.states.async_set(P + "stav_tlace", "finish")
    await hass.async_block_till_done()
    assert a.find(white["id"])["remaining_g"] == 488  # A1: 12 g from its slot 2
    assert a.find(spool["id"])["remaining_g"] == 750  # P1S: 40 % of 50 g from its slot 2
    assert a.data["print_count"] == 1 and b.data["print_count"] == 2
    # the panel sees both printers
    snap = a.snapshot_for_panel()
    assert [p["name"] for p in snap["printers"]] == [a.printer_name, "P1S"]
    assert next(s for s in snap["spools"] if s["id"] == spool["id"])["elsewhere"].startswith("P1S")
    # unknown printer in an action
    import pytest
    from homeassistant.exceptions import ServiceValidationError

    with pytest.raises(ServiceValidationError):
        await svc(hass, "assign_slot", {"slot": "1", "printer": "X9"})
    # unloading one printer keeps the other working
    await hass.config_entries.async_unload(second.entry_id)
    await svc(hass, "assign_slot", {"slot": "1", "spool": spool["code"]})
    assert a.slot_of(spool["id"]) == "1"


async def test_multicolour_spool(hass: HomeAssistant, bambu) -> None:
    await setup(hass, bambu)
    sp = (await svc(hass, "add_spool", {"material": "PLA Silk", "color_name": "Zlatá strieborná", "color": "#D4A640", "finish": "dual", "colors": "#c8ccd2"}, True))["spool"]
    assert sp["finish"] == "dual" and sp["colors"] == "#C8CCD2"
    up = (await svc(hass, "update_spool", {"spool": sp["id"], "finish": "gradient", "colors": ["#ff6a2b", "#b0207a"]}, True))["spool"]
    assert up["finish"] == "gradient" and up["colors"] == "#FF6A2B,#B0207A"
    st = (await svc(hass, "add_spool", {"material": "PLA", "color_name": "Kameň", "finish": "stone"}, True))["spool"]
    assert st["finish"] == "stone"


async def test_price_entity_running_cost_and_stats(hass: HomeAssistant, bambu) -> None:
    hass.config.currency = "EUR"
    hass.states.async_set("sensor.plug_energy", "10.0", {"unit_of_measurement": "kWh", "device_class": "energy"})
    hass.states.async_set("sensor.tempo_price", "0.20", {"unit_of_measurement": "EUR/kWh"})
    entry = await setup(hass, bambu, {"energy_price": 0.25, "energy_sensor": "sensor.plug_energy", "energy_price_entity": "sensor.tempo_price"})
    mgr = entry.runtime_data
    await svc(hass, "add_spool", {"brand": "Sunlu", "material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 1000, "price": 20, "slot": "1"})
    hass.states.async_set(P + "stav_tlace", "running")
    hass.states.async_set(P + "vaha_tlace", "50", {"AMS 1 Tray 1": 50.0, "unit_of_measurement": "g"})
    await hass.async_block_till_done()
    # 0.2 kWh at 0.20, then the tariff changes: 0.2 kWh at 500 EUR/MWh = 0.50 per kWh
    hass.states.async_set("sensor.plug_energy", "10.2", {"unit_of_measurement": "kWh"})
    mgr._energy_tick()
    hass.states.async_set("sensor.tempo_price", "500", {"unit_of_measurement": "EUR/MWh"})
    hass.states.async_set("sensor.plug_energy", "10.4", {"unit_of_measurement": "kWh"})
    hass.states.async_set(P + "stav_tlace", "finish")
    await hass.async_block_till_done()
    cost = hass.states.get("sensor.filament_last_print").attributes["cost"]
    assert cost["energy"] == 0.14 and cost["energy_price_avg"] == 0.35 and cost["energy_price_source"] == "entity"
    attrs = hass.states.get("sensor.filament_print_cost").attributes
    assert attrs["energy_price_source"] == "entity"
    month = mgr.data["months"][mgr._month()]
    assert month["mat"] == {"PLA": [50.0, 1.0]} and month["brand"] == {"Sunlu": [50.0, 1.0]}
    # without a number the fixed price is used
    hass.states.async_set("sensor.tempo_price", "unavailable")
    assert mgr.price_now() == (0.25, "fixed")


async def test_drying_and_humidity(hass: HomeAssistant, bambu) -> None:
    hass.states.async_set("sensor.box_humidity", "30", {"unit_of_measurement": "%", "device_class": "humidity"})
    entry = await setup(hass, bambu, {"dry_days": 30, "humidity_sensor": "sensor.box_humidity", "humidity_max": 40})
    mgr = entry.runtime_data
    sp = (await svc(hass, "add_spool", {"material": "PETG", "color_name": "Biela", "dried": "2020-01-01", "slot": "1"}, True))["spool"]
    assert sp["dried"] == "2020-01-01"
    assert [s for s, _sp, _d in mgr.dry_due()] == ["1"]
    mgr._check_dry()
    assert f"{D}_dry" in notes(hass)
    notes(hass).pop(f"{D}_dry")
    mgr._check_dry()  # once per drying
    assert f"{D}_dry" not in notes(hass)
    hass.states.async_set("sensor.box_humidity", "55", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    assert f"{D}_humidity" in notes(hass)
    assert mgr.snapshot_for_panel()["humidity"] == {"value": 55.0, "max": 40.0, "high": True}


async def test_filament_manager_daily_offer(hass: HomeAssistant, bambu) -> None:
    from homeassistant.helpers import entity_registry as er

    entry = await setup(hass, bambu, {"fm_daily": True})
    mgr = entry.runtime_data
    er.async_get(hass).async_get_or_create(
        "sensor", "bambu_lab", "filament_inventory_me_filament_inventory", config_entry=bambu, suggested_object_id="filament_inventory"
    )
    fm = [{"id": "f2", "vendor": "Bambu Lab", "name": "PETG HF", "type": "PETG", "color": "#2850E0FF", "remaining_g": 1000, "total_g": 1000, "rfid": ""}]
    hass.states.async_set("sensor.filament_inventory", "1", {"spools": fm})
    await mgr.inv._fm_daily()
    assert f"{D}_fm_new" in notes(hass) and not mgr.spools()
    hass.bus.async_fire("mobile_app_notification_action", {"action": "BFOFM|add"})
    await hass.async_block_till_done()
    assert [s["fm_id"] for s in mgr.spools()] == ["f2"]
    notes(hass).pop(f"{D}_fm_new")
    await mgr.inv._fm_daily()  # nothing new
    assert f"{D}_fm_new" not in notes(hass)

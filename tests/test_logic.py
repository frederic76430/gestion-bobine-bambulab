"""Unit tests of the pure logic."""

from custom_components.bambu_filament_organiser import logic


def test_slots():
    assert logic.slot_from_weight_key("AMS 1 Tray 3") == "3"
    assert logic.slot_from_weight_key("AMS 2 Tray 1") == "2-1"
    assert logic.slot_from_weight_key("External Spool") == "ext"
    assert logic.slot_from_weight_key("External Spool 2") == "ext2"
    assert logic.slot_from_weight_key("unit_of_measurement") is None
    assert logic.slot_from_mapping({"ams": 0, "tray": 2}) == "3"
    assert logic.slot_from_mapping({"ams": 254, "tray": 0}) == "ext"
    assert logic.slot_from_mapping(5) == "2-2"
    assert logic.slot_from_mapping(None) is None


def test_split():
    assert logic.split_print(30, {"1": 20, "2": 10}, None, None, 0.5) == {"1": 10.0, "2": 5.0}
    assert logic.split_print(30, {}, [{"ams": 0, "tray": 1}, None], None, 1) == {"2": 30.0}
    assert logic.split_print(30, {}, [0, 1], ["3"], 1) == {"3": 30.0}
    assert logic.split_print(30, {}, [0, 1], ["1", "2"], 1) == {"unassigned": 30.0}
    assert logic.split_by_swaps(100, [{"progress": 30, "old": "a", "new": "b"}], "b") == [("a", 30.0), ("b", 70.0)]


def test_codes():
    spools = []
    s1 = {"id": "1", "material": "PLA", "color_name": "Čierna"}
    s1["code"] = logic.next_code(s1, spools)
    spools.append(s1)
    assert s1["code"] == "A-CIE"
    s2 = {"id": "2", "material": "PLA", "color_name": "Čierna"}
    assert logic.next_code(s2, spools) == "A-CIE-2"
    assert logic.next_code({"material": "PETG", "color_name": "Tmavo modrá"}, spools) == "G-TMO"
    assert logic.next_code({"material": "PLA Matte", "color_name": "Sivá"}, spools) == "AM-SIV"
    assert logic.next_code({"material": "PLA+", "color_name": "Oranžová"}, spools) == "AP-ORA"


def test_low_and_match():
    spools = [
        {"id": "a", "material": "PLA", "color_name": "Biela", "color": "#FFFFFF", "remaining_g": 120},
        {"id": "b", "material": "PLA", "color_name": "Biela", "color": "#FFFFFF", "remaining_g": 60},
        {"id": "c", "material": "PLA", "color_name": "Čierna", "color": "#000000", "remaining_g": 900},
    ]
    low = logic.low_groups(spools, 200)
    assert len(low) == 1 and low[0]["total_g"] == 180
    assert logic.tray_matches(spools[0], "PLA", "#FAFAFAFF")
    assert not logic.tray_matches(spools[0], "PETG", "#FFFFFFFF")
    cands = logic.candidates(spools, "PLA", "#FFFFFF", set())
    assert [c["id"] for c in cands][:2] in (["b", "a"], ["a", "b"])
    assert logic.pick_auto(cands, "#FFFFFF")["id"] == "b"  # open spool with less first
    assert logic.guess_color_name("#FF0000", "sk") == "Červená"


def test_cost():
    from custom_components.bambu_filament_organiser import logic

    a = {"material": "PLA", "price": 20, "net_g": 1000}
    b = {"material": "PLA"}  # no price: average of PLA
    c = {"material": "PETG", "price": 30, "net_g": 1000}
    total, guessed, each = logic.material_cost([(a, 10), (b, 10), (None, 10)], [a, b, c])
    assert each == [0.2, 0.2, 0.25] and guessed and round(total, 2) == 0.65
    assert logic.to_kwh("1500", "Wh") == 1.5 and logic.to_hours("90", "min") == 1.5
    used, whole, src = logic.energy_use(0, 3600, 100, None, None, 2)
    assert (round(used, 3), round(whole, 3), src) == (0.1, 0.3, "estimate")
    used, whole, src = logic.energy_use(0, 3600, 100, 5.0, 5.2, 1)
    assert (round(used, 3), round(whole, 3), src) == (0.2, 0.4, "meter")


def test_brand_codes_and_migration():
    spools = []
    a = {"id": "a", "material": "PLA", "color_name": "Čierna", "brand": "Alzament"}
    a["code"] = logic.next_code(a, spools)
    spools.append(a)
    assert a["code"] == "A-CIE-ALZ"
    b = {"id": "b", "material": "PLA", "color_name": "Čierna", "brand": "Alzament"}
    assert logic.next_code(b, spools) == "A-CIE-ALZ-2"
    assert logic.next_code({"material": "PLA", "color_name": "Čierna", "brand": "Bambu Lab"}, spools) == "A-CIE-BL"
    assert logic.next_code({"material": "PLA", "color_name": "Čierna", "brand": "Moja Firma"}, spools) == "A-CIE-MF"
    assert logic.next_code({"material": "PLA", "color_name": "Čierna", "brand": "Moja"}, spools, custom={"moja": "MJ"}) == "A-CIE-MJ"
    assert logic.next_code({"material": "PLA", "color_name": "Čierna"}, spools) == "A-CIE"
    assert logic.valid_abbr("ps-p") == "PSP" and logic.valid_abbr("123") is None and logic.valid_abbr("ABCDE") is None

    old = [
        {"id": "1", "code": "A-CIE", "material": "PLA", "color_name": "Čierna", "brand": "Alzament"},
        {"id": "2", "code": "A-CIE-2", "material": "PLA", "color_name": "Čierna", "brand": "Alzament"},
        {"id": "3", "code": "A-CIE-3", "material": "PLA", "color_name": "Čierna", "brand": "Sunlu"},
        {"id": "4", "code": "A-OLI", "material": "PLA", "color_name": "Olivovo zelená", "brand": "Professional LAB"},
        {"id": "5", "code": "A-OLI2", "material": "PLA", "color_name": "Olive Green", "brand": "Sunlu"},
        {"id": "6", "code": "A-ORA", "material": "PLA", "color_name": "Oranžová", "brand": ""},
        {"id": "7", "code": "MOJ-1X", "material": "PLA", "color_name": "Biela", "brand": "Sunlu"},
    ]
    new = {sp["id"]: code for sp, code in logic.migrate_codes(old)}
    assert new == {"1": "A-CIE-ALZ", "2": "A-CIE-ALZ-2", "3": "A-CIE-SUN", "4": "A-OLI-PLB", "5": "A-OLI-SUN", "7": "MOJ-1X-SUN"}


def test_technical_material_codes() -> None:
    from custom_components.bambu_filament_organiser.const import MATERIALS

    prefixes = [logic.code_prefix(m, "") for m in MATERIALS]
    assert len(prefixes) == len(set(prefixes))
    assert logic.code_prefix("PA6-GF", "") == "N6F"
    assert logic.code_prefix("PC-ABS", "") == "CB"
    assert logic.code_prefix("PLA", "galaxy") == "AG"
    assert logic.code_prefix("PEBA", "", {"peba": "PEB"}) == "PEB"
    assert logic.is_auto_code("A-ORA", {"material": "PLA", "color_name": "Oranžová"}, "")
    assert logic.is_auto_code("A-ORA2-ALZ-3", {"material": "PLA", "color_name": "Oranžová"}, "ALZ")
    assert not logic.is_auto_code("MOJA-1", {"material": "PLA", "color_name": "Modrá"}, "")
    assert logic.material_prefix_auto("PEBA", logic.builtin_prefixes()) == "PEB"


def test_chinese_japanese_russian_colour_codes() -> None:
    import json
    from pathlib import Path

    from custom_components.bambu_filament_organiser import messages

    assert logic.color_abbr("黑色") == "BLA"
    assert logic.color_abbr("浅红色") == "LRE"
    assert logic.color_abbr("赤") == "RED"
    assert logic.color_abbr("ライトグレー") == "LGR"
    assert logic.color_abbr("Чёрный") == "BLA"
    assert logic.color_abbr("Black") == "BLA"
    assert logic.guess_color_name("#ff8080", "zh-Hans") == "浅红色"
    assert logic.guess_color_name("#ff8080", "ja") == "明るい赤"
    assert logic.next_code({"material": "PLA", "color_name": "黑色", "brand": "Bambu Lab"}, []).startswith("A-BLA")
    assert messages.text("zh-Hans", "slot", n=2) == "槽位 2"
    assert messages.text("ja", "ext") == "外部スプール"
    for lang in ("zh", "ja"):
        assert set(messages.MESSAGES[lang]) == set(messages.MESSAGES["en"])
    folder = Path(__file__).parent.parent / "custom_components" / "bambu_filament_organiser" / "translations"
    en = json.loads((folder / "en.json").read_text(encoding="utf-8"))

    def keys(d, p=""):
        out = set()
        for k, v in d.items():
            out.add(p + k)
            if isinstance(v, dict):
                out |= keys(v, p + k + ".")
        return out

    for lang in ("zh-Hans", "ja"):
        assert keys(json.loads((folder / f"{lang}.json").read_text(encoding="utf-8"))) == keys(en)


def test_units_ht_rack_and_second_external_spool() -> None:
    slots = {"1", "2-1", "ht1", "ext", "ext2"}
    assert logic.slot_from_unit(0, 2, slots) == "3"
    assert logic.slot_from_unit(1, 0, slots) == "2-1"
    assert logic.slot_from_unit(128, 0, slots) == "ht1"
    assert logic.slot_from_unit(255, 0, slots) == "ext"
    assert logic.slot_from_unit(254, 0, slots) == "ext2"
    assert logic.slot_from_unit(254, 0, {"1", "ext"}) == "ext"  # single nozzle printers
    assert logic.slot_from_unit(32, 6, slots, rack=1) == "7"  # AMS 3H slot 7
    assert logic.slot_from_unit(32, 6, slots) is None
    assert logic.slot_from_mapping({"ams": 129, "tray": 0}) == "ht2"
    assert logic.slot_from_mapping(17) == "ht2"
    assert logic.slot_from_mapping(250, rack=2) == "2-6"
    assert logic.split_print(30, {}, [{"ams": 254, "tray": 0}], None, 1, slots) == {"ext2": 30.0}
    assert logic.weights_by_slot({"AMS HT 1": 5, "External Spool 2": 3, "AMS 4 Tray 4": 2}) == {"ht1": 5.0, "ext2": 3.0, "4-4": 2.0}


def test_rfid_and_exact_matches() -> None:
    assert logic.rfid_id("", "0000000000000000", "ab12") == "AB12"
    assert logic.rfid_id(None, "00000000") is None
    a = {"id": "a", "material": "PLA", "remaining_g": 500, "ams_color": logic.hex_color("#FF0000FF")}
    b = {"id": "b", "material": "PLA", "remaining_g": 200, "ams_color": logic.hex_color("#FF0000FF")}
    c = {"id": "c", "material": "PLA", "remaining_g": 900, "ams_tag": "AB12"}
    spools = [a, b, c]
    assert [s["id"] for s in logic.exact_matches(spools, "PLA", "#FF0000FF", None, set())] == ["b", "a"]
    assert [s["id"] for s in logic.exact_matches(spools, "PLA", "#FF0000FF", None, {"b"})] == ["a"]
    assert logic.exact_matches(spools, "PETG", "#FF0000FF", None, set()) == []
    assert logic.exact_matches(spools, "PLA", "#00FF00FF", "AB12", set()) == [c]
    assert logic.bambu_brand("Bambu PLA Basic") == "Bambu Lab" and logic.bambu_brand("Generic PLA") == ""


def test_filament_manager_spool_fields() -> None:
    f = logic.fm_spool({"vendor": "Bambu Lab", "name": "PLA Silk+", "type": "PLA", "color": "FFD700FF", "remaining_g": 420, "total_g": 1000})
    assert (f["material"], f["finish"], f["color"], f["remaining_g"]) == ("PLA", "silk", "#FFD700", 420)
    assert logic.fm_spool({"name": "PLA Matte", "type": "PLA"})["material"] == "PLA Matte"
    assert logic.fm_spool({"name": "PETG Translucent", "type": "PETG"})["finish"] == "clear"


def test_filament_manager_pairs_generic_spools_by_colour_and_weight() -> None:
    ours = [
        {"id": "o1", "brand": "Alzament", "material": "PLA", "color": "#F98C36", "remaining_g": 200},
        {"id": "o2", "brand": "Alzament", "material": "PLA", "color": "#F98C36", "remaining_g": 1000},
        {"id": "o3", "brand": "Sunlu", "material": "PLA", "color": "#FFFFFF", "remaining_g": 300},
    ]
    fm = [
        {"id": "f1", "vendor": "Generic", "type": "PLA", "name": "PLA", "color": "F98C36FF", "remaining_g": 1000},
        {"id": "f2", "vendor": "Generic", "type": "PLA", "name": "PLA", "color": "F98C36FF", "remaining_g": 200},
        {"id": "f3", "vendor": "Generic", "type": "PLA", "name": "PLA", "color": "FFFFFFFF", "remaining_g": 300},
        {"id": "f4", "vendor": "Generic", "type": "PLA", "name": "PLA", "color": "FFFFFFFF", "remaining_g": 1000},
        {"id": "f5", "vendor": "Generic", "type": "PETG", "name": "PETG", "color": "00FF00FF", "remaining_g": 1000},
    ]
    plan = logic.fm_plan(fm, ours)
    assert {r["fm_id"]: r["spool_id"] for r in plan["same"]} == {"f1": "o2", "f2": "o1", "f3": "o3"}
    assert plan["diff"] == []
    add = {r["fm_id"]: r for r in plan["add"]}
    assert set(add) == {"f4", "f5"} and add["f4"]["similar"] and not add["f5"]["similar"]
    assert add["f5"]["brand"] == ""


def test_extra_colors():
    assert logic.extra_colors("#d4a640, c8ccd2") == "#D4A640,#C8CCD2"
    assert logic.extra_colors(["#111111", "bad", "#222222", "#333333"]) == "#111111,#222222"
    assert logic.extra_colors(None) == ""


def test_price_units_and_running_cost():
    assert logic.to_per_kwh("120", "EUR/MWh") == 0.12
    assert logic.to_per_kwh("25", "ct/kWh") == 0.25
    assert logic.to_per_kwh("0.0002", "€/Wh") == 0.2
    assert logic.to_per_kwh("0.3", None) == 0.3
    assert logic.to_per_kwh("x", "EUR/kWh") is None
    acc = {}
    logic.price_slice(1.0, 0.1, acc)
    logic.price_slice(1.0, 0.3, acc)
    cost, avg = logic.energy_cost(2.0, 3.0, acc, 0.5)
    assert round(cost, 3) == 0.9 and round(avg, 3) == 0.3
    assert logic.energy_cost(1.0, 1.0, {}, 0.2) == (0.2, 0.2)

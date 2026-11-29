"""Sending spools to Bambu Studio (the Bambu cloud Filament Manager), with a fake cloud."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from custom_components.bambu_filament_organiser import logic
from custom_components.bambu_filament_organiser.bambu_cloud import CloudAuthError

from .conftest import P
from .test_integration import setup, svc

CLIENT = "custom_components.bambu_filament_organiser.bambu_sync.CloudClient"


class FakeCloud:
    """Keeps spools like the Filament Manager: create answers nothing, the list shows the new spool."""

    def __init__(self, region, token) -> None:
        self.region, self.token = region, token
        FakeCloud.last = self

    spools: list[dict] = []
    created: list[dict] = []
    updated: list[dict] = []
    fail_auth = False

    def get_spools(self):
        if FakeCloud.fail_auth:
            raise CloudAuthError("401")
        return [dict(s) for s in FakeCloud.spools]

    catalog = [
        {"filamentVendor": "Bambu Lab", "filamentType": "PLA", "filamentName": "PLA Basic", "filamentId": "GFA00"},
        {"filamentVendor": "Generic", "filamentType": "PLA", "filamentName": "Generic PLA", "filamentId": "GFL99"},
        {"filamentVendor": "Generic", "filamentType": "PETG", "filamentName": "Generic PETG", "filamentId": "GFG99"},
    ]

    def get_catalog(self):
        return FakeCloud.catalog

    def create_spool(self, payload):
        FakeCloud.created.append(payload)
        FakeCloud.spools.append({**payload, "id": 9000 + len(FakeCloud.spools), "color": payload["color"] + "FF"})

    def update_spool(self, payload):
        FakeCloud.updated.append(payload)

    mapped: list = []

    def slot_mappings_sync(self, dev_id, mappings):
        FakeCloud.mapped.append((dev_id, mappings))


@pytest.fixture
def cloud():
    FakeCloud.spools = [{"id": 1, "filamentVendor": "Bambu Lab", "filamentName": "PLA Basic", "color": "#FFFFFFFF"}]
    FakeCloud.created, FakeCloud.updated, FakeCloud.mapped, FakeCloud.fail_auth = [], [], [], False
    with patch(CLIENT, FakeCloud):
        yield FakeCloud


def _cloud_login(hass, bambu) -> None:
    hass.config_entries.async_update_entry(bambu, options={"region": "Europe", "auth_token": "tok"})


def test_payload() -> None:
    p = logic.cloud_payload(
        {"code": "A-CIE-BL", "brand": "Bambu Lab", "material": "PLA", "finish": "matte", "color_name": "Noir", "color": "#000000", "net_g": 1000, "remaining_g": 640.4}
    )
    assert p["filamentVendor"] == "Bambu Lab" and p["filamentType"] == "PLA" and p["filamentName"] == "PLA Matte"
    assert p["color"] == "#000000" and p["netWeight"] == 640 and p["totalNetWeight"] == 1000
    assert p["filamentId"] == "" and p["displayName"] == "A-CIE-BL Noir" and p["isSupport"] is False
    p = logic.cloud_payload({"material": "PLA+", "remaining_g": 0})
    assert p["filamentVendor"] == "Generic" and p["filamentType"] == "PLA" and p["netWeight"] == 0
    assert logic.cloud_payload({"material": "PVA"})["isSupport"] is True


async def test_export_links_and_never_twice(hass: HomeAssistant, bambu, cloud) -> None:
    _cloud_login(hass, bambu)
    await setup(hass, bambu)
    black = (await svc(hass, "add_spool", {"brand": "Bambu Lab", "material": "PLA", "color_name": "Noir", "color": "#000000", "remaining_g": 800}, True))["spool"]
    await svc(hass, "add_spool", {"brand": "Sunlu", "material": "PETG", "color_name": "Rouge", "color": "#FF0000", "remaining_g": 500})
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Vide", "color": "#00FF00", "remaining_g": 0, "empty": True})

    res = await svc(hass, "filament_manager_export", {}, True)
    assert res["linked"] == 2 and res["unlinked"] == [] and res["error"] is None
    assert cloud.last.token == "tok" and cloud.last.region == "Europe"
    assert [c["filamentName"] for c in cloud.created] == ["PETG", "PLA"]  # empty spool not sent
    # a slicer profile, or Bambu Studio does not offer the spool for AMS slots
    assert [c["filamentId"] for c in cloud.created] == ["GFG99", "GFA00"]

    inv = await svc(hass, "get_inventory", {}, True)
    sent = {s["id"]: s for s in inv["spools"]}
    assert sent[black["id"]]["fm_id"] == "9002"

    # second time: nothing left, nothing created
    res = await svc(hass, "filament_manager_export", {}, True)
    assert res["linked"] == 0 and len(cloud.created) == 2


async def test_export_needs_cloud_account(hass: HomeAssistant, bambu, cloud) -> None:
    await setup(hass, bambu)  # ha-bambulab in LAN mode: no token
    await svc(hass, "add_spool", {"material": "PLA", "color_name": "Noir", "color": "#000000"})
    with pytest.raises(ServiceValidationError) as err:
        await svc(hass, "filament_manager_export", {}, True)
    assert err.value.translation_key == "cloud_no_token"

    _cloud_login(hass, bambu)
    await hass.async_block_till_done()
    cloud.fail_auth = True
    with pytest.raises(ServiceValidationError) as err:
        await svc(hass, "filament_manager_export", {}, True)
    assert err.value.translation_key == "cloud_auth"


async def test_weights_follow_prints_when_enabled(hass: HomeAssistant, bambu, cloud) -> None:
    _cloud_login(hass, bambu)
    await setup(hass, bambu, {"fm_sync": True})
    await svc(hass, "add_spool", {"brand": "Bambu Lab", "material": "PLA", "color_name": "Noir", "color": "#000000", "remaining_g": 800, "slot": "1"})
    await svc(hass, "filament_manager_export", {}, True)
    assert cloud.updated == []

    hass.states.async_set(P + "stav_tlace", "running")
    hass.states.async_set(P + "vaha_tlace", "30", {"AMS 1 Tray 1": 30})
    await hass.async_block_till_done()
    hass.states.async_set(P + "stav_tlace", "finish")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert cloud.updated == [{"id": 9001, "filamentName": "PLA", "netWeight": 770}]


async def test_weights_not_sent_by_default(hass: HomeAssistant, bambu, cloud) -> None:
    _cloud_login(hass, bambu)
    await setup(hass, bambu)
    spool = (await svc(hass, "add_spool", {"material": "PLA", "color_name": "Noir", "color": "#000000", "remaining_g": 800}, True))["spool"]
    await svc(hass, "filament_manager_export", {}, True)
    await svc(hass, "update_spool", {"spool": spool["id"], "remaining_g": 500})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert cloud.updated == []


async def test_spools_sent_without_profile_get_one(hass: HomeAssistant, bambu, cloud) -> None:
    """Spools sent by the first 0.9.2 had no slicer profile: the next sync adds it, nothing else."""
    _cloud_login(hass, bambu)
    await setup(hass, bambu)
    await svc(hass, "add_spool", {"brand": "Sunlu", "material": "PETG", "color_name": "Rouge", "color": "#FF0000"})
    saved = cloud.catalog
    cloud.catalog = []  # catalog not readable: created without a profile
    await svc(hass, "filament_manager_export", {}, True)
    cloud.catalog = saved
    assert cloud.created[0]["filamentId"] == "" and cloud.updated == []

    res = await svc(hass, "filament_manager_export", {}, True)
    assert res["linked"] == 0 and res["profiles"] == 1 and len(cloud.created) == 1
    assert cloud.updated == [{"id": 9001, "filamentName": "PETG", "filamentId": "GFG99"}]


async def test_sync_archives_deleted_spools_and_fixes_weights(hass: HomeAssistant, bambu, cloud) -> None:
    """Deleted in Bambu Studio: archived here. Emptied or changed there: our weight wins."""
    _cloud_login(hass, bambu)
    await setup(hass, bambu)
    await svc(hass, "add_spool", {"brand": "Sunlu", "material": "PETG", "color_name": "Rouge", "color": "#FF0000", "remaining_g": 500})
    black = (await svc(hass, "add_spool", {"brand": "Bambu Lab", "material": "PLA", "color_name": "Noir", "color": "#000000", "remaining_g": 800, "slot": "1"}, True))["spool"]
    await svc(hass, "filament_manager_export", {}, True)
    assert len(cloud.created) == 2

    # nothing changed: nothing to do
    res = await svc(hass, "filament_manager_export", {}, True)
    assert (res["linked"], res["weights"], res["archived"]) == (0, 0, []) and cloud.updated == []

    # one emptied in Bambu Studio, the other deleted there
    red = next(h for h in cloud.spools if h["filamentName"] == "PETG")
    red["netWeight"] = 0
    cloud.spools[:] = [h for h in cloud.spools if h["filamentName"] != "PLA"]
    res = await svc(hass, "filament_manager_export", {}, True)
    assert res["archived"] == [black["code"]] and res["linked"] == 0 and res["weights"] == 1
    assert len(cloud.created) == 2  # not created again
    assert cloud.updated == [{"id": red["id"], "filamentName": "PETG", "netWeight": 500}]
    inv = await svc(hass, "get_inventory", {}, True)
    gone = next(s for s in inv["spools"] if s["id"] == black["id"])
    assert gone["archived"] and not gone.get("fm_id") and gone["slot"] is None

    # restored here (Restore button of the card): the next sync sends it to Bambu Studio again
    await svc(hass, "update_spool", {"spool": black["id"], "archived": False})
    res = await svc(hass, "filament_manager_export", {}, True)
    assert res["linked"] == 1 and len(cloud.created) == 3 and cloud.created[-1]["filamentName"] == "PLA"

    # an empty answer of the cloud archives nothing
    cloud.spools.clear()
    res = await svc(hass, "filament_manager_export", {}, True)
    assert res["archived"] == []


async def test_spool_created_in_bambu_studio_is_imported(hass: HomeAssistant, bambu, cloud) -> None:
    """The import reads the Filament Manager straight from the Bambu cloud (no ha-bambulab sensor needed)."""
    _cloud_login(hass, bambu)
    await setup(hass, bambu)
    await svc(hass, "add_spool", {"brand": "Sunlu", "material": "PETG", "color_name": "Rouge", "color": "#FF0000", "remaining_g": 500})
    await svc(hass, "filament_manager_export", {}, True)
    # created in Bambu Studio, plus one emptied there
    cloud.spools.append({"id": 555, "filamentVendor": "Polymaker", "filamentType": "PLA", "filamentName": "PolyTerra PLA", "color": "#2850E0FF", "netWeight": 900, "totalNetWeight": 1000, "status": 0})
    cloud.spools.append({"id": 556, "filamentVendor": "eSUN", "filamentType": "PLA", "filamentName": "PLA+", "color": "#00FF00FF", "netWeight": 0, "totalNetWeight": 1000, "status": 1})

    plan = await svc(hass, "filament_manager_preview", response=True)
    assert plan["entity_id"] == "cloud"
    assert [r["fm_id"] for r in plan["add"]] == ["1", "555"]  # the first spool of the fake cloud is new too
    assert [r["fm_id"] for r in plan["linked"]] == ["9001"]  # the spool we sent is already linked

    res = await svc(hass, "filament_manager_import", {"add": ["555"]}, response=True)
    assert res["added"] == 1
    inv = await svc(hass, "get_inventory", {}, True)
    new = next(s for s in inv["spools"] if s.get("fm_id") == "555")
    assert new["brand"] == "Polymaker" and new["remaining_g"] == 900
    # imported spools are never sent back
    res = await svc(hass, "filament_manager_export", {}, True)
    assert res["linked"] == 0 and len(cloud.created) == 1


async def test_full_sync_both_ways(hass: HomeAssistant, bambu, cloud) -> None:
    """One button: import what Bambu Studio has, send ours, link the probable doubles, mark emptied spools."""
    _cloud_login(hass, bambu)
    await setup(hass, bambu)
    white = (await svc(hass, "add_spool", {"brand": "Bambu Lab", "material": "PLA", "color_name": "Blanc", "color": "#FFFFFF", "remaining_g": 700}, True))["spool"]
    await svc(hass, "add_spool", {"brand": "Sunlu", "material": "PETG", "color_name": "Rouge", "color": "#FF0000", "remaining_g": 500})
    cloud.spools.append({"id": 555, "filamentVendor": "Polymaker", "filamentType": "PLA", "filamentName": "PolyTerra PLA", "color": "#2850E0FF", "netWeight": 900, "totalNetWeight": 1000, "status": 0})

    res = await svc(hass, "filament_manager_sync", {}, True)
    # the white Bambu PLA of the cloud (id 1) is ours: linked, not imported, not created again
    assert res["imported"] == 1 and res["matched"] == 1 and res["linked"] == 1
    assert [c["filamentName"] for c in cloud.created] == ["PETG"]
    inv = {s["id"]: s for s in (await svc(hass, "get_inventory", {}, True))["spools"]}
    assert inv[white["id"]]["fm_id"] == "1"
    assert any(s.get("fm_id") == "555" and s["brand"] == "Polymaker" for s in inv.values())
    # our weight wins for the linked spool (cloud had none)
    assert {"id": 1, "filamentName": "PLA Basic", "netWeight": 700} in cloud.updated

    # emptied in Bambu Studio: marked empty here, once
    next(h for h in cloud.spools if h["id"] == 555)["status"] = 1
    res = await svc(hass, "filament_manager_sync", {}, True)
    poly = next(s for s in (await svc(hass, "get_inventory", {}, True))["spools"] if s.get("fm_id") == "555")
    assert res["emptied"] == [poly["code"]] and poly["empty"] and res["imported"] == 0
    # filled again here: the next sync leaves it alone
    await svc(hass, "update_spool", {"spool": poly["id"], "empty": False})
    res = await svc(hass, "filament_manager_sync", {}, True)
    assert res["emptied"] == []


async def test_ams_slots_shown_in_bambu_studio(hass: HomeAssistant, bambu, cloud) -> None:
    _cloud_login(hass, bambu)
    await setup(hass, bambu, {"fm_slots": True})
    # green PLA matches no AMS report, so it is not assigned by itself
    spool = (await svc(hass, "add_spool", {"brand": "Sunlu", "material": "PLA", "color_name": "Vert", "color": "#00FF00", "remaining_g": 500}, True))["spool"]
    await svc(hass, "filament_manager_export", {}, True)
    cloud.mapped.clear()

    await svc(hass, "assign_slot", {"slot": "1", "spool": spool["id"]})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert cloud.mapped == [("03919C431400319", [{"amsSn": "AMS0001", "slotId": "0", "amsId": 0, "amsType": 0, "spoolId": 9001}])]

    cloud.mapped.clear()
    await svc(hass, "assign_slot", {"slot": "1", "spool": None})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert cloud.mapped[0][1][0]["spoolId"] is None

    # the external spool has no AMS position: nothing is sent
    cloud.mapped.clear()
    await svc(hass, "assign_slot", {"slot": "ext", "spool": spool["id"]})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert cloud.mapped == []


async def test_ams_slots_not_sent_by_default(hass: HomeAssistant, bambu, cloud) -> None:
    _cloud_login(hass, bambu)
    await setup(hass, bambu)
    spool = (await svc(hass, "add_spool", {"material": "PLA", "color_name": "Vert", "color": "#00FF00"}, True))["spool"]
    await svc(hass, "filament_manager_export", {}, True)
    await svc(hass, "assign_slot", {"slot": "1", "spool": spool["id"]})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert cloud.mapped == []


async def test_sync_sensor_and_refused_login(hass: HomeAssistant, bambu, cloud) -> None:
    from .test_integration import notes

    _cloud_login(hass, bambu)
    await setup(hass, bambu, {"fm_sync": True})
    assert hass.states.get("sensor.filament_bambu_studio_sync").state == "unknown"
    spool = (await svc(hass, "add_spool", {"material": "PLA", "color_name": "Vert", "color": "#00FF00", "remaining_g": 500}, True))["spool"]

    await svc(hass, "filament_manager_sync", {}, True)
    await hass.async_block_till_done()
    st = hass.states.get("sensor.filament_bambu_studio_sync")
    assert st.state not in ("unknown", "unavailable")
    assert st.attributes["result"] == "ok" and st.attributes["sent"] == 1 and not st.attributes["login_refused"]

    # the token of ha-bambulab expired: the button says so, and one notification tells what to do
    cloud.fail_auth = True
    with pytest.raises(ServiceValidationError):
        await svc(hass, "filament_manager_sync", {}, True)
    await hass.async_block_till_done()
    st = hass.states.get("sensor.filament_bambu_studio_sync")
    assert st.attributes["result"] == "error" and st.attributes["login_refused"]
    assert "bambu_filament_organiser_cloud_auth" in notes(hass)
    # the background weight sync fails the same way: still one notification
    notes(hass).pop("bambu_filament_organiser_cloud_auth")
    await svc(hass, "update_spool", {"spool": spool["id"], "remaining_g": 400})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert "bambu_filament_organiser_cloud_auth" not in notes(hass)

    # renewed: the next sync works and the warning goes away
    cloud.fail_auth = False
    await svc(hass, "filament_manager_sync", {}, True)
    await hass.async_block_till_done()
    st = hass.states.get("sensor.filament_bambu_studio_sync")
    assert st.attributes["result"] == "ok" and not st.attributes["login_refused"]

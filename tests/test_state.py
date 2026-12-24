"""Tests for the zone and output bookkeeping. These don't need a Roon server."""

from unittest.mock import patch

import pytest

from roonapi import RoonApi

APPINFO = {"extension_id": "python_roon_test"}


def zone(zone_id, name):
    return {"zone_id": zone_id, "display_name": name, "outputs": []}


def output(output_id, zone_id, name):
    return {"output_id": output_id, "zone_id": zone_id, "display_name": name}


@pytest.fixture()
def make_api():
    with patch.object(RoonApi, "_server_setup"), patch.object(
        RoonApi, "_socket_watcher"
    ):
        yield lambda: RoonApi(APPINFO, None, "localhost", 9330, blocking_init=False)


def test_instances_do_not_share_state(make_api):
    first = make_api()
    first.register_state_callback(lambda event, ids: None)
    first._on_state_change({"zones": [zone("z1", "Kitchen")]})
    first._on_state_change({"outputs": [output("o1", "z1", "Kitchen")]})

    second = make_api()

    assert second.zones == {}
    assert second.outputs == {}
    assert second._state_callbacks == []
    assert second._volume_controls is not first._volume_controls


def test_full_list_drops_vanished_zones_and_outputs(make_api):
    api = make_api()
    api._on_state_change({"zones": [zone("old", "Kitchen"), zone("z2", "Study")]})
    api._on_state_change(
        {"outputs": [output("o1", "old", "Kitchen"), output("o2", "z2", "Study")]}
    )

    # What a new subscription delivers after the server restarted
    api._on_state_change({"zones": [zone("new", "Kitchen"), zone("z2", "Study")]})
    api._on_state_change(
        {"outputs": [output("o3", "new", "Kitchen"), output("o2", "z2", "Study")]}
    )

    assert set(api.zones) == {"new", "z2"}
    assert set(api.outputs) == {"o3", "o2"}
    assert api.zone_by_name("Kitchen")["zone_id"] == "new"


def test_partial_updates_keep_other_zones(make_api):
    api = make_api()
    api._on_state_change({"zones": [zone("z1", "Kitchen"), zone("z2", "Study")]})
    api._on_state_change({"zones_changed": [zone("z1", "Kitchen + 1")]})
    api._on_state_change({"zones_added": [zone("z3", "Hall")]})

    assert set(api.zones) == {"z1", "z2", "z3"}

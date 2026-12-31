"""Intégration dans un vrai cœur Home Assistant, avec une API CrowdSec simulée."""
import json
from datetime import datetime, timezone
from unittest.mock import AsyncMock, Mock, patch

import custom_components.crowdsec_radar  # noqa: F401  (avant le cœur de test)
import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import Unauthorized
from pytest_homeassistant_custom_component.common import MockConfigEntry

URL = "http://crowdsec.test:8080"
DATA = {"url": URL, "username": "homeassistant", "password": "test", "hours": 24}


def alerts():
    return [{
        "scenario": "maison/ia-crawlers", "events_count": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source": {"scope": "Ip", "value": "192.0.2.1", "ip": "192.0.2.1", "cn": "US",
                   "as_name": "Exemple", "latitude": 37.8, "longitude": -122.4},
        "decisions": None, "events": [],
    }]


@pytest.fixture(autouse=True)
def env(hass, enable_custom_integrations):
    hass.config.components.update({"http", "frontend"})
    hass.http = Mock(async_register_static_paths=AsyncMock())
    with patch("custom_components.crowdsec_radar.add_extra_js_url") as add:
        yield add


def api(mock, status=200, payload=None):
    mock.post(f"{URL}/v1/watchers/login", status=status, json={"code": status, "token": "jeton"})
    mock.get(f"{URL}/v1/alerts", text=json.dumps(payload))


async def setup(hass):
    entry = MockConfigEntry(domain="crowdsec_radar", data=DATA)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_sensors(hass, aioclient_mock, env):
    api(aioclient_mock, payload=alerts())
    entry = await setup(hass)
    assert entry.state is ConfigEntryState.LOADED
    # Identifiant attendu par défaut par la carte
    state = hass.states.get("sensor.crowdsec_radar_ip_suspectes")
    assert state.state == "1"
    assert entry.runtime_data.data["ips"][0]["cat"] == "ia"
    assert not any("192.0.2.1" in str(dict(s.attributes)) + s.state for s in hass.states.async_all())
    assert hass.states.get("sensor.crowdsec_radar_robots_ia").state == "1"
    assert len(hass.states.async_entity_ids("sensor")) == 8
    env.assert_called_once()
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_no_alert_is_null(hass, aioclient_mock):
    api(aioclient_mock, payload=None)  # CrowdSec renvoie null sans alerte
    await setup(hass)
    assert hass.states.get("sensor.crowdsec_radar_ip_suspectes").state == "0"


async def test_bad_password_starts_reauth(hass, aioclient_mock):
    api(aioclient_mock, status=401)
    entry = await setup(hass)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert [f["context"]["source"] for f in hass.config_entries.flow.async_progress()] == ["reauth"]


@pytest.mark.parametrize(("status", "expected"), [(401, "invalid_auth"), (500, "cannot_connect")])
async def test_flow_errors(hass, aioclient_mock, status, expected):
    api(aioclient_mock, status=status)
    flow = await hass.config_entries.flow.async_init("crowdsec_radar", context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], dict(DATA))
    assert result["errors"] == {"base": expected}


async def test_flow_ok(hass, aioclient_mock):
    api(aioclient_mock, payload=alerts())
    flow = await hass.config_entries.flow.async_init("crowdsec_radar", context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], dict(DATA))
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()


async def test_flow_address(hass, aioclient_mock):
    api(aioclient_mock, payload=alerts())
    flow = await hass.config_entries.flow.async_init("crowdsec_radar", context={"source": "user"})
    url = next(k for k in flow["data_schema"].schema if k == "url")
    assert not url.description["suggested_value"]  # aucune adresse préremplie
    data = {**DATA, "url": " crowdsec.test:8080/ "}
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], data)
    assert result["data"]["url"] == URL
    await hass.async_block_till_done()


async def test_reconfigure(hass, aioclient_mock):
    api(aioclient_mock, payload=alerts())
    entry = await setup(hass)
    flow = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"url": "crowdsec.test:8080", "username": "homeassistant", "hours": 48})
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert dict(entry.data) == {**DATA, "hours": 48}  # mot de passe conservé
    assert entry.unique_id == URL
    assert hass.states.get("sensor.crowdsec_radar_ip_suspectes").attributes["heures"] == 48


async def test_reconfigure_refused(hass, aioclient_mock):
    api(aioclient_mock, payload=alerts())
    entry = await setup(hass)
    aioclient_mock.clear_requests()
    api(aioclient_mock, status=401)
    flow = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"url": URL, "username": "x", "password": "faux", "hours": 24})
    assert result["errors"] == {"base": "invalid_auth"}
    assert dict(entry.data) == DATA


async def test_list_admin_only(hass, aioclient_mock, hass_admin_user):
    data = alerts()
    api(aioclient_mock, payload=data)
    entry = await setup(hass)
    handler, _ = hass.data["websocket_api"]["crowdsec_radar/ips"]
    msg = {"id": 1, "type": "crowdsec_radar/ips", "entity_id": "sensor.crowdsec_radar_ip_suspectes"}
    connection = Mock(user=hass_admin_user)
    handler(hass, connection, msg)
    assert [r["ip"] for r in connection.send_result.call_args[0][1]["ips"]] == ["192.0.2.1"]
    with pytest.raises(Unauthorized):
        handler(hass, Mock(user=Mock(is_admin=False)), msg)
    handler(hass, connection, {**msg, "entity_id": "sensor.autre"})
    connection.send_error.assert_called_once()

    # « maj » ne bouge que si la liste change
    def maj():
        return hass.states.get("sensor.crowdsec_radar_ip_suspectes").attributes["maj"]
    before = maj()
    await entry.runtime_data.async_refresh()
    assert maj() == before
    aioclient_mock.clear_requests()
    api(aioclient_mock, payload=data + alerts())
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert maj() != before

    assert await hass.config_entries.async_unload(entry.entry_id)
    handler(hass, connection, msg)
    assert connection.send_error.call_count == 2

"""Lit un vrai CrowdSec avec le client de l'intégration (lancé par crowdsec.sh)."""
import asyncio
import json
import os
import pathlib
import sys

import aiohttp

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "custom_components/crowdsec_radar"))
from api import CrowdSecAuthError, CrowdSecClient
from classify import aggregate

URL = "http://127.0.0.1:8080"
# Identifiant envoyé par la session partagée de Home Assistant
HA_AGENT = "HomeAssistant/2026.11.3 aiohttp/3.13.0 Python/3.14"


async def main():
    async with aiohttp.ClientSession(headers={"User-Agent": HA_AGENT}) as session:
        client = CrowdSecClient(session, URL, "homeassistant", os.environ["CS_PW"])
        alerts = await client.alerts(24)
        client._token = "jeton-invalide"  # un jeton refusé doit provoquer une reconnexion
        assert len(await client.alerts(24)) == len(alerts)
        try:
            await CrowdSecClient(session, URL, "homeassistant", "faux").alerts(24)
        except CrowdSecAuthError:
            pass
        else:
            raise AssertionError("mauvais mot de passe accepté")
    return alerts


data = aggregate(asyncio.run(main()), 24, 80)
print(json.dumps(data, indent=1))
found = {r["ip"]: r for r in data["ips"]}
ia, bot = found["52.230.152.10"], found["45.155.205.10"]
assert ia["cat"] == "ia", "robot IA non détecté"
assert bot["cat"] == "bot", "bot non détecté"
assert found["104.236.128.10"]["cat"] == "scanner", "outil de scan mal classé"
assert "81.2.69.142" not in found, "visiteur normal signalé à tort"
assert not any(r["bloquee"] for r in data["ips"]), "les robots ne doivent pas être bannis"
assert ia["pays"] and ia["lat"] is not None, "position absente"
assert "GPTBot" in (ia["agent"] or ""), "nom du robot absent"

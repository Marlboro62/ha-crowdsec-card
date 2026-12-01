import json
import pathlib
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "custom_components/crowdsec_radar"))
from classify import aggregate, classify, duration_seconds

NOW = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)


def alert(ip="192.0.2.1", scenario="crowdsecurity/http-probing",
          at="2026-12-01T11:00:00Z", scope="Ip", source=None, **kw):
    src = {"scope": scope, "value": ip, "ip": ip, "cn": "NL", "as_name": "X",
           "latitude": 52.3, "longitude": 4.9, **(source or {})}
    return {"scenario": scenario, "created_at": at, "events_count": 3, "source": src, **kw}


def run(alerts, cap=80):
    return aggregate(alerts, 24, cap, NOW)


class T(unittest.TestCase):
    def test_classify(self):
        for s, c in {
            "maison/ia-crawlers": "ia", "maison/bots-connus": "bot",
            "maison/outils-scan": "scanner",
            "crowdsecurity/http-bad-user-agent": "bot",
            "crowdsecurity/http-crawl-non_statics": "bot",
            "crowdsecurity/ssh-bf": "force_brute", "crowdsecurity/ssh-slow-bf": "force_brute",
            "crowdsecurity/http-generic-bf": "force_brute",
            "crowdsecurity/home-assistant-bf": "force_brute",
            "crowdsecurity/http-cve-probing": "malveillant",
            "crowdsecurity/http-sqli-probing": "malveillant",
            "crowdsecurity/http-path-traversal-probing": "malveillant",
            "crowdsecurity/http-sensitive-files": "scanner",
            "crowdsecurity/http-probing": "scanner",
            "crowdsecurity/http-wordpress-scan": "scanner",
            "crowdsecurity/CVE-2021-41773": "malveillant",
            "inconnu": "malveillant", "": "malveillant",
        }.items():
            self.assertEqual(classify(s), c, s)

    def test_duration(self):
        self.assertEqual(duration_seconds("3h59m12.5s"), 14352.5)
        self.assertEqual(duration_seconds("500ms"), 0.5)
        self.assertEqual(duration_seconds("-4m1s"), -241)
        self.assertEqual(duration_seconds(None), 0)

    def test_empty(self):
        self.assertEqual(run(None)["total_ips"], 0)

    def test_worst_wins_and_ban(self):
        d = run([alert(scenario="maison/ia-crawlers"),
                 alert(scenario="crowdsecurity/http-cve-probing",
                       decisions=[{"type": "ban", "duration": "3h"}])])
        self.assertEqual((d["total_ips"], d["total_alertes"], d["bloquees"]), (1, 2, 1))
        self.assertEqual(d["ips"][0]["cat"], "malveillant")

    def test_expired_or_simulated_not_banned(self):
        for dec in ({"type": "ban", "duration": "-3h"},
                    {"type": "ban", "duration": "3h", "simulated": True}):
            self.assertEqual(run([alert(decisions=[dec])])["bloquees"], 0)

    def test_filters(self):
        d = run([alert(scope="lists:abc"), alert(at="2026-11-29T00:00:00Z"), alert(at="???")])
        self.assertEqual(d["total_ips"], 0)

    def test_nanoseconds_unknown_position_agent(self):
        d = run([alert(at="2026-12-01T11:00:00.123456789Z",
                       source={"latitude": 0, "longitude": 0},
                       events=[{"meta": [{"key": "http_user_agent", "value": "GPTBot/1.1"}]}])])
        self.assertIsNone(d["ips"][0]["lat"])
        self.assertEqual(d["ips"][0]["agent"], "GPTBot/1.1")

    def test_cap(self):
        d = run([alert(ip=f"192.0.2.{i}") for i in range(1, 11)], 4)
        self.assertEqual((d["total_ips"], len(d["ips"])), (10, 4))

    def test_versions_match(self):
        base = pathlib.Path(__file__).parents[1] / "custom_components/crowdsec_radar"
        version = json.loads((base / "manifest.json").read_text(encoding="utf8"))["version"]
        self.assertIn(f'VERSION = "{version}"', (base / "const.py").read_text(encoding="utf8"))
        card = (base / "frontend/crowdsec-radar-card.js").read_text(encoding="utf8")
        self.assertIn(f'CARD_VERSION = "{version}"', card)
        self.assertIn("© Marlboro62", card)


if __name__ == "__main__":
    unittest.main()

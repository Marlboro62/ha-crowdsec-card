"""Classement et regroupement des alertes (sans dépendance à Home Assistant)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re

# Du moins grave au plus grave.
CATEGORIES = ("ia", "bot", "scanner", "force_brute", "malveillant")

_RULES = (
    ("ia", re.compile(r"ia-crawler|ai-crawler|ai-bot|llm")),
    ("malveillant", re.compile(
        r"cve|sqli|xss|backdoor|traversal|log4|exploit|shell|vpatch|appsec|"
        r"rce|w00tw00t|open-proxy|spring4|fortinet|thinkphp")),
    ("force_brute", re.compile(r"(?:^|[-_/])bf(?:$|[-_])|brute|user-enum|password")),
    ("bot", re.compile(r"bots-connus|bad-user-agent|crawl|bot")),
    ("scanner", re.compile(
        r"prob|scan|sensitive|admin-interface|technology|generic-test")),
)
_DURATION = re.compile(r"(\d+(?:\.\d+)?)(ms|us|µs|ns|h|m|s)")
_UNITS = {"h": 3600, "m": 60, "s": 1, "ms": 1e-3, "us": 1e-6, "µs": 1e-6, "ns": 1e-9}


def classify(scenario: str) -> str:
    """Catégorie d'un scénario ; inconnu = malveillant, puisqu'il a levé une alerte."""
    name = (scenario or "").lower()
    for category, rule in _RULES:
        if rule.search(name):
            return category
    return "malveillant"


def duration_seconds(text: str | None) -> float:
    """Convertit une durée Go (« 3h59m12.5s », « -4m1s »)."""
    text = text or ""
    total = sum(float(v) * _UNITS[u] for v, u in _DURATION.findall(text))
    return -total if text.startswith("-") else total


def _when(value) -> datetime | None:
    if not value:
        return None
    # Go fournit des nanosecondes, Python s'arrête aux microsecondes.
    clean = re.sub(r"(\.\d{6})\d+", r"\1", str(value)).replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(clean)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _coord(value, limit):
    if isinstance(value, (int, float)) and abs(value) <= limit:
        return round(value, 2)
    return None


def _user_agent(alert: dict) -> str | None:
    for event in alert.get("events") or []:
        for meta in event.get("meta") or []:
            if meta.get("key") == "http_user_agent" and meta.get("value"):
                return str(meta["value"])[:160]
    return None


def aggregate(
    alerts: list | None, hours: int, max_ips: int | None, now: datetime | None = None
) -> dict:
    """Regroupe les alertes par adresse."""
    now = now or datetime.now(timezone.utc)
    oldest = now - timedelta(hours=hours)
    ips: dict[str, dict] = {}
    total = 0
    for alert in alerts or []:
        source = alert.get("source") or {}
        # Les alertes de listes (CAPI, blocklists) n'ont pas d'adresse unique.
        if str(source.get("scope", "")).lower() not in ("ip", "range"):
            continue
        address = source.get("ip") or source.get("value")
        seen = _when(alert.get("created_at")) or _when(alert.get("stop_at"))
        if not address or seen is None or seen < oldest:
            continue
        total += 1
        scenario = alert.get("scenario") or "?"
        category = classify(scenario)
        banned = any(
            d.get("type") == "ban"
            and not d.get("simulated")
            and duration_seconds(d.get("duration")) > 0
            for d in alert.get("decisions") or []
        )
        lat = _coord(source.get("latitude"), 90)
        lon = _coord(source.get("longitude"), 180)
        if lat is None or lon is None or (lat == 0 and lon == 0):
            lat = lon = None  # position inconnue
        row = ips.setdefault(address, {
            "ip": address, "cat": category, "pays": None, "lat": None, "lon": None,
            "reseau": None, "scenario": scenario, "agent": None,
            "alertes": 0, "evenements": 0, "bloquee": False, "vu": seen,
        })
        row["alertes"] += 1
        row["evenements"] += alert.get("events_count") or 0
        row["bloquee"] = row["bloquee"] or banned
        row["vu"] = max(row["vu"], seen)
        row["pays"] = row["pays"] or source.get("cn") or None
        row["reseau"] = row["reseau"] or source.get("as_name") or None
        row["agent"] = row["agent"] or _user_agent(alert)
        if row["lat"] is None:
            row["lat"], row["lon"] = lat, lon
        if CATEGORIES.index(category) > CATEGORIES.index(row["cat"]):
            row["cat"], row["scenario"] = category, scenario

    rows = sorted(ips.values(), key=lambda r: r["vu"], reverse=True)
    countries: dict[str, int] = {}
    for row in rows:
        if row["pays"]:
            countries[row["pays"]] = countries.get(row["pays"], 0) + 1
    return {
        "total_ips": len(rows),
        "total_alertes": total,
        "bloquees": sum(r["bloquee"] for r in rows),
        "categories": {c: sum(r["cat"] == c for r in rows) for c in CATEGORIES},
        "pays": dict(sorted(countries.items(), key=lambda p: -p[1])[:10]),
        "ips": [{**r, "vu": r["vu"].isoformat()} for r in rows[:max_ips]],
    }

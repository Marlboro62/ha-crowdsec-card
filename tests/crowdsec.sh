#!/usr/bin/env bash
# Démarre un vrai CrowdSec, lui donne des journaux Nginx Proxy Manager fictifs
# et vérifie que les règles maison lèvent bien des alertes lisibles par l'API.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
mkdir "$tmp/logs"
touch "$tmp/logs/proxy-host-1_access.log"
chmod -R a+rX "$tmp"

docker run -d --name cs -p 127.0.0.1:8080:8080 \
  -e DISABLE_ONLINE_API=true \
  -e COLLECTIONS="crowdsecurity/nginx-proxy-manager" \
  -e PARSERS="crowdsecurity/geoip-enrich" \
  -v cs-data:/var/lib/crowdsec/data \
  -v "$tmp/logs:/data/logs:ro" \
  -v "$PWD/crowdsec/npm-acquis.yaml:/etc/crowdsec/acquis.d/npm.yaml:ro" \
  -v "$PWD/crowdsec/ia-crawlers.yaml:/etc/crowdsec/scenarios/ia-crawlers.yaml:ro" \
  -v "$PWD/crowdsec/bots-connus.yaml:/etc/crowdsec/scenarios/bots-connus.yaml:ro" \
  -v "$PWD/crowdsec/outils-scan.yaml:/etc/crowdsec/scenarios/outils-scan.yaml:ro" \
  crowdsecurity/crowdsec:latest >/dev/null
trap 'docker logs cs 2>&1 | tail -30; docker rm -f cs >/dev/null' EXIT

for _ in $(seq 45); do docker exec cs cscli lapi status >/dev/null 2>&1 && break; sleep 2; done
sleep 5
docker exec cs cscli version 2>&1 | head -1
docker exec cs cscli scenarios list | grep -E "ia-crawlers|bots-connus|outils-scan"
docker exec cs sh -c "grep -rl 8.8.8.8 /etc/crowdsec/parsers/ || true"
# Le mot de passe ne sert qu'à ce conteneur jetable.
pw=$(openssl rand -hex 16)
docker exec cs cscli machines add homeassistant --password "$pw" -f - >/dev/null 2>&1

line() { # adresse, navigateur
  echo "[$(date -u +%d/%b/%Y:%H:%M:%S) +0000] - 200 200 - GET https exemple.test \"/\" [Client $1] [Length 100] [Gzip -] [Sent-to 127.0.0.1] \"$2\" \"-\"" >> "$tmp/logs/proxy-host-1_access.log"
}
line 52.230.152.10 "Mozilla/5.0 (compatible; GPTBot/1.1)"
line 45.155.205.10 "Mozilla/5.0 (compatible; AhrefsBot/7.0)"
line 104.236.128.10 "Mozilla/5.0 zgrab/0.x"
line 81.2.69.142 "Mozilla/5.0 (Windows NT 10.0) Firefox/140.0"
sleep 20

CS_PW="$pw" python3 tests/crowdsec_check.py

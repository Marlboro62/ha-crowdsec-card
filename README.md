# CrowdSec Radar

<img src="custom_components/crowdsec_radar/brand/icon@2x.png" alt="Icône CrowdSec Radar" width="128">

[![Release](https://img.shields.io/github/v/release/Marlboro62/ha-crowdsec-card)](https://github.com/Marlboro62/ha-crowdsec-card/releases)
[![Marketplace Default](https://img.shields.io/badge/Marketplace-Default-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![Validation](https://github.com/Marlboro62/ha-crowdsec-card/actions/workflows/validate.yml/badge.svg)](https://github.com/Marlboro62/ha-crowdsec-card/actions/workflows/validate.yml)

> Projet indépendant, non affilié à CrowdSec.

Intégration et carte Home Assistant : les adresses IP repérées par votre [CrowdSec](https://www.crowdsec.net/) sur une carte du monde, classées en malveillants, force brute, scanners, bots et robots IA.

![Carte CrowdSec Radar, données fictives](docs/carte.jpg)

Nginx Proxy Manager (journaux) → CrowdSec (détection) → intégration → carte.

## 1. CrowdSec, sur la machine de Nginx Proxy Manager

[Installer CrowdSec](https://docs.crowdsec.net/), puis :

```bash
cscli collections install crowdsecurity/nginx-proxy-manager
cscli parsers install crowdsecurity/geoip-enrich
```

Copier les fichiers du dossier [crowdsec](crowdsec) aux emplacements écrits en tête de chacun,
en vérifiant que les journaux sont bien dans `/data/logs`.

Dans `/etc/crowdsec/config.yaml`, sous `api.server`, mettre `listen_uri: 0.0.0.0:8080`.
**Ne jamais rediriger ce port sur Internet** : le limiter à l'adresse de Home Assistant.

```bash
crowdsec -t
systemctl restart crowdsec
cscli machines add homeassistant --auto -f -
```

`crowdsec -t` valide la configuration. La dernière commande affiche le mot de passe à saisir
dans Home Assistant. Ce compte permet aussi l'écriture côté CrowdSec ; l'intégration ne fait que lire.

## 2. Home Assistant

1. Dans le **Marketplace** (appelé HACS avant Home Assistant 2026.11), chercher **CrowdSec Radar** et l'installer.
2. Redémarrer Home Assistant.
3. Paramètres → Appareils et services → Ajouter → **CrowdSec Radar**.

La carte se charge toute seule :

```yaml
type: custom:crowdsec-radar-card
entity: sensor.crowdsec_radar_ip_suspectes
title: Radar CrowdSec   # facultatif
max: 8                  # adresses listées, facultatif
hide_list: true         # liste des IP masquée à l'ouverture, facultatif
```

Le bouton « Liste des IP » affiche ou masque les adresses. Liste masquée, un clic sur un point de la carte montre l'adresse concernée.

Si [AbuseIPDB Radar](https://github.com/Marlboro62/ha-AbuseIPDB-card) est installé, un bouton « Vérifier » apparaît sur chaque adresse : elle est alors envoyée à AbuseIPDB, au clic seulement.

La liste des adresses est réservée aux **administrateurs** de Home Assistant. Les autres comptes voient seulement les nombres : ni carte du monde, ni liste.

Pour changer l'adresse, le compte ou la période : CrowdSec Radar → ⋮ → Reconfigurer.

## Automatisations

L'événement `crowdsec_radar_new_ips` part quand une adresse apparaît ou devient plus grave. Il est réservé
aux automatisations et aux administrateurs. `ips` contient les adresses, avec notamment `ip`, `cat`
(`malveillant`, `force_brute`, `scanner`, `bot`, `ia`), `pays` et `scenario`.

```yaml
triggers:
  - trigger: event
    event_type: crowdsec_radar_new_ips
conditions:
  - "{{ trigger.event.data.ips | selectattr('cat', 'eq', 'malveillant') | list | count > 0 }}"
actions:
  - action: notify.notify
    data:
      message: "{{ trigger.event.data.ips | selectattr('cat', 'eq', 'malveillant') | map(attribute='ip') | join(', ') }}"
```

## Limites

- « bannie » = CrowdSec a décidé un bannissement. Le blocage réel demande un bouncer.
- Robots IA, bots et outils de scan sont reconnus par leur User-Agent, qui peut être falsifié.
- Ces trois règles ne font qu'observer (`remediation: false`).
- Seul ce qui passe par Nginx Proxy Manager est vu.
- 80 adresses au plus sont envoyées à la carte ; les compteurs portent sur 1000 alertes au plus.

## Soutenir le projet

[Buy Me a Coffee](https://www.buymeacoffee.com/Marlboro62) · [Ko-fi](https://ko-fi.com/M4M2QL45X)

Licence [AGPL-3.0](LICENSE) © 2026 Marlboro62

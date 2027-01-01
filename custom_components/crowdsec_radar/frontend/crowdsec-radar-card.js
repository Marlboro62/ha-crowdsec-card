/* Carte CrowdSec Radar : carte du monde autonome, sans tuiles ni CDN. */
(() => {
  const CARD_VERSION = "1.3.0";
  const CATS = {
    malveillant: ["Malveillants", "#e5484d"],
    force_brute: ["Force brute", "#f08c2e"],
    scanner: ["Scanners", "#d9b400"],
    bot: ["Bots", "#3b9eff"],
    ia: ["Robots IA", "#a56eff"],
  };
  // Contours simplifiés [lon, lat…], affichés en trame de points.
  const LAND = [
    [-168,66,-156,71,-141,70,-128,70,-115,68,-108,68,-95,69,-94,72,-85,69,-82,67,-87,64,-94,61,-93,58,-85,55,-82,53,-79,51,-79,55,-77,57,-78,62,-72,61,-65,58,-60,55,-56,52,-60,50,-66,50,-65,48,-61,46,-66,44,-70,43,-70,41,-74,40,-76,37,-76,35,-81,31,-80,26,-82,28,-84,30,-90,29,-94,29,-97,27,-98,22,-95,18,-91,19,-90,21,-87,21,-88,16,-83,15,-83,10,-79,9,-77,8,-80,7,-83,8,-87,12,-92,14,-96,16,-102,18,-106,21,-109,25,-113,31,-114,30,-110,23,-113,26,-117,33,-121,35,-124,40,-124,47,-128,51,-132,56,-139,60,-146,61,-152,59,-158,56,-164,54,-158,58,-162,60,-166,62,-161,64],
    [-125,72,-115,73,-105,73,-95,73,-82,73,-72,70,-62,66,-66,62,-74,65,-78,70,-90,70,-105,70,-117,70],
    [-95,77,-85,77,-76,79,-62,82,-75,83,-90,82,-100,79],
    [-55,60,-50,61,-43,60,-40,65,-32,68,-22,70,-19,75,-18,80,-30,83,-45,82,-60,82,-72,78,-60,76,-54,70,-53,66],
    [-85,22,-80,23,-75,20,-70,20,-68,18,-74,18,-78,20],
    [-77,8,-72,12,-62,11,-52,5,-50,0,-44,-3,-35,-6,-35,-9,-39,-13,-39,-18,-42,-23,-48,-26,-49,-29,-54,-34,-58,-35,-57,-38,-62,-39,-65,-43,-66,-47,-69,-51,-68,-55,-74,-53,-75,-47,-73,-40,-73,-34,-71,-28,-70,-19,-76,-14,-80,-6,-81,-3,-80,1],
    [-24,65,-18,66,-14,65,-19,63],
    [-10,52,-6,55,-6,52],
    [-6,50,-4,53,-5,56,-5,58,-2,58,-2,55,1,53,1,51],
    [-9,37,-9,43,-2,43,-1,46,-5,48,-1,49,2,51,5,53,8,54,8,57,11,57,12,54,18,55,21,57,24,59,30,60,23,60,21,62,25,65,22,66,17,62,18,60,16,56,13,56,11,59,7,58,5,60,6,63,13,67,20,70,28,71,40,67,34,66,41,64,44,68,54,68,62,69,69,73,75,72,82,73,90,75,104,78,113,74,127,73,140,72,155,71,170,70,180,69,180,65,177,62,170,60,163,58,162,55,157,51,156,57,163,61,155,59,143,59,136,55,141,52,140,48,135,43,130,42,127,39,129,36,126,34,125,38,121,39,118,39,122,37,119,35,122,31,120,26,115,23,110,21,107,20,109,15,109,11,105,9,101,13,99,10,103,5,104,1,101,3,98,8,98,14,97,17,94,16,91,22,87,21,82,16,80,13,78,8,74,14,72,20,69,22,66,25,57,27,51,30,48,30,52,24,56,25,59,22,55,17,45,13,42,17,39,21,35,28,36,36,30,36,27,38,28,41,35,42,41,41,37,45,39,47,34,45,31,46,28,43,26,40,23,36,20,40,19,42,14,45,13,44,18,40,16,38,12,42,9,44,4,43,0,40,-2,37,-6,36],
    [-6,35,10,37,11,34,20,31,25,32,33,31,37,22,39,16,43,12,51,12,48,5,41,-2,39,-7,41,-15,35,-21,35,-25,32,-29,26,-34,19,-34,15,-27,12,-18,14,-11,9,-1,9,4,4,6,-4,5,-8,4,-13,9,-17,14,-16,20,-13,27],
    [44,-16,50,-14,48,-24,44,-25],
    [130,31,132,34,136,34,141,36,142,40,145,43,142,45,140,42,137,37,132,35],
    [80,9,82,7,80,6],
    [120,18,122,18,124,13,126,8,125,6,122,8,120,14],
    [95,5,99,3,104,-3,106,-6,102,-4],
    [105,-7,114,-8,114,-9,107,-8],
    [109,1,113,3,117,7,119,5,116,-3,111,-3],
    [119,0,123,1,122,-5,120,-5],
    [131,-1,138,-2,145,-5,150,-10,144,-8,138,-8],
    [114,-22,122,-18,129,-15,132,-11,136,-12,136,-15,140,-17,142,-11,146,-19,150,-23,153,-28,150,-37,146,-39,140,-38,137,-34,131,-32,124,-33,118,-35,115,-34],
    [145,-41,148,-41,147,-43],
    [173,-35,178,-38,175,-41,173,-39],
    [173,-41,174,-42,170,-46,167,-46],
  ];
  const W = 720, H = 330, TOP = 80, BOT = -57;
  const X = (lon) => ((lon + 180) / 360) * W;
  const Y = (lat) => ((TOP - Math.max(BOT, Math.min(TOP, lat))) / (TOP - BOT)) * H;
  const inside = (x, y, p) => {
    let r = false;
    for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) {
      if (p[i + 1] > y !== p[j + 1] > y &&
          x < ((p[j] - p[i]) * (y - p[i + 1])) / (p[j + 1] - p[i + 1]) + p[i]) r = !r;
    }
    return r;
  };
  let dots = "";
  for (let lat = 79; lat > BOT; lat -= 2) {
    for (let lon = -179; lon < 180; lon += 2) {
      if (LAND.some((p) => inside(lon, lat, p))) {
        dots += `M${X(lon).toFixed(1)} ${Y(lat).toFixed(1)}h0`;
      }
    }
  }

  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, attrs = {}, text) => {
    const n = document.createElement(tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (text !== undefined) n.textContent = text;
    return n;
  };
  const svg = (tag, attrs) => {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    return n;
  };
  // Home Assistant remplace Intl.DisplayNames et charge ses données françaises après
  // coup : on ne garde l'objet qu'une fois capable de traduire.
  let names = null;
  const namesReady = () => {
    if (names) return true;
    try {
      const n = new Intl.DisplayNames(["fr"], { type: "region" });
      if (n.of("US") !== "US") names = n;
    } catch (e) { /* pas encore prêt ou ancien navigateur */ }
    return !!names;
  };
  const country = (c) => {
    if (!c) return "Pays inconnu";
    try { return (namesReady() && names.of(c)) || c; } catch (e) { return c; }
  };
  const ago = (iso) => {
    const m = Math.max(0, Math.round((Date.now() - new Date(iso)) / 60000));
    return m < 1 ? "à l'instant" : m < 60 ? `${m} min` : m < 1440 ? `${Math.floor(m / 60)} h` : `${Math.floor(m / 1440)} j`;
  };

  const CSS = `
    :host{display:block}
    ha-card{padding:16px;overflow:hidden;container-type:inline-size}
    .head{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin-bottom:8px}
    .title{font-size:18px;font-weight:600;flex:1;min-width:120px}
    .sum{font-size:13px;color:var(--secondary-text-color);font-variant-numeric:tabular-nums}
    svg{display:block;width:100%;height:auto}
    .land{fill:none;stroke:var(--secondary-text-color);stroke-opacity:.35;stroke-width:2.3;stroke-linecap:round}
    .arc{fill:none;stroke-width:1.1;stroke-opacity:.45}
    .pt{cursor:pointer;stroke:var(--ha-card-background,var(--card-background-color,#fff));stroke-width:1}
    .ring{fill:none;stroke-width:1.5;animation:p 2.4s ease-out infinite;pointer-events:none}
    .home{fill:var(--primary-color,#03a9f4);stroke:var(--card-background-color,#fff);stroke-width:1.5}
    @keyframes p{from{r:3;opacity:.9}to{r:16;opacity:0}}
    @media(prefers-reduced-motion:reduce){.ring{animation:none;opacity:0}}
    .cats{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;margin:10px 0}
    button{font:inherit;color:inherit;background:none;border:1px solid var(--divider-color,#8884);border-radius:10px;padding:6px 8px;text-align:left;cursor:pointer;min-width:0}
    button[aria-pressed=true]{border-color:var(--c);background:color-mix(in srgb,var(--c) 16%,transparent)}
    button:focus-visible{outline:2px solid var(--primary-color,#03a9f4)}
    .n{font-size:20px;font-weight:600;font-variant-numeric:tabular-nums;display:flex;align-items:center;gap:6px}
    .l{font-size:12px;color:var(--secondary-text-color);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
    @container(max-width:520px){button{padding:6px}.l{font-size:11.5px}}
    .d{width:8px;height:8px;border-radius:50%;background:var(--c);flex:none}
    .chk{font-size:12px;padding:3px 8px}
    .chk:disabled{opacity:.5;cursor:default}
    .av{font-weight:600;color:var(--c);cursor:help}
    .tog{display:flex;justify-content:space-between;width:100%;font-size:12px;color:var(--secondary-text-color);margin-bottom:10px}
    .tog:last-child{margin-bottom:0}
    .row{display:grid;grid-template-columns:8px minmax(0,1fr) auto auto;gap:10px;align-items:center;padding:7px 4px;border-top:1px solid var(--divider-color,#8883);font-size:13px}
    .row.sel{background:color-mix(in srgb,var(--c) 14%,transparent)}
    .ip{font-family:ui-monospace,monospace;font-weight:600;overflow-wrap:anywhere}
    .s{color:var(--secondary-text-color);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
    .r{text-align:right;color:var(--secondary-text-color);white-space:nowrap}
    .ban{color:var(--error-color,#e5484d);font-weight:600}
    .msg{padding:18px 4px;text-align:center;color:var(--secondary-text-color)}
    @container(max-width:460px){.cats{grid-template-columns:repeat(2,1fr)}}`;

  class CrowdsecRadarCard extends HTMLElement {
    setConfig(config) {
      this._c = { entity: "sensor.crowdsec_radar_ip_suspectes", title: "Radar CrowdSec", max: 8, ...config };
      this._open = !this._c.hide_list;
      this._last = undefined;
      this._drawn = false;
      this._ips = null;
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
      if (this._hass) this._render();
    }
    set hass(hass) {
      this._hass = hass;
      const st = hass.states[this._c.entity];
      const changed = st !== this._last || !this._loaded;
      if (!changed && this._drawn) return;
      this._last = st;
      this._render();
      if (st && this._admin()) this._load();
    }
    // Les adresses ne sont données qu'aux administrateurs ; les autres comptes voient les nombres.
    _admin() { return !!(this._hass.user && this._hass.user.is_admin); }
    async _load() {
      const n = this._asked = (this._asked || 0) + 1;
      this._loaded = true;
      try {
        const res = await this._hass.callWS({ type: "crowdsec_radar/ips", entity_id: this._c.entity });
        if (n !== this._asked) return;
        this._ips = res.ips;
        this._ipsErr = null;
      } catch (x) {
        if (n !== this._asked) return;
        this._ipsErr = (x && x.message) || "Liste des adresses indisponible.";
      }
      this._render();
    }
    getCardSize() { return this._open === false ? 5 : 8; }
    getGridOptions() { return { columns: 12, min_columns: 6 }; }
    static getStubConfig() { return { entity: "sensor.crowdsec_radar_ip_suspectes" }; }
    static getConfigForm() {
      return {
        schema: [
          { name: "entity", required: true, selector: { entity: { domain: "sensor", integration: "crowdsec_radar" } } },
          { name: "title", selector: { text: {} } },
          { name: "max", selector: { number: { min: 0, max: 30, mode: "box" } } },
          { name: "hide_list", selector: { boolean: {} } },
        ],
        computeLabel: (s) => ({ entity: "Capteur", title: "Titre", max: "Adresses listées", hide_list: "Masquer la liste des IP à l'ouverture" }[s.name]),
      };
    }

    _render() {
      this._drawn = true;
      if (!namesReady() && !this._wait && (this._tries = (this._tries || 0) + 1) <= 10) {
        this._wait = setTimeout(() => { this._wait = null; this._render(); }, 1000);
      }
      const st = this._last || this._hass.states[this._c.entity];
      const card = el("ha-card");
      this.shadowRoot.replaceChildren(el("style", {}, CSS), card);
      const head = el("div", { class: "head" });
      head.append(el("div", { class: "title" }, this._c.title));
      card.append(head);
      if (!st || st.state === "unavailable" || st.state === "unknown") {
        card.append(el("div", { class: "msg" }, st
          ? "CrowdSec ne répond pas. Vérifie le service et l'adresse de l'API."
          : `Capteur introuvable : ${this._c.entity}`));
        return;
      }
      const a = st.attributes;
      const admin = this._admin();
      const all = ((admin && this._ips) || []).filter((i) => CATS[i.cat]);
      const list = this._f ? all.filter((i) => i.cat === this._f) : all;
      head.append(el("div", { class: "sum" },
        `${st.state} IP · ${a.bloquees || 0} bannie${a.bloquees > 1 ? "s" : ""} · ${a.heures || 24} h`));
      if (admin) card.append(this._map(list));
      card.append(this._cats(a.categories || {}));
      if (!admin) {
        card.append(el("div", { class: "msg" }, "Les adresses sont réservées aux administrateurs."));
        return;
      }
      if (this._ipsErr) card.append(el("div", { class: "msg", role: "alert" }, this._ipsErr));

      if (this._c.max > 0) card.append(this._toggle(list.length));
      let rows = this._open ? list.slice(0, this._c.max) : [];
      const sel = list.find((i) => i.ip === this._sel);
      if (sel) rows = [sel, ...rows.filter((i) => i !== sel)].slice(0, Math.max(1, this._c.max));
      for (const i of rows) card.append(this._row(i));
      if (this._open && !list.length && this._ips) card.append(el("div", { class: "msg" }, "Aucune adresse suspecte sur la période."));
    }

    _map(list) {
      const m = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img" });
      m.setAttribute("aria-label", `Carte des ${list.length} adresses suspectes`);
      m.append(svg("path", { class: "land", d: dots }));
      const cfg = this._hass.config || {};
      const hx = X(cfg.longitude ?? 2), hy = Y(cfg.latitude ?? 47);
      const placed = list.filter((i) => i.lat != null && i.lon != null);
      // Les plus récentes en dernier, donc au-dessus.
      for (const i of [...placed].reverse()) {
        const x = X(i.lon), y = Y(i.lat), color = CATS[i.cat][1];
        const lift = Math.min(70, Math.hypot(hx - x, hy - y) * 0.3);
        m.append(svg("path", { class: "arc", stroke: color, d: `M${x} ${y}Q${(x + hx) / 2} ${Math.max(4, (y + hy) / 2 - lift)} ${hx} ${hy}` }));
      }
      for (const i of [...placed].reverse()) {
        const x = X(i.lon), y = Y(i.lat), color = CATS[i.cat][1];
        if (Date.now() - new Date(i.vu) < 3600e3 || i.ip === this._sel) {
          m.append(svg("circle", { class: "ring", cx: x, cy: y, r: 3, stroke: color }));
        }
        const p = svg("circle", { class: "pt", cx: x, cy: y, fill: color,
          r: Math.min(9, 3.5 + Math.log2(1 + (i.alertes || 1))) });
        const t = svg("title", {});
        t.textContent = `${i.ip} – ${country(i.pays)} – ${CATS[i.cat][0]}`;
        p.append(t);
        p.addEventListener("click", () => { this._sel = this._sel === i.ip ? null : i.ip; this._render(); });
        m.append(p);
      }
      m.append(svg("circle", { class: "home", cx: hx, cy: hy, r: 5 }));
      return m;
    }

    _cats(counts) {
      const box = el("div", { class: "cats" });
      for (const k in CATS) {
        const b = el("button", { style: `--c:${CATS[k][1]}`, "aria-pressed": String(this._f === k) });
        const n = el("div", { class: "n" });
        n.append(el("span", { class: "d" }), el("span", {}, counts[k] || 0));
        b.append(n, el("div", { class: "l" }, CATS[k][0]));
        b.addEventListener("click", () => { this._f = this._f === k ? null : k; this._render(); });
        box.append(b);
      }
      return box;
    }

    // Liste masquée : seule l'adresse choisie sur la carte reste visible.
    _toggle(count) {
      const b = el("button", { type: "button", class: "tog", "aria-expanded": String(this._open) });
      b.append(el("span", {}, `Liste des IP (${Math.min(count, this._c.max)})`),
        el("span", {}, this._open ? "Masquer ▴" : "Afficher ▾"));
      b.addEventListener("click", () => {
        this._open = !this._open;
        this._render();
        this.shadowRoot.querySelector(".tog").focus({ preventScroll: true });
      });
      return b;
    }

    _row(i) {
      const r = el("div", { class: "row" + (i.ip === this._sel ? " sel" : ""), style: `--c:${CATS[i.cat][1]}` });
      const mid = el("div", { style: "min-width:0" });
      const what = [country(i.pays), i.reseau, (i.scenario || "").split("/").pop(), i.agent].filter(Boolean).join(" · ");
      mid.append(el("div", { class: "ip" }, i.ip), el("div", { class: "s", title: what }, what));
      const right = el("div", { class: "r" });
      right.append(el("div", i.bloquee ? { class: "ban" } : {}, i.bloquee ? "bannie" : "observée"),
        el("div", {}, ago(i.vu)));
      r.append(el("span", { class: "d" }), mid, this._abuse(i.ip), right);
      return r;
    }

    // Avis d'AbuseIPDB Radar, seulement si cette intégration est installée.
    _abuse(ip) {
      const services = this._hass.services || {};
      const box = el("div", { class: "ab" });
      if (!services.abuseipdb_radar || !services.abuseipdb_radar.check_ip) return box;
      this._seen = this._seen || {};
      const known = this._seen[ip];
      if (known && known.text) {
        box.append(el("span", { class: "av", title: known.title, style: `--c:${known.color}` }, known.text));
        return box;
      }
      const b = el("button", { type: "button", class: "chk", title: "Envoie cette adresse à AbuseIPDB" }, known ? "…" : "Vérifier");
      b.disabled = !!known;
      b.addEventListener("click", async () => {
        this._seen[ip] = {};
        this._render();
        try {
          const res = await this._hass.callService("abuseipdb_radar", "check_ip", { ip }, undefined, false, true);
          const d = (res && res.response) || {};
          const s = d.score, n = d.signalements || 0;
          this._seen[ip] = s == null
            ? { text: "?", title: "Non vérifiée", color: "#8b8d98" }
            : { text: `${s} %`, title: `AbuseIPDB : ${n} signalement${n > 1 ? "s" : ""}`,
                color: s >= 75 ? "#e5484d" : s >= 25 ? "#f08c2e" : s > 0 ? "#d9b400" : "#30a46c" };
        } catch (x) {
          this._seen[ip] = { text: "échec", title: (x && x.message) || "Vérification impossible", color: "#8b8d98" };
          // Une nouvelle tentative redevient possible après une minute.
          setTimeout(() => { delete this._seen[ip]; this._render(); }, 60000);
        }
        this._render();
      });
      box.append(b);
      return box;
    }
  }
  if (!customElements.get("crowdsec-radar-card")) customElements.define("crowdsec-radar-card", CrowdsecRadarCard);
  window.customCards = window.customCards || [];
  if (!window.customCards.some((c) => c.type === "crowdsec-radar-card")) {
    window.customCards.push({ type: "crowdsec-radar-card", name: "CrowdSec Radar",
      description: "Carte mondiale des IP : robots IA, bots, scanners, malveillants" });
  }
  console.info(`%c CROWDSEC-RADAR-CARD %c ${CARD_VERSION} © Marlboro62 `, "background:#a56eff;color:#fff;font-weight:700", "background:#1d93e3;color:#fff");
})();

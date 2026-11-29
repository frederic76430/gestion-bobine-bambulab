// Gestion bobine Bambu Lab – side panel: the dashboard card with every section
// same version query as this file, so an update never mixes old and new code
import(new URL("./card.js" + new URL(import.meta.url).search, import.meta.url).href);

class FilamentOrganiserPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode: "open"});
    this.shadowRoot.innerHTML = `<style>
      :host{display:block;min-height:100vh;background:var(--primary-background-color);color:var(--primary-text-color)}
      header{display:flex;align-items:center;gap:12px;padding:0 16px;height:56px;background:var(--app-header-background-color,var(--primary-color));color:var(--app-header-text-color,#fff)}
      header h1{font-size:20px;font-weight:400;margin:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
      header .sum{font-size:14px;opacity:.85;white-space:nowrap}
      @media (max-width:600px){header .sum{display:none}}
      header .sync{display:flex;align-items:center;gap:8px;font-size:14px;white-space:nowrap;min-width:0;padding-left:12px;border-left:1px solid rgba(255,255,255,.35)}
      header .sync .st{opacity:.9;overflow:hidden;text-overflow:ellipsis}
      header .sync .st.bad{font-weight:600;background:rgba(0,0,0,.25);border-radius:6px;padding:2px 8px;opacity:1}
      header .sync button.go{display:inline-flex;align-items:center;font-size:13px;border:1px solid currentColor;border-radius:8px;padding:3px 10px;opacity:.9}
      header .sync button.go:disabled{opacity:.5;cursor:default}
      @media (max-width:900px){header .sync .st{display:none}}
      header .badges{display:flex;gap:6px;align-items:center;white-space:nowrap}
      header .badge{display:inline-flex;align-items:center;gap:4px;font-size:13px;font-weight:600;color:#fff;border-radius:12px;padding:3px 10px;cursor:pointer;border:0;background:#e65100}
      header .badge.check{background:#c62828}
      header .badge:hover{filter:brightness(1.1)}
      header .month{font-size:14px;opacity:.9;white-space:nowrap;padding-left:12px;border-left:1px solid rgba(255,255,255,.35)}
      @media (max-width:1200px){header .month{display:none}}
      header .badge .nb{display:none}
      header .sync,header .badges,header .sum{flex-shrink:0}
      @media (max-width:1300px){header .badge .tx{display:none}header .badge .nb{display:inline}}
      button{background:none;border:0;color:inherit;font-size:22px;cursor:pointer;display:none}
      header .sp{flex:1}
      :host([scheme=bambu]){background:#1b1b1e;color:#efeff0}
      :host([scheme^=bambu]) header{background:#00ae42;color:#fff}
      header select{font:inherit;font-size:14px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:8px;padding:4px 8px;opacity:.9}
      header select option{color:#000}
      .wrap{max-width:1800px;margin:0 auto;padding:16px}
      @media (max-width:600px){.wrap{padding:8px}}
    </style><header><button id="menu" aria-label="menu">☰</button><h1>Gestion bobine Bambu Lab</h1><span class="sum" id="sum"></span><span class="sync" id="sync" hidden><span class="st" id="syncst"></span><button class="go" id="syncgo"></button></span><span class="badges" id="badges"></span><span class="sp"></span><span class="month" id="month" hidden></span><select id="scheme" aria-label="scheme"></select></header><div class="wrap"></div>`;
    customElements.whenDefined("bambu-filament-organiser-card").then(() => {
      this.card = document.createElement("bambu-filament-organiser-card");
      this.card.setConfig({sections: ["printer", "ams", "code", "low", "shelf", "history"], scheme: this.scheme});
      this._fillSchemes();
      this._paint();
      this.shadowRoot.querySelector(".wrap").appendChild(this.card);
      if (this._hass) this.card.hass = this._hass;
    });
    this.shadowRoot.getElementById("syncgo").onclick = () => this._syncNow();
    this._tick = setInterval(() => this._summary(), 60000);  // "12 min ago" stays right
    this.shadowRoot.getElementById("menu").onclick = () => this.dispatchEvent(new Event("hass-toggle-menu", {bubbles: true, composed: true}));
  }
  // colour scheme of the panel, remembered in this browser
  _paint() { const sc = this.scheme; if (sc && sc !== "default") this.setAttribute("scheme", sc); else this.removeAttribute("scheme"); }
  get scheme() { try { return localStorage.getItem("bfo-scheme") || "default"; } catch (e) { return "default"; } }
  _fillSchemes() {
    const sel = this.shadowRoot.getElementById("scheme"), Card = customElements.get("bambu-filament-organiser-card");
    if (!Card?.schemeNames || !this._hass) return;
    const names = Card.schemeNames(this._hass.language);
    sel.innerHTML = Object.entries(names).map(([k, v]) => `<option value="${k}" ${k === this.scheme ? "selected" : ""}>${v}</option>`).join("");
    sel.onchange = () => {
      try { localStorage.setItem("bfo-scheme", sel.value); } catch (e) {}
      this._paint();
      this.card.setConfig({sections: ["printer", "ams", "code", "low", "shelf", "history"], scheme: sel.value});
      this.card.hass = this._hass;
    };
  }
  set hass(hass) { const first = !this._hass; this._hass = hass; if (this.card) { this.card.hass = hass; if (first) this._fillSchemes(); } this._summary(); }
  // "36 bobines · 22,5 kg" beside the title: the spools in stock and their filament, from the card's data
  _summary() {
    const el = this.shadowRoot.getElementById("sum"), s = this.card?._data?.summary;
    if (!el) return;
    if (!s) { el.textContent = ""; if (this.card && !this._wait) { this._wait = setTimeout(() => { this._wait = null; this._summary(); }, 1000); } return; }
    const lang = this._hass?.language || "fr", t = this.card.t || {};
    const kg = new Intl.NumberFormat(lang, {minimumFractionDigits: 1, maximumFractionDigits: 1}).format((Number(s.total_g) || 0) / 1000);
    const n = Number(s.spools) || 0;
    el.textContent = `${n} ${n === 1 ? (t.spool1 || "bobine") : (t.spoolsN || "bobines")} · ${kg} kg`;
    this._syncState(lang, t);
    this._alerts(lang, t);
  }
  // alerts as badges that lead to the section of the card, nothing when all is fine; and this month
  _alerts(lang, t) {
    const d = this.card?._data, box = this.shadowRoot.getElementById("badges"), mon = this.shadowRoot.getElementById("month");
    if (!d || !t.hdrLowN) { box.innerHTML = ""; mon.hidden = true; return; }
    const low = (d.low || []).length;
    const check = Object.values(d.slots || {}).filter(x => x?.mismatch?.problem).length;
    const badge = (cls, sec, n, text) => `<button class="badge ${cls}" data-go="${sec}" title="${text}">⚠<span class="tx"> ${text}</span><span class="nb"> ${n}</span></button>`;
    const html = (check ? badge("check", "ams", check, check === 1 ? t.hdrCheck1 : t.hdrCheckN.replace("{n}", check)) : "")
      + (low ? badge("low", "low", low, low === 1 ? t.hdrLow1 : t.hdrLowN.replace("{n}", low)) : "");
    if (box.innerHTML !== html) {
      box.innerHTML = html;
      box.querySelectorAll("[data-go]").forEach(b => b.onclick = () => this._goTo(b.dataset.go));
    }
    const m = (d.months || [])[0];
    mon.hidden = !m;
    if (m) {
      const kg = new Intl.NumberFormat(lang, {minimumFractionDigits: 1, maximumFractionDigits: 1}).format((Number(m.grams) || 0) / 1000);
      mon.textContent = `${t.month}${lang.startsWith("fr") ? " : " : ": "}${kg} kg · ${this.card.money ? this.card.money(m.cost) : (Number(m.cost) || 0).toFixed(2)}`;
    }
  }
  _goTo(sec) {
    const el = this.card?.shadowRoot?.querySelector(`[data-sec="${sec}"]`);
    if (!el) return;
    el.scrollIntoView({behavior: "smooth", block: "start"});
    el.animate([{boxShadow: "0 0 0 3px #ff9800"}, {boxShadow: "0 0 0 3px transparent"}], {duration: 1600, easing: "ease-out"});
  }
  // last two-way sync with Bambu Studio, and a button to run it now
  _syncState(lang, t) {
    const box = this.shadowRoot.getElementById("sync"), st = this.shadowRoot.getElementById("syncst"), go = this.shadowRoot.getElementById("syncgo");
    const d = this.card?._data;
    if (!d || !t.hdrSync) { box.hidden = true; return; }
    box.hidden = false;
    const last = d.bambu_sync || {};
    go.textContent = this._busy ? t.hdrSyncing : t.hdrSync;
    go.disabled = !!this._busy;
    st.classList.remove("bad");
    st.title = last.error || "";
    if (last.login_refused) { st.textContent = "⚠ " + t.hdrSyncLogin; st.classList.add("bad"); return; }
    if (!last.at) { st.textContent = t.hdrSyncNever; return; }
    if (last.ok === false) { st.textContent = "⚠ " + t.hdrSyncErr; st.classList.add("bad"); return; }
    st.textContent = "✓ " + t.hdrSyncOk.replace("{t}", this._ago(last.at, lang));
  }
  _ago(at, lang) {
    const s = Math.round(Date.now() / 1000 - at), rtf = new Intl.RelativeTimeFormat(lang, {numeric: "auto"});
    if (s < 60) return rtf.format(0, "second");
    if (s < 3600) return rtf.format(-Math.round(s / 60), "minute");
    if (s < 86400) return rtf.format(-Math.round(s / 3600), "hour");
    return rtf.format(-Math.round(s / 86400), "day");
  }
  async _syncNow() {
    if (this._busy || !this._hass) return;
    this._busy = true; this._summary();
    try {
      await this._hass.callService("bambu_filament_organiser", "filament_manager_sync", {}, undefined, false, true);
    } catch (e) {
      // the error is kept by the integration and shown here as "sync failed" (details in the tooltip)
    } finally {
      this._busy = false; this._summary();
    }
  }
  disconnectedCallback() { clearInterval(this._tick); this._tick = null; }
  connectedCallback() { if (!this._tick) this._tick = setInterval(() => this._summary(), 60000); }
  set narrow(v) { this.shadowRoot.getElementById("menu").style.display = v ? "block" : "none"; }
  set panel(v) {}
}
if (!customElements.get("bambu-filament-organiser-panel")) customElements.define("bambu-filament-organiser-panel", FilamentOrganiserPanel);

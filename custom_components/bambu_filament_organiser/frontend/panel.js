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
      button{background:none;border:0;color:inherit;font-size:22px;cursor:pointer;display:none}
      header .sp{flex:1}
      :host([scheme=bambu]){background:#1b1b1e;color:#efeff0}
      :host([scheme^=bambu]) header{background:#00ae42;color:#fff}
      header select{font:inherit;font-size:14px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:8px;padding:4px 8px;opacity:.9}
      header select option{color:#000}
      .wrap{max-width:1800px;margin:0 auto;padding:16px}
      @media (max-width:600px){.wrap{padding:8px}}
    </style><header><button id="menu" aria-label="menu">☰</button><h1>Gestion bobine Bambu Lab</h1><span class="sum" id="sum"></span><span class="sp"></span><select id="scheme" aria-label="scheme"></select></header><div class="wrap"></div>`;
    customElements.whenDefined("bambu-filament-organiser-card").then(() => {
      this.card = document.createElement("bambu-filament-organiser-card");
      this.card.setConfig({sections: ["printer", "ams", "code", "low", "shelf", "history"], scheme: this.scheme});
      this._fillSchemes();
      this._paint();
      this.shadowRoot.querySelector(".wrap").appendChild(this.card);
      if (this._hass) this.card.hass = this._hass;
    });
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
  }
  set narrow(v) { this.shadowRoot.getElementById("menu").style.display = v ? "block" : "none"; }
  set panel(v) {}
}
if (!customElements.get("bambu-filament-organiser-panel")) customElements.define("bambu-filament-organiser-panel", FilamentOrganiserPanel);

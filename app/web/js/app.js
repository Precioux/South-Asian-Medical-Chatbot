(function () {
  "use strict";
  const I = window.I18N, LANGS = window.LANGS;
  const API = (window.FG_API || "") + "/api";

  /* Emergency shortcuts: section numbers of the guideline (Part 1), with a short name in each language. Khmer and Lao
     names reuse the team's term list (data/glossary.json) and bank wording where possible; to be checked by native
     clinicians. */
  const TILES = [
    { sec: 14, icon: "heart", label: { en: "Cardiac arrest", vi: "Ngừng tim", km: "ការឈប់បេះដូង", lo: "ຫົວໃຈຢຸດເຕັ້ນ" } },
    { sec: 8, icon: "alert", label: { en: "Anaphylaxis", vi: "Phản vệ", km: "ប្រតិកម្ម​អាឡែរហ្សី​ធ្ងន់ធ្ងរ", lo: "ອາການແພ້ຮຸນແຮງ" } },
    { sec: 4, icon: "activity", label: { en: "Shock", vi: "Sốc", km: "ស្ហុក", lo: "ຊ໊ອກ" } },
    { sec: 5, icon: "drop", label: { en: "Hemorrhagic shock", vi: "Sốc xuất huyết", km: "ស្ហុកដោយបាត់បង់ឈាម", lo: "ຊ໊ອກຈາກເລືອດອອກ" } },
    { sec: 6, icon: "brain", label: { en: "Stroke", vi: "Đột quỵ", km: "ដាច់សរសៃឈាមខួរក្បាល", lo: "ເສັ້ນເລືອດສະໝອງ" } },
    { sec: 9, icon: "flask", label: { en: "Poisoning", vi: "Ngộ độc", km: "ការពុល", lo: "ການເປັນພິດ" } },
    { sec: 26, icon: "alert", label: { en: "Snake bite", vi: "Rắn cắn", km: "ពស់ចឹក", lo: "ງູກັດ" } },
    { sec: 20, icon: "activity", label: { en: "Hyperkalemia", vi: "Tăng kali máu", km: "ប៉ូតាស្យូមខ្ពស់ក្នុងឈាម", lo: "ໂພແຕເຊັຽມສູງ" } }
  ];
  /* Example questions for the chat, the same 4 cases in each language (medical words kept in English in brackets
     where a Khmer or Lao reader may know the English term better). */
  const SAMPLES_BY_LANG = {
    en: ["My patient has anuria and acute renal failure. What should I do?",
      "Adrenaline dose for anaphylaxis in an adult?", "Potassium is 7.5 and the ECG shows peaked T waves. What do I give?",
      "Snake bite on the leg, the whole leg is swelling. What should I do?"],
    vi: ["Bệnh nhân của tôi bị vô niệu và suy thận cấp. Tôi nên làm gì?",
      "Liều adrenaline cho phản vệ ở người lớn?", "Kali máu 7,5 và điện tâm đồ có sóng T cao nhọn. Tôi nên cho thuốc gì?",
      "Bị rắn cắn ở chân, cả chân đang sưng. Tôi nên làm gì?"],
    km: ["អ្នកជំងឺរបស់ខ្ញុំគ្មានទឹកនោម (anuria) និងខ្សោយតម្រងនោមស្រួចស្រាវ (acute renal failure)។ តើខ្ញុំគួរធ្វើអ្វី?",
      "កម្រិតថ្នាំ Adrenaline សម្រាប់ប្រតិកម្មអាឡែរហ្សីធ្ងន់ធ្ងរ (anaphylaxis) ចំពោះមនុស្សពេញវ័យ?",
      "ប៉ូតាស្យូម 7.5 ហើយ ECG មានរលក T ស្រួច (peaked T waves)។ តើខ្ញុំគួរឲ្យថ្នាំអ្វី?",
      "ពស់ចឹកជើង ហើយជើងទាំងមូលកំពុងហើម។ តើខ្ញុំគួរធ្វើអ្វី?"],
    lo: ["ຄົນເຈັບຂອງຂ້ອຍບໍ່ມີປັດສະວະ (anuria) ແລະ ໄຕວາຍສ້ຽບພັນ (acute renal failure). ຂ້ອຍຄວນເຮັດແນວໃດ?",
      "ຂະໜາດຢາ Adrenaline ສຳລັບອາການແພ້ຮຸນແຮງ (anaphylaxis) ໃນຜູ້ໃຫຍ່?",
      "ໂພແຕເຊັຽມ 7.5 ແລະ ECG ມີຄື້ນ T ແຫຼມສູງ (peaked T waves). ຂ້ອຍຄວນໃຫ້ຢາຫຍັງ?",
      "ງູກັດຂາ, ຂາທັງໝົດກຳລັງບວມ. ຂ້ອຍຄວນເຮັດແນວໃດ?"]
  };
  const samples = () => SAMPLES_BY_LANG[state.lang] || SAMPLES_BY_LANG.en;
  const tileLabel = (x) => x.label[state.lang] || x.label.en;
  const secTitle = (s) => s.title || s.title_en || "";
  /* Offline mode examples: the same 4 test questions from the team's split, in each language. */
  const OFF_EX = {"en": ["What additional treatments are recommended alongside epinephrine for anaphylaxis?", "How much Dextrose (glucose) should be given to an adult with insulin or oral hypoglycemic overdose?", "What oxygen saturation should I aim for in a recovering patient?", "Early hyperkalemia signs?"], "km": ["អ្វីជាការព្យាបាលបន្ថែមដែលគួរណែនាំរួមជាមួយ epinephrine សម្រាប់ប្រតិកម្ម​អាឡែរហ្សី​ធ្ងន់ធ្ងរ?", "មនុស្សពេញវ័យដែលប្រើប្រាស់លើស Insulin ឬថ្នាំបន្ថែមក្លូវជាតិឈាម ត្រូវឲ្យ Dextrose (glucose) ប៉ុន្មាន?", "តើខ្ញុំគួរតែបម្រុងទុកការឆ្អែតអុកស៊ីសែនប៉ុន្មាននៅក្នុងអ្នកជំងឺដែលកំពុងជាសះស្បើយ?", "សញ្ញាដំបូងនៃភាពខ្ពស់នៃប៉ូតាស្យូម?"], "lo": ["ການປິ່ນປົວເພີ່ມເຕີມທີ່ແນະນໍາພ້ອມກັບ ເອພິເນຟຣິນ (Epinephrine) ສໍາລັບອາການແພ້ຮຸນແຮງ (Anaphylaxis) ແມ່ນຫຍັງ?", "ຄວນໃຫ້ Dextrose (glucose) ແກ່ຜູ້ໃຫຍ່ທີ່ໃຊ້ຢາເກີນຂະໜາດ insulin ຫຼື oral hypoglycemic ເທົ່າໃດ?", "ຕ້ອງມີລະດັບອົກຊີເຈນເທົ່າໃດໃນຜູ້ປ່ວຍທີ່ຟື້ນໂຕ?", "ອາການເລີ່ມຕົ້ນຂອງໂພແຕເຊັຽມສູງແມ່ນຫຍັງ?"], "vi": ["Những điều trị bổ sung nào được khuyến cáo cùng với epinephrine cho phản vệ?", "Cần dùng bao nhiêu Dextrose (glucose) cho người lớn bị quá liều insulin hoặc thuốc hạ đường huyết đường uống?", "Nên duy trì độ bão hòa oxy ở mức nào cho bệnh nhân đang hồi phục?", "Dấu hiệu tăng kali máu sớm?"]};

  /* ---------------- State ---------------- */
  const store = {
    get(k, d) { try { const v = localStorage.getItem("fg_" + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem("fg_" + k, JSON.stringify(v)); } catch (e) { /* storage unavailable */ } }
  };
  const state = {
    lang: store.get("lang", "en"), accepted: store.get("accepted", false), size: store.get("size", "m"),
    online: navigator.onLine !== false, checked: false, chat: [], busy: false, openSrc: null, thread: [], feedback: {}, collapsed: {}, showEnAns: {}, sections: null,
    sectionCache: {}, guideFilter: "", toast: null,
    off: { q: "", busy: false, res: null, err: null, open: null, sec: null, item: {}, showEn: {}, passage: {}, mode: null }
  };
  const save = () => { store.set("lang", state.lang); store.set("accepted", state.accepted); store.set("size", state.size); };
  const t = (k) => (I[state.lang] && I[state.lang][k]) || I.en[k] || k;
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  /* Doses, thresholds and durations stand out. Applied to already-escaped text. */
  const DOSE = /(\d+(?:[.,]\d+)?(?:\s?(?:–|-|to)\s?\d+(?:[.,]\d+)?)?\s?(?:mg\/kg\/h(?:r)?|mg\/kg\/day|mg\/kg|mcg\/kg\/min|mcg\/kg\/h|mcg\/kg|mcg\/min|mcg\/mn|mL\/kg\/h(?:r)?|ml\/kg\/h(?:r)?|mL\/h|ml\/h|mL\/kg|ml\/kg|mmHg|mm Hg|mmol\/L|mEq\/L|mg\/dL|mg|mcg|µg|μg|g|mL|ml|L|IU|units?|%|minutes|mins?|mn|hours?|hrs?|h|days?)(?![A-Za-z]))/g;
  const dose = (h) => h.replace(DOSE, '<mark class="dose">$1</mark>');

  /* Markdown-lite for the guideline chunks: tables, headings, bullets. Input is escaped first. */
  function md(src, highlight) {
    let h = esc(src).replace(/&lt;br\s*\/?&gt;/gi, "<br>");
    if (highlight) {
      const e = esc(highlight).trim();
      if (e.length > 12) { const i = h.indexOf(e); if (i >= 0) h = h.slice(0, i) + '<mark class="ev">' + e + "</mark>" + h.slice(i + e.length); }
    }
    const lines = h.split("\n"), out = [];
    let i = 0;
    while (i < lines.length) {
      const l = lines[i];
      if (/^\s*\|/.test(l)) {
        const rows = [];
        while (i < lines.length && /^\s*\|/.test(lines[i])) { rows.push(lines[i]); i++; }
        const cells = rows.filter((r) => !/^\s*\|[\s:|-]+\|\s*$/.test(r)).map((r) => r.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim()));
        out.push('<div class="tw"><table>' + cells.map((r, k) => "<tr>" + r.map((c) => k === 0 ? `<th>${c}</th>` : `<td>${c}</td>`).join("") + "</tr>").join("") + "</table></div>");
        continue;
      }
      if (/^\s*#{1,6}\s/.test(l)) out.push("<h4>" + l.replace(/^\s*#{1,6}\s/, "") + "</h4>");
      else if (/^\s*[-•▪o]\s+/.test(l)) {
        const items = [];
        while (i < lines.length && /^\s*[-•▪o]\s+/.test(lines[i])) { items.push(lines[i].replace(/^\s*[-•▪o]\s+/, "")); i++; }
        out.push("<ul>" + items.map((x) => "<li>" + x + "</li>").join("") + "</ul>");
        continue;
      } else if (l.trim()) out.push("<p>" + l + "</p>");
      i++;
    }
    return out.join("");
  }

  /* ---------------- API ---------------- */
  async function api(path, opts) {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), 15000);
    try {
      const r = await fetch(API + path, Object.assign({ signal: ctl.signal, headers: { "Content-Type": "application/json" } }, opts || {}));
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw Object.assign(new Error(j.message || "error"), { status: r.status });
      state.online = true;
      return j;
    } catch (e) {
      if (!e.status) state.online = false;
      throw e;
    } finally { clearTimeout(timer); }
  }
  const post = (p, b) => api(p, { method: "POST", body: JSON.stringify(b) });

  /* ---------------- Connection: "online" means the server answers, not just that the phone has a network ---------------- */
  const NET = { checking: false };
  async function checkServer() {
    if (NET.checking) return;
    NET.checking = true;
    let up = false;
    if (navigator.onLine !== false) {
      const ctl = new AbortController(), tm = setTimeout(() => ctl.abort(), 4000);
      try { const r = await fetch(API + "/health", { cache: "no-store", signal: ctl.signal }); up = r.ok; } catch (e) { up = false; }
      clearTimeout(tm);
    }
    NET.checking = false;
    const changed = up !== state.online || !state.checked;
    state.online = up; state.checked = true;
    if (up) { packs.refresh(); if (!phoneModel.info) phoneModel.refresh(); }
    if (changed) render();
  }
  function wentOffline() { if (state.online) { state.online = false; render(); } setTimeout(checkServer, 1500); }

  /* ---------------- Offline answers kept on the phone (one pack per language, Cache Storage) ---------------- */
  const PACKS = "fg-packs";
  const packUrl = (lang) => new URL("offline/pack-" + lang + ".json", location.href).href;
  const vecUrl = (lang) => new URL("offline/vec-" + lang + ".bin", location.href).href;
  const vecxUrl = (lang) => new URL("offline/vecx-" + lang + ".bin", location.href).href;
  const canStore = typeof caches !== "undefined" && window.isSecureContext !== false;
  const packs = {
    info: null, local: store.get("packs", {}), ix: {}, busy: {}, building: null,
    async refresh() {
      try {
        const r = await fetch("offline/index.json", { cache: "no-store" });
        if (!r.ok) return;
        this.info = (await r.json()).langs;
        // keep the current language (and every language already on the phone) up to date
        for (const l of Object.keys(this.info)) {
          if ((l === state.lang || this.local[l]) && (!this.local[l] || this.local[l].v !== this.info[l].v)) this.download(l).catch(() => {});
        }
      } catch (e) { /* offline */ }
    },
    status(l) {
      if (this.busy[l]) return "busy";
      if (!this.local[l]) return "missing";
      if (this.info && this.info[l] && this.info[l].v !== this.local[l].v) return "update";
      return "ready";
    },
    async download(l) {
      if (this.busy[l]) return this.busy[l];
      const meta = this.info && this.info[l];
      const job = (async () => {
        const r = await fetch("offline/pack-" + l + ".json" + (meta ? "?v=" + meta.v : ""), { cache: "no-store" });
        if (!r.ok) throw new Error("download failed");
        const body = await r.clone().json();
        let vec = null;
        if (body.vec) {                                       // the bank's vectors for the phone's search model
          const rv = await fetch("offline/" + body.vec.file + "?v=" + body.vec.v, { cache: "no-store" });
          if (!rv.ok) throw new Error("download failed");
          vec = rv;
        }
        let vecx = null;
        if (body.vec && body.vecx) {                          // answer + passage vectors: the section flow
          const rx = await fetch("offline/" + body.vecx.file + "?v=" + body.vecx.v, { cache: "no-store" });
          if (!rx.ok) throw new Error("download failed");
          vecx = rx;
        }
        if (canStore) {
          const c = await caches.open(PACKS);
          if (vec) await c.put(vecUrl(l), vec);
          if (vecx) await c.put(vecxUrl(l), vecx);
          await c.put(packUrl(l), r);
        } else this.memory = Object.assign(this.memory || {}, { [l]: body }, vec ? { ["vec-" + l]: await vec.arrayBuffer() } : {},
          vecx ? { ["vecx-" + l]: await vecx.arrayBuffer() } : {});
        this.local[l] = { v: body.v, bytes: meta ? meta.bytes : 0, at: Date.now() };
        store.set("packs", this.local);
        delete this.ix[l];
      })();
      this.busy[l] = job;
      render();
      try { await job; } finally { delete this.busy[l]; render(); }
    },
    async load(l) {
      if (this.ix[l]) return this.ix[l];
      let pack = this.memory && this.memory[l];
      if (!pack && canStore) { const hit = await caches.match(packUrl(l)); if (hit) pack = await hit.json(); }
      if (!pack && state.online) { await this.download(l); return this.load(l); }
      if (!pack) return null;
      this.building = l; render();
      await new Promise((ok) => setTimeout(ok, 30));        // let the "preparing" note paint first
      try {
        const ix = new window.FGOffline.Index(pack);
        if (pack.vec) {
          try {
            let buf = this.memory && this.memory["vec-" + l];
            if (!buf && canStore) { const hit = await caches.match(vecUrl(l)); if (hit) buf = await hit.arrayBuffer(); }
            if (buf) ix.setVectors(buf, pack.vec);
            if (buf && pack.vecx) {
              let xb = this.memory && this.memory["vecx-" + l];
              if (!xb && canStore) { const hx = await caches.match(vecxUrl(l)); if (hx) xb = await hx.arrayBuffer(); }
              if (xb) ix.setExtra(xb, pack.vecx);
            }
          } catch (e) { /* letters only, or sections from the stored questions only */ }
        }
        this.ix[l] = ix;
      } finally { this.building = null; }
      return this.ix[l];
    }
  };

  /* ---------------- The search model on the phone (BGE-M3 int8; Settings -> download once) ----------------
     The phone embeds the question itself and matches it against the bank's vectors (offline/vec-<lang>.bin).
     Files come from models/manifest.json (scripts/build_phone_model.py); the model file in 32 MB parts, each retried,
     then stored whole in Cache Storage "fg-model", where js/embed-worker.js reads it. */
  const MODEL_CACHE = "fg-model";
  const BASE = new URL("./", location.href).href;
  const abs = (u) => new URL(u, BASE).href;
  const embedder = {
    worker: null, seq: 0, wait: new Map(), loaded: false, loading: null, failed: null, loadMs: null, lastMs: null,
    reset() {
      if (this.worker) this.worker.terminate();
      for (const w of this.wait.values()) { clearTimeout(w.timer); w.no(new Error("reset")); }
      Object.assign(this, { worker: null, loaded: false, loading: null, failed: null });
      this.wait.clear();
    },
    call(msg, ms) {
      if (!this.worker) {
        this.worker = new Worker("js/embed-worker.js", { type: "module" });
        this.worker.onmessage = (e) => {
          const w = this.wait.get(e.data.id);
          if (!w) return;
          this.wait.delete(e.data.id); clearTimeout(w.timer);
          if (e.data.ok) w.ok(e.data); else w.no(new Error(e.data.error));
        };
        this.worker.onerror = (e) => {
          const err = new Error(e.message || "the model stopped");
          for (const w of this.wait.values()) { clearTimeout(w.timer); w.no(err); }
          this.wait.clear(); this.worker = null; this.loaded = false;
        };
      }
      const id = ++this.seq;
      return new Promise((ok, no) => {
        const timer = setTimeout(() => { this.wait.delete(id); no(new Error("timeout")); }, ms);
        this.wait.set(id, { ok, no, timer });
        this.worker.postMessage(Object.assign({ id, base: BASE }, msg));
      });
    },
    async embed(text) {
      if (typeof window.__fgTestEmbed === "function") { this.loaded = true; this.lastMs = 0; return window.__fgTestEmbed(text); }  // tests only
      if (!this.loaded) {
        if (!this.loading) this.loading = this.call({ type: "load" }, 300000)
          .then((r) => { this.loaded = true; this.loadMs = r.ms; }).finally(() => { this.loading = null; });
        await this.loading;
      }
      const r = await this.call({ type: "embed", text }, 90000);
      this.lastMs = r.ms;
      return r.vec;
    }
  };
  window.FGDebug = { embed: (text) => embedder.embed(text), model: () => ({ status: phoneModel.status(), loadMs: embedder.loadMs, lastMs: embedder.lastMs, failed: embedder.failed }) };
  const phoneModel = {
    info: null, local: store.get("phoneModel", null), busy: null, done: 0, total: 0, error: null,
    async refresh() {
      try {
        const r = await fetch("models/manifest.json", { cache: "no-store" });
        this.info = r.ok ? await r.json() : false;          // false: the server has no model for phones
      } catch (e) { /* offline */ }
      render();
    },
    status() {
      if (this.busy) return "busy";
      if (!this.local) return "missing";
      if (this.info && this.info.v !== this.local.v) return "update";
      return "ready";
    },
    usable() { const st = this.status(); return canStore && (st === "ready" || st === "update"); },
    mb() { const b = (this.info && this.info.bytes) || (this.local && this.local.bytes) || 0; return Math.round(b / 1e6); },
    async fetchPart(url, bytes, v) {
      for (let t = 0; ; t++) {
        try {
          const r = await fetch(url + "?v=" + v, { cache: "no-store" });
          if (!r.ok) throw new Error("HTTP " + r.status);
          const b = await r.blob();
          if (b.size !== bytes) throw new Error("incomplete download");
          return b;
        } catch (e) {
          if (t >= 4) throw e;
          await new Promise((ok) => setTimeout(ok, 2000 * (t + 1)));
        }
      }
    },
    async download() {
      if (this.busy) return this.busy;
      if (!this.info) await this.refresh();
      const m = this.info;
      if (!m) throw new Error("no model");
      this.busy = (async () => {
        this.error = null; this.done = 0; this.total = m.bytes; render();
        if (navigator.storage && navigator.storage.estimate) {
          const est = await navigator.storage.estimate().catch(() => ({}));
          if (est.quota && est.usage != null && est.quota - est.usage < m.bytes * 1.05) throw new Error("space");
        }
        const c = await caches.open(MODEL_CACHE);
        for (const f of m.files) {
          const key = abs(f.url), have = await c.match(key);
          if (have && have.headers.get("x-fg-sha") === f.sha256) { this.done += f.bytes; render(); continue; }
          const blobs = [];
          for (const p of f.parts || [{ url: f.url, bytes: f.bytes }]) {
            const b = await this.fetchPart(p.url, p.bytes, m.v);
            blobs.push(b); this.done += b.size; render();
          }
          const all = new Blob(blobs, { type: f.type });
          await c.put(key, new Response(all, { headers: { "Content-Type": f.type, "Content-Length": String(all.size), "x-fg-sha": f.sha256 } }));
        }
        const keep = new Set(m.files.map((f) => abs(f.url)));
        for (const k of await c.keys()) if (!keep.has(k.url)) await c.delete(k);   // files of an older model
        this.local = { v: m.v, bytes: m.bytes, at: Date.now() };
        store.set("phoneModel", this.local);
        embedder.reset();
      })();
      try { await this.busy; }
      catch (e) { this.error = e.message === "space" || (e && e.name === "QuotaExceededError") ? "space" : "net"; throw e; }
      finally { this.busy = null; render(); }
    },
    async remove() {
      embedder.reset();
      if (canStore) await caches.delete(MODEL_CACHE);
      this.local = null; this.error = null;
      store.set("phoneModel", null);
      render();
    }
  };

  /* ---------------- Icons ---------------- */
  const P = {
    check: '<path d="M5 12l5 5L20 7"/>', checkc: '<circle cx="12" cy="12" r="9"/><path d="M8.5 12.5l2.5 2.5 4.5-5"/>',
    wifioff: '<path d="M12 18h.01"/><path d="M9.2 15.2a4 4 0 0 1 5.6 0"/><path d="M6.3 12.3a8 8 0 0 1 11.4 0"/><path d="M3.5 9.4a12 12 0 0 1 17 0"/><path d="M4 4l16 16"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>', send: '<path d="M5 12h14"/><path d="M13 6l6 6-6 6"/>',
    chat: '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/>', book: '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/><path d="M9 7h6"/>',
    sliders: '<path d="M4 7h10"/><path d="M18 7h2"/><circle cx="16" cy="7" r="2"/><path d="M4 17h4"/><path d="M12 17h8"/><circle cx="10" cy="17" r="2"/>',
    file: '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/><path d="M10 13h6M10 17h4"/>', right: '<path d="M9 6l6 6-6 6"/>', left: '<path d="M15 6l-6 6 6 6"/>',
    alert: '<path d="M12 4l9 16H3z"/><path d="M12 10v4"/><path d="M12 17h.01"/>',
    heart: '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/><path d="M7 12h2l1.5-2 2 4 1.5-2H17"/>',
    activity: '<path d="M3 12h4l2-5 4 10 2-5h6"/>', drop: '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
    brain: '<path d="M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 3 3V4z"/><path d="M15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-3 3V4z"/>',
    flask: '<path d="M9 3h6"/><path d="M10 3v6l-5 9a2 2 0 0 0 1.7 3h10.6a2 2 0 0 0 1.7-3l-5-9V3"/><path d="M7.5 15h9"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
    help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7"/><path d="M12 17h.01"/>',
    up: '<path d="M7 11v9H4v-9z"/><path d="M7 11l4-7a2 2 0 0 1 3 2l-1 4h5a2 2 0 0 1 2 2.3l-1.2 6A2 2 0 0 1 16.8 20H7"/>',
    flag: '<path d="M5 21V4"/><path d="M5 4h12l-2 4 2 4H5"/>', plus: '<path d="M12 5v14M5 12h14"/>', download: '<path d="M12 4v11"/><path d="M7 10l5 5 5-5"/><path d="M5 20h14"/>',
    mark: '<path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z"/><path d="M12 8v6M9 11h6"/>',
    eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    refresh: '<path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 5v6h-6"/>',
    shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>'
  };
  const ic = (n, cls) => `<svg class="i ${cls || ""}" viewBox="0 0 24 24" aria-hidden="true">${P[n] || ""}</svg>`;

  /* ---------------- Routing ---------------- */
  function route() { const p = location.hash.replace(/^#\/?/, "").split("/"); return { name: p[0] || "", a: p[1], b: p[2] }; }
  const go = (path) => { if (location.hash === "#/" + path) render(); else location.hash = "#/" + path; };

  /* ---------------- Conversation (RAG chat: /api/chat, server-sent events) ---------------- */
  // state.chat: [{role:"user", text}, {role:"assistant", kind, text, sources, claims, checks, suggestions, emergency, busy}]
  const history = () => state.chat.filter((m) => m.role === "user" || (m.role === "assistant" && m.kind === "answer" && !m.busy && m.text))
    .map((m) => ({ role: m.role, content: m.text }));

  async function send(text) {
    text = (text || "").trim();
    if (!text || state.busy) return;
    if (state.checked && !state.online) { go("offline"); offSearch(text); return; }
    state.chat.push({ role: "user", text });
    const msgs = history();
    const m = { role: "assistant", kind: "answer", text: "", sources: [], claims: [], checks: null, suggestions: [], busy: true };
    state.chat.push(m);
    state.busy = true;
    goChat();
    try {
      const r = await fetch(API + "/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ messages: msgs, lang: state.lang }) });
      if (!r.ok) { const j = await r.json().catch(() => ({})); throw Object.assign(new Error(j.message || "error"), { status: r.status }); }
      state.online = true;
      const reader = r.body.getReader(), dec = new TextDecoder();
      let buf = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        let i;
        while ((i = buf.indexOf("\n\n")) >= 0) {
          const block = buf.slice(0, i); buf = buf.slice(i + 2);
          const line = block.split("\n").find((l) => l.startsWith("data: "));
          if (line) onEvent(m, JSON.parse(line.slice(6)));
        }
      }
    } catch (e) {
      m.kind = "error"; m.status = e.status; m.retryText = text;
      if (!e.status) wentOffline();
    }
    m.busy = false; state.busy = false;
    render();
  }
  function onEvent(m, ev) {
    switch (ev.type) {
      case "sources": m.sources = ev.sources; m.emergency = ev.emergency; break;
      case "status": m.stage = ev.stage; break;
      case "delta": m.text += ev.text; break;
      case "done": Object.assign(m, { text: ev.text, claims: ev.claims || [], checks: ev.checks, suggestions: ev.suggestions || [], emergency: ev.emergency || m.emergency, text_en: ev.text_en || null, translation: ev.translation || null }); break;
      case "not_covered": m.kind = "not_covered"; break;
      case "refused": m.kind = "refused"; m.text = ev.text; break;
      case "llm_unavailable": m.kind = "llm_unavailable"; m.suggestions = ev.suggestions || []; break;
      case "error": m.kind = "error"; break;
    }
    paint(m);
  }
  /* Repaint one assistant bubble while it streams (keeps the composer and scroll position). */
  let paintTimer = null;
  function paint(m) {
    if (paintTimer) return;
    paintTimer = setTimeout(() => {
      paintTimer = null;
      const idx = state.chat.indexOf(m), el = document.getElementById("msg-" + idx);
      if (!el) { render(); return; }
      el.outerHTML = renderAssistant(m, idx);
      const sc = document.getElementById("scroller");
      if (sc && sc.scrollHeight - sc.scrollTop - sc.clientHeight < 160) sc.scrollTop = sc.scrollHeight;
    }, 60);
  }
  function goChat() { if (route().name !== "chat") go("chat"); else render(); }

  /* Answer text: lists, bold, dose highlighting, [n] source tags as buttons, failed claims marked. */
  function answerHtml(m, idx) {
    const flagged = new Set((m.claims || []).filter((c) => c.status === "flagged").map((c) => c.text));
    const lines = (m.text || "").split("\n");
    const out = [];
    let list = null;
    const inline = (s) => {
      let h = esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
      h = dose(h);
      for (const c of flagged) {
        const e = esc(c).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
        const ed = dose(e);
        if (h.includes(ed)) h = h.replace(ed, `<span class="flag" title="${esc(t("notInSource"))}">${ed}</span>`);
      }
      return h.replace(/\[(\d{1,2})\]/g, (x, n) => (m.sources || []).some((s) => s.n === +n)
        ? `<button class="tag" data-src="${idx}:${n}" aria-label="${esc(t("source"))} ${n}">${n}</button>` : `<span class="tag bad">${n}</span>`);
    };
    for (const raw of lines) {
      const l = raw.trim();
      if (!l) { list = null; continue; }
      const num = l.match(/^(\d{1,2})[.)]\s+(.*)$/), bul = l.match(/^[-*•]\s+(.*)$/);
      if (num || bul) {
        const type = num ? "ol" : "ul";
        if (!list || list.type !== type) { list = { type, items: [] }; out.push(list); }
        list.items.push(inline(num ? num[2] : bul[1]));
      } else { list = null; out.push(`<p>${inline(l.replace(/^#+\s*/, ""))}</p>`); }
    }
    return out.map((b) => typeof b === "string" ? b : `<${b.type}>${b.items.map((x) => `<li>${x}</li>`).join("")}</${b.type}>`).join("");
  }

  function renderAssistant(m, idx) {
    const id = `id="msg-${idx}"`;
    if (m.kind === "not_covered") return `<div class="bot card" ${id}>${renderNotCoveredInner()}</div>`;
    if (m.kind === "refused") return `<div class="bot card" ${id}><div class="status danger">${ic("alert", "sm")}${esc(m.text)}</div></div>`;
    if (m.kind === "error") return `<div class="bot card" ${id}><div class="status danger">${ic("wifioff", "sm")}${esc(t("netErr"))}</div><div class="card-pad"><button class="linkbtn" data-resend="${idx}">${ic("refresh", "sm")}${esc(t("retry"))}</button>${!m.status ? `<br><button class="linkbtn" data-offq="${esc(m.retryText || "")}">${ic("search", "sm")}${esc(t("searchPhone"))}</button>` : ""}</div></div>`;
    const reading = m.busy && !m.text;
    const secs = [...new Map((m.sources || []).map((s) => [s.section, s])).values()];
    const fb = state.feedback[idx];
    return `<div class="bot card answer" ${id}>
      ${m.emergency ? `<div class="status danger">${ic("alert", "sm")}${esc(t("emergencyBanner"))}</div>` : ""}
      ${m.kind === "llm_unavailable" ? `<div class="status warn">${ic("info", "sm")}${esc(t("aiUnavailable"))}</div>` : ""}
      <div class="card-pad">
        ${reading ? `<div class="loadingcard" style="padding:0"><span class="b"></span><span>${m.stage ? esc(t(m.stage === "translating" ? "stageTranslating" : "stageWriting")) : esc(t("reading")) + (secs.length ? " " + secs.map((s) => "§" + s.section + " " + esc(s.section_title_lang || s.section_title)).join(", ") : "…")}</span></div>` : ""}
        ${m.text ? `<div class="answer-md">${answerHtml(m, idx)}${m.busy ? '<span class="caret"></span>' : ""}</div>` : ""}
        ${!m.busy && m.translation && m.translation.english_kept ? `<div class="notice" style="margin-top:8px">${esc(t("keptEnglish").replace("{n}", m.translation.english_kept))}</div>` : ""}
        ${!m.busy && m.text_en && m.text_en !== m.text ? `<button class="linkbtn" data-showen="${idx}">${ic("globe", "sm")}${esc(t(state.showEnAns[idx] ? "hideEnglishAnswer" : "showEnglishAnswer"))}</button>
          ${state.showEnAns[idx] ? `<div class="excerpt md" lang="en"><span class="orig">${esc(t("englishAnswer"))}</span>${answerHtml({ text: m.text_en, claims: m.claims, sources: m.sources }, idx)}</div>` : ""}` : ""}
      </div>
      ${!m.busy && m.checks && m.checks.status === "ok" ? `<div class="check ok">${ic("shield", "sm")}<span>${esc(t("checkedOk").replace("{n}", m.checks.checked))}</span></div>` : ""}
      ${!m.busy && m.checks && m.checks.status === "warn" ? `<div class="check warn">${ic("alert", "sm")}<span>${esc(m.checks.flagged === 1 ? t("checkedWarn1") : t("checkedWarn").replace("{n}", m.checks.flagged))}</span></div>` : ""}
      ${!m.busy && m.checks && m.checks.status === "removed" ? `<div class="check ok">${ic("shield", "sm")}<span>${esc(t("checkedOk").replace("{n}", m.checks.checked))}</span></div><div class="check warn">${ic("alert", "sm")}<span>${esc(m.checks.removed === 1 ? t("removed1") : t("removedN").replace("{n}", m.checks.removed))}</span></div>` : ""}
      ${(m.sources || []).length ? `<div class="divider"></div><div class="source"><div class="lbl">${esc(t("source"))}</div>
        ${m.sources.map((s) => { const open = state.openSrc === idx + ":" + s.n; return `
          <button class="srcrow ${open ? "on" : ""}" data-src="${idx}:${s.n}"><span class="tag">${s.n}</span><span class="st">${esc(state.lang !== "en" && s.citation_lang ? s.citation_lang : s.citation)}</span>${ic(open ? "eye" : "right", "sm")}</button>
          ${open ? `<div class="excerpt md" lang="${state.lang !== "en" && s.text ? state.lang : "en"}"><span class="orig">${esc(t("original"))}</span>${(s.errata || []).map((e) => `<div class="status warn" style="margin:6px 0">${ic("alert", "sm")}<span>${esc(t("erratum"))}: ${esc(e.where || "")}: printed “${esc(e.printed || "")}”. ${esc(e.note || "")}</span></div>`).join("")}${md(state.lang !== "en" && s.text ? s.text : s.text_en)}${state.lang !== "en" && s.text ? `<span class="orig" style="margin-top:10px">${esc(t("offEnOrig"))}</span><div lang="en">${md(s.text_en)}</div>` : ""}
            <button class="linkbtn" data-go="section/${s.section}/${esc(s.chunk_id)}">${ic("file", "sm")}${esc(t("openSection"))}</button></div>` : ""}`; }).join("")}
        </div>` : ""}
      ${!m.busy && (m.suggestions || []).length ? `<div class="siblings"><div class="lbl">${ic("help", "sm")}${esc(t("alsoAsk"))}</div>
        <div class="chips">${m.suggestions.map((q) => `<button class="chip soft" data-ask="${esc(q)}">${esc(q)}</button>`).join("")}</div></div>` : ""}
      ${!m.busy && m.kind === "answer" && m.text ? `<div class="feedback">${fb === "thanks" ? `<span style="font-size:14px;color:var(--brand-ink)">${ic("checkc", "sm")} ${esc(t("thanks"))}</span>`
        : fb === "wrong" ? [["wrong_number", "fbWrongNum"], ["not_what_i_asked", "fbNotAsked"], ["hard_to_understand", "fbHard"]].map(([v, k]) => `<button class="fb" data-fb="${idx}" data-v="${v}">${esc(t(k))}</button>`).join("")
        : `<button class="fb" data-fb="${idx}" data-v="helpful">${ic("up", "sm")}${esc(t("helpful"))}</button><button class="fb" data-fb="${idx}" data-v="wrong">${ic("flag", "sm")}${esc(t("wrong"))}</button>`}</div>
        <div class="safety">${ic("info", "sm")}<span>${esc(t("safety"))}</span></div>` : ""}
    </div>`;
  }
  function renderNotCoveredInner() {
    return `<div class="status danger">${ic("info", "sm")}${esc(t("notCovered"))}</div>
      <div class="card-pad"><p style="margin:0 0 14px">${esc(t("notCoveredBody"))}</p>
      <div style="font-size:13.5px;font-weight:700;color:var(--ink-2);margin-bottom:8px">${esc(t("covers"))}</div>
      <div class="chips"><button class="chip soft" data-go="guide">${esc(t("ch1"))}</button><button class="chip soft" data-go="guide">${esc(t("ch2"))}</button></div></div>`;
  }

  /* ---------------- Shell ---------------- */
  function appbar(extra) {
    const off = state.checked ? !state.online : navigator.onLine === false;
    return `
      <div class="demo-ribbon">${esc(t("pilot"))}</div>
      <header class="appbar">${extra || ""}
        <div class="title"><div class="name">${esc(t("appName"))}</div><div class="sub">${esc(t("appSub"))}</div></div>
        <span class="conn ${off ? "off" : ""}" role="status"><span class="dot"></span>${esc(off ? t("offline") : t("online"))}</span>
      </header>`;
  }
  function nav(active) {
    const b = (id, icon, label, to) => `<button class="${active === id ? "on" : ""}" data-go="${to}" aria-current="${active === id ? "page" : "false"}">${ic(icon)}<span>${esc(t(label))}</span></button>`;
    return `<nav class="nav">${b("ask", "chat", "navAsk", "home")}${b("offline", "search", "navOffline", "offline")}${b("guide", "book", "navGuide", "guide")}${b("settings", "sliders", "navSettings", "settings")}</nav>`;
  }
  const toast = () => state.toast ? `<div class="toast" role="status">${ic("checkc", "sm")}<span>${esc(state.toast)}</span></div>` : "";
  const enNote = () => "";

  /* ---------------- Screens ---------------- */
  function screenWelcome() {
    return `<div class="welcome">
      <div class="mark">${ic("mark")}</div><h1>${esc(t("appName"))}</h1><p class="lead">${esc(t("tagline"))}</p>
      <div class="section-title" style="margin-top:0">${esc(t("chooseLang"))}</div>
      <div class="langs" role="radiogroup">${LANGS.map((l) => `
        <button class="lang ${state.lang === l.code ? "on" : ""}" role="radio" aria-checked="${state.lang === l.code}" data-lang="${l.code}" lang="${l.code}">
          <span><span class="native">${esc(l.native)}</span><br><span class="en">${esc(l.english)}</span></span><span class="radio"></span></button>`).join("")}</div>
      <div class="spacer"></div>
      <button class="btn primary block" data-go="intro">${esc(t("continue"))}</button>
      <div class="fine">${esc(t("changeLater"))}</div></div>`;
  }
  function screenIntro() {
    const item = (icon, h, p) => `<div class="intro-item"><div class="ic">${ic(icon)}</div><div><h3>${esc(t(h))}</h3><p>${esc(t(p))}</p></div></div>`;
    return `<div class="welcome">
      <button class="linkbtn" data-go="welcome" style="align-self:flex-start;margin:-10px 0 6px">${ic("left", "sm")}${esc(t("back"))}</button>
      <h1>${esc(t("howTitle"))}</h1>
      <div class="intro-list">${item("chat", "how1t", "how1b")}${item("file", "how2t", "how2b")}${item("help", "how4t", "how4b")}</div>
      <div class="callout">${ic("alert")}<div>${esc(t("disclaimer"))} ${esc(t("noPatientNames"))}</div></div>
      <div class="spacer"></div>
      <button class="btn primary block" data-act="accept">${esc(t("understand"))}</button></div>`;
  }
  function screenHome() {
    return `${appbar()}
      <main class="main flush">
        <div class="ask-hero"><h2>${esc(t("askHero"))}</h2>
          ${state.checked && !state.online ? `<div class="callout offline" style="margin:0 0 12px">${ic("wifioff")}<div>${esc(t("offlineHome"))}</div></div>` : ""}
          <button class="askbox" data-go="${state.checked && !state.online ? "offline" : "chat"}" data-focus="1">${ic("search")}<span class="ph">${esc(t("askPlaceholder"))}</span><span class="go">${ic("send")}</span></button></div>
        <div style="padding:4px 16px 24px">
          <div class="section-title">${esc(t("tryAsking"))}</div>
          <div class="chips">${state.checked && !state.online ? (OFF_EX[state.lang] || []).map((q) => `<button class="chip" lang="${state.lang}" data-offq="${esc(q)}">${esc(q)}</button>`).join("") : samples().map((q) => `<button class="chip" lang="${state.lang}" data-ask="${esc(q)}">${esc(q)}</button>`).join("")}</div>
          <div class="section-title">${esc(t("emergency"))}</div>
          <div class="tiles">${TILES.map((x) => `<button class="tile" data-go="section/${x.sec}"><span class="ti">${ic(x.icon)}</span><span class="tl" lang="${state.lang}">${esc(tileLabel(x))}</span><span class="tm">§${x.sec}</span></button>`).join("")}</div>
          <div class="section-title">${esc(t("browse"))}</div>
          <div class="chapters">
            <button class="row-card" data-go="guide"><span class="num">I</span><span class="rc-main"><span class="rc-t">${esc(t("ch1"))}</span><br><span class="rc-s">27 ${esc(t("sections"))}</span></span>${ic("right")}</button>
            <button class="row-card" data-go="guide"><span class="num">II</span><span class="rc-main"><span class="rc-t">${esc(t("ch2"))}</span><br><span class="rc-s">24 ${esc(t("sections"))}</span></span>${ic("right")}</button>
          </div></div>
      </main>${nav("ask")}${toast()}`;
  }
  function screenChat() {
    const empty = state.chat.length === 0;
    const back = `<button class="iconbtn" data-go="home" aria-label="${esc(t("back"))}">${ic("left")}</button>`;
    return `${appbar(back)}
      <main class="main" id="scroller">
        ${state.checked && !state.online ? `<div class="callout offline">${ic("wifioff")}<div>${esc(t("offlineChat"))}<br><button class="linkbtn" data-go="offline">${ic("search", "sm")}${esc(t("searchPhone"))}</button></div></div>` : ""}
        ${empty ? `<div class="hello card"><div class="card-pad"><p class="matched" style="margin-bottom:6px">${esc(t("helloTitle"))}</p><p class="lead-sm" style="margin:0">${esc(t("helloBody"))}</p></div></div>
          <div class="section-title">${esc(t("tryAsking"))}</div><div class="chips">${samples().map((q) => `<button class="chip" lang="${state.lang}" data-ask="${esc(q)}">${esc(q)}</button>`).join("")}</div>` : ""}
        <div class="thread">${state.chat.map((m, i) => m.role === "user" ? `<div class="msg-user">${esc(m.text)}</div>` : renderAssistant(m, i)).join("")}</div>
        ${!empty && !state.busy ? `<div style="text-align:center;margin-top:16px"><button class="linkbtn" data-act="new">${ic("plus", "sm")}${esc(t("newQ"))}</button></div>` : ""}
      </main>
      <div class="hint">${esc(t("noPatientNames"))}</div>
      <form class="composer" data-form="ask">
        <label class="sr-only" for="q">${esc(t("askPlaceholder"))}</label>
        <textarea id="q" rows="1" maxlength="1000" placeholder="${esc(state.chat.length ? t("followUp") : t("askPlaceholder"))}" enterkeyhint="send"></textarea>
        <button class="send" type="submit" aria-label="${esc(t("send"))}" ${state.busy ? "disabled" : ""}>${ic("send")}</button>
      </form>${toast()}`;
  }

  /* ---------------- Offline mode, the team's flow: 3 closest sections first, then the closest stored questions
     inside the picked section, in the chosen language (nothing generated) ---------------- */
  async function offSearch(q, mode) {
    const o = state.off;
    q = (q || "").trim();
    if (!q || o.busy) return;
    Object.assign(o, { q, busy: true, err: null, open: null, sec: null });
    render();
    let res = null;
    if (state.online) {
      try { res = await post("/offline", { q, lang: state.lang, mode: mode || o.mode || undefined }); res.where = "server"; o.mode = res.mode; }
      catch (e) { if (e.status === 429) { o.err = e.message; } else if (!e.status) wentOffline(); }
    }
    if (!res && !o.err) {
      const ix = await packs.load(state.lang).catch(() => null);
      if (ix) {
        let qv = null;
        if (ix.hasVectors && phoneModel.usable()) {          // embed the question on the phone, match by meaning
          o.modelStart = !embedder.loaded; render();
          try { qv = await embedder.embed(q); embedder.failed = null; }
          catch (e) { embedder.failed = String(e.message || e); }
          o.modelStart = false;
        }
        res = ix.sectionSearch(q, { qv });
        res.where = "phone";
        res.embedMs = qv ? embedder.lastMs : null;
        for (const sec of res.sections) for (const x of sec.results) o.item[x.qa_id + "|" + state.lang] = { answer_en: x.answer_en, chunk: { text: x.passage, text_en: x.passage_en }, warnings: x.warnings };
      } else o.err = t("offNoPack");
    }
    o.res = res;
    o.busy = false;
    render();
  }
  async function offOpen(id) {
    const o = state.off;
    o.open = o.open === id ? null : id;
    const key = id + "|" + state.lang;
    if (o.open && !o.item[key] && state.online) {
      render();
      try { o.item[key] = await api("/item/" + encodeURIComponent(id) + "?lang=" + state.lang); } catch (e) { o.item[key] = { error: true }; }
    }
    render();
  }
  function offCard(x) {
    const o = state.off, L = state.lang, open = o.open === x.qa_id, it = o.item[x.qa_id + "|" + L];
    const pages = x.pages && x.pages.length ? `${t("page")} ${x.pages[0]}${x.pages.length > 1 ? "–" + x.pages[x.pages.length - 1] : ""}` : "";
    let body = "";
    if (open) {
      const warn = it && it.warnings && it.warnings.length ? it.warnings.map((w) => `<div class="status warn" style="margin:10px 0 0;border-radius:10px">${ic("alert", "sm")}<span>${esc(t(w === "translation_flagged" ? "offTrWarn" : "imgWarn"))}</span></div>`).join("") : "";
      const psg = o.passage[x.qa_id] && it && it.chunk ? `<div class="excerpt md" lang="${L}">${md(it.chunk.text || it.chunk.text_en)}</div>` : "";
      const en = L !== "en" && o.showEn[x.qa_id] && it ? `<div class="excerpt md" lang="en"><span class="orig">${esc(t("offEnOrig"))}</span><p><strong>${esc(it.answer_en || "")}</strong></p>${o.passage[x.qa_id] && it.chunk ? md(it.chunk.text_en || "") : ""}</div>` : "";
      body = `<div class="off-body">
        <div class="lbl">${esc(t("fromGuide"))}</div>
        <div class="off-ans md" lang="${L}">${md(x.answer)}</div>
        <div class="off-cit">${ic("file", "sm")}<span>${esc(x.citation)}</span></div>
        ${it && it.error ? `<div class="notice">${esc(t("netErr"))}</div>` : ""}${warn}
        <div class="src-actions">
          <button class="linkbtn" data-offpsg="${esc(x.qa_id)}">${ic("book", "sm")}${esc(t(o.passage[x.qa_id] ? "offHidePassage" : "offPassage"))}</button>
          ${L !== "en" ? `<button class="linkbtn" data-offen="${esc(x.qa_id)}">${ic("globe", "sm")}${esc(t(o.showEn[x.qa_id] ? "offHideEn" : "offShowEn"))}</button>` : ""}
          <button class="linkbtn" data-go="section/${x.section}">${ic("right", "sm")}§${x.section}</button>
        </div>${psg}${en}</div>`;
    }
    return `<div class="card off-card ${open ? "open" : ""}">
      <button class="off-head" data-offopen="${esc(x.qa_id)}" aria-expanded="${open}">
        <span class="off-rank">${x.rank}</span>
        <span class="off-main"><span class="off-q" lang="${L}">${esc(x.question)}</span>
          <span class="off-meta">${pages ? esc(pages) : "§" + x.section}</span></span>
        <span class="off-chev">${ic("right", "sm")}</span>
      </button>${body}</div>`;
  }
  function screenOffline() {
    const o = state.off, r = o.res;
    const langs = `<div class="seg" role="radiogroup" aria-label="${esc(t("language"))}">${LANGS.map((l) => `<button class="${state.lang === l.code ? "on" : ""}" data-lang="${l.code}" lang="${l.code}" role="radio" aria-checked="${state.lang === l.code}">${esc(l.native)}</button>`).join("")}</div>`;
    const modes = r && r.modes && r.modes.length > 1 ? `<div class="seg off-modes">${["model", "words"].filter((m) => r.modes.includes(m)).map((m) => `<button class="${r.mode === m ? "on" : ""}" data-offmode="${m}">${esc(t(m === "words" ? "offWords" : "offModel"))}</button>`).join("")}</div>` : "";
    let res = "";
    if (o.busy) res = `<div class="loadingcard"><span class="b"></span>${esc(t(o.modelStart ? "modelLoading" : packs.building ? "preparing" : "loading"))}</div>`;
    else if (o.err) res = `<div class="notice">${esc(o.err)}</div>`;
    else if (r && r.sections) {
      const foot = `<div class="off-foot">${ic(r.where === "phone" ? "wifioff" : "globe", "sm")} ${esc(t(r.where === "phone" ? "wherePhone" : "whereServer"))} · ${esc(t("offBy"))}: ${esc(t(r.mode === "words" ? "offWords" : r.mode === "model" ? "offModel" : "offBoth"))}${r.embedMs != null ? ` · ${(r.embedMs / 1000).toFixed(1)} s` : ""}</div>${r.where === "server" ? modes : ""}`;
      const tip = r.where === "phone" && r.mode === "words" ? `<div class="callout info">${ic("alert")}<div>${esc(t(embedder.failed ? "modelFailed" : "modelTip"))}${embedder.failed ? "" : ` <button class="linkbtn" data-go="settings">${esc(t("navSettings"))}</button>`}</div></div>` : "";
      const weak = r.weak ? `<div class="callout info">${ic("alert")}<div>${esc(t("offWeak"))}</div></div>` : "";
      const chap = (c) => (c === "I" ? t("ch1") : c === "II" ? t("ch2") : "");
      const S = o.sec != null ? r.sections[o.sec] : null;
      if (!S) {                                     // step 1: which part of the guideline?
        res = `<div class="section-title">${esc(t("offSecTitle"))}</div>
          <p class="lead-sm">${esc(t("offSecPick"))}</p>${weak}${tip}
          <div class="off-list">${r.sections.map((x, i) => `<button class="card off-sec" data-offsec="${i}">
            <span class="off-rank">${i + 1}</span>
            <span class="off-main"><span class="off-q" lang="${state.lang}">§${x.section} ${esc(x.title)}</span>
              <span class="off-meta">${esc(chap(x.chapter))}</span></span>
            <span class="off-chev">${ic("right", "sm")}</span></button>`).join("")}</div>
          <button class="btn ghost block" style="margin-top:12px" data-go="guide">${esc(t("offSecNone"))}</button>${foot}`;
      } else {                                      // step 2: the closest stored questions in that section
        res = `<button class="linkbtn off-back" data-offsec="-1">${ic("left", "sm")}${esc(t("offOtherSecs"))}</button>
          <div class="section-title" lang="${state.lang}">§${S.section} ${esc(S.title)}</div>
          <p class="lead-sm">${esc(t("offPick"))}</p>
          <div class="off-list">${S.results.map(offCard).join("")}</div>
          <button class="btn ghost block" style="margin-top:12px" data-go="section/${S.section}">${esc(t("offNone"))}</button>${foot}`;
      }
    }
    return `${appbar()}<main class="main">
      <h2 class="off-title">${esc(t("offTitle"))}</h2>
      <p class="lead-sm">${esc(t("offIntro"))}</p>
      ${state.checked && !state.online ? `<div class="callout offline">${ic("wifioff")}<div>${esc(t(packs.status(state.lang) === "missing" ? "offNoPack" : phoneModel.usable() && !embedder.failed ? "offlineSearchModel" : "offlineSearchNote"))}</div></div>` : ""}
      ${langs}
      <form class="search-in off-form" data-form="off" style="margin-top:12px">${ic("search")}
        <input id="oq" type="search" lang="${state.lang}" value="${esc(o.q)}" placeholder="${esc(t("offPlaceholder"))}" aria-label="${esc(t("offPlaceholder"))}" maxlength="300" enterkeyhint="search">
        <button class="off-go" type="submit" aria-label="${esc(t("offSearch"))}" ${o.busy ? "disabled" : ""}>${ic("send")}</button></form>
      ${!r && !o.busy ? `<div class="section-title">${esc(t("tryAsking"))}</div><div class="chips">${(OFF_EX[state.lang] || []).map((q) => `<button class="chip" lang="${state.lang}" data-offq="${esc(q)}">${esc(q)}</button>`).join("")}</div>` : ""}
      ${res}</main>${nav("offline")}${toast()}`;
  }

  function screenGuide() {
    if (!state.sections) { loadSections(); return `${appbar()}<main class="main"><div class="loadingcard"><span class="b"></span>${esc(t("loading"))}</div></main>${nav("guide")}`; }
    const f = state.guideFilter.toLowerCase();
    const list = (ch) => state.sections.filter((s) => s.chapter === ch && (!f || secTitle(s).toLowerCase().includes(f) || (s.title_en || "").toLowerCase().includes(f) || String(s.section) === f));
    const block = (ch, label) => { const L = list(ch); return L.length ? `<div class="section-title">${esc(t(label))}</div>
      <div class="sec-list">${L.map((s) => `<button class="sec-item" data-go="section/${s.section}"><span class="n">§${s.section}</span><span class="t" lang="${state.lang}">${esc(secTitle(s))}</span>${s.first_page ? `<span class="p">${esc(t("page"))} ${s.first_page}</span>` : ""}</button>`).join("")}</div>` : ""; };
    return `${appbar()}<main class="main">
      <label class="search-in">${ic("search")}<input id="gf" type="search" value="${esc(state.guideFilter)}" placeholder="${esc(t("searchSections"))}" aria-label="${esc(t("searchSections"))}"></label>
      ${block("I", "ch1")}${block("II", "ch2")}</main>${nav("guide")}${toast()}`;
  }
  async function loadSections() {
    try { state.sections = (await api("/sections?lang=" + state.lang)).sections; }
    catch (e) {
      const ix = (await packs.load(state.lang).catch(() => null)) || (await packs.load("en").catch(() => null));
      state.sections = ix ? ix.sectionList().map((x) => ({ section: x.section, chapter: x.chapter, title: x.title, title_en: x.title, first_page: "" })) : [];
    }
    render();
  }
  async function localSection(n) {
    const ix = (await packs.load(state.lang).catch(() => null)) || (await packs.load("en").catch(() => null));
    if (!ix) return { error: true };
    const s = ix.section(n), pages = s.passages.flatMap((p) => p.pages || []);
    return { section: n, chapter: s.chapter, title: s.title, title_en: s.title, first_page: pages.length ? Math.min(...pages) : "", last_page: pages.length ? Math.max(...pages) : "",
      local: true, chunks: s.passages.map((p) => ({ chunk_id: p.chunk_id, text: p.text, text_en: p.text_en, pages: p.pages || [], subsection: "" })) };
  }
  function screenSection(n, hl) {
    const s = state.sectionCache[n];
    const back = `<button class="iconbtn" data-act="back" aria-label="${esc(t("back"))}">${ic("left")}</button>`;
    if (!s || !s.chunks) {
      (state.online ? api("/section/" + n + "?lang=" + state.lang) : Promise.reject(new Error("offline"))).then((r) => { state.sectionCache[n] = r; render(); })
        .catch(async () => { state.sectionCache[n] = await localSection(n); render(); });
      return `${appbar(back)}<main class="main"><div class="loadingcard"><span class="b"></span>${esc(t("loading"))}</div></main>${nav("guide")}`;
    }
    if (s.error) return `${appbar(back)}<main class="main"><div class="callout offline">${ic("wifioff")}<div>${esc(t("offNoPack"))}</div></div></main>${nav("guide")}`;
    let lastSub = null;
    const body = s.chunks.map((c) => {
      const head = (c.text_en || "").slice(0, 120).toLowerCase();
      const sub = state.lang === "en" && c.subsection && c.subsection !== lastSub && !head.includes(c.subsection.split(";")[0].toLowerCase().slice(0, 30))
        ? `<div class="sub">${esc(c.subsection)}</div>` : "";
      lastSub = c.subsection;
      return `<div class="chunk-block ${hl === c.chunk_id ? "hl" : ""}" ${hl === c.chunk_id ? 'id="hl"' : ""}>${sub}<div class="md">${md(c.text || c.text_en)}</div><div class="pageno">${esc(t("page"))} ${c.pages.join("–")}</div></div>`;
    }).join("");
    return `${appbar(back)}<main class="main flush">
      <div class="reader-head"><div class="crumb">${esc(s.chapter === "I" ? t("ch1") : t("ch2"))}</div>
        <h1 lang="${state.lang}">§${s.section} ${esc(secTitle(s))}</h1><div class="meta"><span class="tag">${esc(t("page"))} ${s.first_page}–${s.last_page}</span></div></div>
      <div class="reader" lang="${state.lang}">${body}</div></main>${nav("guide")}${toast()}`;
  }
  function modelSettings() {
    const pm = phoneModel, st = pm.status(), mb = pm.mb();
    if (!canStore) return "";
    if (pm.info === false && !pm.local) return `<div class="section-title">${esc(t("modelTitle"))}</div><div class="notice">${esc(t("modelNone"))}</div>`;
    const pct = pm.total ? Math.floor(100 * pm.done / pm.total) : 0;
    const line = st === "busy" ? t("modelBusy").replace("{p}", pct) : st === "ready" ? t("modelReady") : st === "update" ? t("packUpdate") : t("modelMissing");
    const btn = st === "busy" ? "" : (state.online && (st === "missing" || st === "update") && pm.info)
      ? `<button class="linkbtn" data-model="download">${ic("download", "sm")}${esc(t("modelDownload").replace("{mb}", mb))}</button>`
      : (st === "ready" || st === "update") ? `<button class="linkbtn" data-model="remove">${esc(t("modelRemove"))}</button>` : "";
    return `<div class="section-title">${esc(t("modelTitle"))}</div>
      <div class="set-group"><div class="set-row pack-row"><span class="st"><b>BGE-M3</b><span>${esc(line)}${mb && st !== "busy" ? " · " + mb + " MB" : ""}</span></span>${btn}</div>
      ${st === "busy" ? `<div class="progress" role="progressbar" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100"><span style="width:${pct}%"></span></div>` : ""}</div>
      ${pm.error ? `<div class="notice">${esc(t(pm.error === "space" ? "modelSpace" : "netErr"))}</div>` : ""}
      ${embedder.failed && st === "ready" ? `<div class="notice">${esc(t("modelFailed"))}<br><small>${esc(embedder.failed)}</small></div>` : ""}
      <p class="lead-sm" style="margin-top:8px">${esc(t("modelDesc"))}</p>`;
  }
  function screenSettings() {
    const sz = (v, k) => `<button class="${state.size === v ? "on" : ""}" data-size="${v}">${esc(t(k))}</button>`;
    return `${appbar()}<main class="main">
      <div class="section-title">${esc(t("language"))}</div>
      <div class="set-group" role="radiogroup">${LANGS.map((l) => `<button class="set-row lang ${state.lang === l.code ? "on" : ""}" style="border-radius:0;border-width:0 0 1px 0;width:100%" data-lang="${l.code}" role="radio" aria-checked="${state.lang === l.code}" lang="${l.code}">
        <span class="st"><b>${esc(l.native)}</b><span>${esc(l.english)}</span></span><span class="radio"></span></button>`).join("")}</div>
      <div class="section-title">${esc(t("packsTitle"))}</div>
      <div class="set-group">${LANGS.map((l) => { const st = packs.status(l.code), meta = packs.info && packs.info[l.code];
        const size = meta ? (meta.bytes / 1e6).toFixed(1) + " MB" : "";
        return `<div class="set-row pack-row"><span class="st"><b lang="${l.code}">${esc(l.native)}</b><span>${esc(t(st === "ready" ? "packReady" : st === "update" ? "packUpdate" : st === "busy" ? "packBusy" : "packMissing"))}${size ? " · " + size : ""}</span></span>
          ${state.online && (st === "missing" || st === "update") ? `<button class="linkbtn" data-pack="${l.code}">${ic("download", "sm")}${esc(t("packDownload"))}</button>` : ""}</div>`; }).join("")}</div>
      ${state.online ? `<button class="linkbtn" data-pack="all">${ic("download", "sm")}${esc(t("packAll"))}</button>` : ""}
      ${canStore ? "" : `<div class="notice">${esc(t("packNeedsHttps"))}</div>`}
      ${modelSettings()}
      <div class="section-title">${esc(t("textSize"))}</div>
      <div class="seg">${sz("s", "small")}${sz("m", "medium")}${sz("l", "large")}</div>
      <div class="section-title">${esc(t("about"))}</div>
      <div class="set-group"><div class="about"><p>${esc(t("aboutBody"))}</p></div></div></main>${nav("settings")}${toast()}`;
  }

  /* ---------------- Render ---------------- */
  function render() {
    document.documentElement.lang = state.lang;
    document.documentElement.dataset.size = state.size;
    const r = route();
    let name = r.name;
    if (!state.accepted && !["welcome", "intro"].includes(name)) name = "welcome";
    if (!name) name = "home";
    const html = { welcome: screenWelcome, intro: screenIntro, home: screenHome, chat: screenChat, guide: screenGuide,
      settings: screenSettings, offline: screenOffline, section: () => screenSection(+r.a, r.b) }[name] || screenHome;
    document.getElementById("app").innerHTML = html();
    if (name === "chat") { const sc = document.getElementById("scroller"); if (sc && !state.keepScroll) { const b = [...sc.querySelectorAll(".msg-user")].pop(); if (b) sc.scrollTop += b.getBoundingClientRect().top - sc.getBoundingClientRect().top - 8; } state.keepScroll = false; }
    if (name === "section") { const h = document.getElementById("hl"); if (h) h.scrollIntoView({ block: "start" }); }
    document.querySelectorAll(".excerpt").forEach((ex) => { const mk = ex.querySelector("mark.ev"); if (mk) ex.scrollTop += mk.getBoundingClientRect().top - ex.getBoundingClientRect().top - 40; });
  }

  /* ---------------- Events ---------------- */
  document.addEventListener("click", (e) => {
    const el = e.target.closest("button, [data-go]");
    if (!el) return;
    const d = el.dataset;
    if (d.lang) { if (state.lang !== d.lang) Object.assign(state.off, { res: null, q: "", open: null, sec: null, err: null }); state.lang = d.lang; save(); state.sections = null; state.sectionCache = {}; if (state.online) packs.refresh(); render(); return; }
    if (d.offq !== undefined) { if (route().name !== "offline") go("offline"); offSearch(d.offq); return; }
    if (d.showen !== undefined) { state.showEnAns[d.showen] = !state.showEnAns[d.showen]; render(); return; }
    if (d.model) {
      if (d.model === "download") phoneModel.download().catch(() => {});
      else if (d.model === "remove" && confirm(t("modelRemoveQ"))) phoneModel.remove();
      return;
    }
    if (d.pack) { (d.pack === "all" ? LANGS.map((l) => l.code) : [d.pack]).forEach((l) => packs.download(l).catch(() => { state.toast = t("netErr"); render(); })); return; }
    if (d.offopen) { offOpen(d.offopen); return; }
    if (d.offsec !== undefined) { const i = +d.offsec; Object.assign(state.off, { sec: i < 0 ? null : i, open: null }); render(); window.scrollTo(0, 0); return; }
    if (d.offmode) { state.off.mode = d.offmode; offSearch(state.off.q, d.offmode); return; }
    if (d.offen) { state.off.showEn[d.offen] = !state.off.showEn[d.offen]; render(); return; }
    if (d.offpsg) { state.off.passage[d.offpsg] = !state.off.passage[d.offpsg]; render(); return; }
    if (d.size) { state.size = d.size; save(); render(); return; }
    if (d.ask) { send(d.ask); return; }
    if (d.src) { state.openSrc = state.openSrc === d.src ? null : d.src; const sc = document.getElementById("scroller"), y = sc ? sc.scrollTop : 0; state.keepScroll = true; render(); const s2 = document.getElementById("scroller"); if (s2) s2.scrollTop = y; return; }
    if (d.resend !== undefined) {
      const i = +d.resend, u = state.chat[i - 1];
      state.chat.splice(i - 1, 2);
      if (u) send(u.text);
      return;
    }
    if (d.fb !== undefined) {
      state.feedback[d.fb] = d.v === "wrong" ? "wrong" : "thanks";
      if (d.v !== "wrong") {
        const a = state.chat[+d.fb], u = state.chat[+d.fb - 1];
        post("/feedback", { value: d.v, q: u ? u.text : "", qa_id: a && a.claims && a.claims[0] ? (a.claims[0].chunk_ids[0] || "") : "" }).catch(() => {});
      }
      render(); return;
    }
    if (d.go) {
      if (d.go === "chat" && d.focus) { go("chat"); setTimeout(() => { const q = document.getElementById("q"); if (q) q.focus(); }, 30); return; }
      go(d.go); return;
    }
    switch (d.act) {
      case "accept": state.accepted = true; save(); go("home"); break;
      case "toggle-ex": state.collapsed[d.idx] = !state.collapsed[d.idx]; render(); break;
      case "new": if (!state.busy) { state.chat = []; state.feedback = {}; state.openSrc = null; render(); setTimeout(() => { const q = document.getElementById("q"); if (q) q.focus(); }, 30); } break;
      case "back": history.length > 1 ? history.back() : go("home"); break;
    }
  });
  document.addEventListener("submit", (e) => {
    if (e.target.dataset.form === "off") { e.preventDefault(); const q = document.getElementById("oq"); if (q) offSearch(q.value); return; }
    if (e.target.dataset.form === "ask") { e.preventDefault(); const q = document.getElementById("q"); const v = q.value; if (state.busy) return; q.value = ""; send(v); }
  });
  document.addEventListener("keydown", (e) => {
    if (e.target.id === "q" && e.key === "Enter" && !e.shiftKey) { e.preventDefault(); if (state.busy) return; const v = e.target.value; e.target.value = ""; send(v); }
  });
  document.addEventListener("input", (e) => {
    if (e.target.id === "gf") { state.guideFilter = e.target.value; const pos = e.target.selectionStart; render(); const n = document.getElementById("gf"); if (n) { n.focus(); n.setSelectionRange(pos, pos); } }
  });
  window.addEventListener("online", checkServer);
  window.addEventListener("offline", () => { state.online = false; state.checked = true; render(); });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) checkServer(); });
  setInterval(checkServer, 30000);
  window.addEventListener("hashchange", render);
  if (canStore && navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
  render();
  checkServer();
})();

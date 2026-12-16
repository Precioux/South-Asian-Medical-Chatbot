/* Offline search that runs on the phone (no server).
   With the search model on the phone (BGE-M3, js/embed-worker.js) and the bank's vectors (offline/vec-<lang>.bin):
   the question's vector is compared with every stored wording's vector (cosine; vectors are int8 + one scale each),
   an item's score is its closest wording: the team's plan, "embed the question, match it against the Q&A bank".
   Without the model: letters-only matching, the same as the server's offline search (service/offline.py, "words"), copied exactly from
   scikit-learn's TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True): character 2-4-grams
   inside words (padded with a space), tf = 1 + ln(count), idf = ln((1 + n) / (1 + df)) + 1, vectors of length 1.
   An item's score is its closest stored wording; items of one answer group are shown once; the 5 best are shown.
   Section flow (0.8.3, the team's offline design; sectionSearch below, the same as service/offline.py search_sections):
   the 3 closest SECTIONS first, then the closest stored questions inside the section the user picks.
     item score    S = max over wordings [cos + w * letters] + beta * cos(answer) + gamma * cos(source passage)
     section score best item score in the section + lam * best cosine to one of the section's passages
   (weights per language in pack.flow; answer and passage vectors in offline/vecx-<lang>.bin; without them only the
   wordings count; letters only: S = letters score).
   Works in the browser (window.FGOffline) and in node (module.exports), for the tests. */
(function (root) {
  "use strict";
  const SHOW = 5;

  function norm(t) {
    return String(t || "").normalize("NFKC").replace(/[–—]/g, "-").replace(/[’‘]/g, "'").toLowerCase();
  }
  // Python's str.split() whitespace
  const WS = /[\s\u001c-\u001f\u0085]+/;

  function ngrams(text) {
    const out = [];
    for (const w0 of norm(text).split(WS)) {
      if (!w0) continue;
      const w = Array.from(" " + w0 + " ");
      const L = w.length;
      for (let n = 2; n <= 4; n++) {
        let off = 0;
        out.push(w.slice(0, n).join(""));
        while (off + n < L) { off++; out.push(w.slice(off, off + n).join("")); }
        if (off === 0) break;
      }
    }
    return out;
  }

  function counts(grams) {
    const m = new Map();
    for (const g of grams) m.set(g, (m.get(g) || 0) + 1);
    return m;
  }

  class Index {
    /* pack (scripts/build_offline_pack.py): {lang, weak, sections, chapters,
         items: [[qa_id, section, chunk, group, [wordings], answer, answer_en|null, translation_flagged]],
         chunks: [[chunk_id, citation, pages, text, text_en|null, section, numbers_verified]]} */
    constructor(pack) {
      const t0 = Date.now();
      this.pack = pack;
      this.lang = pack.lang;
      this.weak = pack.weak;
      const owner = [], docs = [];
      pack.items.forEach((it, k) => { for (const w of it[4]) { owner.push(k); docs.push(counts(ngrams(w))); } });
      const N = docs.length;
      const vocab = new Map(), df = [];
      for (const d of docs) for (const g of d.keys()) {
        let id = vocab.get(g);
        if (id === undefined) { id = df.length; vocab.set(g, id); df.push(0); }
        df[id]++;
      }
      const idf = new Float32Array(df.length);
      for (let i = 0; i < df.length; i++) idf[i] = Math.log((1 + N) / (1 + df[i])) + 1;
      // postings in CSR form: gram -> (string, weight)
      const len = new Int32Array(df.length);
      let total = 0;
      for (const d of docs) for (const g of d.keys()) { len[vocab.get(g)]++; total++; }
      const start = new Int32Array(df.length + 1);
      for (let i = 0; i < df.length; i++) start[i + 1] = start[i] + len[i];
      const fill = start.slice(0, df.length);
      const pDoc = new Int32Array(total), pW = new Float32Array(total);
      docs.forEach((d, s) => {
        let ss = 0;
        const ws = [];
        for (const [g, c] of d) { const id = vocab.get(g); const w = (1 + Math.log(c)) * idf[id]; ws.push([id, w]); ss += w * w; }
        const nrm = Math.sqrt(ss) || 1;
        for (const [id, w] of ws) { const p = fill[id]++; pDoc[p] = s; pW[p] = w / nrm; }
      });
      Object.assign(this, { owner: Int32Array.from(owner), vocab, idf, start, pDoc, pW, nStrings: N });
      this.group = Int32Array.from(pack.items.map((it) => it[3]));
      this.buildMs = Date.now() - t0;
    }

    /* scores of every item for one question (best wording) */
    itemScores(q) { return this.maxPerItem(this.lexStrings(q), true); }

    /* letters score of every stored wording */
    lexStrings(q) {
      const c = counts(ngrams(q));
      const qw = [];
      let ss = 0;
      for (const [g, n] of c) {
        const id = this.vocab.get(g);
        if (id === undefined) continue;
        const w = (1 + Math.log(n)) * this.idf[id];
        qw.push([id, w]); ss += w * w;
      }
      const nrm = Math.sqrt(ss) || 1;
      const sim = new Float32Array(this.nStrings);
      for (const [id, w] of qw) {
        const a = this.start[id], b = this.start[id + 1], v = w / nrm;
        for (let p = a; p < b; p++) sim[this.pDoc[p]] += v * this.pW[p];
      }
      return sim;
    }

    /* per wording -> per item (best wording); zero: start at 0 like the letters search, else at -Infinity */
    maxPerItem(per, zero) {
      const item = new Float32Array(this.pack.items.length).fill(zero ? 0 : -Infinity);
      for (let s = 0; s < this.nStrings; s++) { const k = this.owner[s]; if (per[s] > item[k]) item[k] = per[s]; }
      return item;
    }

    /* the bank's vectors (scripts/build_offline_pack.py): n*dim int8, then n float32 scales */
    setVectors(buf, meta) {
      const n = meta.n, dim = meta.dim;
      if (n !== this.nStrings) throw new Error("vectors do not match the pack (" + n + " vs " + this.nStrings + ")");
      if (buf.byteLength !== n * dim + 4 * n) throw new Error("vector file has the wrong size");
      this.vI8 = new Int8Array(buf, 0, n * dim);
      this.vScale = new Float32Array(buf, n * dim, n);
      this.dim = dim;
      this.weakModel = this.pack.weak_model;
    }
    get hasVectors() { return !!this.vI8; }

    /* answer and passage vectors (offline/vecx-<lang>.bin): n_items answers, then n_chunks passages, int8 rows, then
       one float32 scale per row */
    setExtra(buf, meta) {
      const nI = meta.n_items, nC = meta.n_chunks, D = meta.dim, n = nI + nC;
      if (nI !== this.pack.items.length || nC !== this.pack.chunks.length || D !== this.dim) throw new Error("answer vectors do not match the pack");
      if (buf.byteLength !== n * D + 4 * n) throw new Error("answer vector file has the wrong size");
      this.xI8 = new Int8Array(buf, 0, n * D);
      this.xScale = new Float32Array(buf, n * D, n);
      this.nX = [nI, nC];
    }
    get hasExtra() { return !!this.xI8; }

    /* cosine of the question with rows a..b-1 of the answer/passage vectors */
    extraDots(q, a, b) {
      const D = this.dim, V = this.xI8, S = this.xScale, out = new Float32Array(b - a);
      for (let r = a; r < b; r++) {
        let dot = 0;
        const o = r * D;
        for (let d = 0; d < D; d++) dot += q[d] * V[o + d];
        out[r - a] = dot * S[r];
      }
      return out;
    }

    /* cosine of the question with every stored wording */
    modelStrings(qv) {
      const D = this.dim, V = this.vI8, S = this.vScale;
      const q = qv instanceof Float32Array ? qv : Float32Array.from(qv);
      const per = new Float32Array(this.nStrings);
      for (let s = 0; s < this.nStrings; s++) {
        let dot = 0;
        const o = s * D;
        for (let d = 0; d < D; d++) dot += q[d] * V[o + d];
        per[s] = dot * S[s];
      }
      return per;
    }

    /* the section flow's scores: {S: item scores, base: best wording (weak-match note), C: passage cosines or null} */
    flowScores(q, qv) {
      const f = this.pack.flow || {};
      if (!(qv && this.vI8)) { const L = this.itemScores(q); return { S: L, base: L, C: null, mode: "words" }; }
      const qf = qv instanceof Float32Array ? qv : Float32Array.from(qv);
      const per = this.modelStrings(qf);
      const base = this.maxPerItem(per);
      let S;
      if (f.w) {
        const lex = this.lexStrings(q), comb = new Float32Array(this.nStrings);
        for (let s = 0; s < this.nStrings; s++) comb[s] = per[s] + f.w * lex[s];
        S = this.maxPerItem(comb);
      } else S = Float32Array.from(base);
      let C = null;
      if (this.xI8) {
        const [nI, nC] = this.nX, A = this.extraDots(qf, 0, nI);
        C = this.extraDots(qf, nI, nI + nC);
        const items = this.pack.items;
        for (let k = 0; k < nI; k++) S[k] = S[k] + f.beta * A[k] + f.gamma * C[items[k][2]];
      }
      return { S, base, C, mode: "model" };
    }

    /* the n best items of a section, one per answer group */
    inSection(S, sec, n) {
      const items = this.pack.items, m = [];
      for (let k = 0; k < items.length; k++) if (items[k][1] === sec) m.push(k);
      m.sort((a, b) => (S[b] - S[a]) || (a - b));
      const out = [], seen = new Set();
      for (const j of m) {
        if (seen.has(this.group[j])) continue;
        out.push(j); seen.add(this.group[j]);
        if (out.length === n) break;
      }
      return out;
    }

    result(j, r, S) {
      const P = this.pack, it = P.items[j], ch = P.chunks[it[2]];
      const warnings = [];
      if (!ch[6]) warnings.push("numbers_not_verified");
      if (it[7]) warnings.push("translation_flagged");
      return { rank: r + 1, qa_id: it[0], score: Math.round(S[j] * 1000) / 1000, question: it[4][0],
        answer: it[5], answer_en: it[6] || it[5], section: it[1], section_title: P.sections[String(it[1])] || "",
        citation: ch[1], pages: ch[2], chunk_id: ch[0], passage: ch[3], passage_en: ch[4] || ch[3], warnings };
    }

    /* The flow shown to the health worker: 3 sections, each with its closest stored questions (shown after a pick). */
    sectionSearch(q, opts) {
      const P = this.pack, f = P.flow || {};
      const nSec = (opts && opts.sections) || f.sections || 3, nQ = (opts && opts.questions) || f.questions || 3;
      const { S, base, C, mode } = this.flowScores(q, opts && opts.qv);
      const best = new Map();
      P.items.forEach((it, k) => { const v = best.get(it[1]); if (v === undefined || S[k] > v) best.set(it[1], S[k]); });
      const bestC = new Map();
      if (C) P.chunks.forEach((c, k) => { if (!best.has(c[5])) return; const v = bestC.get(c[5]); if (v === undefined || C[k] > v) bestC.set(c[5], C[k]); });
      const secs = [...best.keys()].map((sec) => [sec, best.get(sec) + (C && bestC.has(sec) ? f.lam * bestC.get(sec) : 0)]);
      secs.sort((a, b) => (b[1] - a[1]) || (a[0] - b[0]));
      let top = -Infinity;
      for (const v of base) if (v > top) top = v;
      const thr = mode === "model" ? this.weakModel : this.weak;
      const sections = secs.slice(0, nSec).map(([sec, sc]) => ({
        section: sec, score: Math.round(sc * 1000) / 1000, title: P.sections[String(sec)] || "", chapter: (P.chapters || {})[String(sec)] || "",
        results: this.inSection(S, sec, nQ).map((j, r) => this.result(j, r, S)) }));
      return { type: "offline", flow: "sections", lang: this.lang, mode, modes: [mode], query: q,
        weak: thr != null && top < thr, best: top, extra: mode === "model" && !!this.xI8, sections, local: true };
    }

    /* scores of every item for one question vector (best wording; cosine, the vectors have length 1) */
    modelItemScores(qv) {
      const D = this.dim, V = this.vI8, S = this.vScale, own = this.owner;
      const item = new Float32Array(this.pack.items.length).fill(-Infinity);
      const q = qv instanceof Float32Array ? qv : Float32Array.from(qv);
      for (let s = 0; s < this.nStrings; s++) {
        let dot = 0;
        const o = s * D;
        for (let d = 0; d < D; d++) dot += q[d] * V[o + d];
        dot *= S[s];
        const k = own[s];
        if (dot > item[k]) item[k] = dot;
      }
      return item;
    }

    /* indices of the k best items, one per answer group (stable order for ties, like numpy's stable argsort) */
    top(item, k) {
      const order = Array.from(item.keys()).sort((a, b) => (item[b] - item[a]) || (a - b));
      const out = [], seen = new Set();
      for (const j of order) {
        if (seen.has(this.group[j])) continue;
        out.push(j); seen.add(this.group[j]);
        if (out.length === k) break;
      }
      return out;
    }

    /* opts.qv: the question's vector from the phone's model; without it (or without vectors): letters only */
    search(q, k, opts) {
      k = k || SHOW;
      const useModel = !!(opts && opts.qv && this.vI8);
      const item = useModel ? this.modelItemScores(opts.qv) : this.itemScores(q);
      const top = this.top(item, k);
      const P = this.pack;
      const results = top.map((j, r) => {
        const it = P.items[j], ch = P.chunks[it[2]];
        const warnings = [];
        if (!ch[6]) warnings.push("numbers_not_verified");
        if (it[7]) warnings.push("translation_flagged");
        return { rank: r + 1, qa_id: it[0], score: Math.round(item[j] * 1000) / 1000, question: it[4][0],
          answer: it[5], answer_en: it[6] || it[5], section: it[1], section_title: P.sections[String(it[1])] || "",
          citation: ch[1], pages: ch[2], chunk_id: ch[0], passage: ch[3], passage_en: ch[4] || ch[3], warnings };
      });
      const thr = useModel ? this.weakModel : this.weak;
      const weak = thr != null && top.length > 0 && item[top[0]] < thr;
      const mode = useModel ? "model" : "words";
      return { type: "offline", lang: this.lang, mode, modes: [mode], query: q, weak, results, local: true };
    }
  }

  /* a section's passages from the pack, for "None of these" and the guide when there is no connection */
  Index.prototype.section = function (n) {
    const P = this.pack;
    return { section: n, chapter: (P.chapters || {})[String(n)] || "", title: P.sections[String(n)] || "",
      passages: P.chunks.filter((c) => c[5] === n).map((c) => ({ chunk_id: c[0], citation: c[1], pages: c[2], text: c[3], text_en: c[4] || c[3] })) };
  };
  Index.prototype.sectionList = function () {
    const P = this.pack;
    return Object.keys(P.sections).map((k) => ({ section: +k, chapter: (P.chapters || {})[k] || "", title: P.sections[k] }));
  };

  const api = { Index, ngrams, norm, SHOW };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.FGOffline = api;
})(typeof self !== "undefined" ? self : this);

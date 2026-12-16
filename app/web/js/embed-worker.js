/* Runs the search model on the phone, off the main thread (a module worker).
   BGE-M3 int8 (models/bge-m3/onnx/model_quantized.onnx) with transformers.js 3.8.1 (onnxruntime-web, WebAssembly).
   Every file is read from the phone's own storage (Cache Storage "fg-model", filled by the app's download in Settings),
   so it works without a connection. The question's vector: CLS of the last layer, length 1 (BGE-M3's dense vector).
   Messages: {id, type: "load", base} -> {id, ok, ms}; {id, type: "embed", base, text} -> {id, ok, vec: Float32Array}. */
const CACHE = "fg-model";
let ready = null, extractor = null;

async function cached(url) {
  const c = await caches.open(CACHE);
  const r = await c.match(url);
  if (!r) throw new Error("not on this phone: " + url);
  return r;
}
async function blobUrl(url, type) {
  const b = await (await cached(url)).blob();
  return URL.createObjectURL(new Blob([b], { type }));
}

function load(base) {
  if (ready) return ready;
  ready = (async () => {
    const t0 = Date.now();
    const vendor = base + "vendor/transformers/";
    let T;
    try { T = await import(await blobUrl(vendor + "transformers.min.js", "text/javascript")); }
    catch (e) { T = await import(vendor + "transformers.min.js"); }          // served by the app's service worker
    const env = T.env;
    env.allowRemoteModels = false;
    env.allowLocalModels = true;
    env.localModelPath = base + "models/";
    env.useBrowserCache = false;                       // the files are already on the phone: do not store them twice
    env.useCustomCache = true;
    env.customCache = {
      match: async (k) => (await caches.open(CACHE)).match(typeof k === "string" ? k : k.url),
      put: async () => {}
    };
    const wasm = env.backends.onnx.wasm;
    try {
      wasm.wasmPaths = { mjs: await blobUrl(vendor + "ort-wasm-simd-threaded.jsep.mjs", "text/javascript"),
        wasm: await blobUrl(vendor + "ort-wasm-simd-threaded.jsep.wasm", "application/wasm") };
    } catch (e) { wasm.wasmPaths = vendor; }
    wasm.numThreads = self.crossOriginIsolated ? Math.min(4, navigator.hardwareConcurrency || 1) : 1;
    try { extractor = await T.pipeline("feature-extraction", "bge-m3", { dtype: "q8", device: "wasm" }); }
    catch (e) {                                       // older runtimes: the runtime files by address (service worker)
      if (typeof wasm.wasmPaths === "string") throw e;
      wasm.wasmPaths = vendor;
      extractor = await T.pipeline("feature-extraction", "bge-m3", { dtype: "q8", device: "wasm" });
    }
    await extractor("warm up", { pooling: "cls", normalize: true });
    return Date.now() - t0;
  })();
  ready.catch(() => { ready = null; });               // a failed start can be tried again
  return ready;
}

self.onmessage = async (e) => {
  const { id, type, base, text } = e.data || {};
  try {
    if (type === "load") { const ms = await load(base); self.postMessage({ id, ok: true, ms }); return; }
    if (type === "embed") {
      await load(base);
      const t0 = Date.now();
      const out = await extractor(String(text || ""), { pooling: "cls", normalize: true });
      const vec = Float32Array.from(out.data);
      self.postMessage({ id, ok: true, vec, ms: Date.now() - t0 }, [vec.buffer]);
      return;
    }
    self.postMessage({ id, ok: false, error: "unknown message" });
  } catch (err) {
    self.postMessage({ id, ok: false, error: String((err && err.message) || err) });
  }
};

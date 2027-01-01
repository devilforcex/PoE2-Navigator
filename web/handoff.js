"use strict";
// A fragment is never sent with the HTTP request. Remove it before showing any UI.
const HANDOFF_PREFIX = "#navigator-profile=";
const HANDOFF_MAX_BYTES = 24 * 1024;
function decodeHandoff(hash) {
  if (typeof hash !== "string" || !hash.startsWith(HANDOFF_PREFIX)) return null;
  const encoded = hash.slice(HANDOFF_PREFIX.length);
  if (!encoded || encoded.length > Math.ceil(HANDOFF_MAX_BYTES * 4 / 3) ||
      !/^[A-Za-z0-9_-]+$/.test(encoded) || encoded.length % 4 === 1) throw Error("Invalid handoff");
  const base64 = encoded.replace(/-/g, "+").replace(/_/g, "/");
  const bytes = Uint8Array.from(atob(base64), ch => ch.charCodeAt(0));
  if (bytes.length > HANDOFF_MAX_BYTES) throw Error("Handoff too large");
  return JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(bytes));
}
if (typeof module !== "undefined" && module.exports) {
  module.exports = {decodeHandoff, HANDOFF_MAX_BYTES};
}
if (typeof document !== "undefined" && location.hash.startsWith(HANDOFF_PREFIX)) {
  const fragment = location.hash;
  history.replaceState(null, "", location.pathname + location.search);
  const panel = document.getElementById("handoff");
  const message = document.getElementById("handoffMessage");
  const accept = document.getElementById("handoffAccept");
  const reject = document.getElementById("handoffReject");
  try {
    let next = decodeHandoff(fragment);
    const data = validate(next);
    panel.hidden = false;
    message.textContent = "Профил от Windows: " + next.name + ". Зареди го само ако искаш да замениш текущия преглед.";
    reject.onclick = () => { next = null; panel.hidden = true; };
    accept.onclick = () => {
      if (!next || (dirty && !confirm("Да заменя ли незапазените промени?"))) return;
      doc = next; next = null; previous = null; dirty = false;
      $("query").value = ""; $("filter").selectedIndex = doc.progress.only_active ? 1 : 0;
      $("msg").textContent = ""; buildView(data); render(); panel.hidden = true;
    };
  } catch {
    $("msg").textContent = "Невалиден или твърде голям профил. Използвай импорт на JSON файл.";
  }
}

/* Camino Real — cliente del estudiante.
 * El estado de la conversación vive SOLO en este navegador (localStorage) y
 * expira tras N minutos de inactividad (Req 9.1, 9.2, Restricción 6). */
(() => {
  "use strict";
  const KEY = "caminoReal.v1";
  const REQUEST_TIMEOUT_MS = 20000;
  const AREA_ICON = { tecnolog: "💻", arte: "🎨", diseñ: "🎨", salud: "🩺", negocio: "📈", comunic: "📣",
    ingenier: "🛠️", cienc: "🔬", educ: "📚", social: "🤝", derecho: "⚖️", turism: "✈️", gastronom: "🍳",
    natur: "🌱", ambient: "🌱", deport: "⚽" };

  const $ = (id) => document.getElementById(id);
  const chat = $("chat"), input = $("input"), form = $("composer");
  let session = { state: null, log: [], progress: null, lastActive: Date.now() };
  let timeoutMin = 30;
  let pending = null;   // última petición, para reintentar
  let busy = false;

  // ---------------------------------------------------------------- persistencia
  function save() {
    session.lastActive = Date.now();
    try { localStorage.setItem(KEY, JSON.stringify(session)); } catch (_) { /* modo privado */ }
  }
  function load() {
    try {
      const s = JSON.parse(localStorage.getItem(KEY) || "null");
      if (s && s.state && Date.now() - s.lastActive < timeoutMin * 60000) return s;
      localStorage.removeItem(KEY);
    } catch (_) { /* ignore */ }
    return null;
  }
  function clearSession() { try { localStorage.removeItem(KEY); } catch (_) { /* ignore */ } }

  // ---------------------------------------------------------------- utilidades
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  const money = (v) => (v === null || v === undefined ? "—" : "S/ " + Number(v).toLocaleString("es-PE"));
  const range = (a, b) => (a == null && b == null ? "Dato no disponible" : a === b || b == null ? money(a) : `${money(a)} – ${money(b)}`);
  function icon(area) {
    const a = (area || "").toLowerCase();
    for (const k in AREA_ICON) if (a.includes(k)) return AREA_ICON[k];
    return "🎓";
  }
  function el(tag, attrs = {}, html) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "class") e.className = v; else if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v);
    }
    if (html !== undefined) e.innerHTML = html;
    return e;
  }

  // ---------------------------------------------------------------- render
  function renderProgress(p) {
    if (!p) return;
    $("progress-label").textContent = `Estás en: Paso ${p.step} de ${p.total} - ${p.label}`;
    const bar = $("progress-bar");
    bar.innerHTML = "";
    for (let i = 1; i <= p.total; i++) bar.appendChild(el("span", { class: i <= p.step ? "done" : "" }));
  }

  function renderEntry(entry, isLast) {
    if (entry.from === "user") { chat.appendChild(el("div", { class: "msg user" }, esc(entry.text))); return; }
    if (entry.from === "notice") { chat.appendChild(el("div", { class: "msg notice", role: "status" }, esc(entry.text))); return; }
    const m = entry.msg;
    if (m.text) chat.appendChild(el("div", { class: "msg bot" }, fmt(m.text)));
    if (m.payload) chat.appendChild(renderPayload(m.payload));
    if (m.buttons && m.buttons.length) {
      const row = el("div", { class: "actions" });
      m.buttons.forEach((b) => {
        const bt = el("button", { class: "btn small", type: "button" }, esc(b.label));
        bt.disabled = !isLast;
        bt.addEventListener("click", () => send({ action: b.action, value: b.value ?? null, echo: b.label }));
        row.appendChild(bt);
      });
      chat.appendChild(row);
    }
    if (m.chips && m.chips.length && isLast) {
      const row = el("div", { class: "chips" });
      m.chips.forEach((c) => row.appendChild(el("button", { class: "chip", type: "button", onclick: () => send({ message: c }) }, esc(c))));
      chat.appendChild(row);
    }
  }

  function renderAll() {
    chat.innerHTML = "";
    const lastBot = session.log.map((e) => e.from).lastIndexOf("bot");
    // los botones de los últimos mensajes del bot (mismo turno) quedan activos
    const turnStart = session.log.slice(0, lastBot + 1).map((e) => e.from).lastIndexOf("user") + 1;
    session.log.forEach((e, i) => renderEntry(e, i >= turnStart));
    renderProgress(session.progress);
    chat.scrollTop = chat.scrollHeight;
  }

  function renderPayload(p) {
    if (p.type === "recommendations") return renderRecs(p.data);
    if (p.type === "details") return renderDetails(p.data);
    if (p.type === "comparison") return renderComparison(p.data);
    if (p.type === "family_summary") return renderSummary(p.data);
    return el("div");
  }

  function renderRecs(recs) {
    const wrap = el("div", { class: "cards" });
    recs.forEach((r) => {
      const c = el("article", { class: "card" });
      c.innerHTML = `
        <h3>${icon(r.area)} ${esc(r.nombre)}</h3>
        <span class="badge ${esc(r.compatibilidad)}">Compatibilidad ${esc(r.compatibilidad)}</span>
        <div class="meta">${esc(r.tipo || "")} · ${esc(r.area || "")}</div>
        <div class="meta">⏱️ ${r.duracion_anios ?? "—"} años · 💰 ${range(r.pension_min, r.pension_max)}/mes${r.opcion_publica === "Sí" ? " · 🏛️ Hay opción pública" : ""}</div>
        ${r.razones && r.razones.length ? `<div class="reasons">${r.razones.map(esc).join(" · ")}</div>` : ""}
        ${r.dentro_presupuesto === false ? `<div class="reasons">⚠️ Puede superar tu presupuesto</div>` : ""}`;
      c.appendChild(el("button", { class: "btn small", type: "button", onclick: () => send({ action: "details", value: r.id, echo: `Ver detalles de ${r.nombre}` }) }, "Ver detalles"));
      wrap.appendChild(c);
    });
    return wrap;
  }

  const listOrNA = (arr) => (arr && arr.length ? `<ul>${arr.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : `<p class="na">Dato no disponible. Consulta con la institución.</p>`);

  function renderDetails(d) {
    const c = d.costo || {};
    const card = el("article", { class: "card" });
    card.innerHTML = `
      <h3>${icon(d.area)} ${esc(d.nombre)}</h3>
      <div class="meta">${esc(d.tipo || "")} · ${esc(d.area || "")}</div>
      <div class="section"><h4>📋 Requisitos</h4>${listOrNA(d.requisitos)}
        ${c.examen_admision ? `<div>Examen de admisión: <strong>${esc(c.examen_admision)}</strong></div>` : ""}</div>
      <div class="section"><h4>⏱️ Duración</h4><div>${esc(d.duracion)}</div></div>
      <div class="section"><h4>💰 Costo</h4>
        <div>Pensión mensual: <strong>${esc(c.rango)}</strong></div>
        ${c.explicacion ? `<div class="meta">${esc(c.explicacion)}</div>` : ""}
        ${c.ejemplos ? `<div class="meta">Ejemplos: ${esc(c.ejemplos)}</div>` : ""}
        ${c.costos_adicionales ? `<div class="meta">Otros gastos: ${esc(c.costos_adicionales)}</div>` : ""}
        ${d.opcion_publica === "Sí" ? `<div>🏛️ Existe opción pública</div>` : ""}
        ${d.becas ? `<div>🎓 Becas: ${esc(d.becas)}</div>` : ""}</div>
      <div class="section"><h4>💼 Salidas laborales</h4>${listOrNA(d.salidas)}</div>`;
    return card;
  }

  function renderComparison(data) {
    const cols = data.columnas || [];
    const fit = data.ajuste;
    const best = fit && fit.mejor ? fit.mejor.id : null;
    const minCost = Math.min(...cols.map((c) => c.pension_min ?? Infinity));
    const minDur = Math.min(...cols.map((c) => c.duracion_anios ?? Infinity));
    const pr = data.prioridades || (fit && fit.pesos) || { costo: 3, duracion: 3, compatibilidad: 3 };
    const cls = (c) => (c.id === best ? ' class="best"' : "");
    const row = (label, fn) => `<tr><th scope="row">${label}</th>${cols.map((c) => `<td${cls(c)}>${fn(c)}</td>`).join("")}</tr>`;
    const wrap = el("div", { class: "table-wrap" });
    wrap.innerHTML = `
      <table class="compare">
        <thead><tr><th></th>${cols.map((c) => `<th scope="col"${cls(c)}>${esc(c.nombre)}${c.id === best ? " ⭐" : ""}</th>`).join("")}<th class="prio" scope="col">Mis prioridades</th></tr></thead>
        <tbody>
          ${row("Tipo", (c) => esc(c.tipo || "—"))}
          ${row("⏱️ Duración", (c) => `${c.duracion_anios ?? "—"} años${c.duracion_anios === minDur ? " 🟢" : ""}`)}
          ${row("💰 Costo/mes", (c) => `${esc(c.costo)}${c.pension_min === minCost ? " 🟢" : ""}`)}
          ${row("✅ Compatibilidad", (c) => `<span class="badge ${esc(c.compatibilidad)}">${esc(c.compatibilidad)}</span>`)}
          ${row("🏛️ Opción pública", (c) => esc(c.opcion_publica || "—"))}
          ${row("💼 Salidas", (c) => esc((c.salidas || []).join(", ") || "—"))}
          ${fit ? row("Ajuste a ti", (c) => `${(fit.ranking.find((x) => x.id === c.id) || {}).ajuste ?? "—"}%`) : ""}
        </tbody>
      </table>`;
    // columna "Mis prioridades" (Req 6.2, 6.4, 6.5)
    const prio = el("div", { class: "prio card" });
    prio.innerHTML = `<strong>Mis prioridades</strong>
      <label>¿Cuánto te importa el costo? <input type="range" min="0" max="5" name="costo" value="${pr.costo ?? 3}"></label>
      <label>¿Prefieres carreras más cortas? <input type="range" min="0" max="5" name="duracion" value="${pr.duracion ?? 3}"></label>
      <label>¿Qué tanto debe parecerse a ti? <input type="range" min="0" max="5" name="compatibilidad" value="${pr.compatibilidad ?? 3}"></label>`;
    const go = el("button", { class: "btn small primary", type: "button" }, fit ? "Recalcular" : "Ver cuál me conviene");
    go.addEventListener("click", () => {
      const v = {};
      prio.querySelectorAll("input").forEach((i) => (v[i.name] = Number(i.value)));
      send({ action: "priorities", value: v, echo: `Mis prioridades: costo ${v.costo}/5, duración ${v.duracion}/5, compatibilidad ${v.compatibilidad}/5` });
    });
    prio.appendChild(go);
    const td = el("td", { class: "prio", rowspan: String(wrap.querySelectorAll("tbody tr").length) });
    td.appendChild(prio);
    wrap.querySelector("tbody tr").appendChild(td);
    return wrap;
  }

  function renderSummary(d) {
    const box = el("div", { class: "summary-box print-target" });
    box.appendChild(el("pre", {}, esc(d.text)));
    const actions = el("div", { class: "actions" });
    actions.appendChild(el("button", { class: "btn small primary", type: "button", onclick: async (e) => {
      try { await navigator.clipboard.writeText(d.text); e.target.textContent = "¡Copiado!"; }
      catch (_) { e.target.textContent = "Selecciona el texto y cópialo"; }
    } }, "📋 Copiar"));
    actions.appendChild(el("button", { class: "btn small", type: "button", onclick: () => {
      document.querySelectorAll(".print-target").forEach((n) => n.classList.remove("print-target"));
      box.classList.add("print-target"); window.print();
    } }, "🖨️ Imprimir / PDF"));
    actions.appendChild(el("button", { class: "btn small", type: "button", onclick: () => {
      const a = el("a", { href: URL.createObjectURL(new Blob([d.text], { type: "text/plain;charset=utf-8" })), download: "camino-real-resumen.txt" });
      a.click();
    } }, "⬇️ Descargar"));
    if (navigator.share) actions.appendChild(el("button", { class: "btn small", type: "button", onclick: () => navigator.share({ title: "Mi Camino Real", text: d.text }).catch(() => {}) }, "📤 Compartir"));
    box.appendChild(actions);
    return box;
  }

  // ---------------------------------------------------------------- red
  function showBanner(text) { $("banner-text").textContent = text; $("banner").classList.remove("hidden"); }
  function hideBanner() { $("banner").classList.add("hidden"); }
  function setBusy(b) {
    busy = b; $("send").disabled = b; input.disabled = b;
    const t = document.getElementById("typing");
    if (b && !t) { chat.appendChild(el("div", { class: "typing", id: "typing" }, "Camino Real está escribiendo…")); chat.scrollTop = chat.scrollHeight; }
    if (!b && t) t.remove();
  }

  async function send({ message = null, action = null, value = null, echo = null }) {
    if (busy) return;
    if (message || echo) { session.log.push({ from: "user", text: message || echo }); }
    save(); renderAll();
    pending = { message, action, value };
    setBusy(true);
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), REQUEST_TIMEOUT_MS);
    try {
      const res = await fetch("/api/chat", {
        method: "POST", headers: { "Content-Type": "application/json" }, signal: ctrl.signal,
        body: JSON.stringify({ state: session.state, message, action, value }),
      });
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      session.state = data.state;
      session.progress = data.progress;
      data.messages.forEach((m) => session.log.push({ from: "bot", msg: m }));
      pending = null; hideBanner();
    } catch (err) {
      console.error(err);
      showBanner(err.name === "AbortError" ? "⏱️ Tardó demasiado. Tu progreso está guardado. ¿Intentar de nuevo?"
        : "❌ Sin conexión. Tu progreso está guardado; verifica tu conexión y vuelve a intentar.");
    } finally {
      clearTimeout(timer); setBusy(false); save(); renderAll(); input.focus();
    }
  }

  function retry() {
    if (!pending) return hideBanner();
    const p = pending; pending = null;
    // no repetir el mensaje del usuario en el historial
    if (p.message) session.log.pop();
    send({ ...p, echo: null, message: p.message });
  }

  // ---------------------------------------------------------------- eventos
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const t = input.value.trim();
    if (!t) return;
    input.value = "";
    send({ message: t });
  });
  $("banner-retry").addEventListener("click", retry);
  $("btn-back").addEventListener("click", () => send({ action: "back", echo: "← Volver" }));
  $("btn-restart").addEventListener("click", () => {
    if (!confirm("¿Empezar de nuevo? Se borrará tu conversación de este dispositivo.")) return;
    clearSession(); session = { state: null, log: [], progress: null, lastActive: Date.now() };
    send({ action: "init" });
  });
  // expiración por inactividad mientras la pestaña sigue abierta
  setInterval(() => {
    if (session.state && Date.now() - session.lastActive > timeoutMin * 60000) {
      clearSession(); session = { state: null, log: [], progress: null, lastActive: Date.now() };
      session.log.push({ from: "notice", text: "Tu sesión expiró por inactividad y, por tu privacidad, borramos los datos. Empecemos de nuevo." });
      send({ action: "init" });
    }
  }, 60000);

  // ---------------------------------------------------------------- inicio
  (async function start() {
    try {
      const cfg = await (await fetch("/api/public-config")).json();
      timeoutMin = Number(cfg.session_timeout_min) || 30;
      if (!cfg.data_ready) session.log.push({ from: "notice", text: "⚠️ Aún no se cargaron suficientes carreras. Puedes explorar tus intereses, pero las recomendaciones aparecerán cuando el equipo complete los datos." });
    } catch (_) { /* seguimos con valores por defecto */ }
    const saved = load();
    if (saved) {
      session = saved;
      session.log.push({ from: "notice", text: "👋 ¡Hola de nuevo! Retomamos donde lo dejaste." });
      save(); renderAll();
    } else {
      send({ action: "init" });
    }
  })();
})();

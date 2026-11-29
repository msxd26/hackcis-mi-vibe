/* Panel para completar desde la web los datos que faltan (carreras, perfiles y configuración). */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const view = $("view");
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  let schema = null;
  let current = { tab: "estado", rows: [], selected: null, onlyMissing: false };

  try { $("token").value = sessionStorage.getItem("cr.token") || ""; } catch (_) { /* ignore */ }
  $("token").addEventListener("change", () => { try { sessionStorage.setItem("cr.token", $("token").value); } catch (_) { /* ignore */ } show(current.tab); });

  async function api(path, opts = {}) {
    const headers = { ...(opts.headers || {}), "X-Admin-Token": $("token").value };
    if (opts.json !== undefined) { headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(opts.json); }
    const res = await fetch(path, { ...opts, headers });
    const data = res.headers.get("content-type")?.includes("json") ? await res.json() : await res.text();
    if (!res.ok) { const e = new Error(data.error || res.statusText); e.data = data; throw e; }
    return data;
  }
  const note = (text, ok = true) => `<div class="msgbox ${ok ? "ok" : "err"}" role="status">${esc(text)}</div>`;

  document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => show(t.dataset.tab)));

  async function show(tab) {
    current.tab = tab; current.selected = null;
    document.querySelectorAll(".tab").forEach((t) => t.setAttribute("aria-selected", String(t.dataset.tab === tab)));
    try {
      schema = schema || (await api("/api/admin/schema"));
      if (tab === "estado") await renderStatus();
      else if (tab === "config") await renderConfig();
      else await renderKind(tab);
    } catch (e) {
      schema = null;
      view.innerHTML = note(e.message === "No autorizado" ? "No autorizado: ingresa el token de administración arriba." : "Error: " + e.message, false);
    }
  }

  // ---------------------------------------------------------------- estado
  async function renderStatus() {
    const s = await api("/api/admin/status");
    const block = (kind, label, fields) => {
      const st = s[kind];
      const rows = fields.map((f) => {
        const miss = st.faltantes_por_campo[f.key] || 0;
        const pct = st.total ? Math.round(((st.total - miss) / st.total) * 100) : 0;
        return `<tr><td>${esc(f.label)}${f.required ? ' <span class="req">*</span>' : ""}</td>
          <td style="width:40%"><div class="bar"><span style="width:${pct}%"></span></div></td>
          <td>${st.total ? (miss ? `<span class="pill warn">${miss} por completar</span>` : '<span class="pill">completo</span>') : "—"}</td></tr>`;
      }).join("");
      return `<h3>${label}</h3><table class="simple"><thead><tr><th>Campo</th><th>Completitud</th><th></th></tr></thead><tbody>${rows}</tbody></table>
        ${st.filas_con_errores.length ? note(`${st.filas_con_errores.length} filas con errores: ` + st.filas_con_errores.map((r) => `${r.id || "?"} (${r.errores.join("; ")})`).join(" · "), false) : ""}`;
    };
    view.innerHTML = `
      <div class="stat-row">
        <div class="stat"><b>${s.carreras.total}</b>carreras cargadas <span class="help">(se esperan 40)</span></div>
        <div class="stat"><b>${s.perfiles.total}</b>perfiles cargados <span class="help">(se esperan 10)</span></div>
        <div class="stat"><b>${s.config.llm_activo ? (s.config.llm_listo ? "IA activa" : "IA sin configurar") : "Reglas"}</b>modo del chatbot</div>
      </div>
      ${s.carreras.total < 3 ? note("El chatbot necesita al menos 3 carreras para recomendar. Sube manantial-carreras.csv o agrégalas en la pestaña Carreras.", false) : ""}
      ${block("carreras", "Carreras", schema.carreras)}
      <br>${block("perfiles", "Perfiles", schema.perfiles)}`;
  }

  // ---------------------------------------------------------------- carreras / perfiles
  async function renderKind(kind) {
    current.rows = await api(`/api/admin/${kind}`);
    view.innerHTML = `
      <div class="toolbar">
        <label class="btn small" for="csvfile">⬆️ Subir CSV</label>
        <input id="csvfile" type="file" accept=".csv,text/csv" class="hidden">
        <select id="csvmode" aria-label="Modo de carga"><option value="replace">Reemplazar todo</option><option value="merge">Combinar por ID</option></select>
        <a class="btn small" id="export">⬇️ Exportar CSV</a>
        <button class="btn small primary" id="new">＋ Nuevo</button>
        <label><input type="checkbox" id="onlymissing" ${current.onlyMissing ? "checked" : ""}> Solo incompletos</label>
      </div>
      <div id="upload-result"></div>
      <div class="grid-2"><div class="list" id="list"></div><div id="editor"><p class="help">Selecciona un registro para completar sus campos, o crea uno nuevo.</p></div></div>`;
    $("onlymissing").addEventListener("change", (e) => { current.onlyMissing = e.target.checked; renderList(kind); });
    $("new").addEventListener("click", () => renderEditor(kind, null));
    $("export").addEventListener("click", () => exportCsv(kind));
    $("csvfile").addEventListener("change", (e) => uploadCsv(kind, e.target.files[0]));
    renderList(kind);
  }

  function renderList(kind) {
    const fields = schema[kind];
    const list = $("list");
    const rows = current.rows.filter((r) => !current.onlyMissing || r._faltantes.length || r._errores.length);
    if (!rows.length) { list.innerHTML = `<p class="help" style="padding:.7rem">${current.rows.length ? "Todo completo 🎉" : "No hay registros todavía. Sube el CSV o crea uno nuevo."}</p>`; return; }
    list.innerHTML = "";
    rows.forEach((r) => {
      const filled = fields.length - r._faltantes.length;
      const b = document.createElement("button");
      b.type = "button";
      b.setAttribute("aria-current", String(current.selected === r.id));
      const pill = r._errores.length ? `<span class="pill err">error</span>` : r._faltantes.length ? `<span class="pill warn">${filled}/${fields.length}</span>` : `<span class="pill">completo</span>`;
      b.innerHTML = `<span><strong>${esc(r.id)}</strong> · ${esc(r.nombre || "(sin nombre)")}</span>${pill}`;
      b.addEventListener("click", () => { current.selected = r.id; renderList(kind); renderEditor(kind, r); });
      list.appendChild(b);
    });
  }

  function fieldInput(f, value, missing) {
    const id = "f_" + f.key;
    let control;
    const v = value ?? "";
    if (f.type === "choice") {
      control = `<select id="${id}" name="${f.key}"><option value="">— Por completar —</option>${f.options.map((o) => `<option ${o === v ? "selected" : ""}>${esc(o)}</option>`).join("")}</select>`;
    } else if (f.type === "list") {
      control = `<textarea id="${id}" name="${f.key}" placeholder="Uno por línea">${esc(Array.isArray(v) ? v.join("\n") : v)}</textarea>`;
    } else if (f.type === "longtext") {
      control = `<textarea id="${id}" name="${f.key}">${esc(v)}</textarea>`;
    } else if (f.type === "secret") {
      control = `<input id="${id}" name="${f.key}" type="password" autocomplete="off" value="${esc(v)}" placeholder="Pega aquí la clave">`;
    } else {
      control = `<input id="${id}" name="${f.key}" type="${f.type === "number" ? "number" : "text"}" step="any" value="${esc(v)}" placeholder="Por completar">`;
    }
    return `<div class="field ${missing ? "missing" : ""}"><label for="${id}">${esc(f.label)}${f.required ? ' <span class="req">*</span>' : ""}</label>
      ${control}${f.help ? `<div class="help">${esc(f.help)}</div>` : ""}</div>`;
  }

  function collect(formEl, fields) {
    const out = {};
    fields.forEach((f) => {
      const elx = formEl.elements[f.key];
      if (!elx) return;
      const raw = elx.value.trim();
      if (f.type === "list") out[f.key] = raw ? raw.split("\n").map((s) => s.trim()).filter(Boolean) : null;
      else if (f.type === "number") out[f.key] = raw === "" ? null : Number(raw);
      else out[f.key] = raw === "" ? null : raw;
    });
    return out;
  }

  function renderEditor(kind, row) {
    const fields = schema[kind];
    const ed = $("editor");
    ed.innerHTML = `<form class="form" id="rowform">
        <h3>${row ? "Editar " + esc(row.id) : "Nuevo registro"}</h3>
        ${row && row._faltantes.length ? note(`Faltan ${row._faltantes.length} campos (resaltados).`, false) : ""}
        ${fields.map((f) => fieldInput(f, row ? row[f.key] : null, row && row._faltantes.includes(f.key))).join("")}
        ${row && row.extra ? `<details><summary class="help">Columnas extra del CSV original</summary><pre class="help">${esc(JSON.stringify(row.extra, null, 2))}</pre></details>` : ""}
        <div id="formmsg"></div>
        <div class="toolbar"><button class="btn primary" type="submit">Guardar</button>
        ${row ? '<button class="btn danger" type="button" id="del">Eliminar</button>' : ""}</div>
      </form>`;
    const formEl = $("rowform");
    formEl.addEventListener("submit", async (e) => {
      e.preventDefault();
      const data = collect(formEl, fields);
      try {
        await api(`/api/admin/${kind}/${encodeURIComponent(row ? row.id : data.id || "_")}`, { method: "PUT", json: data });
        current.selected = data.id;
        current.rows = await api(`/api/admin/${kind}`);
        renderList(kind);
        renderEditor(kind, current.rows.find((r) => r.id === data.id));
        $("formmsg").innerHTML = note("Guardado ✔");
      } catch (err) {
        $("formmsg").innerHTML = note((err.data && err.data.errores ? err.data.errores.join("\n") : err.message), false);
      }
    });
    if (row) $("del").addEventListener("click", async () => {
      if (!confirm(`¿Eliminar ${row.id}?`)) return;
      await api(`/api/admin/${kind}/${encodeURIComponent(row.id)}`, { method: "DELETE" });
      renderKind(kind);
    });
  }

  async function uploadCsv(kind, file) {
    if (!file) return;
    const out = $("upload-result");
    const fd = () => { const f = new FormData(); f.append("file", file); return f; };
    try {
      const check = await api(`/api/admin/${kind}/upload?dry_run=1`, { method: "POST", body: fd() });
      const msgs = [`${check.rows} filas leídas.`];
      if (check.unmapped_columns.length) msgs.push(`Columnas no reconocidas (se guardan como extra): ${check.unmapped_columns.join(", ")}`);
      if (check.errors.length) msgs.push(`${check.errors.length} filas con errores; se guardarán igual y podrás completarlas aquí:\n` + check.errors.slice(0, 10).map((e) => `Fila ${e.fila} (${e.id || "?"}): ${e.errores.join("; ")}`).join("\n"));
      const mode = $("csvmode").value;
      if (!confirm(msgs.join("\n\n") + `\n\n¿${mode === "merge" ? "Combinar con" : "Reemplazar"} los datos actuales?`)) { out.innerHTML = note("Carga cancelada.", false); return; }
      const res = await api(`/api/admin/${kind}/upload?mode=${mode}`, { method: "POST", body: fd() });
      out.innerHTML = note(`${res.guardadas} registros guardados.`);
      current.rows = await api(`/api/admin/${kind}`);
      renderList(kind);
    } catch (e) {
      out.innerHTML = note("Error al subir: " + e.message, false);
    }
  }

  async function exportCsv(kind) {
    const res = await fetch(`/api/admin/${kind}/export`, { headers: { "X-Admin-Token": $("token").value } });
    if (!res.ok) return alert("No se pudo exportar");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await res.blob());
    a.download = `manantial-${kind}.csv`;
    a.click();
  }

  // ---------------------------------------------------------------- configuración
  async function renderConfig() {
    const cfg = await api("/api/admin/config");
    const fields = schema.config;
    view.innerHTML = `<form class="form" id="cfgform">
        ${fields.map((f) => fieldInput(f, cfg[f.key], f.type !== "choice" && (cfg[f.key] === "" || cfg[f.key] == null))).join("")}
        <div id="cfgmsg"></div><button class="btn primary" type="submit">Guardar configuración</button></form>`;
    $("cfgform").addEventListener("submit", async (e) => {
      e.preventDefault();
      const data = collect(e.target, fields);
      Object.keys(data).forEach((k) => { if (data[k] === null) data[k] = fields.find((f) => f.key === k).type === "list" ? [] : ""; });
      try { await api("/api/admin/config", { method: "PUT", json: data }); $("cfgmsg").innerHTML = note("Configuración guardada ✔"); }
      catch (err) { $("cfgmsg").innerHTML = note(err.data && err.data.errores ? err.data.errores.join("\n") : err.message, false); }
    });
  }

  show("estado");
})();

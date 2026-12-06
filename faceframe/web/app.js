/* faceframe front end. No build step. Routes: / (onboard + galleries), /j/:id (live job), /g/:id (gallery). STATIC = exported bundle. */
const STATIC = !!window.FG_STATIC;
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = { n: n => (n ?? 0).toLocaleString(), t: s => s == null ? "-" : s < 60 ? `${Math.round(s)}s` : `${Math.floor(s / 60)}m ${Math.round(s % 60)}s`,
  b: b => b > 1e9 ? `${(b / 1e9).toFixed(1)} GB` : `${Math.round((b || 0) / 1e6)} MB`, clock: t => new Date(t * 1000).toTimeString().slice(0, 8) };
const api = async (url, opt) => { const r = await fetch(url, opt); if (!r.ok) { let m = r.statusText; try { m = (await r.json()).detail || m } catch {} throw new Error(m) } return r.json(); };
const post = (url, body) => api(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body || {}) });
const GD = (n = 18) => `<svg class="gd" width="${n}" height="${n}" viewBox="0 0 87.3 78" aria-hidden="true"><path fill="#0066da" d="M6.6 66.85l3.85 6.65c.8 1.4 1.95 2.5 3.3 3.3l13.75-23.8H0c0 1.55.4 3.1 1.2 4.5z"/><path fill="#00ac47" d="M43.65 25L29.9 1.2c-1.35.8-2.5 1.9-3.3 3.3l-25.4 44a9.06 9.06 0 00-1.2 4.5h27.5z"/><path fill="#ea4335" d="M73.55 76.8c1.35-.8 2.5-1.9 3.3-3.3l1.6-2.75 7.65-13.25c.8-1.4 1.2-2.95 1.2-4.5H59.8l5.85 11.5z"/><path fill="#00832d" d="M43.65 25L57.4 1.2C56.05.4 54.5 0 52.9 0H34.4c-1.6 0-3.15.45-4.5 1.2z"/><path fill="#2684fc" d="M59.8 53H27.5L13.75 76.8c1.35.8 2.9 1.2 4.5 1.2h50.8c1.6 0 3.15-.45 4.5-1.2z"/><path fill="#ffba00" d="M73.4 26.5l-12.7-22c-.8-1.4-1.95-2.5-3.3-3.3L43.65 25 59.8 53h27.45c0-1.55-.4-3.1-1.2-4.5z"/></svg>`;
const icon = (n, f) => `<i class="ph${f ? "-fill" : ""} ph-${n}"></i>`;
const reduced = () => matchMedia("(prefers-reduced-motion:reduce)").matches;
let dispose = () => {};
const app = $("#app");

/* ---------- motion helpers ---------- */
function countTo(el, to, ms = 450) {
  const from = +el.dataset.v || 0; el.dataset.v = to; if (from === to) return;
  if (el.classList.contains("count-tick")) { el.classList.remove("tick"); void el.offsetWidth; el.classList.add("tick"); }
  if (reduced()) { el.textContent = fmt.n(to); return; }
  const t0 = performance.now(), step = t => { const k = Math.min(1, (t - t0) / ms); el.textContent = fmt.n(Math.round(from + (to - from) * (1 - Math.pow(1 - k, 3)))); if (k < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
}
let mag; document.addEventListener("pointermove", e => {   // primary buttons lean toward the cursor
  const b = e.target.closest?.(".btn.primary");
  if (mag && mag !== b) { mag.style.setProperty("--mx", "0px"); mag.style.setProperty("--my", "0px"); mag = null; }
  if (!b || reduced()) return; const r = b.getBoundingClientRect(); mag = b;
  b.style.setProperty("--mx", ((e.clientX - r.left - r.width / 2) / r.width * 9).toFixed(1) + "px"); b.style.setProperty("--my", ((e.clientY - r.top - r.height / 2) / r.height * 7).toFixed(1) + "px");
}, { passive: true });
const renameJob = (el, id, cur, done) => { if (el.querySelector("input")) return; const orig = el.innerHTML;
  el.innerHTML = `<input class="input" style="height:34px;font:inherit;max-width:100%;width:min(420px,100%)" value="${esc(cur)}" maxlength="80" aria-label="Name">`;
  const inp = el.querySelector("input"); inp.focus(); inp.select(); let ended = false;
  const end = async save => { if (ended) return; ended = true; const nm = inp.value.trim();
    if (save && nm && nm !== cur) { try { await api(`/api/jobs/${id}`, { method: "PATCH", headers: { "content-type": "application/json" }, body: JSON.stringify({ name: nm }) }); done(nm); toast("Renamed"); return; } catch (e) { toast(e.message, { err: 1 }); } }
    el.innerHTML = orig; };
  inp.onkeydown = e => { if (e.key === "Enter") end(true); else if (e.key === "Escape") end(false); }; inp.onblur = () => end(true); inp.onclick = e => { e.preventDefault(); e.stopPropagation(); }; };
const QUIPS = ["Hi.", "That's my lens.", "I only look at faces.", "Still watching.", "Ready when you are."]; let quip = 0;
document.addEventListener("click", e => { const p = e.target.closest(".pip"); if (!p) return;
  p.classList.remove("pip-pop"); void p.getBoundingClientRect(); p.classList.add("pip-pop"); const h = p.closest(".pip-host"); if (h && h.id === "hp") Pip.say(h, QUIPS[quip++ % QUIPS.length]); });
function toast(msg, o = {}) {
  const t = document.createElement("div"); t.className = "panel toast"; if (o.err) t.style.borderColor = "var(--err)"; t.append(msg);
  if (o.action) { const b = document.createElement("button"); b.className = "btn sm"; b.textContent = o.action.label; b.onclick = () => { o.action.fn(); close(); }; t.append(b); }
  const close = () => { t.classList.add("out"); setTimeout(() => t.remove(), 300); }; $("#layer").append(t); setTimeout(close, o.action ? 7000 : 4200);
}

/* ---------- router ---------- */
function go(path) { history.pushState({}, "", path); route(); }
document.addEventListener("click", e => { const a = e.target.closest("a[data-l]"); if (a && !e.metaKey && !e.ctrlKey) { e.preventDefault(); go(a.getAttribute("href")); } });
addEventListener("popstate", route);
function route() {
  const render = () => { dispose(); dispose = () => {}; $("#topx").innerHTML = ""; $("#lb").classList.remove("open");
    if (STATIC) return gallery(null); const [, kind, id] = location.pathname.split("/");
    if (kind === "j" && id) job(id); else if (kind === "g" && id) gallery(id); else home(); };
  if (document.startViewTransition && !reduced()) { const vt = document.startViewTransition(render); for (const k of ["ready", "finished", "updateCallbackDone"]) vt[k].catch(() => {}); } else render();
}
$("#theme").onclick = () => { const cur = document.documentElement.dataset.theme || (matchMedia("(prefers-color-scheme:light)").matches ? "light" : "dark");
  const nx = cur === "dark" ? "light" : "dark"; document.documentElement.dataset.theme = nx; try { localStorage.setItem("theme", nx) } catch {} };
$(".brand").innerHTML = `${Pip.html("idle", 32)}faceframe`; if (STATIC) $(".brand").removeAttribute("data-l");

/* ---------- home ---------- */
const DRIVE = /drive\.google\.com\/(?:drive\/(?:u\/\d+\/)?folders\/|folderview\?id=|open\?id=)[\w-]{10,}/;
function classify(v) { v = v.trim(); if (!v) return null; if (DRIVE.test(v)) return { ok: true, label: "Public Google Drive folder", ic: "google-drive-logo" };
  if (/^(\/|~)/.test(v)) return { ok: true, label: "Local folder on this Mac", ic: "folder-simple" };
  if (/google\.com/.test(v)) return { ok: false, label: "Use a folder link: drive.google.com/drive/folders/..." }; return { ok: false, label: "Enter a path starting with / or ~, or a Drive folder link" }; }

async function home() {
  app.innerHTML = `<div class="wrap"><div class="home">
  <section>
    <div class="hero-pip rise" style="--i:0"><span class="pip-host" id="hp">${Pip.html("idle", 104)}</span></div>
    <h1 class="rise" style="--i:1">Drop in a folder. Get a gallery <em>sorted by face.</em></h1>
    <p class="lede rise" style="--i:2">Paste the Google Drive link your photographer shared. Faces are matched on this Mac. A local folder works too.</p>
    <form class="panel onboard rise" style="--i:3" id="f" autocomplete="off">
      <div class="field"><label for="src">Source</label>
        <div class="srcrow"><input class="input" id="src" placeholder="Paste a Google Drive folder link  https://drive.google.com/drive/folders/..." spellcheck="false" autofocus>
        <button type="button" class="btn" id="gdb" title="Paste a public Google Drive folder link">${GD(16)} Drive</button><button type="button" class="btn ghost" id="br" title="Use a folder on this Mac instead">${icon("folder-open")} Local folder</button><button class="btn primary" id="go" disabled>Build gallery ${icon("arrow-right")}</button></div></div>
      <div class="kind hint" id="kind">Shared in Drive as "Anyone with the link". Have a folder on disk instead? Use Local folder.</div>
      <details class="opts"><summary>${icon("sliders-horizontal")} Options</summary>
        <div class="grid2"><div class="field"><label for="nm">Gallery name</label><input class="input" id="nm" placeholder="Taken from the folder name"></div>
        <div class="field"><label for="lim">Process only the first N files</label><input class="input" id="lim" inputmode="numeric" placeholder="All files"></div></div>
        <label class="check"><input type="checkbox" id="nov"> Skip videos <span class="hint">Photos only. Much faster for folders with large videos.</span></label>
      </details>
    </form>
    <div class="steps rise" style="--i:4"><div><b>Fetch and scan</b>Folders, subfolders, photos and videos.</div><div><b>Match every face</b>On the Neural Engine, in parallel.</div><div><b>Browse and download</b>By person, in one click or as a zip.</div></div>
  </section>
  <section class="rise" style="--i:3"><div class="list-h"><h2>Your galleries</h2><span class="hint" id="cnt"></span></div><div id="list">${[1, 2, 3].map(() => '<div class="skel" style="height:96px;margin-bottom:10px"></div>').join("")}</div></section></div></div>`;
  const host = $("#hp"), pip = host.querySelector(".pip"); pip.dataset.canNap = 1;
  setTimeout(() => Pip.say(host, "Hi, I'm Pip. Paste a Drive link and I'll sort the faces."), 500);
  const src = $("#src"), kind = $("#kind"), go_ = $("#go"); let lastOk = null;
  src.onfocus = () => { if (!src.value) { Pip.mood(pip, "curious"); Pip.say(host, "Paste a Drive link, or pick a local folder."); } };
  src.onblur = () => { if (!src.value) Pip.mood(pip, "idle"); };
  src.oninput = () => { const c = classify(src.value); go_.disabled = !c?.ok; src.classList.remove("bad");
    kind.className = "kind hint" + (c && !c.ok ? " err" : ""); kind.innerHTML = c ? `${c.ic === "google-drive-logo" ? GD(16) : c.ic ? icon(c.ic) : ""}${esc(c.label)}` : "Shared in Drive as \"Anyone with the link\". Have a folder on disk instead? Use Local folder.";
    if (!c) { Pip.mood(pip, "curious"); Pip.say(host, "Paste a Drive link, or pick a local folder."); lastOk = null; }
    else if (c.ok && lastOk !== true) { Pip.mood(pip, "happy"); Pip.say(host, c.ic === "folder-simple" ? "Found a folder path. Hit build." : "That's a Drive folder. Hit build."); lastOk = true; }
    else if (!c.ok && lastOk !== false) { Pip.mood(pip, "curious"); Pip.say(host, "That doesn't look like a folder yet."); lastOk = false; } };
  $("#gdb").onclick = () => { src.focus(); Pip.mood(pip, "curious"); Pip.say(host, "Paste a public Drive folder link. It must be shared as anyone with the link."); };
  $("#br").onclick = async () => { const b = $("#br"); b.disabled = true; Pip.mood(pip, "curious"); Pip.say(host, "Pick a folder in the Finder window.");
    try { const r = await post("/api/pick"); if (r.path) { src.value = r.path; src.oninput(); } } catch {} b.disabled = false; };
  $("#f").onsubmit = async e => { e.preventDefault(); go_.disabled = true; go_.innerHTML = `Starting...`; Pip.mood(pip, "scan"); Pip.say(host, "On it.");
    try { const j = await post("/api/jobs", { source: src.value, name: $("#nm").value, limit: $("#lim").value || undefined, skip_videos: $("#nov").checked || undefined }); setTimeout(() => go(`/j/${j.id}`), 450); }
    catch (err) { src.classList.add("bad"); kind.className = "kind hint err"; kind.textContent = err.message; go_.disabled = false; go_.innerHTML = `Build gallery ${icon("arrow-right")}`;
      Pip.mood(pip, "sad"); Pip.say(host, "I couldn't use that."); setTimeout(() => Pip.mood(pip, "curious"), 2400); } };
  let timer;
  let last = "", first = true;
  const load = async () => { let jobs; try { jobs = await api("/api/jobs"); } catch { return; }
    $("#cnt").textContent = jobs.length ? `${jobs.length} total` : "";
    const html = jobs.length ? jobs.map((j, i) => { const done = j.status === "done", n = Math.min(j.media || 0, 4);
      const cover = done ? Array.from({ length: n }, (_, k) => `<img loading="lazy" alt="" src="/media/${j.id}/thumbs/${k}.jpg">`).join("") : "";
      return `<a class="gal ${first ? "rise" : ""}" style="--i:${i}" href="/${done ? "g" : "j"}/${j.id}" data-l><div class="cover">${cover}</div>
      <div><h3>${j.kind === "drive" ? GD(15) + " " : ""}${esc(j.name)}</h3><div class="meta">${done ? `${fmt.n(j.media)} items, ${fmt.n(j.people)} people` : esc(j.error || j.status)}</div></div>
      <span class="badge ${j.status}">${j.status}</span><button class="btn sm icon ghost gren" data-id="${j.id}" data-n="${esc(j.name)}" aria-label="Rename">${icon("pencil-simple")}</button></a>`; }).join("")
      : `<div class="empty">${Pip.html("sleep", 72)}<div style="margin-top:6px">Nothing here yet. Paste a source on the left and your first gallery will appear.</div></div>`;
    if (html !== last) { last = html; first = false; $("#list").innerHTML = html; }
    $("#list .empty .pip")?.style.setProperty("margin", "0 auto");
    clearTimeout(timer); if (jobs.some(j => ["running", "queued"].includes(j.status))) timer = setTimeout(load, 2000); };
  $("#list").onclick = e => { const b = e.target.closest(".gren"); if (!b) return; e.preventDefault(); e.stopPropagation(); clearTimeout(timer);
    const h = b.closest(".gal").querySelector("h3"); renameJob(h, b.dataset.id, b.dataset.n, () => load()); };
  load(); dispose = () => clearTimeout(timer);
}

/* ---------- job dashboard ---------- */
const STAGES = ["resolve", "model", "fetch", "scan", "extract", "cluster", "finalize"];
async function job(id) {
  app.innerHTML = `<div class="wrap"><div class="jobhead rise"><div style="flex:1;min-width:260px"><h1 id="jn" title="Click to rename" style="cursor:text">Loading</h1><div class="src mono" id="js"></div></div><div id="ja" style="display:flex;gap:8px"></div></div>
  <div class="panel rail rise" style="--i:1" id="rail"></div>
  <div class="dash"><div class="panel bigp rise" style="--i:2"><span class="pip-host job-pip" id="jp">${Pip.html("scan", 96)}</span><h3 id="ph">Progress</h3>
    <div class="row"><span class="num mono" id="pn">0</span><span class="of mono" id="pof"></span></div><div class="bar" id="pbar"><i id="pb" style="width:0"></i></div>
    <div class="kpis"><div class="kpi"><b class="mono" id="k1">-</b><span>files per second</span></div><div class="kpi"><b class="mono" id="k2">-</b><span>time remaining</span></div>
    <div class="kpi"><b class="mono count-up count-tick" id="k3">0</b><span>faces found</span></div><div class="kpi"><b class="mono" id="k4">0</b><span>failed files</span></div></div>
    <svg class="spark" id="sp" viewBox="0 0 300 64" preserveAspectRatio="none"></svg></div>
  <div class="panel sys rise" style="--i:3"><h3>This Mac</h3><div class="gauge"><div class="lab"><span>CPU</span><span class="mono" id="gc">-</span></div><div class="bar"><i id="gcb" style="width:0"></i></div></div>
    <div class="gauge"><div class="lab"><span>Memory</span><span class="mono" id="gm">-</span></div><div class="bar"><i id="gmb" style="width:0"></i></div></div>
    <svg class="spark" id="cs" viewBox="0 0 300 64" preserveAspectRatio="none" style="margin-top:0"></svg>
    <div class="hint mono" id="gx"></div></div></div>
  <div class="panel logs rise" style="--i:4"><div class="logbar"><div class="seg" id="lv"><button data-v="" class="on">All</button><button data-v="info">Info</button><button data-v="warn">Warn</button><button data-v="error">Error</button></div>
    <input class="input" id="q" placeholder="Filter logs" aria-label="Filter logs"><span class="spacer"></span><span class="hint mono" id="lc"></span>
    <a class="btn sm" id="dlog" href="/api/jobs/${id}/logs?limit=1000000" download="${id}-events.json">${icon("download-simple")} Export</a></div>
    <div class="logbody" id="lg" role="log" aria-live="off"></div></div></div>`;
  const events = []; let lvl = "", q = "", lastSeq = 0, stick = true, rates = [], cpu = [], jobData, sawRunning = false, lastSay = 0;
  const jhost = $("#jp"), jpip = jhost.querySelector(".pip");
  const spark = (el, vals, max) => { if (vals.length < 2) { el.innerHTML = ""; return; } const m = max || Math.max(...vals, .001), w = 300 / (vals.length - 1);
    const pts = vals.map((v, i) => `${(i * w).toFixed(1)},${(62 - (v / m) * 58).toFixed(1)}`); el.innerHTML = `<path class="a" d="M0,64 L${pts.join(" L")} L300,64Z"/><path class="l" d="M${pts.join(" L")}"/>`; };
  const renderLogs = () => { const rows = events.filter(e => (!lvl || e.level === lvl) && (!q || (e.msg + e.stage + (e.file || "")).toLowerCase().includes(q))).slice(-600);
    $("#lg").innerHTML = rows.map(e => `<div class="ll ${e.level}"><span class="t">${fmt.clock(e.t)}</span><span class="s">${esc(e.stage || "")}</span><span class="lv">${e.level}</span><span class="m">${esc(e.msg)}${e.type === "error" && e.tb ? "\n" + esc(e.tb) : ""}</span></div>`).join("");
    $("#lc").textContent = `${rows.length} shown of ${events.length}`; if (stick) $("#lg").scrollTop = 1e9; };
  $("#lg").onscroll = e => { const l = e.target; stick = l.scrollHeight - l.scrollTop - l.clientHeight < 30; };
  $("#lv").onclick = e => { const b = e.target.closest("button"); if (!b) return; lvl = b.dataset.v; [...$("#lv").children].forEach(x => x.classList.toggle("on", x === b)); renderLogs(); };
  $("#q").oninput = e => { q = e.target.value.toLowerCase(); renderLogs(); };
  const setProg = p => { if (!p) return; countTo($("#pn"), p.done); $("#pof").textContent = `of ${fmt.n(p.total)} ${$("#ph").dataset.unit || "files"}`;
    $("#pb").style.width = `${(p.done / p.total) * 100}%`; if (p.rate != null) { $("#k1").textContent = p.rate.toFixed(1); $("#k2").textContent = fmt.t(p.eta); }
    if (p.faces != null) countTo($("#k3"), p.faces); if (p.failed != null) $("#k4").textContent = p.failed;
    if (jobData?.status === "running" && p.rate && performance.now() - lastSay > 2500 && /extract|fetch/.test(jobData.stages.at(-1)?.name || "extract")) { lastSay = performance.now();
      Pip.say(jhost, jobData.stages.at(-1)?.name === "fetch" ? `Downloading ${p.rate.toFixed(1)} files a second.` : `Looking at ${p.rate.toFixed(1)} files a second.`); } };
  const mood = j => { const st = j.stages.at(-1)?.name, line = { resolve: "Warming up.", model: "Getting my eyes. First run only.", scan: "Counting what's in there.", cluster: "Working out who is who.", finalize: "Almost there." }[st];
    if (j.status === "running" || j.status === "queued") { sawRunning = true; Pip.mood(jpip, "scan"); if (line) Pip.say(jhost, line); }
    else if (j.status === "done") { Pip.mood(jpip, "happy"); Pip.say(jhost, "All sorted."); if (sawRunning) { Pip.burst(jpip); sawRunning = false; } }
    else if (j.status === "failed") { Pip.mood(jpip, "sad"); Pip.say(jhost, "Something broke. The logs have details."); }
    else { Pip.mood(jpip, "sleep"); Pip.say(jhost, "Stopped."); } };
  const refresh = async () => { try { jobData = await api(`/api/jobs/${id}`); } catch { return; } const j = jobData;
    $("#jn").textContent = j.name; $("#js").textContent = j.source; $("#ph").textContent = `${j.status === "running" ? "Working" : j.status === "done" ? "Complete" : j.status}${j.error ? ": " + j.error : ""}`;
    $("#pbar").classList.toggle("live", j.status === "running");
    const by = Object.fromEntries(j.stages.map(s => [s.name, s]));
    const shown = STAGES.filter(s => (s !== "fetch" || j.kind === "drive") && (s !== "model" || by.model));
    $("#rail").innerHTML = shown.map(s => { const st = by[s]; const c = st ? st.status : "";
      return `<div class="stage ${c}"><div class="n">${s}</div><div class="t mono">${st ? (st.status === "running" ? "running" : fmt.t(st.secs)) : "waiting"}</div></div>`; }).join("");
    $("#rail").style.gridTemplateColumns = `repeat(${shown.length},1fr)`;
    $("#ph").dataset.unit = { fetch: "downloaded", model: "MB (face model, first run only)" }[j.stages.at(-1)?.name] || "files"; if (j.progress) setProg(j.progress); mood(j);
    $("#ja").innerHTML = j.status === "done" ? `<a class="btn primary" href="/g/${id}" data-l>Open gallery ${icon("arrow-right")}</a>`
      : ["running", "queued"].includes(j.status) ? `<button class="btn danger" id="cx">${icon("stop")} Cancel</button>` : `<button class="btn danger" id="rm">${icon("trash")} Remove</button>`;
    const cx = $("#cx"); if (cx) cx.onclick = async () => { await api(`/api/jobs/${id}/cancel`, { method: "POST" }); refresh(); };
    const rm = $("#rm"); if (rm) rm.onclick = async () => { await api(`/api/jobs/${id}`, { method: "DELETE" }); go("/"); };
    if (j.status === "done") $("#pb").style.width = "100%"; };
  $("#jn").onclick = () => renameJob($("#jn"), id, jobData?.name || $("#jn").textContent, nm => { $("#jn").textContent = nm; if (jobData) jobData.name = nm; });
  const es = new EventSource(`/api/jobs/${id}/stream`);
  es.onmessage = m => { const e = JSON.parse(m.data); if (e.seq <= lastSeq) return; lastSeq = e.seq; events.push(e); if (events.length > 5000) events.shift();
    if (e.type === "progress") { setProg(e); if (e.rate != null) { rates.push(e.rate); if (rates.length > 80) rates.shift(); spark($("#sp"), rates); } }
    if (/^(stage_|job_)/.test(e.type)) refresh(); if (!renderLogs.t) renderLogs.t = setTimeout(() => { renderLogs.t = 0; renderLogs(); }, 150); };
  es.addEventListener("end", () => { es.close(); refresh(); });
  const sys = async () => { try { const s = await api("/api/system"); cpu.push(s.cpu); if (cpu.length > 80) cpu.shift(); $("#gc").textContent = `${s.cpu.toFixed(0)}%`; $("#gcb").style.width = `${s.cpu}%`;
    $("#gm").textContent = `${s.mem_used_gb} / ${s.mem_total_gb} GB`; $("#gmb").style.width = `${s.mem}%`; $("#gx").textContent = `${s.cores} cores, load ${s.load.toFixed(1)}, ${s.disk_free_gb} GB free`; spark($("#cs"), cpu, 100); } catch {} };
  await refresh(); sys(); const t1 = setInterval(sys, 2000), t2 = setInterval(() => jobData && ["running", "queued"].includes(jobData.status) && refresh(), 3000);
  dispose = () => { es.close(); clearInterval(t1); clearInterval(t2); };
}

/* ---------- gallery ---------- */
async function gallery(id) {
  app.innerHTML = `<div class="wrap"><div class="skel" style="height:90px;margin-bottom:20px"></div><div class="skel" style="height:520px"></div></div>`;
  let D, people, byId; const setD = d => { D = d; people = d.people; byId = Object.fromEntries(people.map(p => [p.id, p])); };
  const fetchD = () => STATIC && window.FG_DATA ? Promise.resolve(window.FG_DATA) : api(STATIC ? "index.json" : `/api/g/${id}`);
  try { setD(await fetchD()); } catch (e) { app.innerHTML = `<div class="wrap"><div class="empty">${Pip.html("sad", 72)}<div style="margin-top:6px">${esc(e.message)}. <a class="mut" href="/" data-l>Back to galleries</a></div></div></div>`; return; }
  document.title = `${D.title} | faceframe`;
  const U = p => /^https?:/.test(p) ? p : STATIC ? p : `/media/${id}/${p}`, ORIG = m => `/o/${id}/${m.id}`, DL = m => m.drive ? `https://drive.google.com/uc?export=download&id=${m.drive}` : STATIC ? U(m.view || m.thumb) : `/dl/${id}/${m.id}`, layer = $("#layer");
  const exp = q => `/api/g/${id}/export${q}${S.links ? (q ? "&" : "?") + "links=1" : ""}`;
  const S = { links: false, person: null, kind: "all", matches: null, sel: false, picked: new Set(), list: [] };
  const list = () => { let l = D.media; if (S.matches) l = S.matches.map(i => D.media[i]); if (S.person != null) l = l.filter(m => m.people.includes(S.person));
    if (S.kind !== "all") l = l.filter(m => m.type === S.kind); return l; };
  $("#topx").innerHTML = STATIC ? "" : `<a class="btn sm ghost" href="/" data-l>${icon("arrow-left")} Galleries</a>`;
  const shell = () => { app.innerHTML = `<div class="wrap" id="gw"><div class="gtop rise"><h1 id="gt" ${STATIC ? "" : `title="Click to rename" style="cursor:text"`}>${esc(D.title)}</h1><span class="hint mono">${fmt.n(D.media.length)} items</span><span class="spacer"></span>
    <span id="dupw"></span>
    ${STATIC ? "" : `<button class="btn" id="cam">${icon("camera")} Find me</button><label class="btn" for="up">${icon("upload-simple")} Upload selfie</label><input id="up" type="file" accept="image/*" class="sr">`}
    <button class="btn" id="seltog">${icon("check-square")} Select</button>
    ${STATIC ? "" : `<button class="btn" id="zipall">${icon("file-zip")} Download all</button>${D.kind === "drive" ? `<span class="seg" id="xmode" title="Drive galleries can export a site that links to the files on Drive instead of copying photos"><button type="button" class="on" data-l="0">Copy photos</button><button type="button" data-l="1">Link to Drive</button></span>` : ""}<a class="btn" id="xsite" href="${exp("")}" download>${icon("export")} Export site</a><a class="btn" id="xsplit" href="${exp("?split=1")}" download title="One standalone site per person, in one zip">${icon("users-three")} Export per person</a>`}</div>
    <div class="people rise" style="--i:1" id="ppl"></div><div class="bar2" id="bar2"></div><div id="ban"></div><div class="just" id="grid"></div></div>`; };
  shell();
  const drawPeople = () => { $("#ppl").innerHTML = `<div class="pp all ${S.person == null ? "on" : ""}" data-p=""><div class="allb">${icon("squares-four")}</div><div class="nm">Everyone</div><div class="ct mono">${fmt.n(D.media.length)}</div></div>` +
    people.map(p => `<div class="pp ${S.person === p.id ? "on" : ""}" data-p="${p.id}"><img loading="lazy" alt="${esc(p.name)}" src="${U(p.avatar)}"><div class="nm">${esc(p.name)}</div><div class="ct mono">${fmt.n(p.count)}</div></div>`).join("");
    const n = (D.suggestions || []).length; $("#dupw").innerHTML = !STATIC && n ? `<button class="btn" id="dups">${icon("git-merge")} Possible duplicates <b class="badge running mono">${n}</b></button>` : ""; };
  const drawBar = () => { const p = S.person != null ? byId[S.person] : null, l = list(), real = p && p.id !== -1;
    $("#bar2").innerHTML = `<div class="seg" id="kseg">${["all", "image", "video"].map(k => `<button data-k="${k}" class="${S.kind === k ? "on" : ""}">${{ all: "All", image: "Photos", video: "Videos" }[k]}</button>`).join("")}</div>
      ${p ? `<span class="chip on" id="ren" title="Rename">${esc(p.name)} ${STATIC || !real ? "" : icon("pencil-simple")}</span>` : ""}<span class="hint mono">${fmt.n(l.length)} shown</span><span class="spacer"></span>
      ${real && !STATIC ? `<button class="btn sm" id="ren2">${icon("pencil-simple")} Rename</button><button class="btn sm" id="mrg">${icon("git-merge")} Merge into...</button><button class="btn sm" id="hid">${icon("eye-slash")} Not a person</button>` : ""}
      ${real && !STATIC ? `<a class="btn sm" href="${exp("?person=" + p.id)}" download>${icon("export")} Export ${esc(p.name)}'s site</a>` : ""}
      ${p && !STATIC ? `<a class="btn sm" href="/zip/${id}?person=${p.id}">${icon("file-zip")} Download ${esc(p.name)}</a>` : ""}`;
    $("#ban").innerHTML = S.matches ? `<div class="banner">${icon("scan", 1)}<b>${fmt.n(S.matches.length)} matches</b><span class="mut">${S.guess != null ? `Looks like ${esc(byId[S.guess]?.name || "someone")}.` : ""}</span><span class="spacer"></span>
      ${!STATIC && S.matches.length ? `<a class="btn sm" href="/zip/${id}?ids=${S.matches.join(",")}">${icon("file-zip")} Download matches</a>` : ""}<button class="btn sm" id="clr">Clear</button></div>` : ""; };
  const drawGrid = () => { const l = S.list = list(); const g = $("#grid");
    if (!l.length) { g.innerHTML = `<div class="empty" style="width:100%">${Pip.html("sleep", 72)}<div style="margin-top:6px">No items match this view.</div></div>`; return; }
    g.innerHTML = l.map((m, i) => { const r = Math.max(.4, Math.min(m.w / m.h, 3)); const vid = m.type === "video";
      return `<div class="it pop ${S.picked.has(m.id) ? "picked" : ""}" data-i="${i}" style="--i:${i};--g:${(r * 100).toFixed(0)};--b:${(r * 230).toFixed(0)}px;--p:${(100 / r).toFixed(2)}%">
      <img loading="lazy" decoding="async" alt="" src="${U(m.thumb)}" onload="this.classList.add('ld')">${vid ? `<span class="tag">${icon("play", 1)} video</span>` : ""}
      <span class="ck">${icon("check")}</span><a class="dl" href="${DL(m)}" download aria-label="Download" onclick="event.stopPropagation()">${icon("download-simple")}</a></div>`; }).join(""); };
  const all = () => { drawPeople(); drawBar(); drawGrid(); }; all();
  const reload = async () => { setD(await fetchD()); if (S.person != null && !byId[S.person]) S.person = null; S.matches = null; all(); };
  const selbar = () => { let b = $("#selbar"); if (!S.picked.size) { b?.remove(); return; } if (!b) { b = document.createElement("div"); b.id = "selbar"; b.className = "panel selbar"; layer.append(b); }
    b.innerHTML = `<b class="mono">${S.picked.size}</b> selected ${STATIC ? "" : `<a class="btn primary sm" href="/zip/${id}?ids=${[...S.picked].join(",")}">${icon("file-zip")} Download zip</a>`}<button class="btn sm" id="sx">Clear</button>`;
    $("#sx").onclick = () => { S.picked.clear(); drawGrid(); selbar(); }; };

  /* review actions (server only) */
  const undo = async () => { try { await post(`/api/g/${id}/undo`); await reload(); toast("Undone"); } catch (e) { toast(e.message, { err: 1 }); } };
  const act = async (url, body, msg) => { try { await post(`/api/g/${id}/${url}`, body); await reload(); toast(msg, { action: { label: "Undo", fn: undo } }); return true; } catch (e) { toast(e.message, { err: 1 }); return false; } };
  const modal = html => { const m = document.createElement("div"); m.className = "modal"; m.innerHTML = html; layer.append(m); const close = () => m.remove(); m.addEventListener("click", e => { if (e.target === m) close(); }); return { m, close }; };
  const strip = p => `<div class="strip">${(p.samples?.length ? p.samples.slice(0, 4) : [p.avatar]).map(s => `<img loading="lazy" src="${U(s)}" alt="">`).join("")}</div>`;
  const openSuggestions = () => { const { m, close } = modal(`<div class="panel box sugbox"><header>${Pip.html("curious", 46)}<div><b>Possible duplicates</b><div class="hint">Same person? Merge them, or tell me they are different.</div></div><span class="spacer"></span><button class="btn sm icon" id="sc" aria-label="Close">${icon("x")}</button></header><div id="sl"></div></div>`);
    $("#sc", m).onclick = close;
    const draw = () => { const rows = (D.suggestions || []).filter(s => byId[s.a] && byId[s.b]);
      $("#sl", m).innerHTML = rows.length ? rows.map((s, i) => { const a = byId[s.a], b = byId[s.b], strong = s.score >= .5;
        return `<div class="dup rise" style="--i:${i}" data-a="${s.a}" data-b="${s.b}"><div class="who">${strip(a)}<div><div class="nm">${esc(a.name)}</div><div class="sub">${fmt.n(a.count)} items</div></div></div>
        <div class="act"><button class="btn primary sm" data-do="merge">Same person</button><button class="btn sm" data-do="no">Different</button><span class="hint" style="text-align:center">${strong ? "Likely the same" : "Could be the same"}</span></div>
        <div class="who">${strip(b)}<div><div class="nm">${esc(b.name)}</div><div class="sub">${fmt.n(b.count)} items</div></div></div></div>`; }).join("")
        : `<div class="empty" style="border:0">${Pip.html("happy", 84)}<div style="margin-top:8px">Nothing left to review.</div></div>`; };
    draw();
    m.onclick = async e => { const btn = e.target.closest("[data-do]"); if (!btn) { if (e.target === m) close(); return; } const row = btn.closest(".dup"), a = +row.dataset.a, b = +row.dataset.b; row.classList.add("out");
      await new Promise(r => setTimeout(r, 280));
      if (btn.dataset.do === "merge") { const [into, frm] = byId[a].count >= byId[b].count ? [a, b] : [b, a]; await act("merge", { into, from: frm }, `Merged ${byId[frm].name} into ${byId[into].name}`); }
      else { try { await post(`/api/g/${id}/dismiss`, { a, b }); await reload(); } catch (er) { toast(er.message, { err: 1 }); } }
      draw(); if (!D.suggestions?.length) setTimeout(close, 1400); }; };
  const openMergeInto = p => { const { m, close } = modal(`<div class="panel box sugbox" style="width:min(560px,100%)"><header><div><b>Merge ${esc(p.name)} into...</b><div class="hint">Pick the person it belongs to.</div></div><span class="spacer"></span><button class="btn sm icon" id="sc" aria-label="Close">${icon("x")}</button></header>
    <div class="pick">${people.filter(x => x.id !== p.id && x.id !== -1).map(x => `<button data-id="${x.id}"><img src="${U(x.avatar)}" alt=""><span>${esc(x.name)}</span></button>`).join("")}</div></div>`);
    $("#sc", m).onclick = close; m.onclick = async e => { const b = e.target.closest("[data-id]"); if (!b) { if (e.target === m) close(); return; } close();
      const into = +b.dataset.id, nm = byId[into].name; if (await act("merge", { into, from: p.id }, `Merged ${p.name} into ${nm}`)) { S.person = into; all(); } }; };

  const rename = p => { const chip = $("#ren"); if (!chip || chip.querySelector("input")) return; const old = p.name;
    chip.innerHTML = `<input class="input" style="height:28px;width:170px;padding:0 8px" value="${esc(old)}" maxlength="60" aria-label="Person name">`;
    const inp = chip.querySelector("input"); inp.focus(); inp.select(); let done = false;
    const end = async save => { if (done) return; done = true; const nm = inp.value.trim();
      if (save && nm && nm !== old) { p.name = nm; try { await api(`/api/g/${id}/people/${p.id}`, { method: "PATCH", headers: { "content-type": "application/json" }, body: JSON.stringify({ name: nm }) }); toast(`Renamed to ${nm}`); } catch { p.name = old; toast("Could not save name", { err: 1 }); } }
      all(); };
    inp.onkeydown = e => { if (e.key === "Enter") end(true); else if (e.key === "Escape") end(false); }; inp.onblur = () => end(true); inp.onclick = e => e.stopPropagation(); };
  if (!STATIC) $("#gt").onclick = () => renameJob($("#gt"), id, D.title, nm => { D.title = nm; $("#gt").textContent = nm; document.title = `${nm} | faceframe`; });
  if ($("#xmode")) $("#xmode").onclick = e => { const b = e.target.closest("button"); if (!b) return; S.links = b.dataset.l === "1";
    [...$("#xmode").children].forEach(x => x.classList.toggle("on", x === b)); $("#xsite").href = exp(""); $("#xsplit").href = exp("?split=1"); drawBar();
    if (S.links) toast("Exports will link to the files on Drive and stay tiny. The Drive folder must stay shared."); };
  /* events */
  $("#ppl").onclick = e => { const c = e.target.closest(".pp"); if (!c) return; S.person = c.dataset.p === "" ? null : +c.dataset.p; S.matches = null; all(); };
  $("#ppl").ondblclick = e => { const c = e.target.closest(".pp[data-p]:not(.all)"); if (!c) return; S.person = +c.dataset.p; S.matches = null; all(); rename(byId[S.person]); };
  $("#dupw").onclick = e => { if (e.target.closest("#dups")) openSuggestions(); };
  $("#bar2").onclick = e => { const k = e.target.closest("[data-k]"); if (k) { S.kind = k.dataset.k; drawBar(); drawGrid(); }
    const p = byId[S.person];
    if (e.target.closest("#ren") && !STATIC && p && p.id !== -1) rename(p);
    if (e.target.closest("#ren2") && p) rename(p);
    if (e.target.closest("#mrg") && p) openMergeInto(p);
    if (e.target.closest("#hid") && p) act("hide", { id: p.id }, `Hid ${p.name}. Its photos moved to Unsorted.`); };
  $("#ban").onclick = e => { if (e.target.id === "clr") { S.matches = null; S.guess = null; all(); } };
  $("#seltog").onclick = () => { S.sel = !S.sel; $("#gw").classList.toggle("sel", S.sel); if (!S.sel) { S.picked.clear(); drawGrid(); selbar(); } };
  $("#grid").onclick = e => { const it = e.target.closest(".it"); if (!it) return; const m = S.list[+it.dataset.i];
    if (S.sel) { S.picked.has(m.id) ? S.picked.delete(m.id) : S.picked.add(m.id); it.classList.toggle("picked"); selbar(); } else openLb(+it.dataset.i, it.querySelector("img")); };

  /* lightbox: grows out of the clicked thumbnail (FLIP), slides between photos */
  let cur = 0; const lb = $("#lb"); const ease = "cubic-bezier(.16,1,.3,1)";
  const showLb = (dir = 0, from = null) => { const m = S.list[cur]; if (!m) return; const ppl = m.people.filter(p => p !== -1).map(p => byId[p]).filter(Boolean);
    const media = m.drive && m.type === "video" ? `<iframe src="https://drive.google.com/file/d/${m.drive}/preview" allow="autoplay; fullscreen" allowfullscreen></iframe>` : m.type === "video" ? (STATIC ? `<img src="${U(m.thumb)}" alt="">` : `<video src="${ORIG(m)}" controls autoplay playsinline poster="${U(m.thumb)}"></video>`) : `<img src="${U(m.view || m.thumb)}" alt="">`;
    lb.innerHTML = `<div class="hd"><b class="mono">${cur + 1} / ${S.list.length}</b><span class="spacer"></span><div class="ppl">${ppl.slice(0, 6).map(p => `<img src="${U(p.avatar)}" title="${esc(p.name)}" data-p="${p.id}" alt="${esc(p.name)}">`).join("")}</div>
      <a class="btn sm primary" href="${DL(m)}" download>${icon("download-simple")} Download</a><button class="btn sm icon" id="lx" aria-label="Close">${icon("x")}</button></div>
      <div class="st">${media}<button class="nav l" id="lp" aria-label="Previous">${icon("caret-left")}</button><button class="nav r" id="ln" aria-label="Next">${icon("caret-right")}</button></div><div class="ft mono" style="justify-content:center;font-size:12px;opacity:.7">${esc(m.name)}</div>`;
    $("#lx").onclick = closeLb; $("#lp").onclick = () => step(-1); $("#ln").onclick = () => step(1);
    lb.querySelectorAll(".ppl img").forEach(i => i.onclick = () => { S.person = +i.dataset.p; S.matches = null; closeLb(); all(); });
    const el = lb.querySelector(".st img, .st video"); if (el && !reduced()) {
      const go = () => { if (from) { const to = el.getBoundingClientRect(), r = from.getBoundingClientRect(); el.animate([{ transform: `translate(${r.left - to.left}px,${r.top - to.top}px) scale(${r.width / to.width},${r.height / to.height})`, opacity: .5 }, { transform: "none", opacity: 1 }], { duration: 460, easing: ease }); }
        else if (dir) el.animate([{ opacity: 0, transform: `translateX(${dir * 48}px)` }, { opacity: 1, transform: "none" }], { duration: 320, easing: ease }); };
      el.complete === false ? el.addEventListener("load", go, { once: true }) : go(); }
    for (const d of [-1, 1]) { const n = S.list[cur + d]; if (n && n.type === "image") new Image().src = U(n.view || n.thumb); } };
  const openLb = (i, thumb) => { cur = i; lb.classList.add("open"); showLb(0, thumb); }; const closeLb = () => { lb.classList.remove("open"); lb.innerHTML = ""; };
  const step = d => { const n = cur + d; if (n >= 0 && n < S.list.length) { cur = n; showLb(d); } };
  const key = e => { if (!lb.classList.contains("open")) return; if (e.key === "Escape") closeLb(); if (e.key === "ArrowRight") step(1); if (e.key === "ArrowLeft") step(-1); };
  addEventListener("keydown", key); lb.onclick = e => { if (e.target === lb || e.target.classList.contains("st")) closeLb(); };

  /* find me: Pip scans while the server matches */
  if (!STATIC) {
    const match = async blob => { const { m, close } = modal(`<div class="panel box" style="align-items:center;text-align:center"><span class="pip-host">${Pip.html("scan", 110)}</span><b>Looking for you</b><span class="hint">Comparing your face with every face in this gallery.</span></div>`);
      const fd = new FormData(); fd.append("file", blob, "selfie.jpg"); const t0 = performance.now();
      try { const r = await api(`/api/g/${id}/match`, { method: "POST", body: fd }); await new Promise(res => setTimeout(res, Math.max(0, 900 - (performance.now() - t0)))); close();
        if (!r.found) return toast(r.msg, { err: 1 });
        S.matches = r.media; S.guess = r.person; S.person = null; all(); if (!r.media.length) toast("No close matches in this gallery", { err: 1 }); } catch (e) { close(); toast(e.message, { err: 1 }); } };
    $("#up").onchange = e => { if (e.target.files[0]) match(e.target.files[0]); e.target.value = ""; };
    $("#cam").onclick = async () => { let stream; try { stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" }, audio: false }); } catch { return toast("Camera unavailable. Use Upload selfie instead.", { err: 1 }); }
      const { m, close } = modal(`<div class="panel box"><b>Look at the camera</b><video autoplay playsinline muted></video><div style="display:flex;gap:8px;justify-content:flex-end"><button class="btn" id="mc">Cancel</button><button class="btn primary" id="ms">${icon("camera")} Capture</button></div></div>`);
      const v = m.querySelector("video"); v.srcObject = stream; const done = () => { stream.getTracks().forEach(t => t.stop()); close(); };
      $("#mc").onclick = done; $("#ms").onclick = () => { const c = document.createElement("canvas"); c.width = v.videoWidth; c.height = v.videoHeight; c.getContext("2d").drawImage(v, 0, 0); done(); c.toBlob(match, "image/jpeg", .92); }; };
    $("#zipall").onclick = () => { location.href = `/zip/${id}`; };
  }
  dispose = () => { removeEventListener("keydown", key); $("#selbar")?.remove(); document.title = "faceframe"; };
}
route();

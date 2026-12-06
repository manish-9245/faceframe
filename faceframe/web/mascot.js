/* Pip, the faceframe mascot: a lens-eyed camera creature. Pure SVG + CSS; no libraries.
   Pip.html(mood, size) -> markup | Pip.mood(el, mood) | Pip.say(host, text) | Pip.burst(el)
   Moods: idle, curious, scan, happy, sad, sleep. Eye tracking uses one rAF-throttled pointermove writing CSS variables. */
(() => {
  const still = matchMedia("(prefers-reduced-motion:reduce)");
  let uid = 0;
  const blades = Array.from({ length: 6 }, (_, i) => `<path class="pip-blade" d="M60 49 L66.5 60 L55 57Z" transform="rotate(${i * 60} 60 60)"/>`).join("");
  function html(mood = "idle", size = 120, cls = "") {
    const id = `pc${++uid}`;
    return `<svg class="pip ${cls}" viewBox="0 0 120 120" width="${size}" height="${size}" data-mood="${mood}" role="img" aria-label="Pip, the faceframe mascot" style="--lx:0;--ly:0">
  <defs><clipPath id="${id}"><circle cx="60" cy="62" r="25"/></clipPath>
    <radialGradient id="${id}g" cx="35%" cy="25%" r="85%"><stop offset="0" stop-color="#fff" stop-opacity=".38"/><stop offset=".55" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>
  <ellipse class="pip-shadow" cx="60" cy="113" rx="28" ry="4.5"/>
  <g class="pip-all"><g class="pip-body">
    <rect class="pip-shoe" x="42" y="6" width="26" height="10" rx="3"/><circle class="pip-led" cx="48.5" cy="11" r="2.2"/><rect class="pip-shoe-line" x="54" y="9.5" width="10" height="3" rx="1.5"/>
    <rect class="pip-main" x="12" y="14" width="96" height="92" rx="40"/><rect x="12" y="14" width="96" height="92" rx="40" fill="url(#${id}g)"/>
    <g class="pip-cheeks"><ellipse cx="28" cy="82" rx="7" ry="4.2"/><ellipse cx="92" cy="82" rx="7" ry="4.2"/></g>
    <g class="pip-brackets"><path d="M30 44V34H40M80 34H90V44M90 80V90H80M40 90H30V80"/></g>
    <circle class="pip-ring" cx="60" cy="62" r="29"/><circle class="pip-sclera" cx="60" cy="62" r="25"/>
    <g clip-path="url(#${id})"><g class="pip-iris"><circle class="pip-iris-c" cx="60" cy="62" r="15"/><g class="pip-blades" transform="translate(0 2)">${blades}</g>
      <circle class="pip-pupil" cx="60" cy="62" r="6.2"/><circle class="pip-hl" cx="53.5" cy="55.5" r="3.4"/><circle class="pip-hl" cx="65.5" cy="67" r="1.6"/></g>
      <rect class="pip-scanline" x="30" y="30" width="60" height="5" rx="2.5"/>
      <rect class="pip-lid" x="30" y="30" width="60" height="64"/><rect class="pip-lid-b" x="30" y="30" width="60" height="64"/></g>
    <g class="pip-brow-l"><path d="M43 41 L55 37"/></g><g class="pip-brow-r"><path d="M77 41 L65 37"/></g>
    <g class="pip-mouths"><path class="m-smile" d="M51 91 Q60 98 69 91"/><path class="m-o" d="M60 90 a3.4 4 0 1 0 .01 0Z"/><path class="m-flat" d="M53 93 H67"/>
      <path class="m-sad" d="M52 96 Q60 89 68 96"/><path class="m-grin" d="M49 89 Q60 104 71 89Z"/></g>
    <path class="pip-tear" d="M36 70 q-3 6 0 8.5 q3 -2.5 0 -8.5Z"/>
    <g class="pip-sparkles"><path d="M14 30l2 5 5 2-5 2-2 5-2-5-5-2 5-2z"/><path d="M104 22l1.6 4 4 1.6-4 1.6-1.6 4-1.6-4-4-1.6 4-1.6z"/><path d="M108 66l1.2 3 3 1.2-3 1.2-1.2 3-1.2-3-3-1.2 3-1.2z"/></g>
    <g class="pip-zzz"><text x="92" y="24">z</text><text x="100" y="14">z</text></g>
  </g></g></svg>`;
  }
  const mood = (el, m) => { if (el && el.dataset.mood !== m) { el.dataset.mood = m; el.classList.remove("pip-pop"); void el.getBoundingClientRect(); el.classList.add("pip-pop"); } };

  /* speech bubble: lives in the host element, swaps text with a small slide */
  function say(host, text) {
    if (!host) return; let b = host.querySelector(".bubble");
    if (!b) { b = document.createElement("div"); b.className = "bubble"; b.setAttribute("role", "status"); host.append(b); }
    if (b.dataset.t === text) return; b.dataset.t = text; b.classList.remove("show"); void b.offsetWidth; b.textContent = text; b.classList.add("show");
  }

  /* confetti: DOM particles that fly from the mascot, then clean up */
  function burst(el) {
    if (still.matches || !el) return; const r = el.getBoundingClientRect(), colors = ["var(--accent)", "var(--ok)", "var(--text)", "var(--warn)"];
    for (let i = 0; i < 26; i++) {
      const p = document.createElement("i"); p.className = "confetti"; const a = Math.random() * Math.PI * 2, d = 70 + Math.random() * 130;
      p.style.cssText = `left:${r.left + r.width / 2}px;top:${r.top + r.height / 2}px;background:${colors[i % 4]};--x:${Math.cos(a) * d}px;--y:${Math.sin(a) * d - 50}px;--r:${Math.random() * 540 - 270}deg`;
      document.body.append(p); p.addEventListener("animationend", () => p.remove());
    }
  }

  /* cursor tracking + idle look-around + nap. One listener, rAF throttled, writes CSS vars only. */
  let mx = innerWidth / 2, my = innerHeight / 2, raf = 0, last = performance.now(), looking = 0;
  const all = () => document.querySelectorAll(".pip");
  function frame() {
    raf = 0; if (still.matches) return;
    all().forEach(el => { const r = el.getBoundingClientRect(); if (!r.width) return;
      const dx = mx - (r.left + r.width / 2), dy = my - (r.top + r.height / 2), d = Math.hypot(dx, dy) || 1, k = Math.min(1, d / 260);
      el.style.setProperty("--lx", (dx / d * k).toFixed(3)); el.style.setProperty("--ly", (dy / d * k).toFixed(3));
      el.style.setProperty("--tilt", (Math.max(-1, Math.min(1, dx / 600)) * 4).toFixed(2) + "deg"); });
  }
  addEventListener("pointermove", e => { mx = e.clientX; my = e.clientY; last = performance.now(); if (!raf) raf = requestAnimationFrame(frame);
    all().forEach(el => { if (el.dataset.mood === "sleep" && el.dataset.nap) mood(el, el.dataset.nap); }); }, { passive: true });
  setInterval(() => { if (still.matches || document.hidden) return; const idle = performance.now() - last;
    all().forEach(el => { if (el.dataset.mood === "idle" && idle > 3500 && !looking) { looking = 1;   // glance around when nobody is moving the mouse
        el.style.setProperty("--lx", (Math.random() * 2 - 1).toFixed(2)); el.style.setProperty("--ly", (Math.random() * .8 - .4).toFixed(2)); setTimeout(() => looking = 0, 1800); }
      if (el.dataset.mood === "idle" && el.dataset.canNap && idle > 25000) { el.dataset.nap = "idle"; mood(el, "sleep"); } }); }, 1200);
  window.Pip = { html, mood, say, burst };
})();

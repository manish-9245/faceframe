const $ = s => document.querySelector(s);
$("#brand-pip").innerHTML = Pip.html("idle", 28);
$("#hero-pip").innerHTML = Pip.html("happy", 300);
$("#maker-pip").innerHTML = Pip.html("idle", 150);
$("#hero-pip .pip").dataset.canNap = 1;
setTimeout(() => Pip.say($("#hero-pip"), "Hi, I'm Pip. I sort your photos by face."), 700);
const QUIPS = ["Everything stays on your Mac.", "Try the install line.", "I only look at faces.", "Star the repo?"]; let q = 0;
$("#hero-pip").addEventListener("click", () => Pip.say($("#hero-pip"), QUIPS[q++ % QUIPS.length]));
$("#copy").onclick = async e => { const t = $("#install code").textContent.replace(/^\$\s*/, "").trim();
  try { await navigator.clipboard.writeText(t); e.target.textContent = "Copied"; Pip.mood($("#hero-pip .pip"), "happy"); Pip.burst($("#hero-pip .pip")); } catch { e.target.textContent = "Select and copy"; }
  setTimeout(() => e.target.textContent = "Copy", 1800); };
document.querySelectorAll(".tabs button").forEach(b => b.onclick = () => { document.querySelectorAll(".tabs button").forEach(x => x.setAttribute("aria-selected", x === b));
  document.querySelectorAll(".start pre").forEach(p => p.hidden = p.dataset.p !== b.dataset.t); });
const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), { threshold: .12 });
document.querySelectorAll("section:not(.hero) > *, .guards li, .feats li").forEach(el => { el.classList.add("rev"); io.observe(el); });

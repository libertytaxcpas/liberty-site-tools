/* Hub: the notice search and the tax bracket card. Nothing typed leaves the page; the search only
   moves the browser to a notice page on this site, and the card does its arithmetic here. */
import { compute, money, pct } from "./brackets-calc.js";

const $ = id => document.getElementById(id);

/* Notice search: an exact match opens that notice; anything else opens the lookup with the text. */
const idx = JSON.parse($("nidx").textContent);
function norm(s){ return String(s || "").toLowerCase().replace(/[^a-z0-9]/g, ""); }
function go(){
  const q = norm($("hfind").value);
  if (!q){ location.href = "/irs-notices/"; return; }
  const hit = idx.find(([key, slug, code]) => norm(code) === q || slug.replace(/-/g, "") === q) ||
              idx.filter(([key]) => key.indexOf(q) > -1).length === 1 && idx.find(([key]) => key.indexOf(q) > -1);
  location.href = hit ? "/irs-notices/" + hit[1] + "/" : "/irs-notices/#q=" + encodeURIComponent($("hfind").value.trim());
}
$("hgo").addEventListener("click", go);
$("hfind").addEventListener("keydown", e => { if (e.key === "Enter"){ e.preventDefault(); go(); } });

/* Tax bracket card: year, filing status and taxable income; each band taxed at its own rate. */
const B = JSON.parse($("brk").textContent);
const WORDS = { single: "a single filer", mfj: "married couples filing jointly", hoh: "a head of household", mfs: "married people filing separately" };
let year = B.default;
const status = () => (document.querySelector('input[name="bstatus"]:checked') || {}).value || "single";
const typed = () => Number(String($("bInc").value).replace(/[^0-9.]/g, "")) || 0;

function el(tag, cls, text){ const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

function render(){
  const Y = B.years[year], s = status(), x = typed();
  const r = compute(Y, s, x);
  $("bYr").textContent = year + ": " + Y.label + ".";
  $("bTop").replaceChildren(document.createTextNode(pct(r.top) + " "), el("small", "", x ? "on your last dollar" : "on your first dollar"));
  $("bEff").textContent = "Effective rate " + pct(r.effective, 1) + " · tax at these rates about " + money(r.tax) + ", before credits";

  const bar = $("bBar"); bar.replaceChildren();
  r.parts.forEach((p, i) => {
    const w = p.amount / r.income;
    const seg = el("span", "b" + i, w >= 0.09 ? pct(p.rate) : "");
    seg.style.width = (w * 100).toFixed(2) + "%";
    bar.append(seg);
  });

  const list = $("bBands"); list.replaceChildren();
  r.parts.forEach((p, i) => {
    const word = i === 0 ? "first" : i === r.parts.length - 1 ? "last" : "next";
    const left = el("span"); left.append(el("b", "", pct(p.rate)), document.createTextNode(" on the " + word + " " + money(p.amount)));
    const li = el("li"); li.append(left, el("span", "", money(p.tax)));
    list.append(li);
  });
  if (r.next) list.append(el("li", "nx", r.next.room > 0 ? money(r.next.room) + " more before the " + pct(r.next.rate) + " bracket"
                                                            : "Your next dollar is taxed at " + pct(r.next.rate)));
  $("bNote").textContent = "Only the dollars above each line are taxed at the higher rate. Taxable income is income after deductions; the " +
    year + " standard deduction for " + WORDS[s] + " is " + money(Y.standard[s]) + ". Ordinary income only: long term gains, qualified dividends and credits are not counted.";
}

document.querySelectorAll(".yr button").forEach(b => b.addEventListener("click", () => {
  year = b.dataset.y;
  document.querySelectorAll(".yr button").forEach(o => o.setAttribute("aria-pressed", String(o === b)));
  render();
}));
document.querySelectorAll('input[name="bstatus"]').forEach(i => i.addEventListener("change", render));
$("bInc").addEventListener("input", () => { $("bRange").value = Math.min(typed(), Number($("bRange").max)); render(); });
$("bInc").addEventListener("blur", () => { $("bInc").value = typed().toLocaleString("en-US"); });
$("bRange").addEventListener("input", () => { $("bInc").value = Number($("bRange").value).toLocaleString("en-US"); render(); });
render();

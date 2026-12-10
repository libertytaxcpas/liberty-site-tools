/* Hub: the notice search and the example S corporation check. Nothing typed leaves the page;
   the search only moves the browser to a notice page on this site. */
import { estimate, money } from "./scorp-calc.js";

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

/* Example S corporation check: single filer, 22% bracket, no other wages. */
const fig = JSON.parse($("fig").textContent);
function render(){
  const profit = Number($("mProfit").value), salary = Number($("mSalary").value);
  $("mProfitV").textContent = money(profit);
  $("mSalaryV").textContent = money(salary);
  const r = estimate({ status: "single", profit, salary, otherWages: 0, rate: 0.22, aboveQbiThreshold: false }, fig);
  const less = r.savings > 0;
  $("mOut").innerHTML = money(r.savings) + " <small>" + (less ? "less a year" : "more a year") + "</small>";
  $("mNote").textContent = less ? "Worth it if payroll and the extra return cost less than that. Single filer, 22% bracket."
                                 : "On these numbers an S corporation would not lower federal tax. Single filer, 22% bracket.";
  $("mMore").href = "/s-corporation-estimator/?profit=" + profit + "&salary=" + salary;
}
["mProfit", "mSalary"].forEach(id => $(id).addEventListener("input", render));
render();

/* S corporation estimator page. The arithmetic is in scorp-calc.js; this file reads the
   form and writes the result. Nothing is sent anywhere and nothing is stored. */
import { estimate, parseMoney, money } from "./scorp-calc.js";

const fig = JSON.parse(document.getElementById("fig").textContent);
const $ = id => document.getElementById(id);
const out = $("result");
const bar = $("sumbar");

const WARN = {
  salary: "Enter a salary. An S corporation must pay you a reasonable salary for your work before it pays you anything else.",
  salaryOverProfit: "The salary plus the payroll taxes on it is more than the profit. Lower the salary to what the business can pay.",
  qbiThreshold: "Above that income the qualified business income deduction can be limited, for both choices, and the limits can move the answer in either direction. This estimate assumes the full deduction; we work it out exactly with you."
};

function status(){ const c = document.querySelector("input[name=status]:checked"); return c ? c.value : "single"; }
function thresholdText(){ $("qbiAmt").textContent = money(fig.qbiThreshold[status()]); }

function field(id){
  const el = $(id), err = $(id + "Err");
  const raw = el.value.trim();
  const v = raw === "" ? NaN : parseMoney(raw);
  const bad = raw !== "" && Number.isNaN(v);
  el.setAttribute("aria-invalid", bad ? "true" : "false");
  err.textContent = bad ? "Enter a whole dollar amount, such as 120,000." : "";
  return v;
}

/* Sliders mirror the typed amounts; typing stays the exact way to enter a figure. */
function syncRange(id){
  const r = $(id + "Range"); if (!r) return;
  const v = parseMoney($(id).value);
  if (!Number.isNaN(v)) r.value = Math.min(Number(r.max), v);
}
function fromRange(id){
  $(id).value = Number($(id + "Range").value).toLocaleString("en-US");
  render();
}

function row(label, now, s){
  return "<tr><td>" + label + "</td><td>" + (now === null ? "" : money(now)) + "</td><td>" + (s === null ? "" : money(s)) + "</td></tr>";
}

function render(){
  thresholdText();
  ["profit", "salary"].forEach(syncRange);
  const profit = field("profit"), salary = field("salary");
  let other = field("other");
  if (Number.isNaN(other)) other = 0;
  if (Number.isNaN(profit) || Number.isNaN(salary) || profit <= 0){
    out.innerHTML = '<p class="lead">Enter the business profit and the salary you would pay yourself to see the estimate.</p>';
    if (bar) bar.hidden = true;
    return;
  }
  const r = estimate({ status: status(), profit, salary, otherWages: other,
                       rate: Number($("rate").value), aboveQbiThreshold: $("above").checked }, fig);
  const less = r.savings > 0;
  const warns = r.warnings.filter(w => WARN[w]).map(w => "<p>" + WARN[w] + "</p>").join("");
  out.innerHTML =
    '<div class="big">' + money(r.savings) + ' <small>' + (less ? "less a year" : "more a year") + '</small></div>' +
    '<div class="bar"></div>' +
    '<p class="verdict' + (less ? "" : " no") + '">' +
      (less ? "Worth it if payroll and the extra S corporation return cost less than " + money(r.breakEven) + " a year."
            : "On these numbers, an S corporation election would not lower your federal taxes.") + '</p>' +
    (warns ? '<div class="warns">' + warns + '</div>' : "") +
    '<table><thead><tr><th scope="col">Federal tax, ' + r.year + '</th><th scope="col">Now</th><th scope="col">S corp</th></tr></thead><tbody>' +
      row("Self-employment tax, including Additional Medicare", r.sole.payroll, null) +
      row("Payroll taxes on your salary, both sides, and unemployment tax", null, r.scorp.payroll) +
      row("Income tax on the business income", r.sole.incomeTax, r.scorp.incomeTax) +
    '</tbody><tfoot><tr><td>Total</td><td>' + money(r.sole.total) + '</td><td>' + money(r.scorp.total) + '</td></tr></tfoot></table>' +
    '<p class="note">Income tax includes the qualified business income deduction: ' + money(r.sole.qbiDeduction) +
      ' now, ' + money(r.scorp.qbiDeduction) + ' as an S corporation, because your salary does not count toward it.</p>';
  if (bar){
    bar.innerHTML = "<span>" + money(r.savings) + " " + (less ? "less a year" : "more a year") + "</span><span>See the estimate</span>";
    bar.hidden = false;
  }
}

/* A link from the hub's example check can prefill profit and salary. */
const qs = new URLSearchParams(location.search);
["profit", "salary"].forEach(k => { const v = Number(qs.get(k)); if (v > 0) $(k).value = v.toLocaleString("en-US"); });

document.querySelectorAll("#est input:not(.range), #est select").forEach(el => {
  el.addEventListener("input", render);
  el.addEventListener("change", render);
});
["profit", "salary"].forEach(id => { const r = $(id + "Range"); if (r) r.addEventListener("input", () => fromRange(id)); });
$("est").addEventListener("submit", e => e.preventDefault());

/* The phone summary bar shows only while the result panel is off screen. */
if (bar && "IntersectionObserver" in window){
  let resultVisible = false;
  new IntersectionObserver(es => { resultVisible = es[0].isIntersecting; bar.style.visibility = resultVisible ? "hidden" : "visible"; })
    .observe($("resultBox"));
}
render();

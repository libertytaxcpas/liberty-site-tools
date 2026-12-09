/* S corporation estimator page. The arithmetic is in scorp-calc.js; this file reads the
   form and writes the result. Nothing is sent anywhere and nothing is stored. */
import { estimate, parseMoney, money } from "./scorp-calc.js";

const fig = JSON.parse(document.getElementById("fig").textContent);
const $ = id => document.getElementById(id);
const out = $("result");

const WARN = {
  salary: "Enter a salary. An S corporation must pay you a reasonable salary for your work before it pays you anything else.",
  salaryOverProfit: "The salary plus the payroll taxes on it is more than the profit. Lower the salary to what the business can pay.",
  qbiThreshold: "Above that income the qualified business income deduction can be limited, for both choices, and the limits can move the answer in either direction. This estimate assumes the full deduction; we work it out exactly with you."
};

function row(label, now, s){ return '<tr><td>' + label + '</td><td>' + money(now) + '</td><td>' + money(s) + '</td></tr>'; }

function status(){ const c = document.querySelector("input[name=status]:checked"); return c ? c.value : "single"; }

function thresholdText(){
  const t = fig.qbiThreshold[status()];
  $("qbiAmt").textContent = money(t);
}

function field(id){
  const el = $(id), err = $(id + "Err");
  const raw = el.value.trim();
  const v = raw === "" ? NaN : parseMoney(raw);
  const bad = raw !== "" && Number.isNaN(v);
  el.setAttribute("aria-invalid", bad ? "true" : "false");
  err.textContent = bad ? "Enter a whole dollar amount, such as 120,000." : "";
  return v;
}

function render(){
  thresholdText();
  const profit = field("profit"), salary = field("salary");
  let other = field("other");
  if (Number.isNaN(other)) other = 0;
  if (Number.isNaN(profit) || Number.isNaN(salary) || profit <= 0){
    out.innerHTML = '<p class="lead">Enter the business profit and the salary you would pay yourself to see the estimate.</p>';
    return;
  }
  const r = estimate({ status: status(), profit, salary, otherWages: other,
                       rate: Number($("rate").value), aboveQbiThreshold: $("above").checked }, fig);
  const less = r.savings > 0;
  const warns = r.warnings.filter(w => WARN[w]).map(w => "<p>" + WARN[w] + "</p>").join("");
  out.innerHTML =
    '<div class="fine">Estimated yearly federal tax difference, ' + r.year + '</div>' +
    '<div class="big">' + money(r.savings) + ' <small>' + (less ? "less" : "more") + '</small></div>' +
    '<div class="fine">with an S corporation than without one</div>' +
    '<p class="verdict ' + (less ? "good" : "no") + '">' +
      (less ? "The election pays off if the added yearly costs of running payroll and filing the S corporation return stay under " + money(r.breakEven) + "."
            : "On these numbers, an S corporation election would not lower your federal taxes.") + '</p>' +
    (warns ? '<div class="warns">' + warns + '</div>' : "") +
    '<table class="lines"><thead><tr><th scope="col">Yearly tax</th><th scope="col">Now</th><th scope="col">S corp</th></tr></thead><tbody>' +
      row("Self-employment tax", r.sole.seTax, 0) +
      row("Employer Social Security and Medicare", 0, r.scorp.employerTaxes - r.scorp.unemployment) +
      row("Federal and Florida unemployment tax", 0, r.scorp.unemployment) +
      row("Employee Social Security and Medicare", 0, r.scorp.employeeTaxes) +
      row("Additional Medicare Tax", r.sole.addlMedicare, r.scorp.addlMedicare) +
      row("Income tax on the business income", r.sole.incomeTax, r.scorp.incomeTax) +
    '</tbody><tfoot><tr><td>Total</td><td>' + money(r.sole.total) + '</td><td>' + money(r.scorp.total) + '</td></tr></tfoot></table>' +
    '<p class="fine">The income tax line includes the qualified business income deduction: ' + money(r.sole.qbiDeduction) +
      ' now, ' + money(r.scorp.qbiDeduction) + ' as an S corporation, because your salary does not count toward it.</p>';
}

document.querySelectorAll("#est input, #est select").forEach(el => {
  el.addEventListener("input", render);
  el.addEventListener("change", render);
});
$("est").addEventListener("submit", e => e.preventDefault());
render();

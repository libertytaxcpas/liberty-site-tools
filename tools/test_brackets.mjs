// Tests for src/assets/js/brackets-calc.js: hand-worked cases from the printed IRS rate tables
// (Rev. Proc. 2025-32 §4.01 for 2026; Rev. Proc. 2026-35 §3.01 for 2027, via src/data/pros.json).
import { readFileSync } from "node:fs";
import { compute, bases, money, STATUSES } from "../src/assets/js/brackets-calc.js";

const root = new URL("..", import.meta.url);
const B = JSON.parse(readFileSync(new URL("src/data/brackets.json", root)));
const P = JSON.parse(readFileSync(new URL("src/data/pros.json", root)));

// The same reading of pros.json that tools/build.py does: rows are [rate, mfj, hoh, single, mfs].
export function fromPros(fig) {
  const col = { mfj: 1, hoh: 2, single: 3, mfs: 4 };
  const rows = fig.brackets.rows;
  const starts = {};
  for (const s of STATUSES) starts[s] = rows.map(r => r[col[s]]);
  return { rates: rows.map(r => Number(r[0].replace("%", "")) / 100), starts };
}

const Y26 = B.years["2026"];
const Y27 = fromPros(P.figures);
let fails = 0, n = 0;
const t = (name, cond) => { n++; if (!cond) { fails++; console.log("FAIL", name); } };
const near = (a, b) => Math.abs(a - b) < 0.005;

// The printed base tax of every 2026 row equals the rates applied band by band.
for (const s of STATUSES) t(`2026 ${s}: printed base amounts`, bases(Y26, s).every((v, i) => near(v, Y26.printedBase[s][i])));

let r = compute(Y26, "single", 60000);
t("2026 single 60,000: tax 7,912", near(r.tax, 7912) && r.top === 0.22 && money(r.tax) === "$7,912");
t("2026 single 60,000: three bands 12,400 / 38,000 / 9,600", r.parts.map(p => p.amount).join() === "12400,38000,9600");
t("2026 single 60,000: effective 13.2%", (r.effective * 100).toFixed(1) === "13.2");
t("2026 single 60,000: next bracket 24% at 105,700", r.next.rate === 0.24 && r.next.at === 105700 && r.next.room === 45700);
r = compute(Y26, "single", 12400);
t("2026 single 12,400 (not over): 10%, tax 1,240", r.top === 0.10 && near(r.tax, 1240) && r.next.room === 0);
r = compute(Y26, "single", 12401);
t("2026 single 12,401: 12%, tax 1,240.12", r.top === 0.12 && near(r.tax, 1240.12));
r = compute(Y26, "mfj", 250000);
t("2026 mfj 250,000: 24%, tax 45,196", r.top === 0.24 && near(r.tax, 45196));
r = compute(Y26, "hoh", 0);
t("2026 hoh 0: no tax, 10% next dollar", r.tax === 0 && r.top === 0.10 && r.parts.length === 0);
r = compute(Y26, "mfs", 400000);
t("2026 mfs 400,000: 37%, tax 109,082.25", r.top === 0.37 && near(r.tax, 109082.25) && r.next === null);
r = compute(Y26, "single", 1000000);
t("2026 single 1,000,000: tax 325,957.25", near(r.tax, 325957.25));
r = compute(Y27, "single", 60000);
t("2027 single 60,000: tax 7,741.50", near(r.tax, 7741.5) && r.top === 0.22 && money(r.tax) === "$7,742");
r = compute(Y27, "mfj", 100000);
t("2027 mfj 100,000: 12%, tax 11,488", r.top === 0.12 && near(r.tax, 11488));
t("bad input reads as zero", compute(Y26, "single", "abc").tax === 0 && compute(Y26, "single", -5).tax === 0);

// Shape: seven rates, starts rising, and more income never lowers the tax or lifts the effective rate above the top rate.
for (const [label, Y] of [["2026", Y26], ["2027", Y27]]) {
  t(`${label}: seven rates`, Y.rates.length === 7);
  for (const s of STATUSES) {
    t(`${label} ${s}: starts rise`, Y.starts[s].every((v, i, a) => i === 0 ? v === 0 : v > a[i - 1]));
    let prev = -1, ok = true;
    for (let x = 0; x <= 900000; x += 2500) {
      const c = compute(Y, s, x);
      if (c.tax < prev || c.effective > c.top + 1e-12) ok = false;
      prev = c.tax;
    }
    t(`${label} ${s}: tax rises with income; effective below top`, ok);
  }
}

console.log(fails ? `BRACKET TESTS: ${fails} of ${n} FAILED` : `BRACKET TESTS: PASS (${n})`);
process.exit(fails ? 1 : 0);

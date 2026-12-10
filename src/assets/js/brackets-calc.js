/* Federal tax brackets: how a taxable income is taxed band by band (IRC §1(j)(2), the rate tables
   in the year's revenue procedure). Pure arithmetic, no page access, so tools/test_brackets.mjs can
   check it. Rate schedule math: below $100,000 the IRS Tax Table rounds to $50 bands, so a return
   can differ by a few dollars. Ordinary income only; no capital gains rates and no credits. */

export const STATUSES = ["single", "mfj", "hoh", "mfs"];

export function compute(year, status, income) {
  const starts = year.starts[status], rates = year.rates;
  const x = Math.max(0, Math.floor(Number(income) || 0));
  const parts = [];
  let tax = 0;
  for (let i = 0; i < rates.length; i++) {
    const lo = starts[i], hi = i + 1 < starts.length ? starts[i + 1] : Infinity;
    if (x <= lo && i > 0) break;
    const amount = Math.min(x, hi) - lo;
    if (amount <= 0) break;
    tax += amount * rates[i];
    parts.push({ rate: rates[i], lo, hi, amount, tax: amount * rates[i] });
  }
  tax = Math.round(tax * 100) / 100;
  const top = parts.length ? parts[parts.length - 1].rate : rates[0];
  const n = parts.length;
  const next = n && n < rates.length ? { rate: rates[n], at: starts[n], room: starts[n] - x } : null;
  return { income: x, tax, top, effective: x ? tax / x : 0, parts, next };
}

/* Tax at each bracket's start, from the rates: the gate compares these with the printed tables. */
export function bases(year, status) {
  const s = year.starts[status], r = year.rates, out = [0];
  for (let i = 1; i < s.length; i++) out.push(Math.round((out[i - 1] + (s[i] - s[i - 1]) * r[i - 1]) * 100) / 100);
  return out;
}

export function money(n) {
  return "$" + Math.round(n).toLocaleString("en-US");
}

export function pct(r, digits = 0) {
  return (r * 100).toFixed(digits) + "%";
}

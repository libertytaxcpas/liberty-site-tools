/* S corporation election estimator: the arithmetic only. No page, no network.
   Used by the page (scorp.js) and by the tests (tools/test_scorp.mjs).

   One owner, a Florida business, federal taxes only. Compares a year as a sole
   proprietor (or single-member LLC taxed that way) with the same year as an S
   corporation that pays the owner a salary. Both sides count only the taxes the
   choice changes:
     sole proprietor  self-employment tax, Additional Medicare Tax on it, and the
                      income tax on the business's share of taxable income after
                      the half self-employment tax deduction and the 20% QBI deduction
     S corporation    employer and employee Social Security and Medicare on the
                      salary, Additional Medicare Tax on it, federal and Florida
                      unemployment tax, and the income tax on salary plus K-1 income
                      after the deductible employer taxes and the 20% QBI deduction
                      (the salary itself is not QBI)
   Income tax is the owner's top bracket times the change in taxable income.
   The QBI deduction is taken at the full 20%; above the threshold it can be
   limited, which the page says. Every figure comes from src/data/scorp.json. */

/* Half-cents round up: x * 100 is taken to 15 significant digits first, so 616.725 is not read as 616.72499. */
export function round2(x){ return Math.round(Number((x * 100).toPrecision(15))) / 100; }

export function estimate(input, fig){
  const status = input.status in fig.addlMedThreshold ? input.status : "single";
  const P = Math.max(0, Number(input.profit) || 0);
  const W = Math.max(0, Number(input.salary) || 0);
  const other = Math.max(0, Number(input.otherWages) || 0);
  const rate = Number(input.rate);
  const thr = fig.addlMedThreshold[status];
  const ssRoom = Math.max(0, fig.ssWageBase - other);

  /* Sole proprietor */
  const ne = P * fig.seBaseFactor;
  const seSs = fig.seSsRate * Math.min(ne, ssRoom);
  const seMed = fig.seMedRate * ne;
  const seTax = seSs + seMed;
  const addlSe = fig.addlMedRate * Math.max(0, ne - Math.max(0, thr - other));
  const halfSe = seTax / 2;
  const qbiSp = Math.max(0, P - halfSe);
  const qbiDedSp = fig.qbiRate * qbiSp;
  const taxableSp = P - halfSe - qbiDedSp;
  const incomeTaxSp = rate * taxableSp;
  const payrollSp = seTax + addlSe;
  const totalSp = payrollSp + incomeTaxSp;

  /* S corporation */
  const erSs = fig.ssRateEach * Math.min(W, fig.ssWageBase);
  const erMed = fig.medRateEach * W;
  const futa = fig.futaNetRate * Math.min(W, fig.futaWageBase);
  const reemp = fig.flReemploymentRate * Math.min(W, fig.flReemploymentWageBase);
  const erTax = erSs + erMed + futa + reemp;
  /* Employee Social Security above the wage base, counting other jobs, comes back as a credit. */
  const eeSs = fig.ssRateEach * Math.min(W, ssRoom);
  const eeMed = fig.medRateEach * W;
  const addlW = fig.addlMedRate * (Math.max(0, other + W - thr) - Math.max(0, other - thr));
  const k1 = P - W - erTax;
  const qbiDedS = fig.qbiRate * Math.max(0, k1);
  const taxableS = P - erTax - qbiDedS;
  const incomeTaxS = rate * taxableS;
  const payrollS = erTax + eeSs + eeMed + addlW;
  const totalS = payrollS + incomeTaxS;

  const savings = totalSp - totalS;
  const warnings = [];
  if (P <= 0) warnings.push("profit");
  if (W <= 0) warnings.push("salary");
  if (W > 0 && k1 < 0) warnings.push("salaryOverProfit");
  if (input.aboveQbiThreshold) warnings.push("qbiThreshold");

  return {
    status, year: fig.year,
    sole: { seTax: round2(seTax), addlMedicare: round2(addlSe), payroll: round2(payrollSp),
            qbiDeduction: round2(qbiDedSp), incomeTax: round2(incomeTaxSp), total: round2(totalSp) },
    scorp: { employerTaxes: round2(erTax), unemployment: round2(futa + reemp), employeeTaxes: round2(eeSs + eeMed),
             addlMedicare: round2(addlW), payroll: round2(payrollS), k1: round2(k1),
             qbiDeduction: round2(qbiDedS), incomeTax: round2(incomeTaxS), total: round2(totalS) },
    payrollDiff: round2(payrollSp - payrollS),
    incomeTaxDiff: round2(incomeTaxSp - incomeTaxS),
    savings: round2(savings),
    breakEven: round2(Math.max(0, savings)),
    warnings
  };
}

/* "$120,000", "120000", "120,000.50" -> number; anything else -> NaN. */
export function parseMoney(s){
  const t = String(s == null ? "" : s).replace(/[$,\s]/g, "");
  if (t === "") return NaN;
  return /^\d+(\.\d{1,2})?$/.test(t) ? Number(t) : NaN;
}

export function money(x){
  const n = Math.round(Math.abs(x));
  return "$" + n.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

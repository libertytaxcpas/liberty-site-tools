/* Tests for src/assets/js/scorp-calc.js. Run: node tools/test_scorp.mjs
   Expected values were worked by hand from the 2027 figures in src/data/scorp.json
   (the working is in the comment above each case), not produced by the code under test. */
import { readFileSync } from "node:fs";
import { estimate, parseMoney, money } from "../src/assets/js/scorp-calc.js";

const fig = JSON.parse(readFileSync(new URL("../src/data/scorp.json", import.meta.url)));
let pass = 0, fail = 0;
function eq(name, got, want){
  const ok = JSON.stringify(got) === JSON.stringify(want);
  if (ok) pass++; else { fail++; console.log("FAIL", name, "got", got, "want", want); }
}

/* A. Single, profit 100,000, salary 50,000, 22%.
   Sole: NE 92,350; SE 11,451.40 + 2,678.15 = 14,129.55; half 7,064.775; QBI 92,935.225 x 20% = 18,587.045;
         taxable 74,348.18 x 22% = 16,356.60; total 30,486.15.
   S:    employer 3,100 + 725 + 42 + 189 = 4,056; employee 3,100 + 725 = 3,825; K-1 45,944; QBI 9,188.80;
         taxable 86,755.20 x 22% = 19,086.14; total 26,967.14. Savings 3,519.01. */
const a = estimate({ status:"single", profit:100000, salary:50000, otherWages:0, rate:0.22 }, fig);
eq("A sole SE tax", a.sole.seTax, 14129.55);
eq("A sole total", a.sole.total, 30486.15);
eq("A S employer taxes", a.scorp.employerTaxes, 4056);
eq("A S employee taxes", a.scorp.employeeTaxes, 3825);
eq("A S K-1", a.scorp.k1, 45944);
eq("A S total", a.scorp.total, 26967.14);
eq("A savings", a.savings, 3519.01);
eq("A payroll side", a.payrollDiff, 6248.55);
eq("A income tax side", a.incomeTaxDiff, -2729.54);
eq("A break-even", a.breakEven, 3519.01);
eq("A no warnings", a.warnings, []);

/* B. Single, profit 400,000, salary 200,000, 35%.
   Sole: NE 369,400; SS on 192,300 = 23,845.20; Medicare 10,712.60; SE 34,557.80; Additional Medicare
         0.9% x 169,400 = 1,524.60; half 17,278.90; QBI 382,721.10 -> 76,544.22; taxable 306,176.88 -> 107,161.91;
         total 143,244.31.
   S:    employer 11,922.60 + 2,900 + 42 + 189 = 15,053.60; employee 11,922.60 + 2,900; Additional Medicare 0;
         K-1 184,946.40 -> QBI 36,989.28; taxable 347,957.12 -> 121,784.99; total 151,661.19. Savings -8,416.88. */
const b = estimate({ status:"single", profit:400000, salary:200000, otherWages:0, rate:0.35, aboveQbiThreshold:true }, fig);
eq("B sole Additional Medicare", b.sole.addlMedicare, 1524.6);
eq("B sole total", b.sole.total, 143244.31);
eq("B S total", b.scorp.total, 151661.19);
eq("B savings", b.savings, -8416.88);
eq("B break-even floors at zero", b.breakEven, 0);
eq("B flags the QBI threshold", b.warnings, ["qbiThreshold"]);

/* C. Joint, profit 150,000, salary 60,000, other wages 180,000, 24%.
   Sole: NE 138,525; SS room 12,300 -> 1,525.20; Medicare 4,017.225; SE 5,542.425; Additional Medicare
         0.9% x (138,525 - 70,000) = 616.725; half 2,771.2125; QBI 147,228.7875 -> 29,445.7575;
         taxable 117,783.03 -> 28,267.93; total 34,427.08.
   S:    employer 3,720 + 870 + 42 + 189 = 4,821; employee SS 0.062 x 12,300 = 762.60, Medicare 870;
         Additional Medicare 0 (240,000 < 250,000); K-1 85,179 -> 17,035.80; taxable 128,143.20 -> 30,754.37;
         total 37,207.97. Savings -2,780.89. */
const c = estimate({ status:"mfj", profit:150000, salary:60000, otherWages:180000, rate:0.24 }, fig);
eq("C sole SE tax", c.sole.seTax, 5542.43);
eq("C sole Additional Medicare", c.sole.addlMedicare, 616.73);
eq("C S employee taxes", c.scorp.employeeTaxes, 1632.6);
eq("C savings", c.savings, -2780.89);

/* D. Warnings: no salary; salary plus employer taxes above profit. */
eq("D no salary", estimate({ status:"single", profit:80000, salary:0, otherWages:0, rate:0.22 }, fig).warnings, ["salary"]);
eq("D salary over profit", estimate({ status:"single", profit:50000, salary:49000, otherWages:0, rate:0.22 }, fig).warnings, ["salaryOverProfit"]);
eq("D unknown status reads as single", estimate({ status:"x", profit:1, salary:1, otherWages:0, rate:0.1 }, fig).status, "single");

/* E. Parsing and display. */
eq("E parse $120,000", parseMoney("$120,000"), 120000);
eq("E parse 120000.5", parseMoney("120000.5"), 120000.5);
eq("E parse blank", Number.isNaN(parseMoney("")), true);
eq("E parse words", Number.isNaN(parseMoney("about 100k")), true);
eq("E parse negative", Number.isNaN(parseMoney("-5")), true);
eq("E money", money(3519.01), "$3,519");
eq("E money negative shows size", money(-8416.88), "$8,417");

/* F. Figures match the sources recorded beside them. */
eq("F wage base 2027", fig.ssWageBase, 192300);
eq("F QBI threshold joint 2027", fig.qbiThreshold.mfj, 416600);
eq("F every source has a URL", fig.sources.every(s => /^https:\/\//.test(s.url)), true);

console.log(`scorp-calc: ${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);

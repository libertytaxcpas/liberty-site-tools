"""Deploy gate for tools.libertytaxcpas.com. Nothing is published by this script.

python3 tools/gate.py

Netlify runs it before every publish, and GitHub runs it on every pull request.
Passes only when:
  1. site/ is byte for byte the build of src/ (tools/build.py), so what goes live is
     exactly what the pull request shows;
  2. the estimator arithmetic tests pass (tools/test_scorp.mjs);
  3. every IRS notice was checked against its sources within the last 400 days;
  4. no page asks for or collects client data: no <form> posts anywhere, no external script;
  5. no page offers IRS representation while config "representation" is false (D237);
  6. no page offers a consultation or links to the booking page: the firm offers none (Dec 9, 2026).
"""
import datetime, filecmp, json, pathlib, re, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
problems = []

with tempfile.TemporaryDirectory() as t:
    out = pathlib.Path(t) / "site"
    subprocess.run([sys.executable, str(ROOT / "tools" / "build.py"), str(out)], check=True, stdout=subprocess.DEVNULL)
    built = sorted(p.relative_to(out) for p in out.rglob("*") if p.is_file())
    live = sorted(p.relative_to(ROOT / "site") for p in (ROOT / "site").rglob("*") if p.is_file())
    if built != live:
        problems.append(f"site/ files differ from the build: extra {sorted(set(live) - set(built))[:5]}, missing {sorted(set(built) - set(live))[:5]}")
    for rel in set(built) & set(live):
        if not filecmp.cmp(out / rel, ROOT / "site" / rel, shallow=False):
            problems.append(f"site/{rel} is not the build of src/ (run python3 tools/build.py and commit site/)")
print("site/ matches the build of src/:", "yes" if not problems else "NO")

r = subprocess.run(["node", str(ROOT / "tools" / "test_scorp.mjs")], capture_output=True, text=True)
print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-300:])
if r.returncode != 0:
    problems.append("estimator tests failed: " + (r.stdout + r.stderr).strip()[-400:])

today = datetime.date.today()
for n in json.loads((ROOT / "src" / "data" / "notices.json").read_text())["notices"]:
    age = (today - datetime.date.fromisoformat(n["reviewed"])).days
    if age > 400:
        problems.append(f"notice {n['code']}: last checked {n['reviewed']}, {age} days ago; recheck it against its sources")
fig = json.loads((ROOT / "src" / "data" / "scorp.json").read_text())
if today.year > fig["year"]:
    problems.append(f"estimator figures are for {fig['year']}; update src/data/scorp.json for {today.year}")
print("content dates current:", "yes" if not any(p.startswith(("notice", "estimator figures")) for p in problems) else "NO")

for page in (ROOT / "site").rglob("*.html"):
    text = page.read_text()
    if re.search(r"<form[^>]*\baction=", text, re.I):
        problems.append(f"{page.relative_to(ROOT)}: a form with an action (these pages must not send data)")
    if re.search(r"<script[^>]+src=\"(https?:)?//", text, re.I):
        problems.append(f"{page.relative_to(ROOT)}: an external script")
print("no data collection, no external scripts:", "yes" if not any("form" in p or "external" in p for p in problems) else "NO")

# 5. IRS representation is offered only once it has a working intake (D237). Until
#    config "representation" is true, no page may offer it.
cfg = json.loads((ROOT / "src" / "config.json").read_text())
if not cfg.get("representation", False):
    offer = re.compile(r"2848|\bfor you\b|on your behalf|\brepresent", re.I)
    for page in (ROOT / "site").rglob("*.html"):
        visible = re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", page.read_text(), flags=re.S))
        m = offer.search(visible)
        if m:
            problems.append(f"{page.relative_to(ROOT)}: offers IRS representation ({m.group(0)!r}); no intake exists yet (D237)")
print("no IRS representation offer:", "yes" if not any("representation" in p for p in problems) else "NO")

# 6. No consultations are offered (principal, Dec 9, 2026): pages offer the phone and the quote tool only.
for page in (ROOT / "site").rglob("*.html"):
    text = page.read_text()
    visible = re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.S))
    if re.search(r"consultation|book a call", visible, re.I) or re.search(r"libertytaxcpas\.com/book", text, re.I):
        problems.append(f"{page.relative_to(ROOT)}: offers a consultation or links to the booking page")
print("no consultation offer:", "yes" if not any("consultation" in p for p in problems) else "NO")

for p in problems:
    print("PROBLEM", p)
print("GATE:", "PASS" if not problems else "FAIL")
sys.exit(1 if problems else 0)

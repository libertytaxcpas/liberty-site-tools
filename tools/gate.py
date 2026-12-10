"""Deploy gate for tools.libertytaxcpas.com. Nothing is published by this script.

python3 tools/gate.py

Netlify runs it before every publish, and GitHub runs it on every pull request.
Passes only when:
  1. site/ is byte for byte the build of src/ (tools/build.py), so what goes live is
     exactly what the pull request shows;
  2. the estimator arithmetic tests pass (tools/test_scorp.mjs), and the hub's tax bracket card tests pass
     (tools/test_brackets.mjs: hand-worked cases, and every printed base tax in the 2026 tables) with its
     newest year not behind the calendar year;
  3. every IRS notice was checked against its sources within the last 400 days;
  4. no page asks for or collects client data: no <form> posts anywhere, no external script;
  5. no page offers IRS representation while config "representation" is false (D237);
  6. no page offers a consultation or links to the booking page: the firm offers none (Dec 9, 2026);
  7. every review stamp is current: the hub and estimator review dates within 400 days (TX115 (b));
  8. the Tax updates box follows its rules: at most 5 reviewed items, each reviewed within the last
     120 days, two or three sentences, one source on irs.gov or a Florida government site, no
     offer wording (TX115 (f); S6 exception D241);
  9. every content page carries a review stamp, and nothing is indexable before launch;
 10. the professionals section (/pros/) stays locked: the login check covers /pros/*, no login is in
     the repository, every /pros/ page is noindex, robots.txt keeps crawlers out; while config
     pros.open is false a client page links only to the For tax professionals page (/pros/), and only
     from its footer (D249 as amended Dec 10, 2026); that page offers the Sign in link and carries no
     partner program wording until config pros.partnerWording is true; opening needs a review date.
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
r = subprocess.run(["node", str(ROOT / "tools" / "test_brackets.mjs")], capture_output=True, text=True)
print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-300:])
if r.returncode != 0:
    problems.append("bracket card tests failed: " + (r.stdout + r.stderr).strip()[-400:])

today = datetime.date.today()
for n in json.loads((ROOT / "src" / "data" / "notices.json").read_text())["notices"]:
    age = (today - datetime.date.fromisoformat(n["reviewed"])).days
    if age > 400:
        problems.append(f"notice {n['code']}: last checked {n['reviewed']}, {age} days ago; recheck it against its sources")
fig = json.loads((ROOT / "src" / "data" / "scorp.json").read_text())
if today.year > fig["year"]:
    problems.append(f"estimator figures are for {fig['year']}; update src/data/scorp.json for {today.year}")
brk_newest = max(int(y) for y in json.loads((ROOT / "src" / "data" / "brackets.json").read_text())["years"])
if today.year > brk_newest:
    problems.append(f"estimator figures: the bracket card's newest year is {brk_newest}; add {today.year} (src/data/brackets.json or pros.json)")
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

# 7. Review stamps on the hub and the estimator are current.
for label, d in (("hub review", cfg["hubReviewed"]), ("estimator review", fig["asOf"])):
    age = (today - datetime.date.fromisoformat(d)).days
    if age > 400:
        problems.append(f"{label}: last reviewed {d}, {age} days ago; recheck and update the date")

# 8. Tax updates box rules.
upd = json.loads((ROOT / "src" / "data" / "updates.json").read_text())
reviewed = [u for u in upd["items"] if u.get("reviewed")]
if len(reviewed) > upd["maxItems"]:
    problems.append(f"updates: {len(reviewed)} reviewed items; at most {upd['maxItems']}")
for u in upd["items"]:
    tag = f"updates item {u['id']}"
    if u.get("reviewed"):
        age = (today - datetime.date.fromisoformat(u["reviewed"])).days
        if age > upd["maxAgeDays"]:
            problems.append(f"{tag}: reviewed {u['reviewed']}, {age} days ago; remove it from src/data/updates.json")
    n = len(re.findall(r"[.!?](?=\s|$)", u["text"]))
    if not 2 <= n <= 3:
        problems.append(f"{tag}: {n} sentences; two or three")
    host = re.sub(r"^https://([^/]+)/.*$", r"\1", u["source"]["url"])
    if not re.search(r"(^|\.)(irs\.gov|floridarevenue\.com|leg\.state\.fl\.us|flsenate\.gov|myflorida\.com)$", host):
        problems.append(f"{tag}: source {host} is not irs.gov or a Florida government site")
    if re.search(r"\bwe\b|\bour\b|call us|quote|\bfee\b", u["text"] + u["title"], re.I):
        problems.append(f"{tag}: offer or firm wording in a box item")
if upd.get("guide") and not re.match(r"^https://www\.irs\.gov/", upd["guide"]["url"]):
    problems.append("updates guide link: must be an irs.gov page")
print("tax updates box rules:", "yes" if not any(p.startswith("updates") for p in problems) else "NO")

# 9. A review stamp on every content page; noindex everywhere until launch.
for page in (ROOT / "site").rglob("index.html"):
    text = page.read_text()
    if not re.search(r'class="[^"]*\bstamp\b', text):
        problems.append(f"{page.relative_to(ROOT)}: no review stamp")
    if not cfg["launched"] and 'content="noindex' not in text:
        problems.append(f"{page.relative_to(ROOT)}: indexable before launch")
# 10. Professionals section.
fn = ROOT / "netlify" / "edge-functions" / "pros-auth.js"
src = fn.read_text() if fn.exists() else ""
if '"/pros/*"' not in src or 'Netlify.env.get("PROS_LOGINS")' not in src:
    problems.append("pros: netlify/edge-functions/pros-auth.js missing or not covering /pros/*")
if subprocess.run(["node", str(ROOT / "tools" / "test_pros_auth.mjs")], capture_output=True).returncode != 0:
    problems.append("pros: login check tests failed (tools/test_pros_auth.mjs)")
for f in [ROOT / "netlify.toml", *(ROOT / "src").rglob("*.json")]:
    if "PROS_LOGINS" in f.read_text():
        problems.append(f"pros: {f.name} mentions PROS_LOGINS; logins belong only in the Netlify UI")
pros_cfg = json.loads((ROOT / "src" / "config.json").read_text())["pros"]
for p in (ROOT / "site" / "pros").rglob("index.html"):
    if 'name="robots" content="noindex' not in p.read_text():
        problems.append(f"pros: {p.relative_to(ROOT)} is indexable")
if "Disallow: /" not in (ROOT / "site" / "robots.txt").read_text():
    problems.append("pros: robots.txt does not keep crawlers out of /pros/")
if not pros_cfg["open"]:
    for p in (ROOT / "site").rglob("*.html"):
        if "pros" in p.relative_to(ROOT / "site").parts:
            continue
        text = p.read_text()
        foot = re.search(r"<footer>.*?</footer>", text, re.S)
        outside = text.replace(foot.group(0), "") if foot else text
        if 'href="/pros' in outside:
            problems.append(f"pros: {p.relative_to(ROOT)} links to /pros/ outside the footer while the section is closed (D249)")
        if foot and re.search(r'href="/pros(?!/")', foot.group(0)):
            problems.append(f"pros: {p.relative_to(ROOT)} footer links below /pros/; only the For tax professionals page (D249)")
    landing = (ROOT / "site" / "pros" / "index.html").read_text()
    if 'href="/pros/tools/"' not in landing:
        problems.append("pros: the For tax professionals page has no Sign in link to /pros/tools/")
    if not pros_cfg.get("partnerWording"):
        visible = re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", landing, flags=re.S))
        m = re.search(r"\bpartner|\bjoin|\bearn|commission|revenue shar|recruit|opportunit|work with us\b", visible, re.I)
        if m:
            problems.append(f"pros: partner program wording ({m.group(0)!r}) on the For tax professionals page before Liberty HQ approves it (D249)")
elif not pros_cfg["reviewed"] or (today - datetime.date.fromisoformat(pros_cfg["reviewed"])).days > 400:
    problems.append("pros: opening the section needs a review date within 400 days in config pros.reviewed")
print("professionals section locked and unlisted:", "yes" if not any(p.startswith("pros") for p in problems) else "NO")
print("review stamp on every page:", "yes" if not any("stamp" in p or "indexable" in p for p in problems) else "NO")

for p in problems:
    print("PROBLEM", p)
print("GATE:", "PASS" if not problems else "FAIL")
sys.exit(1 if problems else 0)

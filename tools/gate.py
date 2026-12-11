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
     partner program wording until config pros.partnerWording is true; opening needs a review date;
 11. guides follow their rules (D237 as amended Dec 10, 2026): a guide is built only once reviewed, and
     the review is on or after its last update and within 400 days; every source is on irs.gov or another
     official federal or Florida site; no guide is published, updated or reviewed between January 1 and
     April 15 (S6); no promise of savings or of a refund, no price; and every built guide page matches a
     reviewed guide;
 12. the Liberty Alliance Program page (D253 as amended Dec 10 and Dec 11, 2026): src/data/program.json
     holds the D253 copy to the character (SHA-256 of its 19 lines); while config pros.programLive is false, no
     program wording is served anywhere and /pros/notes/ is not built; once true, /pros/ shows exactly
     those lines and nothing else in its main content, Request an introduction opens an email to
     info@libertytaxcpas.com with the subject Liberty Alliance Program introduction, Sign in goes to /pros/tools/, the switch needs the principal's review
     date and a date on or after Apr 16, 2027; "join" and the approved lines appear on no other page;
     partner and the other words of rule 10 still fail; pros.partnerWording stays false (D136, D253);
     every practitioner note is reviewed and names a reviewed Tax updates item or guide.
"""
import datetime, filecmp, hashlib, html, json, pathlib, re, subprocess, sys, tempfile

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
        visible = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", landing, flags=re.S)))
        visible = re.sub(r"\s+", " ", visible)
        if pros_cfg.get("programLive"):
            # Only the D253 lines themselves may say "join" (rule 12 checks they are the approved copy).
            prog = json.loads((ROOT / "src" / "data" / "program.json").read_text())
            for line in [prog["sections"][1]["bullets"][0], prog["sections"][1]["bullets"][3]]:
                visible = visible.replace(line, " ")
        m = re.search(r"\bpartner|\bjoin|\bearn|commission|revenue shar|recruit|opportunit|work with us\b", visible, re.I)
        if m:
            problems.append(f"pros: partner program wording ({m.group(0)!r}) on the For tax professionals page before Liberty HQ approves it (D249)")
elif not pros_cfg["reviewed"] or (today - datetime.date.fromisoformat(pros_cfg["reviewed"])).days > 400:
    problems.append("pros: opening the section needs a review date within 400 days in config pros.reviewed")
# 11. Guides (D237 as amended Dec 10, 2026).
gd = json.loads((ROOT / "src" / "data" / "guides.json").read_text())
OFFICIAL = r"(^|\.)(irs\.gov|uscode\.house\.gov|ecfr\.gov|ustaxcourt\.gov|federalregister\.gov|floridarevenue\.com|leg\.state\.fl\.us|flsenate\.gov|myflorida\.com|dos\.fl\.gov|sunbiz\.org)$"
def in_season(d):
    t = datetime.date.fromisoformat(d)
    return (t.month, t.day) <= (4, 15)
slugs = set()
for g in gd["guides"]:
    tag = f"guides {g.get('slug', '?')}"
    missing = [k for k in ("slug", "title", "summary", "audience", "sections", "sources", "published", "updated", "reviewed") if k not in g]
    if missing:
        problems.append(f"{tag}: missing {', '.join(missing)}")
        continue
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", g["slug"]) or g["slug"] in slugs:
        problems.append(f"{tag}: slug must be lowercase words joined by hyphens, and unique")
    slugs.add(g["slug"])
    if g.get("quoteTag") is not None and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", g["quoteTag"]):
        problems.append(f"{tag}: quoteTag must be lowercase words joined by hyphens")
    if len(g["summary"]) > 160:
        problems.append(f"{tag}: summary is {len(g['summary'])} characters; at most 160")
    if not g["sections"] or any(not s.get("h") or not (s.get("p") or s.get("list")) for s in g["sections"]):
        problems.append(f"{tag}: every section needs a heading and a paragraph or a list")
    if not g["sources"]:
        problems.append(f"{tag}: no source")
    for x in g["sources"]:
        host = re.sub(r"^https://([^/]+)(/.*)?$", r"\1", x.get("url", ""))
        if not x.get("url", "").startswith("https://") or not re.search(OFFICIAL, host):
            problems.append(f"{tag}: source {x.get('url', '')[:60]!r} is not an official federal or Florida site")
    if g["updated"] < g["published"]:
        problems.append(f"{tag}: updated {g['updated']} is before published {g['published']}")
    for k in ("published", "updated") + (("reviewed",) if g["reviewed"] else ()):
        if in_season(g[k]):
            problems.append(f"{tag}: {k} {g[k]} falls between January 1 and April 15; guides publish and change only outside the season (S6, D241)")
    if g["reviewed"]:
        if g["reviewed"] < g["updated"]:
            problems.append(f"{tag}: reviewed {g['reviewed']} is before its last update {g['updated']}; it needs a new review")
        age = (today - datetime.date.fromisoformat(g["reviewed"])).days
        if age > 400:
            problems.append(f"{tag}: reviewed {g['reviewed']}, {age} days ago; review it again or remove it")
        if age < 0:
            problems.append(f"{tag}: reviewed date {g['reviewed']} is in the future")
    words = " ".join([g["title"], g["summary"], g["audience"]] + [t for s in g["sections"] for t in [s["h"], *s.get("p", []), *s.get("list", [])]])
    m = re.search(r"guarantee|maximi[sz]e your refund|bigger refund|biggest refund|largest refund|save you|we will save|we'll save|free money|loophole|\bour fees?\b|\bprice", words, re.I)
    if m:
        problems.append(f"{tag}: promise or price wording ({m.group(0)!r}); guides inform, the quote tool prices")
built = {p.parent.name for p in (ROOT / "site" / "guides").glob("*/index.html")} if (ROOT / "site" / "guides").exists() else set()
want = {g["slug"] for g in gd["guides"] if g.get("reviewed")}
if built != want:
    problems.append(f"guides: built pages {sorted(built)} do not match the reviewed guides {sorted(want)}")
print("guides follow their rules:", "yes" if not any(p.startswith("guides") for p in problems) else "NO")
# 12. The Liberty Alliance Program page (D253 as amended Dec 10 and Dec 11, 2026).
D253_SHA256 = "7ac67dfebf04c978b63f12c710542185cfe066ee86b1419a48a330970198eb79"  # the 19 approved lines, joined by newlines, read from the Register Dec 11
D253_EMAIL, D253_SUBJECT = "info@libertytaxcpas.com", "Liberty Alliance Program introduction"  # D253 item (3) as amended Dec 11
D253_MAILTO = "mailto:" + D253_EMAIL + "?subject=" + D253_SUBJECT.replace(" ", "%20")
prog = json.loads((ROOT / "src" / "data" / "program.json").read_text())
lines = [prog["title"], prog["lead"]]
for sec in prog["sections"]:
    lines += [sec["h"], *sec.get("bullets", [])] + ([sec["p"]] if sec.get("p") else [])
lines += [f'[{prog["introduction"]["button"]}] {prog["introduction"]["text"]}', f'[{prog["signIn"]}]', prog["closing"]]
if hashlib.sha256("\n".join(lines).encode()).hexdigest() != D253_SHA256 or len(lines) != 19:
    problems.append("program: src/data/program.json differs from the copy approved in D253; change it only by a new Register entry")
if prog["introduction"]["email"] != D253_EMAIL or prog["introduction"].get("subject") != D253_SUBJECT:
    problems.append(f"program: Request an introduction must open an email to {D253_EMAIL} with the subject {D253_SUBJECT} (D253 item 3)")
if pros_cfg.get("partnerWording"):
    problems.append("program: pros.partnerWording must stay false; partner is an internal term (D136, D253)")
def seen(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S)))).strip()
def flat(t):
    # Inline tags join their text without a space, so "(239) 422-6376</a>." reads as written.
    t = re.sub(r"<svg\b.*?</svg>", "", t, flags=re.S)
    return seen(re.sub(r"</?(a|span|b|i|em|strong)\b[^>]*>", "", t))
MARKERS = re.compile(r"liberty(%20| )alliance|request an introduction|practitioner notes|members' area|/pros/notes", re.I)
JOIN = re.compile(r"\bjoin(s|ed|ing)?\b", re.I)
approved = [l for l in lines if len(l) > 30]
live = bool(pros_cfg.get("programLive"))
site = ROOT / "site"
for f in site.rglob("*"):
    if not f.is_file() or f.suffix not in (".html", ".js", ".css", ".xml", ".txt", ".json", ".ics"):
        continue
    rel = f.relative_to(site).as_posix()
    raw = f.read_text(errors="ignore")
    text = seen(raw) if f.suffix == ".html" else html.unescape(raw)
    if not live:
        m = MARKERS.search(text) or MARKERS.search(raw)
        if m:
            problems.append(f"program: {rel} serves program wording ({m.group(0)!r}) while pros.programLive is false (D253)")
    elif rel not in ("pros/index.html", "pros/notes/index.html", "pros/tools/index.html"):
        m = MARKERS.search(text)
        if m:
            problems.append(f"program: {rel} carries program wording ({m.group(0)!r}); it belongs on /pros/ only")
    if rel != "pros/index.html" and f.suffix == ".html":
        m = JOIN.search(text)
        if m:
            problems.append(f"program: {rel} says {m.group(0)!r}; only the program page may (D253)")
        for l in approved:
            if l in text:
                problems.append(f"program: {rel} repeats approved program copy ({l[:40]!r}); it belongs on /pros/ only")
if not live:
    if (site / "pros" / "notes").exists():
        problems.append("program: /pros/notes/ is built while pros.programLive is false")
else:
    r = pros_cfg.get("reviewed", "")
    if not r or (today - datetime.date.fromisoformat(r)).days > 400 or datetime.date.fromisoformat(r) > today:
        problems.append("program: switching it on needs the principal's review date (pros.reviewed) within 400 days (D249, D253)")
    if today < datetime.date(2027, 4, 16):
        problems.append("program: switching it on waits until Apr 16, 2027 (S6, D241, D253)")
    page_html = (site / "pros" / "index.html").read_text()
    mm = re.search(r'<main id="main">(.*)</main>', page_html, re.S)
    main = mm.group(1) if mm else ""
    got = []
    for m in re.finditer(r'<(h1|h2|li|p)\b[^>]*\bdata-copy="(\d+)"[^>]*>(.*?)</\1>', main, re.S):
        inner = m.group(3)
        b = re.search(r'<a\b[^>]*\bdata-btn\b[^>]*>(.*?)</a>', inner, re.S)
        if b:
            rest = flat(inner.replace(b.group(0), "", 1))
            got.append((f"[{flat(b.group(1))}] {rest}").strip())
        else:
            got.append(flat(inner))
    if got != lines:
        diff = next((i + 1 for i, (a, b) in enumerate(zip(got, lines)) if a != b), min(len(got), len(lines)) + 1)
        problems.append(f"program: /pros/ does not show the D253 copy exactly (first difference at line {diff})")
    leftover = seen(re.sub(r'<(h1|h2|li|p)\b[^>]*\bdata-copy="\d+"[^>]*>.*?</\1>', " ", main, flags=re.S))
    if leftover:
        problems.append(f"program: /pros/ main content has text beyond the approved copy ({leftover[:60]!r})")
    if f'data-btn href="{D253_MAILTO}"' not in main or 'data-btn href="/pros/tools/"' not in main:
        problems.append(f"program: the two buttons must be Request an introduction ({D253_MAILTO}) and Members: Sign in (/pros/tools/)")
    if not (site / "pros" / "notes" / "index.html").exists():
        problems.append("program: /pros/notes/ is not built")
notes = json.loads((ROOT / "src" / "data" / "notes.json").read_text())
ups = {u.get("id"): u for u in json.loads((ROOT / "src" / "data" / "updates.json").read_text())["items"]}
gds = {g.get("slug"): g for g in json.loads((ROOT / "src" / "data" / "guides.json").read_text())["guides"]}
for x in notes["notes"]:
    tag = f"program: note {x.get('id', '?')}"
    if any(k not in x for k in ("id", "for", "title", "body", "reviewed")):
        problems.append(f"{tag}: needs id, for, title, body and reviewed"); continue
    kind, _, key = x["for"].partition(":")
    t = (ups if kind == "update" else gds if kind == "guide" else {}).get(key)
    if not t or not t.get("reviewed"):
        problems.append(f"{tag}: 'for' must name a reviewed Tax updates item (update:<id>) or guide (guide:<slug>)")
    elif x["reviewed"] and x["reviewed"] < t["reviewed"]:
        problems.append(f"{tag}: reviewed before the item it covers")
    if x["reviewed"] and in_season(x["reviewed"]):
        problems.append(f"{tag}: reviewed {x['reviewed']} falls between January 1 and April 15 (S6, D241)")
print("program page dark or exactly D253:", "yes" if not any(p.startswith("program") for p in problems) else "NO")
print("professionals section locked and unlisted:", "yes" if not any(p.startswith("pros") for p in problems) else "NO")
print("review stamp on every page:", "yes" if not any("stamp" in p or "indexable" in p for p in problems) else "NO")

for p in problems:
    print("PROBLEM", p)
print("GATE:", "PASS" if not problems else "FAIL")
sys.exit(1 if problems else 0)

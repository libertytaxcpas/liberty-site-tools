"""Behavior checks for the built site. Nothing is published by this script.

python3 tools/check_site.py [site_dir] [--shots out_dir]

Serves site/ locally with the security headers from site/_headers, opens every page in
headless Chrome at phone (390 px) and desktop (1280 px) widths, and fails on:
  a page error, a console error or a Content-Security-Policy violation; text wider than
  the screen; not exactly one h1; an image without alt text; a form control without a
  label; an en or em dash in visible text (house style); an internal link that does not
  load; the estimator not showing the hand-checked result for case A in tools/test_scorp.mjs;
  the notice finder not narrowing the list; the hub not named Resources, without three tool tiles or the credentials card,
  or showing a Guides section without a built guide (or the reverse), its tax bracket card not showing the hand-checked cases in
  tools/test_brackets.mjs (2026 single $60,000; 2027 single $60,000; 2026 married jointly $250,000), or its search not opening CP2000;
  the Tax updates box shown with no current item, or hidden with one.
Needs Chrome and Playwright.
"""
import http.server, os, pathlib, re, sys, threading, functools
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SITE = pathlib.Path(args[0]).resolve() if args else ROOT / "site"
SHOTS = pathlib.Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
CHROME = os.environ.get("CHROME_PATH") or ("/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None)

HEADERS = {}
for line in (SITE / "_headers").read_text().splitlines():
    if ":" in line and line.startswith("  "):
        k, v = line.strip().split(":", 1)
        HEADERS[k.strip()] = v.strip()


class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        for k, v in HEADERS.items():
            self.send_header(k, v)
        super().end_headers()

    def log_message(self, *a):
        pass

    def send_error(self, code, message=None, explain=None):
        if code == 404 and (SITE / "404.html").exists():
            body = (SITE / "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().send_error(code, message, explain)


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(SITE)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_address[1]}"

pages = sorted("/" + str(p.relative_to(SITE)).replace("index.html", "") for p in SITE.rglob("index.html"))
problems, checked_links = [], set()
WATCH = """window.__csp=[];document.addEventListener('securitypolicyviolation',e=>window.__csp.push(e.violatedDirective+' '+e.blockedURI));"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    for width, name in [(390, "phone"), (1280, "desktop")]:
        ctx = b.new_context(viewport={"width": width, "height": 900})
        ctx.add_init_script(WATCH)
        for path in pages:
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append("pageerror " + str(e)))
            pg.on("console", lambda m: errs.append("console " + m.text) if m.type == "error" else None)
            r = pg.goto(BASE + path); pg.wait_for_load_state("networkidle")
            tag = f"{name} {path}"
            if not r or r.status != 200:
                problems.append(f"{tag}: status {r.status if r else 'none'}")
            info = pg.evaluate("""() => ({
              csp: window.__csp,
              over: document.documentElement.scrollWidth - document.documentElement.clientWidth,
              h1: document.querySelectorAll('h1').length,
              noAlt: [...document.images].filter(i => !i.hasAttribute('alt')).length,
              unlabeled: [...document.querySelectorAll('input,select,textarea')].filter(el => !(el.labels && el.labels.length) && !el.getAttribute('aria-label')).map(el => el.id || el.name),
              text: document.body.innerText,
              links: [...document.querySelectorAll('a[href^="/"]')].map(a => a.getAttribute('href'))
            })""")
            if errs: problems.append(f"{tag}: {errs[:3]}")
            if info["csp"]: problems.append(f"{tag}: CSP violations {info['csp'][:3]}")
            if info["over"] > 1: problems.append(f"{tag}: content {info['over']} px wider than the screen")
            if info["h1"] != 1: problems.append(f"{tag}: {info['h1']} h1 elements")
            if info["noAlt"]: problems.append(f"{tag}: {info['noAlt']} images without alt")
            if info["unlabeled"]: problems.append(f"{tag}: unlabeled controls {info['unlabeled']}")
            if re.search("[–—]", info["text"]): problems.append(f"{tag}: en or em dash in visible text")
            if path == "/pros/" and 'data-copy="1"' in (SITE / "pros" / "index.html").read_text():
                # The Liberty Alliance Program page (D253): its two buttons work and nothing overlaps them.
                if pg.locator('a.btn[href="mailto:info@libertytaxcpas.com?subject=Liberty%20Alliance%20Program%20introduction"]').count() != 1 or pg.locator('a.btn[href="/pros/tools/"]').count() != 1:
                    problems.append(f"{tag}: program page buttons missing")
                if pg.inner_text("h1").strip() != "Liberty Alliance Program":
                    problems.append(f"{tag}: program page title is not Liberty Alliance Program")
            if name == "desktop":
                for l in info["links"]:
                    if l not in checked_links:
                        checked_links.add(l)
                        lr = ctx.request.get(BASE + l)
                        if lr.status != 200: problems.append(f"link {l} from {path}: status {lr.status}")
            if SHOTS:
                SHOTS.mkdir(parents=True, exist_ok=True)
                pg.screenshot(path=str(SHOTS / f"{name}{path.strip('/').replace('/', '_') or '_home'}.png"), full_page=True)
            pg.close()

        pg = ctx.new_page()
        pg.goto(BASE + "/s-corporation-estimator/"); pg.wait_for_load_state("networkidle")
        pg.fill("#profit", "100,000"); pg.fill("#salary", "50000"); pg.select_option("#rate", "0.22")
        txt = pg.inner_text("#result")
        if "$3,519 less a year" not in txt.replace("\n", " "):
            problems.append(f"{name} estimator: case A shows {txt[:160]!r}")
        if "less than $3,519 a year" not in txt:
            problems.append(f"{name} estimator: case A shows {txt[:160]!r}")
        pg.fill("#salary", "abc")
        if pg.get_attribute("#salary", "aria-invalid") != "true":
            problems.append(f"{name} estimator: bad input not flagged")
        pg.fill("#salary", "0")
        if "reasonable salary" not in pg.inner_text("#result"):
            problems.append(f"{name} estimator: zero salary not warned")
        if SHOTS:
            pg.fill("#salary", "50000"); pg.screenshot(path=str(SHOTS / f"{name}_estimator_filled.png"), full_page=True)
        pg.close()

        pg = ctx.new_page()
        pg.goto(BASE + "/"); pg.wait_for_load_state("networkidle")
        if pg.locator('section[aria-labelledby="toolsH"] .tile').count() != 3: problems.append(f"{name} hub: not three tool tiles")
        if not pg.title().startswith("Resources |") or pg.inner_text("h1").strip() == "" or pg.get_attribute("nav.sub", "aria-label") != "Resources":
            problems.append(f"{name} hub: not named Resources (title {pg.title()!r})")
        guides = pg.locator("#guH").count()
        if guides != (1 if (SITE / "guides" / "index.html").exists() else 0):
            problems.append(f"{name} hub: Guides section shown={guides} but built guides={(SITE / 'guides').exists()}")
        eff, top = pg.inner_text("#bEff"), pg.inner_text("#bTop")
        if "22%" not in top or "$7,912" not in eff or "13.2%" not in eff:
            problems.append(f"{name} hub: bracket card shows {top!r} {eff!r} for 2026 single $60,000")
        pg.click('.yr button[data-y="2027"]')
        if "$7,742" not in pg.inner_text("#bEff") or pg.get_attribute('.yr button[data-y="2027"]', "aria-pressed") != "true":
            problems.append(f"{name} hub: 2027 single $60,000 shows {pg.inner_text('#bEff')!r}")
        pg.click('.yr button[data-y="2026"]'); pg.check('input[name="bstatus"][value="mfj"]'); pg.fill("#bInc", "250,000")
        if "24%" not in pg.inner_text("#bTop") or "$45,196" not in pg.inner_text("#bEff") or "$32,200" not in pg.inner_text("#bNote"):
            problems.append(f"{name} hub: 2026 married jointly $250,000 shows {pg.inner_text('#bTop')!r} {pg.inner_text('#bEff')!r}")
        if pg.locator("#bBands li").count() != 5:
            problems.append(f"{name} hub: 2026 married jointly $250,000 lists {pg.locator('#bBands li').count()} lines, not four bands and the next bracket")
        if name == "desktop":
            pg.goto(BASE + "/"); pg.wait_for_load_state("networkidle")
            pg.fill("#hfind", "cp 2000"); pg.click("#hgo"); pg.wait_for_load_state("networkidle")
            if not pg.url.endswith("/irs-notices/cp2000/"): problems.append(f"{name} hub: search for 'cp 2000' went to {pg.url}")
            pg.goto(BASE + "/"); pg.wait_for_load_state("networkidle")
        if not pg.locator("#credentials").count(): problems.append(f"{name} hub: no credentials card")
        if pg.locator("#updates").count():
            shown = pg.evaluate("() => [...document.querySelectorAll('#updates [data-expires]')].filter(li => !li.hidden).length")
            boxhidden = pg.evaluate("() => document.getElementById('updates').hidden")
            if boxhidden != (shown == 0): problems.append(f"{name} hub: updates box hidden={boxhidden} with {shown} current items")
        pg.close()

        pg = ctx.new_page()
        pg.goto(BASE + "/irs-notices/"); pg.wait_for_load_state("networkidle")
        pg.fill("#find", "cp 2000")
        vis = pg.evaluate("() => [...document.querySelectorAll('[data-key]')].filter(li => !li.classList.contains('none')).length")
        if vis != 1: problems.append(f"{name} finder: 'cp 2000' shows {vis} notices")
        pg.fill("#find", "zz999")
        if pg.is_hidden("#nomatch"): problems.append(f"{name} finder: no-match message hidden")
        pg.fill("#find", "1058")
        vis = pg.evaluate("() => [...document.querySelectorAll('[data-key]')].filter(li => !li.classList.contains('none')).length")
        if vis != 1: problems.append(f"{name} finder: '1058' shows {vis} notices")
        pg.close()
        ctx.close()
    b.close()
srv.shutdown()

print(f"pages {len(pages)} at 2 widths, internal links {len(checked_links)}")
for x in problems:
    print("PROBLEM", x)
print("SITE CHECK:", "PASS" if not problems else "FAIL")
sys.exit(1 if problems else 0)

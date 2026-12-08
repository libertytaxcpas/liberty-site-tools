"""Build tools.libertytaxcpas.com from src/ into an output folder (default site/).

python3 tools/build.py [out_dir]

Deterministic: the same src/ always gives byte-identical output, so tools/gate.py can
prove that site/ is the build of src/. No network, no third-party packages.
"""
import html, json, pathlib, shutil, sys, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "site"

CFG = json.loads((SRC / "config.json").read_text())
NOTICES = json.loads((SRC / "data" / "notices.json").read_text())
FIG = json.loads((SRC / "data" / "scorp.json").read_text())
E = html.escape

URGENCY = {
    "deadline": ("Hard deadline", "Hard deadlines"),
    "act": ("Act now", "Act now"),
    "respond": ("Reply by the date on the notice", "Reply by the date on the notice"),
    "bill": ("Pay by the date on the notice", "Bills and reminders"),
    "wait": ("Usually no reply needed", "Usually no reply needed"),
}
ORDER = ["deadline", "act", "respond", "bill", "wait"]


def pretty(d):
    if not d:
        return ""
    t = datetime.date.fromisoformat(d)
    return f"{t.strftime('%B')} {t.day}, {t.year}"


def quote_link(tag):
    return f"{CFG['quote']}?utm_content=site-tools-{tag}"


def page(path, title, desc, body, head_h1, head_p="", crumb="", scripts=(), extra_head=""):
    canonical = CFG["site"] + path
    robots = "" if CFG["launched"] else '<meta name="robots" content="noindex, nofollow">\n'
    nav_items = [("/irs-notices/", "IRS notices"), ("/s-corporation-estimator/", "S corporation estimator")]
    cur = ' aria-current="page"'
    nav = "".join(f'<a href="{h}"{cur if path.startswith(h) else ""}>{E(t)}</a>' for h, t in nav_items)
    nav += f'<a class="cta" href="{E(quote_link("nav"))}">Get a quote</a>'
    js = "".join(f'<script type="module" src="{s}"></script>' if s.endswith("scorp.js") else f'<script defer src="{s}"></script>' for s in scripts)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
{robots}<link rel="canonical" href="{E(canonical)}">
<link rel="icon" href="/assets/logo.png">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{E(canonical)}">
<meta property="og:type" content="website">
<link rel="stylesheet" href="/assets/site.css">
{extra_head}</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
<header class="top"><div class="w">
  <a class="brand" href="{E(CFG['home'])}"><span class="logobox"><img src="/assets/logo.png" alt="Liberty Tax Advisors LLC, a CPA firm" width="47" height="46"></span>
    <span><b>Liberty Tax Advisors</b><span>CPA firm, Naples, Florida</span></span></a>
  <nav class="nav" aria-label="Tools">{nav}</nav>
</div></header>
<div class="head"><div class="w">
  {f'<div class="crumb">{crumb}</div>' if crumb else ''}<h1>{head_h1}</h1>
  {f'<p>{head_p}</p>' if head_p else ''}
</div></div>
<main id="main"><div class="w">
{body}
</div></main>
<footer><div class="w">
  <div><b>Liberty Tax Advisors LLC</b><br>{E(CFG['address'][0])}<br>{E(CFG['address'][1])}<br>
    <a href="tel:{CFG['tel']}">{E(CFG['phone'])}</a> · <a href="mailto:{CFG['email']}">{E(CFG['email'])}</a><br>{E(CFG['licenses'])}</div>
  <div style="max-width:46ch">General information, not advice for your situation. Using these pages does not create an engagement; an engagement begins with a signed engagement letter.<br>
    <a class="pp" href="{E(CFG['privacy'])}">Privacy policy</a></div>
</div></footer>
{js}
</body>
</html>
"""


def cta_block(n):
    tag = n["slug"]
    book = f'<a class="btn" href="{E(CFG["book"])}">Book a consultation</a>'
    call = f'<a class="btn alt" href="tel:{CFG["tel"]}">Call {E(CFG["phone"])}</a>'
    quote = f'<a class="btn" href="{E(quote_link(tag))}">Get a quote</a>'
    btns = (quote + book + call) if n["cta"] == "quote" else (book + call)
    return f'<section class="card" aria-labelledby="help"><h2 id="help" style="margin-top:0">How we help</h2><p>{E(n["help"])}</p><div class="btns">{btns}</div></section>'


def notice_page(n, by_slug):
    code = n["code"] + (f" or {n['alias']}" if n.get("alias") else "")
    label, _ = URGENCY[n["urgency"]]
    h1 = f"IRS notice {E(code)}: {E(n['name'][0].lower() + n['name'][1:])}"
    dl_cls = ' class="urgent"' if n["urgency"] in ("deadline", "act") else ""
    parts = [f'<section class="card" aria-label="At a glance"><dl class="glance">'
             f'<dt>How urgent</dt><dd><span class="tag {n["urgency"]}">{E(label)}</span></dd>'
             f'<dt>Is it a bill?</dt><dd>{E(n["isBill"])}</dd>'
             f'<dt>Deadline</dt><dd{dl_cls}>{E(n["deadline"])}</dd></dl></section>']
    parts.append("<h2>What it means</h2>" + "".join(f"<p>{E(p)}</p>" for p in n["meaning"]))
    parts.append('<h2>What to do</h2><ol class="steps">' + "".join(f"<li>{E(s)}</li>" for s in n["steps"]) + "</ol>")
    if n.get("disagree"):
        parts.append(f"<h2>If you disagree</h2><p>{E(n['disagree'])}</p>")
    if n.get("note"):
        parts.append(f'<div class="callout">{E(n["note"])}</div>')
    parts.append(f"<h2>If you do nothing</h2><p>{E(n['ifNothing'])}</p>")
    parts.append(cta_block(n))
    rel = [by_slug[s] for s in n.get("related", []) if s in by_slug]
    if rel:
        parts.append('<h2>Related notices</h2><ul class="nlist">' + "".join(
            f'<li><a href="/irs-notices/{r["slug"]}/"><span class="code">{E(r["code"])}</span><span class="nm">{E(r["name"])}</span></a></li>' for r in rel) + "</ul>")
    src = "".join(f'<li><a href="{E(s["url"])}">{E(s["title"])}</a>{", updated on the source " + pretty(s["updated"]) if s.get("updated") else ""}</li>' for s in n["sources"])
    parts.append(f'<div class="src"><b>Sources</b><ul>{src}</ul><p style="margin-top:10px">Checked against these sources by {E(NOTICES["reviewedBy"])} on {pretty(n["reviewed"])}. '
                 'Always follow the dates and instructions on your own notice; they control if anything here differs.</p></div>')
    crumb = '<a href="/irs-notices/">IRS notices</a> / ' + E(n["code"])
    return page(f"/irs-notices/{n['slug']}/", f"IRS notice {code}: what it means and what to do | Liberty Tax Advisors",
                f"{n['code']}: {n['summary']}", "\n".join(parts), h1, E(n["summary"]), crumb)


def notices_index(ns):
    parts = ['<section class="card finder"><label for="find">Type the notice or letter number</label>'
             '<p class="fine" style="margin:0 0 8px">It is printed in the right corner of the notice, for example CP2000 or LT11.</p>'
             '<input id="find" type="search" inputmode="text" autocomplete="off" spellcheck="false" placeholder="CP2000">'
             '<p class="fine" id="findcount" aria-live="polite" style="margin:8px 0 0"></p></section>']
    parts.append(f'<div id="nomatch" class="card none"><h2 style="margin-top:0">Not on our list yet</h2>'
                 f'<p>Look it up with the IRS notice search on irs.gov (Understanding your IRS notice or letter), or call us at {E(CFG["phone"])} and we will read it with you.</p></div>')
    for u in ORDER:
        group = [n for n in ns if n["urgency"] == u]
        if not group:
            continue
        label, heading = URGENCY[u]
        items = "".join(
            f'<li data-key="{E(" ".join([n["code"], n.get("alias", ""), n["slug"]]).lower().replace("-", "").replace(" ", ""))}">'
            f'<a href="/irs-notices/{n["slug"]}/"><span class="code">{E(n["code"])}</span><span class="nm">{E(n["name"])}'
            f'{" (" + E(n["alias"]) + ")" if n.get("alias") else ""}</span><span class="sm">{E(n["summary"])}</span></a></li>' for n in group)
        parts.append(f'<section class="group"><h2>{E(heading)}</h2><ul class="nlist">{items}</ul></section>')
    parts.append(f'<section class="card" style="margin-top:28px"><h2 style="margin-top:0">Not sure what your letter means?</h2>'
                 f'<p>Bring it to us. In a consultation we read it against your return and tell you what it needs and by when.</p>'
                 f'<div class="btns"><a class="btn" href="{E(CFG["book"])}">Book a consultation</a><a class="btn alt" href="tel:{CFG["tel"]}">Call {E(CFG["phone"])}</a></div>'
                 f'<p class="fine" style="margin-top:14px">Please do not email a copy of your notice or any Social Security number. If we work together, documents go through our secure client portal.</p></section>')
    return page("/irs-notices/", "IRS notice lookup: what your letter means and what to do | Liberty Tax Advisors",
                "Look up an IRS notice by its number: what it means, how urgent it is, and what to do next. From a Naples, Florida CPA firm.",
                "\n".join(parts), "What does your IRS notice mean?",
                "Look up the notice by its number to see how urgent it is, what it means, and what to do next.",
                scripts=["/assets/js/notices.js"])


def scorp_page():
    f = FIG
    options = "".join(f'<option value="{r}"{" selected" if r == f["defaultBracket"] else ""}>{round(r*100)}%</option>' for r in f["brackets"])
    statuses = [("single", "Single"), ("mfj", "Married filing jointly"), ("mfs", "Married filing separately"), ("hoh", "Head of household")]
    chips = "".join(f'<label><input type="radio" name="status" value="{v}"{" checked" if v == "single" else ""}> {E(t)}</label>' for v, t in statuses)
    def money_q(id_, label, hint, ph):
        return (f'<div class="q"><label for="{id_}">{E(label)}</label><p class="hint" id="{id_}Hint">{E(hint)}</p>'
                f'<div class="money"><span aria-hidden="true">$</span><input id="{id_}" inputmode="decimal" autocomplete="off" placeholder="{ph}" aria-describedby="{id_}Hint {id_}Err"></div>'
                f'<div class="err" id="{id_}Err" aria-live="polite"></div></div>')
    form = (f'<form id="est" class="form card" novalidate>'
            f'<fieldset><legend>Filing status</legend><div class="chips">{chips}</div></fieldset>'
            + money_q("profit", "Yearly business profit before paying yourself", "Income less business expenses, for a full year.", "120,000")
            + money_q("salary", "Salary you would pay yourself as an S corporation", "What would the business pay someone else to do your job? The IRS expects a reasonable salary before any other payments to you.", "60,000")
            + money_q("other", "Other W-2 wages you earn, if any", "From another job. Leave blank if none.", "0")
            + f'<div class="q"><label for="rate">Your top federal income tax bracket</label><p class="hint">If you are not sure, leave 22% and come back to it.</p><select id="rate">{options}</select></div>'
            f'<div class="q check"><input type="checkbox" id="above"><label for="above">Taxable income on your return is above <span id="qbiAmt">{E("$" + format(f["qbiThreshold"]["single"], ","))}</span> for {f["year"]}</label></div>'
            '</form>')
    result = '<section class="card result" aria-labelledby="resH"><h2 id="resH" style="margin-top:0">Your estimate</h2><div id="result" aria-live="polite"></div>' \
             f'<div class="btns"><a class="btn" href="{E(quote_link("scorp"))}">See our fee for an S corporation return</a>' \
             f'<a class="btn alt" href="{E(CFG["book"])}">Book a call</a></div></section>'
    srcs = "".join(f'<li><a href="{E(s["url"])}">{E(s["title"])}</a>: {E(s["what"])}</li>' for s in f["sources"])
    more = f"""
<section class="card">
<h2 style="margin-top:0">What this estimate covers</h2>
<p>It compares one year as a sole proprietor, or a single-member LLC taxed as one, with the same year as an S corporation that pays you a salary. It counts the federal taxes the choice changes: self-employment tax, or Social Security and Medicare on the salary from both sides; federal and Florida unemployment tax on the first $7,000 of salary; and income tax on the business income, including the 20% qualified business income deduction, which your salary does not count toward.</p>
<details><summary>What it leaves out</summary>
<ul>
<li>The added costs of an S corporation: payroll processing, a separate business return, and bookkeeping to support them. The result tells you how much those can be before the election stops paying off.</li>
<li>State income tax outside Florida. Some states tax S corporations differently, which can change the answer.</li>
<li>Retirement plan contributions and health insurance, which work differently for an S corporation owner.</li>
<li>The limits on the qualified business income deduction above the income threshold.</li>
<li>The effect of lower Social Security wages on your future Social Security benefits.</li>
<li>More than one owner, and businesses with employees other than you.</li>
</ul></details>
<details><summary>When an election takes effect</summary>
<p>An S corporation election on Form 2553 applies to a year if it is filed no more than 2 months and 15 days after that year begins (March 15 for a calendar year business), or at any time during the year before. Relief for a late election may be available in some cases.</p></details>
<details><summary>Figures used ({f['year']}, checked {pretty(f['asOf'])})</summary>
<ul>{srcs}</ul></details>
<p class="fine" style="margin-top:12px">An estimate for planning, not tax advice. Whether to elect, and the right salary, are decisions to make with your CPA on your actual numbers.</p>
</section>"""
    body = f'<noscript><p>The estimate needs JavaScript. Call us at {E(CFG["phone"])} and we will run it with you.</p></noscript>' \
           f'<div class="layout">{form}{result}</div>{more}'
    extra = f'<script type="application/json" id="fig">{json.dumps(f, separators=(",", ":"), ensure_ascii=True)}</script>\n'
    return page("/s-corporation-estimator/", f"S corporation election estimator, {f['year']} | Liberty Tax Advisors",
                "Estimate whether electing S corporation status would lower your federal taxes, and how much the added costs can be before it stops paying off.",
                body, "Would an S corporation lower your taxes?",
                f"Compare a year as a sole proprietor with the same year as an S corporation, using {f['year']} federal figures. Nothing you enter leaves this page.",
                scripts=["/assets/js/scorp.js"], extra_head=extra)


def home_page(ns):
    body = f"""<div class="grid2">
<a class="card tool" href="/irs-notices/"><h2>IRS notice lookup</h2><p>Got a letter from the IRS? Find it by its number to see how urgent it is, what it means and what to do next. {len(ns)} notices covered.</p><span class="go">Look up a notice</span></a>
<a class="card tool" href="/s-corporation-estimator/"><h2>S corporation estimator</h2><p>See whether electing S corporation status would lower your federal taxes, and how much the added costs can be before it stops paying off.</p><span class="go">Run the estimate</span></a>
</div>
<section class="card"><h2 style="margin-top:0">Ready for a quote?</h2><p>Get an upfront fee for your return in a few minutes.</p><div class="btns"><a class="btn" href="{E(quote_link("home"))}">Get my upfront quote</a><a class="btn alt" href="{E(CFG['book'])}">Book a call</a></div></section>"""
    return page("/", "Client tools | Liberty Tax Advisors", "Free tools from Liberty Tax Advisors, a Naples, Florida CPA firm: IRS notice lookup and S corporation estimator.",
                body, "Client tools", "Free tools from our CPA firm. Nothing you enter is sent or stored.")


def not_found():
    body = f'<section class="card"><p>That page is not here. Try the <a href="/irs-notices/">IRS notice lookup</a> or the <a href="/s-corporation-estimator/">S corporation estimator</a>.</p></section>'
    return page("/404.html", "Page not found | Liberty Tax Advisors", "Page not found.", body, "Page not found")


HEADERS = """/*
  Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data:; connect-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'self'; object-src 'none'; frame-ancestors 'none'
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), interest-cohort=()
"""


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets" / "js").mkdir(parents=True)
    (OUT / "fonts").mkdir()
    for f in sorted((SRC / "assets" / "fonts").iterdir()):
        shutil.copyfile(f, OUT / "fonts" / f.name)
    shutil.copyfile(SRC / "assets" / "site.css", OUT / "assets" / "site.css")
    shutil.copyfile(SRC / "assets" / "logo.png", OUT / "assets" / "logo.png")
    for f in sorted((SRC / "assets" / "js").iterdir()):
        shutil.copyfile(f, OUT / "assets" / "js" / f.name)

    ns = NOTICES["notices"]
    by_slug = {n["slug"]: n for n in ns}
    pages = {"index.html": home_page(ns), "irs-notices/index.html": notices_index(ns),
             "s-corporation-estimator/index.html": scorp_page(), "404.html": not_found()}
    for n in ns:
        pages[f"irs-notices/{n['slug']}/index.html"] = notice_page(n, by_slug)
    for rel, text in pages.items():
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    urls = ["/", "/irs-notices/", "/s-corporation-estimator/"] + [f"/irs-notices/{n['slug']}/" for n in ns]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "".join(f"  <url><loc>{CFG['site']}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    if CFG["launched"]:
        (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {CFG['site']}/sitemap.xml\n")
        (OUT / "_headers").write_text(HEADERS)
    else:
        (OUT / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
        (OUT / "_headers").write_text(HEADERS + "  X-Robots-Tag: noindex, nofollow\n")
    print(f"built {len(pages)} pages into {OUT} (launched: {CFG['launched']})")


if __name__ == "__main__":
    build()

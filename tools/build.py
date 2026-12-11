"""Build tools.libertytaxcpas.com from src/ into an output folder (default site/).

python3 tools/build.py [out_dir]

Deterministic: the same src/ always gives byte-identical output, so tools/gate.py can
prove that site/ is the build of src/. No network, no third-party packages.
Design (Dec 2026): consumer friendly and professional; navy with a gold accent line,
Public Sans, the firm's shield in the header and the full logo in the footer.
"""
import html, json, pathlib, shutil, sys, datetime, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "site"

CFG = json.loads((SRC / "config.json").read_text())
NOTICES = json.loads((SRC / "data" / "notices.json").read_text())
FIG = json.loads((SRC / "data" / "scorp.json").read_text())
UPDATES = json.loads((SRC / "data" / "updates.json").read_text())
BRACKETS = json.loads((SRC / "data" / "brackets.json").read_text())
GUIDES = json.loads((SRC / "data" / "guides.json").read_text())
PROGRAM = json.loads((SRC / "data" / "program.json").read_text())
NOTES = json.loads((SRC / "data" / "notes.json").read_text())
E = html.escape

URGENCY = {
    "deadline": ("Hard deadline", "Hard deadlines"),
    "act": ("Act now", "Act now"),
    "respond": ("Reply by the date on the notice", "Reply by the date on the notice"),
    "bill": ("Pay by the date on the notice", "Bills and reminders"),
    "wait": ("Usually no reply needed", "Usually no reply needed"),
}
ORDER = ["deadline", "act", "respond", "bill", "wait"]

ICON = {
    "doc": '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/></svg>',
    "mail": '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
    "chart": '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19h16M7 16V9M12 16V5M17 16v-4"/></svg>',
    "search": '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
}


def pretty(d):
    if not d:
        return ""
    t = datetime.date.fromisoformat(d)
    return f"{t.strftime('%B')} {t.day}, {t.year}"


def short(d):
    t = datetime.date.fromisoformat(d)
    return f"{t.strftime('%b')} {t.day}, {t.year}"


def quote_link(tag):
    return f"{CFG['quote']}?utm_content=site-tools-{tag}"


def src_link(s):
    return f'<a href="{E(s["url"])}">{E(s["title"])}</a>'


def current_updates():
    return sorted([u for u in UPDATES["items"] if u.get("reviewed")], key=lambda u: u["reviewed"], reverse=True)


def current_guides():
    """Guides the principal has reviewed (D237 as amended Dec 10, 2026), newest first. An unreviewed guide is
    not built, listed or linked."""
    return sorted([g for g in GUIDES["guides"] if g.get("reviewed")], key=lambda g: (g["updated"], g["slug"]), reverse=True)


def by_line():
    """Who stands behind the pages. Until the principal records his own reread (config principalReview),
    pages name the firm and do not claim a personal CPA review (launched Dec 10, 2026 on his go)."""
    if CFG.get("principalReview"):
        return ("ST", f'Reviewed by <a href="/#credentials">{E(CFG["reviewer"])}</a>')
    return ("LT", 'Prepared by <a href="/#credentials">Liberty Tax Advisors</a> from the cited sources')


def stamp(date, extra="", sources="#sources"):
    """The review stamp on every content page (TX115 (b)): reviewer, date and a link to the sources.
    The gate fails when the date is more than 400 days old."""
    av, who = by_line()
    return (f'<p class="stamp byline"><span class="av" aria-hidden="true">{av}</span>'
            f'<span>{who}{" · " + extra if extra else ""} · Updated {short(date)} · '
            f'<a href="{sources}">Sources</a></span></p>')


LOCK = '<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>'


def main_header(path, current):
    """The libertytaxcpas.com menu on every public page (Dec 10, 2026): the same items, order and actions as
    the main site's header, so a visitor who clicks Resources there keeps the site's menu. The tools have
    their own row under it."""
    cur = ' aria-current="true"'
    home = CFG["home"]
    main = [(home + "/", "Home"), (home + "/tax-prep", "Tax Prep"), ("/", "Resources"), (home + "/about", "About")]
    menu = "".join(f'<a href="{E(h)}"{cur if t == "Resources" and current == "resources" else ""}>{E(t)}</a>' for h, t in main)
    tools = [("/irs-notices/", "IRS notices"), ("/s-corporation-estimator/", "S corp estimator")]
    if current_guides():
        tools.append(("/guides/", "Guides"))
    if current_updates():
        tools.append(("/#updates", "Tax updates"))
    sub = "".join(f'<a href="{h}"{cur if path.startswith(h) and h != "/#updates" else ""}>{E(t)}</a>' for h, t in tools)
    quote = f'<a class="btn gold cta" href="{E(quote_link("nav"))}"><span class="long">Get a Quote</span><span class="shortq">Quote</span></a>'
    portal = f'<a class="btn portal" href="{E(CFG["portal"])}" target="_blank" rel="noopener">{LOCK}Client Portal</a>'
    return f"""<header class="top main"><div class="w">
  <a class="brand" href="{E(home)}/"><img src="/assets/shield.png" alt="" width="34" height="42"><span class="wm">Liberty Tax Advisors<small>A CPA FIRM</small></span></a>
  <nav class="nav" aria-label="Main">{menu}</nav>
  <div class="acts">{quote}{portal}</div>
  <details class="mnav"><summary>Menu</summary><nav aria-label="Main menu">{menu}<a href="{E(CFG["portal"])}" target="_blank" rel="noopener">Client Portal</a></nav></details>
</div></header>
<nav class="sub" aria-label="Resources"><div class="w"><span class="sl">Resources</span>{sub}</div></nav>
"""


def page(path, title, desc, body, scripts=(), extra_head="", wide_head="", pro=False, noindex=False, current="resources"):
    canonical = CFG["site"] + path
    robots = "" if CFG["launched"] and not pro and not noindex else '<meta name="robots" content="noindex, nofollow">\n'
    if pro:
        nav_items = [("/pros/due-dates-2027/", "Due dates"), ("/pros/key-figures-2027/", "Key figures"), ("/", "Resources")]
        cur = ' aria-current="page"'
        nav = "".join(f'<a href="{h}"{cur if path.startswith(h) and h != "/" else ""}>{E(t)}</a>' for h, t in nav_items)
        header = f"""<header class="top"><div class="w">
  <a class="brand" href="/pros/tools/"><img src="/assets/shield.png" alt="" width="34" height="42"><span class="wm">Liberty Tax Advisors<small>FOR TAX PROFESSIONALS</small></span></a>
  <nav class="nav" aria-label="Tools">{nav}</nav>
  <a class="btn g cta" href="/pros/tools/">Professional tools</a>
</div></header>
"""
        util = '<span><b>For tax professionals</b><span class="free"> · Private section, by login</span></span>'
    else:
        header = main_header(path, current)
        util = f'<span><span class="free">Free resources from a Naples, Florida CPA firm · </span><b>Nothing you enter is sent or stored</b></span><span class="lang">{E(CFG["languages"])}</span>'
    js = "".join(f'<script type="module" src="{x}"></script>' if x.endswith((".mjs", "scorp.js", "hub.js")) else f'<script defer src="{x}"></script>' for x in scripts)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
{robots}<link rel="canonical" href="{E(canonical)}">
<link rel="icon" href="/assets/shield.png">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{E(canonical)}">
<meta property="og:type" content="website">
<link rel="stylesheet" href="/assets/site.css">
{extra_head}</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
<div class="util"><div class="w">{util}</div></div>
{header}{wide_head}<main id="main">
{body}
</main>
<footer><div class="w">
  <div class="fa"><span class="flogo"><img src="/assets/logo.png" alt="Liberty Tax Advisors, a CPA firm" width="66" height="65"></span>
    <div><b>Liberty Tax Advisors LLC</b><br>{E(CFG['address'][0])}, {E(CFG['address'][1])}<br>
    <a href="tel:{CFG['tel']}">{E(CFG['phone'])}</a> · <a href="mailto:{CFG['email']}">{E(CFG['email'])}</a><br>{E(CFG['licenses'])}<br>We serve clients in {E(CFG["languages"].replace(" · ", ", ").replace(", Shqip", " and Shqip"))}.</div></div>
  <div class="fb">General information, not advice for your situation. Using these pages does not create an engagement; an engagement begins with a signed engagement letter.<br>
    <a href="{E(CFG['privacy'])}">Privacy policy</a> · <a href="{E(CFG['terms'])}">Terms of use</a> · <a href="{E(CFG['home'])}">libertytaxcpas.com</a> · <a href="/pros/">For tax professionals</a></div>
</div></footer>
{js}
</body>
</html>
"""


# ---------------------------------------------------------------- notice pages

def cta_block(n):
    tag = n["slug"]
    if n["cta"] == "quote":
        btns = f'<a class="btn p" href="{E(quote_link(tag))}">Get a quote</a><a class="btn g" href="tel:{CFG["tel"]}">Call {E(CFG["phone"])}</a>'
        fine = ""
    else:
        btns = f'<a class="btn p" href="tel:{CFG["tel"]}">Call {E(CFG["phone"])}</a>'
        fine = '<p class="fine">We do not yet handle IRS notices for returns we did not prepare.</p>'
    return (f'<section class="help" id="help" aria-labelledby="helpH"><div><h2 id="helpH">How we help</h2><p>{E(n["help"])}</p>{fine}</div>'
            f'<div class="btns">{btns}</div></section>')


def notice_page(n, by_slug):
    code = n["code"] + (f" or {n['alias']}" if n.get("alias") else "")
    label, _ = URGENCY[n["urgency"]]
    toc = [("meaning", "What it means"), ("todo", "What to do")]
    if n.get("disagree"):
        toc.append(("disagree", "If you disagree"))
    toc += [("nothing", "If you do nothing"), ("help", "How we help"), ("sources", "Sources")]
    glance = (f'<section class="panel glance" aria-label="At a glance"><h2 class="k">At a glance</h2><dl>'
              f'<dt>How urgent</dt><dd><span class="tag {n["urgency"]}">{E(label)}</span></dd>'
              f'<dt>Is it a bill?</dt><dd>{E(n["isBill"])}</dd>'
              f'<dt>Deadline</dt><dd{" class=urgent" if n["urgency"] in ("deadline", "act") else ""}>{E(n["deadline"])}</dd></dl></section>')
    toc_html = '<nav class="panel toc" aria-label="On this page"><h2 class="k">On this page</h2>' + "".join(f'<a href="#{a}">{E(t)}</a>' for a, t in toc) + "</nav>"
    parts = [f'<h2 id="meaning">What it means</h2>' + "".join(f"<p>{E(p)}</p>" for p in n["meaning"])]
    parts.append('<h2 id="todo">What to do</h2><ol class="steps">' + "".join(f"<li>{E(s)}</li>" for s in n["steps"]) + "</ol>")
    if n.get("disagree"):
        parts.append(f'<h2 id="disagree">If you disagree</h2><p>{E(n["disagree"])}</p>')
    if n.get("note"):
        parts.append(f'<div class="callout">{E(n["note"])}</div>')
    parts.append(f'<h2 id="nothing">If you do nothing</h2><p>{E(n["ifNothing"])}</p>')
    parts.append(cta_block(n))
    rel = [by_slug[s] for s in n.get("related", []) if s in by_slug]
    if rel:
        parts.append('<h2>Related notices</h2><ul class="nlist">' + "".join(
            f'<li><a href="/irs-notices/{r["slug"]}/"><span class="code">{E(r["code"])}</span><span class="nm">{E(r["name"])}</span></a></li>' for r in rel) + "</ul>")
    src = "".join(f'<li>{src_link(s)}{", updated on the source " + pretty(s["updated"]) if s.get("updated") else ""}</li>' for s in n["sources"])
    parts.append(f'<section class="src" id="sources"><h2>Sources</h2><ul>{src}</ul><p>Checked against these sources by {E(CFG["reviewer"]) if CFG.get("principalReview") else "Liberty Tax Advisors"} on {pretty(max(n["reviewed"], CFG.get("principalReview") or ""))}. '
                 'Always follow the dates and instructions on your own notice; they control if anything here differs.</p></section>')
    head = (f'<div class="crumb"><a href="/">Resources</a> › <a href="/irs-notices/">IRS notices</a> › {E(n["code"])}</div>'
            f'<h1>IRS notice {E(code)}: {E(n["name"][0].lower() + n["name"][1:])}</h1><p class="dek">{E(n["summary"])}</p>'
            + stamp(n["reviewed"], "Checked against the IRS source"))
    body = (f'<div class="w article"><div class="ahead">{head}</div><aside class="side">{glance}{toc_html}</aside>'
            f'<div class="acontent">{"".join(parts)}</div></div>')
    return page(f"/irs-notices/{n['slug']}/", f"IRS notice {code}: what it means and what to do | Liberty Tax Advisors",
                f"{n['code']}: {n['summary']}", body)


def notices_index(ns):
    parts = ['<section class="panel finder"><label for="find">Type the notice or letter number</label>'
             '<p class="fine">It is printed in the top or bottom right corner of the notice, for example CP2000 or LT11.</p>'
             f'<div class="search">{ICON["search"]}<input id="find" type="search" inputmode="text" autocomplete="off" spellcheck="false" placeholder="CP2000"></div>'
             '<p class="fine" id="findcount" aria-live="polite"></p></section>']
    parts.append(f'<div id="nomatch" class="panel none"><h2>Not on our list yet</h2>'
                 f'<p>Look it up with the IRS notice search on irs.gov (Understanding your IRS notice or letter). If we prepared your return, call us at {E(CFG["phone"])}.</p></div>')
    for u in ORDER:
        group = [n for n in ns if n["urgency"] == u]
        if not group:
            continue
        label, heading = URGENCY[u]
        items = "".join(
            f'<li data-key="{E(" ".join([n["code"], n.get("alias", ""), n["slug"]]).lower().replace("-", "").replace(" ", ""))}">'
            f'<a href="/irs-notices/{n["slug"]}/"><span class="code">{E(n["code"])}</span><span class="nm">{E(n["name"])}'
            f'{" (" + E(n["alias"]) + ")" if n.get("alias") else ""}</span><span class="sm">{E(n["summary"])}</span></a></li>' for n in group)
        parts.append(f'<section class="group"><h2>{E(heading)} <span class="tag {u}">{E(label if u != "bill" else "Pay by the date")}</span></h2><ul class="nlist">{items}</ul></section>')
    parts.append(f'<section class="help"><div><h2>Not sure what your letter means?</h2><p>If we prepared your return, call us with the notice in hand.</p>'
                 f'<p class="fine">Please do not email a copy of your notice or any Social Security number. If we work together, documents go through our secure client portal.</p></div>'
                 f'<div class="btns"><a class="btn p" href="tel:{CFG["tel"]}">Call {E(CFG["phone"])}</a></div></section>')
    srcs = "".join(f'<li>{src_link(n["sources"][0])}</li>' for n in ns)
    parts.append(f'<section class="src" id="sources"><h2>Sources</h2><ul>{srcs}</ul></section>')
    head = ('<div class="crumb"><a href="/">Resources</a> › IRS notices</div><h1>What does your IRS notice mean?</h1>'
            '<p class="dek">Look up the notice by its number to see how urgent it is, what it means, and what to do next.</p>'
            + stamp(min(n["reviewed"] for n in ns), "Each page names its IRS source"))
    body = f'<div class="w narrow"><div class="ahead">{head}</div>{"".join(parts)}</div>'
    return page("/irs-notices/", "IRS notice lookup: what your letter means and what to do | Liberty Tax Advisors",
                "Look up an IRS notice by its number: what it means, how urgent it is, and what to do next. From a Naples, Florida CPA firm.",
                body, scripts=["/assets/js/notices.js"])


# ---------------------------------------------------------------- estimator

def scorp_page():
    f = FIG
    options = "".join(f'<option value="{r}"{" selected" if r == f["defaultBracket"] else ""}>{round(r*100)}%</option>' for r in f["brackets"])
    statuses = [("single", "Single"), ("mfj", "Married, jointly"), ("mfs", "Married, separately"), ("hoh", "Head of household")]
    chips = "".join(f'<label><input type="radio" name="status" value="{v}"{" checked" if v == "single" else ""}> {E(t)}</label>' for v, t in statuses)

    def money_q(id_, label, hint, ph, rng=None):
        r = (f'<input class="range" type="range" id="{id_}Range" min="0" max="{rng}" step="1000" value="0" aria-label="{E(label)} slider" tabindex="-1">' if rng else "")
        return (f'<div class="q"><label for="{id_}">{E(label)}</label><p class="hint" id="{id_}Hint">{E(hint)}</p>'
                f'<div class="money"><span aria-hidden="true">$</span><input id="{id_}" inputmode="decimal" autocomplete="off" placeholder="{ph}" aria-describedby="{id_}Hint {id_}Err"></div>'
                f'{r}<div class="err" id="{id_}Err" aria-live="polite"></div></div>')
    form = (f'<form id="est" class="panel calc-in" novalidate><h2 class="k">Your numbers</h2>'
            f'<fieldset><legend>Filing status</legend><div class="chips">{chips}</div></fieldset>'
            + money_q("profit", "Yearly business profit", "Before paying yourself, for a full year.", "120,000", 500000)
            + money_q("salary", "Salary you would pay yourself", "What would the business pay someone else to do your job?", "60,000", 300000)
            + money_q("other", "Other W-2 wages, if any", "From another job. Leave blank if none.", "0")
            + f'<div class="q"><label for="rate">Top federal income tax bracket</label><p class="hint" id="rateHint">If you are not sure, leave 22%.</p><select id="rate" aria-describedby="rateHint">{options}</select></div>'
            f'<div class="q check"><input type="checkbox" id="above"><label for="above">Taxable income above <span id="qbiAmt">{E("$" + format(f["qbiThreshold"]["single"], ","))}</span> for {f["year"]}</label></div>'
            '</form>')
    result = ('<section class="panel result" id="resultBox" aria-labelledby="resH"><h2 id="resH" class="k">Your estimate, ' + str(f["year"]) + '</h2><div id="result" aria-live="polite"></div>'
              f'<div class="btns"><a class="btn w" href="{E(quote_link("scorp"))}">See our fee for an S corporation return</a>'
              f'<a class="btn gl" href="tel:{CFG["tel"]}">Call {E(CFG["phone"])}</a></div></section>')
    bar = '<a class="sumbar" id="sumbar" href="#resultBox" hidden></a>'
    fields = [
        ("Filing status", f"Sets the Additional Medicare Tax threshold and the {f['year']} income level above which the qualified business income deduction can be limited."),
        ("Yearly business profit", "Income less business expenses for a full year, before anything you pay yourself. For a sole proprietor this is Schedule C net profit."),
        ("Salary you would pay yourself", "An S corporation must pay an owner who works in the business a reasonable salary before it pays anything else to the owner. Use what the business would pay someone else to do your job. A higher salary means more payroll tax and less saving; the IRS can reclassify payments when the salary is too low."),
        ("Other W-2 wages", f"Wages from another job count toward the {f['year']} Social Security wage base of ${format(f['ssWageBase'], ',')}, so they can lower the Social Security tax on either choice."),
        ("Top federal income tax bracket", "The rate on your last dollar of taxable income. The estimate applies it to the change in taxable income each choice causes; it does not compute your whole return."),
        ("Taxable income above the threshold", "Tick it if your taxable income is above this level. The estimate keeps the full 20% deduction and warns you, because the limits above it depend on facts this page does not ask for."),
    ]
    how = ('<section class="panel" aria-labelledby="howH"><h2 id="howH">How each field works</h2><dl class="fields">'
           + "".join(f"<dt>{E(a)}</dt><dd>{E(b)}</dd>" for a, b in fields) + "</dl></section>")
    srcs = "".join(f'<li><a href="{E(s["url"])}">{E(s["title"])}</a>: {E(s["what"])}</li>' for s in f["sources"])
    more = f"""
<section class="panel">
<h2>What this estimate covers</h2>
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
<details id="sources"><summary>Figures used ({f['year']}, checked {pretty(f['asOf'])})</summary>
<ul>{srcs}</ul></details>
<p class="fine">An estimate for planning, not tax advice. Whether to elect, and the right salary, are decisions to make with your CPA on your actual numbers.</p>
</section>"""
    head = ('<div class="crumb"><a href="/">Resources</a> › S corporation estimator</div>'
            f'<h1>Would an S corporation lower your taxes?</h1><p class="dek">Compare a year as a sole proprietor with the same year as an S corporation, using {f["year"]} federal figures. Nothing you enter leaves this page.</p>'
            + stamp(f["asOf"], f'{f["year"]} IRS, SSA and Florida figures'))
    body = (f'<div class="w"><div class="ahead">{head}</div><noscript><p class="panel">The estimate needs JavaScript. Call us at {E(CFG["phone"])} and we will run it with you.</p></noscript>'
            f'<div class="layout calc">{form}{result}</div>{how}{more}</div>{bar}')
    extra = f'<script type="application/json" id="fig">{json.dumps(f, separators=(",", ":"), ensure_ascii=True)}</script>\n'
    return page("/s-corporation-estimator/", f"S corporation election estimator, {f['year']} | Liberty Tax Advisors",
                "Estimate whether electing S corporation status would lower your federal taxes, and how much the added costs can be before it stops paying off.",
                body, scripts=["/assets/js/scorp.js"], extra_head=extra)


# ---------------------------------------------------------------- guides (D237 as amended Dec 10, 2026)
# Plain English articles on a federal or Florida tax topic that stays true for a year or more. Content lives in
# src/data/guides.json as headings, paragraphs and lists (no HTML), each guide with its official sources and the
# principal's review date. Gate rule 11 holds the rules.

def guide_tag(g):
    return g.get("quoteTag") or "guide-" + g["slug"]


def guide_stamp(g):
    # A guide is built only once the principal has reviewed it against its sources, so its stamp names him.
    return (f'<p class="stamp byline"><span class="av" aria-hidden="true">ST</span><span>Reviewed by '
            f'<a href="/#credentials">{E(CFG["reviewer"])}</a> · Updated {short(g["updated"])} · <a href="#sources">Sources</a></span></p>')


def guide_page(g):
    secs = g["sections"]
    toc = [(f"s{i}", s["h"]) for i, s in enumerate(secs, 1)] + [("help", "How we help"), ("sources", "Sources")]
    glance = (f'<section class="panel glance" aria-label="At a glance"><h2 class="k">Who it is for</h2><p>{E(g["audience"])}</p></section>')
    toc_html = '<nav class="panel toc" aria-label="On this page"><h2 class="k">On this page</h2>' + "".join(f'<a href="#{a}">{E(t)}</a>' for a, t in toc) + "</nav>"
    parts = []
    for i, s in enumerate(secs, 1):
        h = f'<h2 id="s{i}">{E(s["h"])}</h2>' + "".join(f"<p>{E(x)}</p>" for x in s.get("p", []))
        if s.get("list"):
            h += '<ul class="glist">' + "".join(f"<li>{E(x)}</li>" for x in s["list"]) + "</ul>"
        parts.append(h)
    parts.append(f'<section class="help" id="help" aria-labelledby="helpH"><div><h2 id="helpH">How we help</h2>'
                 f'<p>We prepare individual and business returns, with your fee and a list of the documents your return needs before you engage us.</p></div>'
                 f'<div class="btns"><a class="btn p" href="{E(quote_link(guide_tag(g)))}">Get a quote</a><a class="btn g" href="tel:{CFG["tel"]}">Call {E(CFG["phone"])}</a></div></section>')
    src = "".join(f'<li>{src_link(x)}{", " + E(x["cite"]) if x.get("cite") else ""}</li>' for x in g["sources"])
    parts.append(f'<section class="src" id="sources"><h2>Sources</h2><ul>{src}</ul><p>Checked against these sources by {E(CFG["reviewer"])} on {pretty(g["reviewed"])}. '
                 'General information, not advice for your situation; the law and IRS instructions control if anything here differs.</p></section>')
    head = (f'<div class="crumb"><a href="/">Resources</a> › <a href="/guides/">Guides</a> › {E(g["title"])}</div>'
            f'<h1>{E(g["title"])}</h1><p class="dek">{E(g["summary"])}</p>' + guide_stamp(g))
    body = (f'<div class="w article"><div class="ahead">{head}</div><aside class="side">{glance}{toc_html}</aside>'
            f'<div class="acontent">{"".join(parts)}</div></div>')
    return page(f"/guides/{g['slug']}/", f"{g['title']} | Liberty Tax Advisors", g["summary"], body)


def guide_card(g):
    return (f'<a class="tile" href="/guides/{g["slug"]}/"><span class="cat">{E(g["audience"])}</span><h3>{E(g["title"])}</h3>'
            f'<p>{E(g["summary"])}</p><span class="go">Read the guide →</span></a>')


def guides_index():
    gs = current_guides()
    head = ('<div class="crumb"><a href="/">Resources</a> › Guides</div><h1>Tax guides</h1>'
            '<p class="dek">Plain English guides to federal and Florida tax topics, each checked against the IRS or Florida source it cites.</p>'
            + f'<p class="stamp byline"><span class="av" aria-hidden="true">ST</span><span>Reviewed by <a href="/#credentials">{E(CFG["reviewer"])}</a> · '
              f'Updated {short(max(g["updated"] for g in gs))} · Each guide lists its sources</span></p>')
    body = f'<div class="w"><div class="ahead">{head}</div><div class="grid3">{"".join(guide_card(g) for g in gs)}</div></div>'
    return page("/guides/", "Tax guides | Liberty Tax Advisors",
                "Plain English guides to federal and Florida tax topics from Liberty Tax Advisors, a Naples, Florida CPA firm.", body)


def guides_section():
    """The hub's Guides section: the three newest reviewed guides; hidden when there are none."""
    gs = current_guides()
    if not gs:
        return ""
    more = f'<p class="more"><a href="/guides/">All {len(gs)} guides →</a></p>' if len(gs) > 3 else ""
    return (f'<section class="tools guides" aria-labelledby="guH"><h2 id="guH">Guides</h2><div class="grid3">'
            + "".join(guide_card(g) for g in gs[:3]) + f"</div>{more}</section>")


# ---------------------------------------------------------------- hub

def guide_link():
    g = UPDATES.get("guide")
    if not g:
        return ""
    return f'<p class="guide"><a href="{E(g["url"])}" rel="noopener">{E(g["title"])} ↗</a></p>'


def updates_box():
    """Tax updates box (TX115 (f)). Only reviewed items; each hides itself 120 days after its review
    (updates.js), and the box hides when none is current. Nothing here depends on the build date."""
    items = current_updates()
    if not items:
        return ""
    def expires(u):
        return (datetime.date.fromisoformat(u["reviewed"]) + datetime.timedelta(days=UPDATES["maxAgeDays"])).isoformat()
    def d(u):
        t = datetime.date.fromisoformat(u["reviewed"])
        return f'<span class="d" aria-hidden="true">{t.strftime("%b").upper()}<br>{t.day}</span>'
    lis = "".join(
        f'<li class="upd" data-expires="{expires(u)}">{d(u)}<div><h3>{E(u["title"])}</h3><p class="who">{E(u["who"])}</p><p>{E(u["text"])}</p>'
        f'<p class="fine">Source: {src_link(u["source"])}. Reviewed by {E(CFG["reviewer"])}, {pretty(u["reviewed"])}.</p></div></li>'
        for u in items)
    return (f'<section class="panel updates" id="updates" aria-labelledby="updH"><h2 id="updH">Latest tax updates</h2>'
            f'<p class="fine">Recent federal and Florida changes and who they affect, each checked against its source. General information, not advice for your situation.</p>'
            f'<ul class="ulist">{lis}</ul>{guide_link()}</section>')


# ---------------------------------------------------------------- tax bracket card (hub hero, Dec 10, 2026)

STATUS_NAMES = [("single", "Single"), ("mfj", "Married, jointly"), ("hoh", "Head of household"), ("mfs", "Married, separately")]
STATUS_WORDS = {"single": "a single filer", "mfj": "married couples filing jointly", "hoh": "a head of household", "mfs": "married people filing separately"}


def bracket_years():
    """Each year's rates, bracket starts and standard deductions for the card. 2027 is read from
    pros.json (Rev. Proc. 2026-35), so those figures live in one place."""
    out = {}
    for y, d in BRACKETS["years"].items():
        if d.get("from") == "pros":
            fg = PROS["figures"]
            col = {"mfj": 1, "hoh": 2, "single": 3, "mfs": 4}
            rows = fg["brackets"]["rows"]
            std_t = next(t for t in fg["tables"] if t["title"] == "Standard deduction")
            names = {"Married filing jointly and surviving spouses": "mfj", "Head of household": "hoh", "Single": "single", "Married filing separately": "mfs"}
            out[y] = {"label": d["label"], "rates": [int(r[0].rstrip("%")) / 100 for r in rows],
                      "starts": {k: [r[c] for r in rows] for k, c in col.items()},
                      "standard": {names[n]: v for n, v in std_t["rows"] if n in names},
                      "source": {"title": "Rev. Proc. 2026-35", "url": fg["pdf"], "cite": f'{fg["brackets"]["cite"]}, and {std_t["cite"]}', "opened": fg["opened"]}}
        else:
            out[y] = {k: d[k] for k in ("label", "rates", "starts", "standard", "source")}
    return dict(sorted(out.items()))


def bracket_tax(year, status, x):
    starts, rates = year["starts"][status], year["rates"]
    parts = []
    for i, r in enumerate(rates):
        lo = starts[i]
        hi = starts[i + 1] if i + 1 < len(starts) else float("inf")
        amt = min(x, hi) - lo
        if amt <= 0:
            break
        parts.append((r, amt))
    return parts


def bracket_card():
    """Static first view for single, $60,000, the default year; hub.js redraws it as the visitor
    changes the year, status or income. Same arithmetic as src/assets/js/brackets-calc.js."""
    Y = bracket_years(); d = str(BRACKETS["default"]); yr = Y[d]; x = 60000
    parts = bracket_tax(yr, "single", x)
    tax = sum(r * a for r, a in parts); top = parts[-1][0]
    nxt = len(parts)
    room = yr["starts"]["single"][nxt] - x
    def m(v): return "$" + format(round(v), ",")
    def p(r): return f"{r * 100:.0f}%"
    bar = "".join(f'<span class="b{i}" style="width:{a / x * 100:.2f}%">{p(r) if a / x >= 0.09 else ""}</span>' for i, (r, a) in enumerate(parts))
    words = ["first"] + ["next"] * (len(parts) - 2) + (["last"] if len(parts) > 1 else [])
    bands = "".join(f'<li><span><b>{p(r)}</b> on the {w} {m(a)}</span><span>{m(r * a)}</span></li>' for (r, a), w in zip(parts, words))
    bands += f'<li class="nx">{m(room)} more before the {p(yr["rates"][nxt])} bracket</li>'
    yrbtns = "".join(f'<button type="button" data-y="{y}" aria-pressed="{"true" if y == d else "false"}">{y}</button>' for y in Y)
    chips = "".join(f'<label><input type="radio" name="bstatus" value="{v}"{" checked" if v == "single" else ""}> {E(t)}</label>' for v, t in STATUS_NAMES)
    srcs = "; ".join(f'<a href="{E(v["source"]["url"])}">{E(v["source"]["title"])}</a>, {E(v["source"]["cite"])} ({y})' for y, v in Y.items())
    note = (f'Only the dollars above each line are taxed at the higher rate. Taxable income is income after deductions; '
            f'the {d} standard deduction for {STATUS_WORDS["single"]} is {m(yr["standard"]["single"])}. '
            'Ordinary income only: long term gains, qualified dividends and credits are not counted.')
    return f"""<div class="widget panel brk" aria-labelledby="bH">
    <div class="wh"><h2 id="bH">How your tax bracket works</h2><div class="yr" role="group" aria-label="Tax year">{yrbtns}</div></div>
    <p class="fine yrnote" id="bYr">{d}: {E(yr["label"])}.</p>
    <fieldset class="chips"><legend class="sr">Filing status</legend>{chips}</fieldset>
    <div class="lbl"><label for="bInc">Taxable income</label><div class="money"><span aria-hidden="true">$</span><input id="bInc" inputmode="decimal" autocomplete="off" value="60,000"></div></div>
    <input class="range" type="range" id="bRange" min="0" max="400000" step="1000" value="{x}" aria-label="Taxable income slider" tabindex="-1">
    <div class="out" aria-live="polite"><span class="k2">Top bracket</span><div class="n" id="bTop">{p(top)} <small>on your last dollar</small></div><small id="bEff">Effective rate {tax / x * 100:.1f}% · tax at these rates about {m(tax)}, before credits</small></div>
    <div class="bar" id="bBar" aria-hidden="true">{bar}</div>
    <ol class="bands" id="bBands">{bands}</ol>
    <p class="fine" id="bNote">{note}</p>
    <div class="btns"><a class="btn p" href="{E(quote_link("hub-brackets"))}">Get my upfront quote</a></div>
    <a class="more" href="/s-corporation-estimator/">Own a business? Try the S corporation estimator →</a>
    <p class="fine src2">Sources: {srcs}. Not an estimate of your return; nothing you enter leaves this page.</p>
  </div>"""


def home_page(ns):
    idx = [[" ".join([n["code"], n.get("alias", ""), n["slug"]]).lower().replace("-", "").replace(" ", ""), n["slug"], n["code"].lower()] for n in ns]
    pop = [n for n in ns if n["slug"] in ("cp2000", "cp14", "cp501", "lt11-letter-1058")]
    pop.sort(key=lambda n: ["cp2000", "cp14", "cp501", "lt11-letter-1058"].index(n["slug"]))
    hero = f"""<section class="hero"><div class="w">
  <div class="hl">
    <p class="byline stamp"><span class="av" aria-hidden="true">{by_line()[0]}</span><span>{by_line()[1]} · Updated {short(CFG["hubReviewed"])}</span><span class="badge">Sourced and dated</span></p>
    <h1>Clear tax answers, from a CPA.</h1>
    <p class="lead">Look up an IRS letter, see how the tax brackets apply to your income, or get your fee and document list before you engage us.</p>
    <div class="search hsearch">{ICON["search"]}<label class="sr" for="hfind">IRS notice number</label><input id="hfind" type="search" autocomplete="off" spellcheck="false" placeholder="Notice number"><button type="button" class="btn p" id="hgo">Look up</button></div>
    <p class="pop">Popular: {" ".join(f'<a href="/irs-notices/{n["slug"]}/">{E(n["code"])}</a>' for n in pop)}</p>
  </div>
  {bracket_card()}
</div></section>"""
    tiles = [
        (quote_link("hub-quote"), "doc", "Your return", "Upfront quote and document checklist", "See your fee before you engage us, with the documents your return needs.", "Get my quote →"),
        ("/irs-notices/", "mail", "IRS letters", "IRS notice lookup", f"{len(ns)} notices by urgency: what each means, the deadline and what to do.", "Look up a notice →"),
        ("/s-corporation-estimator/", "chart", "Business owners", "S corporation estimator", f"The {FIG['year']} federal difference and your break even, line by line.", "Run the estimate →"),
    ]
    tiles_html = ('<section class="tools" aria-labelledby="toolsH"><h2 id="toolsH">Tools</h2><div class="grid3">'
                  + "".join(f'<a class="tile" href="{E(h)}"><span class="ic">{ICON[i]}</span><span class="cat">{E(c)}</span><h3>{E(t)}</h3><p>{E(d)}</p><span class="go">{E(g)}</span></a>'
                            for h, i, c, t, d, g in tiles) + "</div></section>")
    creds = " · ".join(E(c) for c in CFG["credentials"])
    trust = (f'<section class="trust" id="credentials" aria-labelledby="crH"><span class="av big" aria-hidden="true">{by_line()[0]}</span><div>'
             f'<h2 id="crH">{("Every page is reviewed by " + E(CFG["reviewer"])) if CFG.get("principalReview") else "From a Florida CPA firm led by " + E(CFG["reviewer"])}</h2><p>{creds}.</p>'
             f'<p class="fine">Each page names the IRS or Florida source it was checked against, and the date. Licenses can be confirmed on the Florida Department of Business and Professional Regulation license search.</p></div></section>')
    fl = CFG["florida"]
    flsrc = "; ".join(src_link(x) for x in fl["sources"])
    florida = (f'<section class="panel" aria-labelledby="flH"><h2 id="flH">Living in Florida</h2><p>{E(fl["text"])}</p>'
               f'<p class="fine">Sources: {flsrc}.</p></section>')
    lower = f'<div class="lower">{updates_box()}{florida}</div>'
    body = hero + f'<div class="w">{tiles_html}{guides_section()}{trust}{lower}</div>'
    brk = {"default": str(BRACKETS["default"]), "years": bracket_years()}
    extra = (f'<script type="application/json" id="brk">{json.dumps(brk, separators=(",", ":"), ensure_ascii=True)}</script>\n'
             f'<script type="application/json" id="nidx">{json.dumps(idx, separators=(",", ":"))}</script>\n')
    return page("/", "Resources | Liberty Tax Advisors",
                "Tax resources from Liberty Tax Advisors, a Naples, Florida CPA firm: tax updates, guides and free tools, including your upfront quote, an IRS notice lookup and a tax bracket card.",
                body, scripts=["/assets/js/hub.js", "/assets/js/updates.js"], extra_head=extra)


# ---------------------------------------------------------------- professionals section (/pros/)
# /pros/ is a public page, For tax professionals, with the Sign in button (D249 as amended Dec 10, 2026);
# it carries no partner program wording until Liberty HQ approves it (config pros.partnerWording) and is
# linked only from the footer. Everything below it (/pros/tools/ and the tool pages) is locked by the login
# check in netlify/edge-functions/pros-auth.js. Every /pros/ page is noindex (gate rule 10).

PROS = json.loads((SRC / "data" / "pros.json").read_text())
GROUPS = {"ind": "Individuals", "ptr": "Partnerships", "scorp": "S corporations", "ccorp": "C corporations",
          "emp": "Employers", "info": "Information returns"}


def pro_stamp(src_date):
    r = CFG["pros"]["reviewed"]
    who = (f'Reviewed by <a href="/#credentials">{E(CFG["reviewer"])}</a> · Updated {short(r)}' if r
           else f'Draft for CPA review · Sources opened {short(src_date)}')
    return (f'<p class="stamp byline"><span class="av" aria-hidden="true">ST</span><span>{who} · '
            f'<a href="#sources">Sources</a></span></p>')


def money(n):
    return "$0" if n == 0 else f"${n:,}"


def pro_sources(block, extra=""):
    return (f'<details class="panel src" id="sources" open><summary><h2>Sources</h2></summary><ul>'
            f'<li>{src_link(block["source"])}; <a href="{E(block["pdf"])}">PDF</a>. Opened {pretty(block["opened"])}.</li>{extra}</ul>'
            + "".join(f"<p class=\"fine\">{E(n)}</p>" for n in block["notes"]) + "</details>")


def pros_home():
    dd, fg = PROS["dueDates"], PROS["figures"]
    tiles = [
        ("/pros/due-dates-2027/", "2027 due dates", f"Key federal filing and payment dates for calendar year filers in {dd['year']}, filtered by return type, with extended dates and a calendar file to import."),
        ("/pros/key-figures-2027/", "2027 key figures", "Rate brackets, standard deduction, capital gains, AMT, QBI, section 179 and estate and gift amounts, each with its Rev. Proc. 2026-35 section."),
        ("/irs-notices/", "IRS notice lookup", "What each common CP and LT notice means and its response window. Useful when a client forwards a letter."),
        ("/s-corporation-estimator/", "S corporation estimator", "Break even between Schedule C and an S corporation salary, line by line, for client conversations."),
    ]
    if program_live():
        tiles.append(("/pros/notes/", "Practitioner notes", "What each reviewed Tax updates item and guide changes for preparers."))
    cards = "".join(f'<a class="tile" href="{h}"><h2>{E(t)}</h2><p>{E(x)}</p><span class="more">Open →</span></a>' for h, t, x in tiles)
    body = f"""<div class="w">
<div class="ahead"><p class="crumb">Tax professionals</p><h1>Tools for tax professionals</h1>
<p class="lead">Quick references for preparers and accountants, each figure tied to the IRS source it comes from.</p>
{pro_stamp(fg["opened"])}</div>
<div class="grid3 pros4">{cards}</div>
<section class="panel"><h2>Coming next</h2><p>The 2025 tax law by topic: what changed, when it takes effect and the IRS guidance for each provision.</p>
<p class="fine">General reference only. Confirm each figure against the cited source before you rely on it for a client.</p></section>
</div>"""
    return page("/pros/tools/", "Tools for tax professionals | Liberty Tax Advisors", "Due dates and key figures for tax professionals.", body, pro=True)


def program_live():
    return bool(CFG["pros"].get("programLive"))


def program_lines():
    """The D253 copy as its 19 approved lines, in page order. Gate rule 12 hashes these against D253."""
    P = PROGRAM
    lines = [P["title"], P["lead"]]
    for sec in P["sections"]:
        lines.append(sec["h"])
        lines += sec.get("bullets", [])
        if sec.get("p"):
            lines.append(sec["p"])
    lines.append(f'[{P["introduction"]["button"]}] {P["introduction"]["text"]}')
    lines.append(f'[{P["signIn"]}]')
    lines.append(P["closing"])
    return lines


def program_page():
    """The Liberty Alliance Program page (D253), shown at /pros/ only while pros.programLive is true. Every
    visible line in its main content is approved copy, marked data-copy in page order; nothing else is added."""
    P = PROGRAM
    n = iter(range(1, 100))
    parts = [f'<div class="ahead"><h1 data-copy="{next(n)}">{E(P["title"])}</h1><p class="lead" data-copy="{next(n)}">{E(P["lead"])}</p></div>']
    for i, sec in enumerate(P["sections"], 1):
        h = f'<section class="panel prog" aria-labelledby="pg{i}"><h2 id="pg{i}" data-copy="{next(n)}">{E(sec["h"])}</h2>'
        if sec.get("bullets"):
            h += "<ul>" + "".join(f'<li data-copy="{next(n)}">{E(b)}</li>' for b in sec["bullets"]) + "</ul>"
        if sec.get("p"):
            h += f'<p data-copy="{next(n)}">{E(sec["p"])}</p>'
        parts.append(h + "</section>")
    intro = P["introduction"]
    mail = "mailto:" + intro["email"] + "?subject=" + urllib.parse.quote(intro["subject"])
    text = E(intro["text"]).replace(E(intro["email"]), f'<a href="{mail}">{E(intro["email"])}</a>', 1)
    text = text.replace(E(CFG["phone"]), f'<a href="tel:{CFG["tel"]}">{E(CFG["phone"])}</a>', 1)
    parts.append(f'<section class="panel signin" aria-labelledby="pgJ">'
                 f'<p data-copy="{next(n)}"><a class="btn p" id="pgJ" data-btn href="{mail}">{E(intro["button"])}</a> <span>{text}</span></p>'
                 f'<p data-copy="{next(n)}"><a class="btn g" data-btn href="/pros/tools/">{LOCK}{E(P["signIn"])}</a></p></section>')
    parts.append(f'<p class="stamp byline fine" data-copy="{next(n)}">{E(P["closing"])}</p>')
    body = f'<div class="w narrow">{"".join(parts)}</div>'
    return page("/pros/", f'{P["title"]} | Liberty Tax Advisors', P["lead"], body, noindex=True, current=None)


def current_notes():
    """Practitioner notes the principal has reviewed (D253 item 5), newest first."""
    return sorted([x for x in NOTES["notes"] if x.get("reviewed")], key=lambda x: (x["reviewed"], x["id"]), reverse=True)


def note_target(ref):
    kind, _, key = ref.partition(":")
    if kind == "update":
        return next((u for u in UPDATES["items"] if u.get("id") == key and u.get("reviewed")), None)
    if kind == "guide":
        return next((g for g in GUIDES["guides"] if g.get("slug") == key and g.get("reviewed")), None)
    return None


def notes_page():
    ns = current_notes()
    items = []
    for x in ns:
        t = note_target(x["for"])
        link = (f'/guides/{t["slug"]}/' if x["for"].startswith("guide:") else "/#updates") if t else "/"
        items.append(f'<article class="panel note" id="{E(x["id"])}"><h2>{E(x["title"])}</h2>'
                     f'<p class="fine">For <a href="{link}">{E(t["title"] if t else x["for"])}</a> · Reviewed {short(x["reviewed"])}</p>'
                     + "".join(f"<p>{E(b)}</p>" for b in x["body"]) + "</article>")
    inner = "".join(items) or ('<section class="panel"><p>No notes yet. Each note covers what a reviewed Tax updates item '
                               'or guide changes for preparers, and is reviewed with that item.</p></section>')
    body = (f'<div class="w narrow"><div class="ahead"><p class="crumb"><a href="/pros/tools/">Tax professionals</a> › Practitioner notes</p>'
            f'<h1>Practitioner notes</h1><p class="lead">What each reviewed Tax updates item and guide changes for preparers.</p>'
            f'<p class="stamp byline"><span class="av" aria-hidden="true">{"ST" if ns else "LT"}</span><span>'
            + (f'Reviewed by {E(CFG["reviewer"])} · Updated {short(ns[0]["reviewed"])}' if ns else "Liberty Tax Advisors")
            + f'</span></p></div>{inner}</div>')
    return page("/pros/notes/", "Practitioner notes | Liberty Tax Advisors", "Practitioner notes for tax professionals.", body, pro=True)


def pros_landing():
    if program_live():
        return program_page()
    dd, fg = PROS["dueDates"], PROS["figures"]
    body = f"""<div class="w narrow">
<div class="ahead"><p class="crumb">Tax professionals</p><h1>For tax professionals</h1>
<p class="lead">Reference tools for tax professionals who work with Liberty Tax Advisors, each figure tied to the IRS source it comes from.</p>
<p class="stamp byline"><span class="av" aria-hidden="true">LT</span><span>Liberty Tax Advisors · Updated {short(CFG["pros"]["landingUpdated"])}</span></p></div>
<section class="panel signin" aria-labelledby="inH"><h2 id="inH">Inside</h2>
<ul><li>{dd["year"]} federal due dates for calendar year filers, by return type, with extended dates and a calendar file</li>
<li>{fg["year"]} key figures from Rev. Proc. 2026-35, each with its section</li></ul>
<div class="btns"><a class="btn p" href="/pros/tools/">{LOCK}Sign in</a></div>
<p class="fine">Use the login Liberty Tax Advisors gave you; your browser asks for it. Logins are given one per person.</p></section>
<p class="fine">Looking for help with your own taxes? See our <a href="/">resources</a> or call <a href="tel:{CFG["tel"]}">{E(CFG["phone"])}</a>.</p>
</div>"""
    return page("/pros/", "For tax professionals | Liberty Tax Advisors",
                "Reference tools for tax professionals who work with Liberty Tax Advisors. Sign in required.", body, noindex=True, current=None)


def due_dates_page():
    dd = PROS["dueDates"]
    chips = "".join(f'<label><input type="checkbox" value="{k}" checked> {E(v)}</label>' for k, v in GROUPS.items())
    rows = []
    for i in dd["items"]:
        d = datetime.date.fromisoformat(i["date"])
        ext = f'{short(i["ext"])}<br><small>{E(i.get("extNote", ""))}</small>' if i.get("ext") else ""
        rows.append(f'<tr data-g="{" ".join(i["g"])}" data-d="{i["date"]}"><td class="dt"><b>{d.strftime("%b")} {d.day}</b><br><small>{d.strftime("%a")}</small></td>'
                    f'<td><span class="who">{E(", ".join(GROUPS[g] for g in i["g"]))}</span><br><b>{E(i["form"])}</b><br>{E(i["what"])}</td><td>{ext}</td></tr>')
    body = f"""<div class="w">
<div class="ahead"><p class="crumb"><a href="/pros/tools/">Tax professionals</a> › Due dates</p><h1>{dd["year"]} federal due dates</h1>
<p class="lead">Calendar year filers, as the IRS publishes them in Publication 509 for {dd["year"]}.</p>
{pro_stamp(dd["opened"])}</div>
<section class="panel"><fieldset class="chips" id="groups"><legend class="lbl">Show</legend>{chips}</fieldset>
<p class="fine"><label><input type="checkbox" id="upcoming"> Hide dates that have passed</label> · <a href="/pros/due-dates-2027/liberty-due-dates-2027.ics" download>Download calendar file (.ics)</a></p>
<div class="tblwrap"><table class="dd" id="dd"><thead><tr><th>Date</th><th>What is due</th><th>Extended date</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p class="fine" id="ddEmpty" hidden>Nothing to show for this selection.</p></section>
{pro_sources(dd)}
</div>"""
    return page("/pros/due-dates-2027/", f"{dd['year']} federal due dates | Liberty Tax Advisors", "Federal due dates for calendar year filers.", body,
                scripts=["/assets/js/pros-dates.js"], pro=True)


def ics():
    dd = PROS["dueDates"]
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Liberty Tax Advisors//Due dates//EN", "CALSCALE:GREGORIAN",
           f"X-WR-CALNAME:Federal due dates {dd['year']} (Liberty Tax Advisors)"]
    def esc(s):
        return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    for n, i in enumerate(dd["items"]):
        d = datetime.date.fromisoformat(i["date"])
        nxt = d + datetime.timedelta(days=1)
        desc = i["what"] + (f". Extended date {short(i['ext'])} {i.get('extNote', '')}".rstrip() if i.get("ext") else "") + f". Source: {dd['source']['title']}."
        out += ["BEGIN:VEVENT", f"UID:{i['date']}-{n}@tools.libertytaxcpas.com", f"DTSTAMP:{dd['opened'].replace('-', '')}T000000Z",
                f"DTSTART;VALUE=DATE:{d.strftime('%Y%m%d')}", f"DTEND;VALUE=DATE:{nxt.strftime('%Y%m%d')}",
                f"SUMMARY:{esc(i['form'] + ': ' + ', '.join(GROUPS[g] for g in i['g']))}", f"DESCRIPTION:{esc(desc)}", "TRANSP:TRANSPARENT", "END:VEVENT"]
    out.append("END:VCALENDAR")
    return "\r\n".join(out) + "\r\n"


def figures_page():
    fg = PROS["figures"]
    br = fg["brackets"]
    head = "".join(f"<th>{E(s)}</th>" for s in br["statuses"])
    brows = "".join(f'<tr><th scope="row">{r[0]}</th>' + "".join(f"<td>{'$0' if v == 0 else 'Over ' + money(v)}</td>" for v in r[1:]) + "</tr>" for r in br["rows"])
    sec = [f'<section class="panel fig"><h2>Tax rate brackets <small>{E(br["cite"])}</small></h2><p class="fine">Taxable income where each rate begins.</p>'
           f'<div class="tblwrap"><table><thead><tr><th>Rate</th>{head}</tr></thead><tbody>{brows}</tbody></table></div></section>']
    for t in fg["tables"]:
        cols = t.get("cols", ["Amount"])
        th = "".join(f"<th>{E(c)}</th>" for c in cols)
        rows = "".join(f'<tr><th scope="row">{E(r[0])}</th>' + "".join(f"<td>{money(v)}</td>" for v in r[1:]) + "</tr>" for r in t["rows"])
        foot = f'<p class="fine">{E(t["foot"])}</p>' if t.get("foot") else ""
        sec.append(f'<section class="panel fig"><h2>{E(t["title"])} <small>{E(t["cite"])}</small></h2><div class="tblwrap"><table><thead><tr><th></th>{th}</tr></thead><tbody>{rows}</tbody></table></div>{foot}</section>')
    body = f"""<div class="w">
<div class="ahead"><p class="crumb"><a href="/pros/tools/">Tax professionals</a> › Key figures</p><h1>{fg["year"]} key figures</h1>
<p class="lead">Inflation adjusted amounts for {fg["year"]} from Rev. Proc. 2026-35, with the section for each.</p>
{pro_stamp(fg["opened"])}</div>
<div class="figs">{"".join(sec)}</div>
{pro_sources(fg)}
</div>"""
    return page("/pros/key-figures-2027/", f"{fg['year']} key tax figures | Liberty Tax Advisors", "Inflation adjusted tax figures with sources.", body, pro=True)


def not_found():
    body = ('<div class="w narrow"><div class="ahead"><h1>Page not found</h1></div><section class="panel"><p>That page is not here. Try the <a href="/irs-notices/">IRS notice lookup</a>, '
            'the <a href="/s-corporation-estimator/">S corporation estimator</a> or <a href="/">Resources</a>.</p></section></div>')
    return page("/404.html", "Page not found | Liberty Tax Advisors", "Page not found.", body)


AI_TRAINING = ["GPTBot", "ClaudeBot", "Google-Extended", "Applebot-Extended", "CCBot", "Meta-ExternalAgent", "__usage_ai-training"]

HEADERS = """/*
  Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data:; connect-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'self'; object-src 'none'; frame-ancestors 'none'
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), interest-cohort=()
"""

PRO_HEADERS = """/pros/*
  X-Robots-Tag: noindex, nofollow
  Cache-Control: private, no-store
"""


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets" / "js").mkdir(parents=True)
    (OUT / "fonts").mkdir()
    for f in sorted((SRC / "assets" / "fonts").iterdir()):
        shutil.copyfile(f, OUT / "fonts" / f.name)
    for name in ("site.css", "logo.png", "shield.png"):
        shutil.copyfile(SRC / "assets" / name, OUT / "assets" / name)
    for f in sorted((SRC / "assets" / "js").iterdir()):
        shutil.copyfile(f, OUT / "assets" / "js" / f.name)

    ns = NOTICES["notices"]
    by_slug = {n["slug"]: n for n in ns}
    pages = {"index.html": home_page(ns), "irs-notices/index.html": notices_index(ns),
             "s-corporation-estimator/index.html": scorp_page(), "404.html": not_found()}
    for n in ns:
        pages[f"irs-notices/{n['slug']}/index.html"] = notice_page(n, by_slug)
    gs = current_guides()
    if gs:
        pages["guides/index.html"] = guides_index()
        for g in gs:
            pages[f"guides/{g['slug']}/index.html"] = guide_page(g)
    pages["pros/index.html"] = pros_landing()
    if program_live():
        pages["pros/notes/index.html"] = notes_page()
    pages["pros/tools/index.html"] = pros_home()
    pages["pros/due-dates-2027/index.html"] = due_dates_page()
    pages["pros/key-figures-2027/index.html"] = figures_page()
    for rel, text in pages.items():
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    (OUT / "pros" / "due-dates-2027" / "liberty-due-dates-2027.ics").write_bytes(ics().encode())

    urls = ["/", "/irs-notices/", "/s-corporation-estimator/"] + [f"/irs-notices/{n['slug']}/" for n in ns]
    if gs:
        urls += ["/guides/"] + [f"/guides/{g['slug']}/" for g in gs]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "".join(f"  <url><loc>{CFG['site']}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    if CFG["launched"]:
        # No AI training on the firm's sites (principal, Dec 9, 2026); search and answer crawlers stay allowed.
        ai = "".join(f"User-agent: {b}\nDisallow: /\n\n" for b in AI_TRAINING)
        (OUT / "robots.txt").write_text(f"{ai}User-agent: *\nDisallow: /pros/\nAllow: /\n\nSitemap: {CFG['site']}/sitemap.xml\n")
        (OUT / "_headers").write_text(HEADERS + PRO_HEADERS)
    else:
        (OUT / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
        (OUT / "_headers").write_text(HEADERS + "  X-Robots-Tag: noindex, nofollow\n" + PRO_HEADERS)
    print(f"built {len(pages)} pages into {OUT} (launched: {CFG['launched']})")


if __name__ == "__main__":
    build()

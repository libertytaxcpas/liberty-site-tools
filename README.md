# Liberty Resources

Resources for Liberty Tax Advisors LLC clients at **tools.libertytaxcpas.com**, reached from Resources in the main site's menu: tax updates, guides and free tools (the IRS notice lookup, the tax bracket card and the S corporation estimator), plus the For tax professionals section. Public repository with no client data; the principal approves every release.

This repository holds code and public content only. It never holds client data, SSNs, account numbers, credentials or tax documents. The pages collect nothing: no form sends data, no analytics, no cookies, no external scripts. The estimator runs entirely in the visitor's browser.

## What is where

| Path | What it is |
|---|---|
| `site/` | Exactly what is live. Built by `tools/build.py`; never edited by hand. |
| `src/config.json` | Site address, firm contact lines, links, and `launched` (see Launch). |
| `src/data/notices.json` | Every IRS notice page: plain English text, urgency, sources, and the date it was last checked. |
| `src/data/scorp.json` | Every figure the estimator uses, for one tax year, with the source of each. |
| `src/data/updates.json` | The hub's Tax updates box: at most five items, each shown once `reviewed` is set and hidden 120 days later. |
| `src/data/guides.json` | Guides: plain English articles, each built at `/guides/<slug>/` only once `reviewed` holds the principal's review date. Rules in the file and in gate rule 11; `_example` shows the format. |
| `src/data/brackets.json` | The hub's tax bracket card: the 2026 rate tables and standard deductions (Rev. Proc. 2025-32), the default year, and 2027 read from `src/data/pros.json` (Rev. Proc. 2026-35). Arithmetic in `src/assets/js/brackets-calc.js`, tested by `tools/test_brackets.mjs`. |
| `src/assets/` | Styles, logo, self hosted fonts (SIL Open Font License files included), and scripts: `scorp-calc.js` (the arithmetic), `scorp.js` (the form), `notices.js` (the finder). |
| `tools/build.py` | Builds `site/` from `src/`. Deterministic. |
| `tools/gate.py` | Deploy gate: `site/` is the build of `src/`, estimator tests pass, content dates are current, nothing collects data. |
| `tools/test_scorp.mjs` | Estimator tests against hand-worked cases. |
| `tools/check_site.py` | Every page in headless Chrome at phone and desktop widths: errors, security policy, layout, accessibility basics, the estimator and the finder. |

## How a change goes live

1. A branch and a pull request. Change `src/`, run `python3 tools/build.py`, commit `src/` and `site/` together.
2. GitHub runs **Site tools checks** (`tools/gate.py`, then `tools/check_site.py`).
3. The principal reviews the change and the checks and clicks **Merge**. That click is the release approval. Do not merge on red.
4. Netlify runs the gate again and publishes `site/`. If the gate fails, nothing publishes and the current site stays live.

Rollback: Netlify, Deploys, the last good deploy, Publish deploy. Then revert the pull request so main matches what is live.

Nothing client facing changes from January 1 to April 15 (S6).

## Launch (target December 22, 2026; hard stop December 31, else April 16, 2027)

Launched Dec 10, 2026 on the principal's go (`launched` true). Before launch, `launched` was `false`: every page carries `noindex`, `robots.txt` disallows everything, and the headers add `X-Robots-Tag: noindex`. Launch is one pull request that sets it to `true`, after:

1. Netlify: a new site from this repository (publish directory `site`, build command from `netlify.toml`), Git contributor access approved for libertytaxcpas.
2. DNS: a CNAME record `tools` pointing at the Netlify site's address, at the DNS host for libertytaxcpas.com; then the custom domain and HTTPS in Netlify.
3. The principal rereads every notice page against its IRS source. Launched before that reread on his go: until he records it in `principalReview` (config), pages say "Prepared by Liberty Tax Advisors from the cited sources", not "Reviewed by" him.
4. Links from libertytaxcpas.com (menu, footer, Tax Prep page) to `/irs-notices/` and `/s-corporation-estimator/`.

## Rules

* Every public page carries the libertytaxcpas.com header: the same menu (Home, Tax Prep, Resources, About) and the outline Client Portal (no Get a Quote since D254, Dec 10; quote links stay in page content), so a visitor who clicks Resources on the main site keeps its menu (Dec 10, 2026). The tools have their own row under it. When the main site's menu changes, change `main_header` in `tools/build.py` the same day.
* The professionals section (D249 as amended Dec 10, 2026): `/pros/` is a public page, For tax professionals, with a Sign in button to `/pros/tools/`; everything below `/pros/` is locked by `netlify/edge-functions/pros-auth.js` (one login per person, set by the principal in the Netlify variable `PROS_LOGINS`). Client pages link only to `/pros/`, and only from the footer. The page carries no partner program wording until Liberty HQ approves it under HQ29 (then set `pros.partnerWording` to `true` in the same pull request as the wording). Every `/pros/` page is noindex. The gate (rule 10) enforces all of this.
* Notice pages say only what the cited IRS or Tax Court source says. A new claim needs a source in the entry's `sources`, opened before it is relied on. The visitor's own notice controls; every page says so.
* No page asks for a notice copy, an SSN, an amount or any other client data. Calls to action go to the phone and the quote tool only; the firm offers no consultations (Dec 9, 2026), and the gate fails on consultation wording or a booking page link.
* Quote links carry `utm_content=site-tools-<page>`, which the quote tool records as "Our website: tools-<page>" (its `siteTag` rule). Never `utm_source`.
* The estimator shows no Liberty fee. The quote tool is the only pricing source; the estimator links to it.
* No dashes as punctuation in visible text (house style); `tools/check_site.py` enforces it.
* No page offers IRS representation (dealing with the IRS for a client, Form 2848, payment plans set up on a client's behalf) until an IRS representation intake with a working engagement workflow is live (D237). Until then `representation` stays `false` in `src/config.json`, help copy offers a phone call, or a quote where a return is the fix (CP59, and an amended return for CP2000 and CP2501), and the gate fails on representation wording.

## Every December (with the fee schedule release)

* `src/data/scorp.json`: the new year, the Social Security wage base (SSA, October), the section 199A thresholds (the IRS inflation revenue procedure, October or November), and any change to the Florida reemployment tax new employer rate or FUTA. Update `asOf` and every source's `read` date. The gate fails from January 1 if the year is behind.
* `src/data/notices.json`: reread each notice page against its source; update `reviewed`. The gate fails when any notice is more than 400 days past its check.
* The hub's tax bracket card: add the new year's rate tables and standard deductions (the IRS inflation revenue procedure, October or November) and move `default` in `src/data/brackets.json` to the return clients file next season. The gate fails from January 1 if the newest year is behind.

## Guides (D237 as amended Dec 10, 2026)

* A guide covers a federal or Florida tax topic that stays true for a year or more. News goes in the Tax updates box.
* Write it in `src/data/guides.json` as headings, paragraphs and lists (no HTML). Every source is an official federal or Florida page (irs.gov, uscode.house.gov, ecfr.gov, ustaxcourt.gov, federalregister.gov, floridarevenue.com, the Florida Legislature), opened before it is relied on.
* It is built, listed on the hub and in the Resources row, and added to the sitemap only once `reviewed` holds the principal's review date, given after he checked it against its sources. A later change needs a new review date. Its stamp then reads "Reviewed by" him.
* Not in season: `published`, `updated` and `reviewed` fall outside January 1 to April 15 (S6; D241 covers only Tax updates items and notice source refreshes). Taking a guide down is always allowed.
* Light in tone, but no promise of savings or of a refund, no client story, no price, no offer beyond the quote link. The gate checks the wording it can; the principal's review covers the rest.
* Quote links carry `utm_content=site-tools-guide-<slug>` unless `quoteTag` names another (the Florida explainer keeps `florida-move`, already in TX111).

## Liberty Alliance Program page (D253 as amended Dec 10 and Dec 11, 2026)

* `/pros/` becomes the public page of the Liberty Alliance Program, the public name of the Liberty Partner Program. Partner stays an internal term (D136): the page never uses it, and `pros.partnerWording` stays false.
* The copy lives in `src/data/program.json`, approved word for word in D253. Gate rule 12 fails if it differs from D253 by one character (a SHA-256 of its 19 lines) or if the built page shows any other text in its main content. Change it only by a new Register entry, then update the hash in `tools/gate.py` in the same pull request.
* Dark until switched on: while `pros.programLive` is false, `/pros/` is the For tax professionals page, `/pros/notes/` is not built, and the gate fails if any program wording is served. Switching on (one line in `src/config.json`) needs the principal's review date in `pros.reviewed` and a date on or after Apr 16, 2027; publish between Apr 16 and Apr 30, 2027 on his yes.
* Request an introduction opens an email to info@libertytaxcpas.com, the firm's public address, with the subject Liberty Alliance Program introduction (no separate alias, D253 as amended Dec 11); the line beside it gives the office phone. No form and no data collected on the page (D237).
* "Join" and the approved lines may appear only on the program page.
* No representation bullet: D253 as amended Dec 11 took the CPA representation bullet off until an IRS representation intake is live (D239, TX117); it returns then by its own Register entry, with the hash. Rule 5 (no IRS representation offer while `representation` is false, D237) applies to this page as to every other.
* Practitioner notes (`src/data/notes.json`, behind the login at `/pros/notes/`): one short note per reviewed Tax updates item or guide on what it changes for preparers, reviewed with that item, never dated January 1 to April 15.

## Tax updates box (D241)

* Each item: two or three sentences on what changed and who it affects, one source on irs.gov or a Florida government site (opened before use), and `reviewed`, the date the principal checked it against that source. An item with no `reviewed` date does not show.
* The browser hides an item 120 days after `reviewed`, and the box when none is current, with no publish needed. The gate then fails until the item is removed from the file.
* From January 1 to April 15, box items and source refreshes on existing notice pages may publish at most weekly, each reviewed by the principal (D241); corrections and removals any time. Nothing else on the site changes in season (S6).

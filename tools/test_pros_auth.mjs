// Tests for netlify/edge-functions/pros-auth.js with made up test logins only.
import fn, { check, logins, isPublic } from "../netlify/edge-functions/pros-auth.js";
let fails = 0;
const t = (name, cond) => { if (!cond) { fails++; console.log("FAIL", name); } };
const req = (user, pass, path = "/pros/tools/") => new Request("https://x.test" + path, user === undefined ? {} :
  { headers: { authorization: "Basic " + btoa(`${user}:${pass}`) } });
const RAW = "testuser:test-pass-1; second:pa:ss;bad;empty:";
t("parses two valid entries", logins(RAW).length === 2);
t("right login", await check(req("testuser", "test-pass-1"), RAW));
t("password with a colon", await check(req("second", "pa:ss"), RAW));
t("wrong password", !(await check(req("testuser", "nope"), RAW)));
t("no header", !(await check(req(), RAW)));
t("malformed entry not usable", !(await check(req("bad", ""), RAW)));
t("unset variable refuses all", !(await check(req("testuser", "test-pass-1"), undefined)));
t("empty variable refuses all", !(await check(req("testuser", "test-pass-1"), "")));
globalThis.Netlify = { env: { get: () => undefined } };
const r1 = await fn(req("testuser", "test-pass-1"), { next: async () => new Response("page") });
t("default refuses with 401 when unset", r1.status === 401 && r1.headers.get("www-authenticate").startsWith("Basic"));
globalThis.Netlify = { env: { get: () => RAW } };
const r2 = await fn(req("testuser", "test-pass-1"), { next: async () => new Response("page", { headers: { "Cache-Control": "public" } }) });
t("passes through when right", r2.status === 200 && (await r2.text()) === "page");
t("no caching, no index", r2.headers.get("cache-control") === "private, no-store" && r2.headers.get("x-robots-tag").includes("noindex"));
// D249 as amended Dec 10, 2026: only the For tax professionals page is public.
t("public: /pros/", isPublic("/pros/") && isPublic("/pros") && isPublic("/pros/index.html"));
t("locked: tools home and pages", !isPublic("/pros/tools/") && !isPublic("/pros/due-dates-2027/") && !isPublic("/pros/key-figures-2027/") && !isPublic("/pros/due-dates-2027/liberty-due-dates-2027.ics"));
t("locked: odd spellings", !isPublic("/pros//") && !isPublic("/pros/index.htm") && !isPublic("/PROS/tools/") && !isPublic("/pros/tools"));
const open = await fn(req(undefined, undefined, "/pros/"), { next: async () => new Response("landing") });
t("landing served without a login, noindex", open.status === 200 && (await open.text()) === "landing" && open.headers.get("x-robots-tag").includes("noindex"));
for (const path of ["/pros/tools/", "/pros/due-dates-2027/", "/pros/key-figures-2027/", "/pros//", "/pros/tools/%2e%2e/due-dates-2027/"]) {
  const r = await fn(req(undefined, undefined, path), { next: async () => new Response("secret") });
  t("no login refused: " + path, r.status === 401 && !(await r.text()).includes("secret"));
}
const wrong = await fn(req("testuser", "nope", "/pros/key-figures-2027/"), { next: async () => new Response("secret") });
t("wrong login refused on a tool page", wrong.status === 401);
console.log(fails ? `PROS AUTH TESTS: ${fails} FAILED` : "PROS AUTH TESTS: PASS (21)");
process.exit(fails ? 1 : 0);

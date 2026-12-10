// Tests for netlify/edge-functions/pros-auth.js with made up test logins only.
import fn, { check, logins } from "../netlify/edge-functions/pros-auth.js";
let fails = 0;
const t = (name, cond) => { if (!cond) { fails++; console.log("FAIL", name); } };
const req = (user, pass) => new Request("https://x.test/pros/", user === undefined ? {} :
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
console.log(fails ? `PROS AUTH TESTS: ${fails} FAILED` : "PROS AUTH TESTS: PASS (11)");
process.exit(fails ? 1 : 0);

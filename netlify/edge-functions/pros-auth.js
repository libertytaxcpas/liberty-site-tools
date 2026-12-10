// Login check for the professionals section, tools.libertytaxcpas.com/pros/.
//
// Runs on Netlify's servers before any /pros/ page is sent. The page at /pros/ itself is public:
// For tax professionals, with the Sign in button (D249 as amended Dec 10, 2026). Every other
// address under /pros/ (/pros/tools/ and the tool pages) cannot be read without a login. The browser shows its own sign in box (HTTP Basic over HTTPS); the site
// has no login form.
//
// Logins come only from the Netlify environment variable PROS_LOGINS, which the principal
// sets in the Netlify UI: entries separated by semicolons, each "name:password".
// Never put a login in this repository (it is public). With PROS_LOGINS unset or empty,
// everyone is refused.

const REALM = "Liberty Tax Advisors, for tax professionals";

async function digest(text) {
  return new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
}

async function same(a, b) {
  const [x, y] = await Promise.all([digest(a), digest(b)]);
  let diff = 0;
  for (let i = 0; i < x.length; i++) diff |= x[i] ^ y[i];
  return diff === 0;
}

export function logins(raw) {
  return (raw || "")
    .split(";")
    .map((s) => s.trim())
    .filter((s) => s.indexOf(":") > 0 && s.indexOf(":") < s.length - 1);
}

function given(request) {
  const h = request.headers.get("authorization") || "";
  const m = h.match(/^Basic\s+([A-Za-z0-9+/=]+)$/);
  if (!m) return null;
  try {
    const bytes = Uint8Array.from(atob(m[1]), (c) => c.charCodeAt(0));
    return new TextDecoder().decode(bytes);
  } catch {
    return null;
  }
}

function refuse() {
  return new Response(
    "<!doctype html><meta charset=utf-8><meta name=robots content=noindex><title>Sign in required</title>" +
      "<p style='font:16px system-ui;margin:40px'>This section is for tax professionals with a login from Liberty Tax Advisors. " +
      "<a href='/'>Back to the tools</a></p>",
    {
      status: 401,
      headers: {
        "WWW-Authenticate": `Basic realm="${REALM}", charset="UTF-8"`,
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": "no-store",
        "X-Robots-Tag": "noindex, nofollow",
      },
    }
  );
}

export async function check(request, raw) {
  const pair = given(request);
  const list = logins(raw);
  if (!pair || list.length === 0) return false;
  let ok = false;
  for (const entry of list) {
    if (await same(pair, entry)) ok = true; // no early exit: every entry is compared
  }
  return ok;
}

// Exactly these addresses are public; anything else under /pros/ is locked, including
// odd spellings such as /pros//, which fall through to the login check.
export function isPublic(pathname) {
  return pathname === "/pros" || pathname === "/pros/" || pathname === "/pros/index.html";
}

export default async (request, context) => {
  if (isPublic(new URL(request.url).pathname)) {
    const page = await context.next();
    const open = new Response(page.body, page);
    open.headers.set("X-Robots-Tag", "noindex, nofollow");
    return open;
  }
  const ok = await check(request, Netlify.env.get("PROS_LOGINS"));
  if (!ok) {
    await new Promise((r) => setTimeout(r, 400)); // slows password guessing
    return refuse();
  }
  const res = await context.next();
  const out = new Response(res.body, res);
  out.headers.set("Cache-Control", "private, no-store");
  out.headers.set("X-Robots-Tag", "noindex, nofollow");
  return out;
};

export const config = { path: ["/pros", "/pros/*"] };

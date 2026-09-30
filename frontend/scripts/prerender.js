/* eslint-disable no-console */
/**
 * Build-time pre-rendering for the public Alexanders.life website (SEO).
 *
 * Runs after `craco build`. It server-renders the *real* React marketing
 * components (no duplicated copy) for a curated list of public routes and writes:
 *   build/<route>.html and build/<route>/index.html   — full content + unique head tags
 *   build/index.html                                   — homepage content, path-aware canonical
 *   build/sitemap.xml, build/robots.txt                — canonical production domain
 *
 * The browser app still mounts normally (createRoot replaces the static markup).
 * Private areas (profiles, messages, dating data) are never rendered or listed.
 * This script must never fail the production build: every error is logged and skipped.
 */
const fs = require("fs");
const path = require("path");
const Module = require("module");

const ROOT = path.resolve(__dirname, "..");
const SRC = path.join(ROOT, "src");
const BUILD = process.env.PRERENDER_BUILD_DIR || path.join(ROOT, "build");

function readEnvFile() {
  try {
    const out = {};
    fs.readFileSync(path.join(ROOT, ".env"), "utf8").split(/\r?\n/).forEach((line) => {
      const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/);
      if (m) out[m[1]] = m[2].replace(/^["']|["']$/g, "");
    });
    return out;
  } catch {
    return {};
  }
}
const ENV = readEnvFile();
for (const k of ["REACT_APP_SITE_URL", "REACT_APP_BACKEND_URL"]) {
  if (!process.env[k] && ENV[k]) process.env[k] = ENV[k];
}
const SITE_URL = (process.env.REACT_APP_SITE_URL || "https://alexanders.life").replace(/\/+$/, "");
process.env.NODE_ENV = process.env.NODE_ENV || "production";

/* --------------------------- Public routes to render --------------------------- */
const CITIES = ["pune", "mumbai", "dubai", "london"];
const INTERESTS = ["cricket", "travel", "coffee", "books", "movies", "music", "football", "photography", "food", "fitness", "gaming", "running"];
const ROUTES = [
  ["/", "home"], ["/how-it-works", "how"], ["/discover", "feature:discover"], ["/dating", "feature:dating"],
  ["/friendship", "feature:friendship"], ["/experiences", "feature:experiences"], ["/world", "world"],
  ["/life", "life"], ["/about", "about"], ["/faq", "faq"], ["/contact", "contact"],
  ["/meet-people", "landing:meet-people"], ["/make-friends", "landing:make-friends"],
  ["/travel-friends", "landing:travel-friends"], ["/activity-partners", "landing:activity-partners"],
  ["/social-discovery", "landing:social-discovery"],
  ...CITIES.map((c) => [`/people/${c}`, "city"]), ...CITIES.map((c) => [`/dating/${c}`, "city:dating"]),
  ...INTERESTS.map((i) => [`/interests/${i}`, "interest"]),
];
const PRIORITY = (p) => (p === "/" ? "1.0" : p.split("/").length === 2 ? "0.8" : "0.6");

/* --------------------------- Sitemap + robots (always) --------------------------- */
function writeSitemapAndRobots() {
  const urls = ROUTES.map(([p]) => `  <url><loc>${SITE_URL}${p}</loc><changefreq>weekly</changefreq><priority>${PRIORITY(p)}</priority></url>`);
  fs.writeFileSync(path.join(BUILD, "sitemap.xml"),
    `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join("\n")}\n</urlset>\n`);
  const disallow = ["/api/", "/person/", "/citizen/", "/messages", "/connections", "/notifications", "/profile",
    "/settings", "/dashboard", "/onboarding", "/admin/", "/wallet", "/my-home", "/experiences/", "/invite", "/join/",
    "/e/", "/login", "/register", "/assets", "/work", "/business", "/market", "/skills", "/products", "/safety"];
  fs.writeFileSync(path.join(BUILD, "robots.txt"),
    `# Alexanders.life — only public marketing pages are indexable. Member areas and profiles are not.\nUser-agent: *\nAllow: /\n${disallow.map((d) => `Disallow: ${d}`).join("\n")}\n\nSitemap: ${SITE_URL}/sitemap.xml\n`);
  console.log(`[prerender] sitemap.xml (${ROUTES.length} urls) + robots.txt for ${SITE_URL}`);
}

/* --------------------------- Node require hooks for src --------------------------- */
function installHooks() {
  const babel = require("@babel/core");
  const presets = [
    [require.resolve("@babel/preset-env"), { targets: { node: "current" }, modules: "commonjs" }],
    [require.resolve("@babel/preset-react"), { runtime: "automatic" }],
  ];
  const originalResolve = Module._resolveFilename;
  Module._resolveFilename = function resolve(request, parent, ...rest) {
    const req = request.startsWith("@/") ? path.join(SRC, request.slice(2)) : request;
    return originalResolve.call(this, req, parent, ...rest);
  };
  const jsLoader = Module._extensions[".js"];
  const compile = (mod, filename) => {
    if (!filename.startsWith(SRC)) return jsLoader(mod, filename);
    const { code } = babel.transformSync(fs.readFileSync(filename, "utf8"), { filename, babelrc: false, configFile: false, presets });
    return mod._compile(code, filename);
  };
  Module._extensions[".js"] = compile;
  Module._extensions[".jsx"] = compile;
  [".css", ".scss", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif"].forEach((ext) => {
    Module._extensions[ext] = (mod, filename) => { mod.exports = ext === ".css" || ext === ".scss" ? {} : `/${path.basename(filename)}`; };
  });
}

/* --------------------------- HTML helpers --------------------------- */
const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const jsonForScript = (o) => JSON.stringify(o).replace(/</g, "\\u003c");

function stripHead(template) {
  return template
    .replace(/<title>[\s\S]*?<\/title>/i, "")
    .replace(/<meta\s+(name|property)="(description|robots|og:[^"]+|twitter:[^"]+)"[^>]*>/gi, "")
    .replace(/<link\s+rel="canonical"[^>]*>/gi, "")
    .replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/gi, "");
}

function headTags(head, { dynamicCanonical = false } = {}) {
  const tags = [`<title>${esc(head.title)}</title>`];
  head.meta.forEach(([attr, key, value]) => {
    if (dynamicCanonical && key === "og:url") return;
    tags.push(`<meta ${attr}="${key}" content="${esc(value)}">`);
  });
  if (dynamicCanonical) {
    // index.html is also the SPA fallback for every route: derive canonical from the real path.
    tags.push(`<script>(function(){var p=location.pathname.replace(/\\/+$/,"")||"/";var u=${JSON.stringify(SITE_URL)}+(p==="/"?"/":p);var l=document.createElement("link");l.rel="canonical";l.href=u;document.head.appendChild(l);var m=document.createElement("meta");m.setAttribute("property","og:url");m.content=u;document.head.appendChild(m);})();</script>`);
  } else if (head.canonical) {
    tags.push(`<link rel="canonical" href="${esc(head.canonical)}">`);
  }
  head.jsonLd.forEach((ld) => tags.push(`<script type="application/ld+json">${jsonForScript(ld)}</script>`));
  return tags.join("");
}

function page(template, head, html, { isRoot = false } = {}) {
  let out = stripHead(template).replace("</head>", `${headTags(head, { dynamicCanonical: isRoot })}</head>`);
  // Homepage markup inside the SPA fallback is cleared instantly on non-home routes (no flash).
  const guard = isRoot
    ? `<script>if((location.pathname.replace(/\\/+$/,"")||"/")!=="/"){var r=document.getElementById("root");if(r)r.innerHTML="";}</script>`
    : "";
  out = out.replace(/<div id="root"><\/div>/, `<div id="root">${html}</div>${guard}`);
  return out;
}

function writeRoute(route, html) {
  if (route === "/") return fs.writeFileSync(path.join(BUILD, "index.html"), html);
  const rel = route.replace(/^\//, "");
  fs.mkdirSync(path.join(BUILD, path.dirname(rel)), { recursive: true });
  fs.writeFileSync(path.join(BUILD, `${rel}.html`), html);
  fs.mkdirSync(path.join(BUILD, rel), { recursive: true });
  fs.writeFileSync(path.join(BUILD, rel, "index.html"), html);
}

/* --------------------------- Render --------------------------- */
function prerender() {
  installHooks();
  const React = require("react");
  const { renderToString } = require("react-dom/server");
  const { StaticRouter, Routes, Route } = require("react-router-dom");
  const { AuthProvider } = require(path.join(SRC, "context/AuthContext"));
  const load = (p) => require(path.join(SRC, p));
  const Home = load("pages/marketing/Home").default;
  const Feature = load("pages/marketing/FeaturePage").default;
  const Seo = load("pages/marketing/SeoPages");
  const C = {
    home: () => React.createElement(Home), how: () => React.createElement(load("pages/marketing/HowItWorks").default),
    world: () => React.createElement(load("pages/marketing/WorldPublic").default),
    life: () => React.createElement(load("pages/marketing/Life").default),
    about: () => React.createElement(load("pages/marketing/About").default),
    faq: () => React.createElement(load("pages/marketing/Faq").default),
    contact: () => React.createElement(load("pages/marketing/Contact").default),
  };
  // Keep a pristine SPA shell so re-runs never nest pre-rendered markup.
  const shell = path.join(BUILD, "_spa-shell.html");
  if (!fs.existsSync(shell)) fs.copyFileSync(path.join(BUILD, "index.html"), shell);
  const template = fs.readFileSync(shell, "utf8");
  if (!/<div id="root"><\/div>/.test(template)) throw new Error("SPA shell has no empty #root");
  let ok = 0;
  for (const [route, kind] of ROUTES) {
    try {
      let element; let pattern = route;
      const [type, arg] = kind.split(":");
      if (C[type]) element = C[type]();
      else if (type === "feature") element = React.createElement(Feature, { page: arg });
      else if (type === "landing") element = React.createElement(Seo.SeoLanding, { page: arg });
      else if (type === "city") { pattern = arg ? "/dating/:city" : "/people/:city"; element = React.createElement(Seo.CityHub, { dating: !!arg }); }
      else if (type === "interest") { pattern = "/interests/:slug"; element = React.createElement(Seo.InterestHub); }
      let head = null;
      globalThis.__ALEX_SEO__ = (h) => { head = h; };
      const html = renderToString(
        React.createElement(StaticRouter, { location: route },
          React.createElement(AuthProvider, null,
            React.createElement(Routes, null, React.createElement(Route, { path: pattern, element })))));
      if (!head) throw new Error("page did not declare SEO metadata");
      if (!/<h1[\s>]/.test(html)) throw new Error("no <h1> rendered");
      writeRoute(route, page(template, head, html, { isRoot: route === "/" }));
      ok += 1;
    } catch (err) {
      console.warn(`[prerender] skipped ${route}: ${err && err.message}`);
    }
  }
  console.log(`[prerender] rendered ${ok}/${ROUTES.length} public pages`);
}

try {
  if (!fs.existsSync(path.join(BUILD, "index.html"))) {
    console.warn("[prerender] build/index.html not found — skipping");
  } else {
    writeSitemapAndRobots();
    prerender();
  }
} catch (err) {
  console.warn(`[prerender] skipped: ${err && err.stack}`);
}
process.exit(0);

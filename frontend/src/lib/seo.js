/**
 * Document metadata for the public marketing pages.
 *
 * Dependency-free (no react-helmet). `buildHead()` is a pure function shared by:
 *  - the browser (`useSeo` writes tags into document.head), and
 *  - the build-time pre-renderer (scripts/prerender.js), which collects the same
 *    values synchronously during server rendering and writes them into static HTML.
 *
 * Canonical / Open Graph URLs always use the production canonical domain
 * (REACT_APP_SITE_URL, default https://alexanders.life) — never a preview host.
 */
import { useEffect } from "react";

const SITE_NAME = "Alexanders.life";
export const SITE_URL = (process.env.REACT_APP_SITE_URL || "https://alexanders.life").replace(/\/+$/, "");
export const DEFAULT_TITLE = `${SITE_NAME} — Meet. Connect. Date. Live.`;
export const DEFAULT_DESCRIPTION = "Meet interesting people, make friends, find someone special, discover experiences and explore your world on Alexanders.life.";
export const DEFAULT_IMAGE = "https://images.unsplash.com/photo-1582298538104-fe2e74c27f59?crop=entropy&cs=srgb&fm=jpg&q=80&w=1200";

const SEGMENT_LABELS = {
  people: "People", dating: "Dating", interests: "Interests", e: "Experiences",
  "meet-people": "Meet People", "make-friends": "Make Friends", "travel-friends": "Travel Friends",
  "activity-partners": "Activity Partners", "social-discovery": "Social Discovery", "how-it-works": "How It Works",
  faq: "FAQ", about: "About", contact: "Contact", discover: "Discover", friendship: "Friendship",
  experiences: "Experiences", world: "World", life: "Digital Life",
};
const label = (seg) => SEGMENT_LABELS[seg] || seg.split("-").map((w) => w[0]?.toUpperCase() + w.slice(1)).join(" ");

function breadcrumbs(path) {
  const segs = (path || "/").split("/").filter(Boolean);
  if (!segs.length) return null;
  const items = [{ name: SITE_NAME, url: `${SITE_URL}/` }];
  segs.forEach((seg, i) => items.push({ name: label(seg), url: `${SITE_URL}/${segs.slice(0, i + 1).join("/")}` }));
  return {
    "@context": "https://schema.org", "@type": "BreadcrumbList",
    itemListElement: items.map((it, i) => ({ "@type": "ListItem", position: i + 1, name: it.name, item: it.url })),
  };
}

/** Pure: everything a page's <head> needs. */
export function buildHead({ title, description, image, path, structuredData, robots } = {}) {
  const fullTitle = title || DEFAULT_TITLE;
  const desc = description || DEFAULT_DESCRIPTION;
  const url = path ? `${SITE_URL}${path === "/" ? "/" : path}` : null;
  const ld = [];
  if (structuredData) ld.push(...(Array.isArray(structuredData) ? structuredData : [structuredData]));
  const hasCrumbs = ld.some((x) => x?.["@type"] === "BreadcrumbList");
  if (path && path !== "/" && !hasCrumbs && !(robots || "").includes("noindex")) {
    const crumbs = breadcrumbs(path);
    if (crumbs) ld.push(crumbs);
  }
  return {
    title: fullTitle,
    canonical: url,
    meta: [
      ["name", "description", desc],
      ["name", "robots", robots || "index, follow"],
      ["property", "og:site_name", SITE_NAME],
      ["property", "og:type", "website"],
      ["property", "og:title", fullTitle],
      ["property", "og:description", desc],
      ["property", "og:image", image || DEFAULT_IMAGE],
      ["property", "og:url", url],
      ["name", "twitter:card", "summary_large_image"],
      ["name", "twitter:title", fullTitle],
      ["name", "twitter:description", desc],
      ["name", "twitter:image", image || DEFAULT_IMAGE],
    ].filter(([, , v]) => v),
    jsonLd: ld,
  };
}

function upsertMeta(attribute, key, content) {
  let tag = document.head.querySelector(`meta[${attribute}="${key}"]`);
  if (!tag) {
    tag = document.createElement("meta");
    tag.setAttribute(attribute, key);
    document.head.appendChild(tag);
  }
  tag.setAttribute("content", content);
}

function upsertCanonical(href) {
  let link = document.head.querySelector('link[rel="canonical"]');
  if (!link) {
    link = document.createElement("link");
    link.setAttribute("rel", "canonical");
    document.head.appendChild(link);
  }
  link.setAttribute("href", href);
}

export function useSeo(args = {}) {
  const { title, description, image, path, structuredData, robots } = args;
  // Build-time pre-render: effects don't run on the server, so hand the values over now.
  if (typeof window === "undefined" && typeof globalThis.__ALEX_SEO__ === "function") {
    globalThis.__ALEX_SEO__(buildHead(args));
  }
  useEffect(() => {
    const head = buildHead({ title, description, image, path, structuredData, robots });
    document.title = head.title;
    head.meta.forEach(([a, k, v]) => upsertMeta(a, k, v));
    if (head.canonical) upsertCanonical(head.canonical);
    // Replace any pre-rendered / previous JSON-LD with this page's.
    document.head.querySelectorAll('script[type="application/ld+json"]').forEach((s) => s.remove());
    const scripts = head.jsonLd.map((data) => {
      const s = document.createElement("script");
      s.type = "application/ld+json";
      s.text = JSON.stringify(data);
      document.head.appendChild(s);
      return s;
    });
    return () => scripts.forEach((s) => s.parentNode && s.parentNode.removeChild(s));
  }, [title, description, image, path, structuredData, robots]);
}

export const SITE = SITE_NAME;

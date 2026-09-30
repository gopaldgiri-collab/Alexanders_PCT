/**
 * Lightweight document metadata for the public marketing pages.
 *
 * Deliberately dependency-free (no react-helmet): it writes directly to the
 * document head and restores nothing on unmount because every public page sets
 * its own values on mount.
 */
import { useEffect } from "react";

const SITE_NAME = "Alexanders.life";

function upsertMeta(attribute, key, content) {
  if (!content) return;
  let tag = document.head.querySelector(`meta[${attribute}="${key}"]`);
  if (!tag) {
    tag = document.createElement("meta");
    tag.setAttribute(attribute, key);
    document.head.appendChild(tag);
  }
  tag.setAttribute("content", content);
}

function upsertCanonical(path) {
  if (!path) return;
  let link = document.head.querySelector('link[rel="canonical"]');
  if (!link) {
    link = document.createElement("link");
    link.setAttribute("rel", "canonical");
    document.head.appendChild(link);
  }
  link.setAttribute("href", `${window.location.origin}${path}`);
}

export function useSeo({ title, description, image, path, structuredData, robots } = {}) {
  useEffect(() => {
    const fullTitle = title || `${SITE_NAME} — Meet. Connect. Date. Live.`;
    document.title = fullTitle;

    upsertMeta("name", "description", description);
    upsertMeta("name", "robots", robots || "index, follow");
    upsertMeta("property", "og:site_name", SITE_NAME);
    upsertMeta("property", "og:type", "website");
    upsertMeta("property", "og:title", fullTitle);
    upsertMeta("property", "og:description", description);
    upsertMeta("property", "og:image", image);
    upsertMeta("name", "twitter:card", "summary_large_image");
    upsertMeta("name", "twitter:title", fullTitle);
    upsertMeta("name", "twitter:description", description);
    upsertMeta("name", "twitter:image", image);
    if (path) {
      upsertMeta("property", "og:url", `${window.location.origin}${path}`);
      upsertCanonical(path);
    }

    let script = null;
    if (structuredData) {
      script = document.createElement("script");
      script.type = "application/ld+json";
      script.text = JSON.stringify(structuredData);
      document.head.appendChild(script);
    }
    return () => {
      if (script && script.parentNode) script.parentNode.removeChild(script);
    };
  }, [title, description, image, path, structuredData, robots]);
}

export const SITE = SITE_NAME;

#!/usr/bin/env node
// Enriquece public/sitemap.xml con xhtml:link hreflang (es, en, x-default) usando solo Node.js stdlib.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SITEMAP_PATH = path.join(ROOT, "public", "sitemap.xml");
const CATALOG_PATH = path.join(ROOT, "data", "_generated_catalog.json");

if (fs.existsSync(SITEMAP_PATH) && fs.existsSync(CATALOG_PATH)) {
  const rawXml = fs.readFileSync(SITEMAP_PATH, "utf8");
  if (!rawXml.includes("xmlns:xhtml=")) {
    const catalog = JSON.parse(fs.readFileSync(CATALOG_PATH, "utf8"));
    const baseUrl = String(catalog.base_url || "https://pepagold.blog").replace(/\/+$/, "");
    const pairs = new Map();

    const registerPair = (esRel, enRel) => {
      const esFull = `${baseUrl}${esRel}`;
      const enFull = `${baseUrl}${enRel}`;
      pairs.set(esFull, [esFull, enFull]);
      pairs.set(enFull, [esFull, enFull]);
    };

    registerPair("/", "/en/");
    registerPair("/infantil/", "/en/infantil/");
    registerPair("/montessori/", "/en/montessori/");
    registerPair("/montessori/coleccion-mindy/practicar/", "/en/montessori/coleccion-mindy/practicar/");
    registerPair("/sobre-el-autor/", "/en/sobre-el-autor/");

    const tmap = catalog.translation_map || {};
    for (const groupKey of ["books", "stories"]) {
      const group = tmap[groupKey];
      if (group && typeof group === "object") {
        for (const langs of Object.values(group)) {
          if (langs && typeof langs === "object" && langs.es && langs.en) {
            registerPair(String(langs.es), String(langs.en));
          }
        }
      }
    }

    let enriched = rawXml.replace(
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
    );

    for (const locUrl of Array.from(pairs.keys()).sort()) {
      const [esUrl, enUrl] = pairs.get(locUrl);
      const needle = `<loc>${locUrl}</loc>`;
      const replacement =
        `<loc>${locUrl}</loc>\n` +
        `        <xhtml:link rel="alternate" hreflang="es" href="${esUrl}"/>\n` +
        `        <xhtml:link rel="alternate" hreflang="en" href="${enUrl}"/>\n` +
        `        <xhtml:link rel="alternate" hreflang="x-default" href="${esUrl}"/>`;
      enriched = enriched.split(needle).join(replacement);
    }

    fs.writeFileSync(SITEMAP_PATH, enriched, "utf8");
    console.log("[vercel-build] public/sitemap.xml enriquecido con xhtml:link hreflang (es/en/x-default)");
  }
}

import { useEffect, useState } from "react";
import { cancelRender, continueRender, delayRender, staticFile } from "remotion";

export type RaynLogo = {
  viewBox: [number, number, number, number];
  /** <defs>/<style> blocks, re-used by every group. */
  defs: string;
  /** Word mark letters (RAYN, incl. orange A). */
  main: string;
  /** "AGENCY" line (element id contains "agency"). Empty if the SVG doesn't separate it. */
  agency: string;
  /** The orange diagonal of the R (element id "r-beam"). Empty if not marked. */
  beam: string;
};

const hexToRgb = (h: string): [number, number, number] | null => {
  let s = h.replace("#", "");
  if (s.length === 3) s = s.split("").map((c) => c + c).join("");
  if (s.length !== 6) return null;
  return [parseInt(s.slice(0, 2), 16), parseInt(s.slice(2, 4), 16), parseInt(s.slice(4, 6), 16)];
};

/** Brand orange (and anything close to it) is kept; every other colour becomes ivory. */
const isOrangeish = ([r, g, b]: [number, number, number]) => {
  const mx = Math.max(r, g, b) / 255;
  const mn = Math.min(r, g, b) / 255;
  const l = (mx + mn) / 2;
  const d = mx - mn;
  if (d < 0.25) return false;
  const s = d / (1 - Math.abs(2 * l - 1));
  let h = 0;
  const R = r / 255, G = g / 255, B = b / 255;
  if (mx === R) h = 60 * (((G - B) / d) % 6);
  else if (mx === G) h = 60 * ((B - R) / d + 2);
  else h = 60 * ((R - G) / d + 4);
  if (h < 0) h += 360;
  return h >= 12 && h <= 52 && s > 0.5;
};

const recolor = (markup: string, ivory: string) =>
  markup
    .replace(/#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b/g, (m) => {
      const rgb = hexToRgb(m);
      return rgb && isOrangeish(rgb) ? m : ivory;
    })
    .replace(/rgba?\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+)[^)]*\)/g, (m, r, g, b) =>
      isOrangeish([+r, +g, +b]) ? m : ivory,
    )
    .replace(/(fill|stroke)(\s*[:=]\s*["']?)black\b/g, `$1$2${ivory}`);

const cache = new Map<string, RaynLogo>();

export const useRaynLogo = (src: string, ivory: string): RaynLogo | null => {
  const key = `${src}|${ivory}`;
  const [logo, setLogo] = useState<RaynLogo | null>(cache.get(key) ?? null);
  const [handle] = useState(() => (cache.has(key) ? null : delayRender(`logo ${src}`)));

  useEffect(() => {
    if (cache.has(key)) return;
    fetch(staticFile(src))
      .then((r) => r.text())
      .then((text) => {
        const doc = new DOMParser().parseFromString(text, "image/svg+xml");
        const svg = doc.documentElement;
        const vbAttr = svg.getAttribute("viewBox");
        const vb = (vbAttr
          ? vbAttr.split(/[\s,]+/).map(Number)
          : [0, 0, parseFloat(svg.getAttribute("width") || "100"), parseFloat(svg.getAttribute("height") || "100")]) as RaynLogo["viewBox"];
        let defs = "";
        let main = "";
        let agency = "";
        let beam = "";
        for (const el of Array.from(svg.children)) {
          const tag = el.tagName.toLowerCase();
          const html = new XMLSerializer().serializeToString(el);
          const id = (el.getAttribute("id") || "").toLowerCase();
          if (tag === "defs" || tag === "style") defs += html;
          else if (tag === "title" || tag === "desc" || tag === "metadata") continue;
          else if (id.includes("agency")) agency += html;
          else if (id === "r-beam" || id.includes("beam")) beam += html;
          else main += html;
        }
        const out: RaynLogo = {
          viewBox: vb,
          defs: recolor(defs, ivory),
          main: recolor(main, ivory),
          agency: recolor(agency, ivory),
          beam: recolor(beam, ivory),
        };
        cache.set(key, out);
        setLogo(out);
        if (handle !== null) continueRender(handle);
      })
      .catch((e) => cancelRender(new Error(`RAYN logo failed to load: ${e}`)));
  }, [key, src, ivory, handle]);

  return logo;
};

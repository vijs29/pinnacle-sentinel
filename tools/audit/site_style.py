"""site_style.py — style baseline for the shared site crawler (INF-038).

What the text really looks like, measured, not flagged: how much text there is at each font size and in each
colour, how much of it is hard to read, and how many screens tall each page is. Nothing here changes the
crawler's exit code. It is the baseline for one shared standard (sizes, colours, page length) across the five
platforms. This file is kept identical in Quant, Veridia, Sentinel, the Hub and Career Intelligence.

Used by site_crawl.py:  styles[route] = page.evaluate(STYLE_JS)   then   format_style_report(styles)
"""

STYLE_JS = """() => {
  const rect = e => e.getBoundingClientRect();
  const shut = e => { const d = e.closest('details:not([open])'), sm = e.closest('summary'); return !!d && !(sm && sm.parentElement === d); };
  const vis = e => { const r = rect(e), s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0.05 && !shut(e); };
  const ownLen = e => [...e.childNodes].filter(k => k.nodeType === 3).reduce((a, k) => a + k.textContent.trim().length, 0);
  const parse = c => { const m = (c || '').match(/^rgba?\\(([^)]+)\\)$/); if (!m) return null;
    const p = m[1].split(/[ ,\\/]+/).filter(Boolean).map(Number); return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  // what the text really sits on: translucent layers are blended over whatever is behind them, up to the first solid one
  const bgOf = e => { const layers = [];
    for (let p = e; p && p.nodeType === 1; p = p.parentElement) { const s = getComputedStyle(p);
      if (s.backgroundImage !== 'none') return null;
      const c = parse(s.backgroundColor); if (c && c.a > 0) { layers.push(c); if (c.a > 0.95) break; } }
    let base = {r: 255, g: 255, b: 255};
    for (const c of layers.reverse()) { const a = c.a > 0.95 ? 1 : c.a;
      base = {r: c.r * a + base.r * (1 - a), g: c.g * a + base.g * (1 - a), b: c.b * a + base.b * (1 - a)}; }
    return base; };
  const hex = c => '#' + [c.r, c.g, c.b].map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
  const sizes = {}, colors = {};
  let chars = 0, elements = 0, low = 0, lowChars = 0, minSize = null;
  for (const e of [...document.querySelectorAll('body *')].filter(vis)) {
    const len = ownLen(e); if (len < 2) continue;
    const s = getComputedStyle(e), fs = Math.round(parseFloat(s.fontSize) * 2) / 2;
    sizes[fs] = (sizes[fs] || 0) + len; chars += len; elements += 1;
    if (minSize === null || fs < minSize) minSize = fs;
    const fg = parse(s.color), bg = bgOf(e);
    if (!fg || !bg) continue;
    const f = {r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a), b: fg.b * fg.a + bg.b * (1 - fg.a)};
    colors[hex(f)] = (colors[hex(f)] || 0) + len;
    const l1 = lum(f), l2 = lum(bg), ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    if (ratio < 4.5) { low += 1; lowChars += len; }
  }
  return {sizes, colors, chars, elements, low, lowChars, minSize,
          screens: Math.round(document.documentElement.scrollHeight / window.innerHeight * 10) / 10};
}"""

SIZE_BANDS = [(0, 12, "under 12px"), (12, 14, "12 to 13.5px"), (14, 16, "14 to 15.5px"), (16, 10000, "16px and over")]
COLOR_TOLERANCE = 30       # two text colours this close (straight-line distance in RGB) count as one colour written twice
CONTRAST_TARGET = 4.5      # the usual minimum for body text
LONG_PAGE_SCREENS = 3      # pages taller than this are candidates for tabs


def _rgb(h):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def color_groups(colors, tolerance=COLOR_TOLERANCE):
    """Groups text colours that are near-duplicates. colors: {"#c9a84c": characters}. Returns the groups with two or
    more colours, biggest first, each as [(hex, characters), ...] with the most used colour first."""
    groups = []
    for h, n in sorted(colors.items(), key=lambda kv: (-kv[1], kv[0])):
        r, g, b = _rgb(h)
        for grp in groups:
            r2, g2, b2 = _rgb(grp[0][0])
            if ((r - r2) ** 2 + (g - g2) ** 2 + (b - b2) ** 2) ** 0.5 <= tolerance:
                grp.append((h, n))
                break
        else:
            groups.append([(h, n)])
    multi = [grp for grp in groups if len(grp) > 1]
    return sorted(multi, key=lambda grp: -sum(n for _, n in grp))


def summarize_styles(styles):
    """styles: {route: STYLE_JS result}. Pure: totals for the whole site."""
    sizes, colors = {}, {}
    chars = low_chars = 0
    for st in styles.values():
        chars += st.get("chars", 0)
        low_chars += st.get("lowChars", 0)
        for k, v in st.get("sizes", {}).items():
            sizes[float(k)] = sizes.get(float(k), 0) + v
        for k, v in st.get("colors", {}).items():
            colors[k] = colors.get(k, 0) + v
    bands = []
    for lo, hi, label in SIZE_BANDS:
        n = sum(v for k, v in sizes.items() if lo <= k < hi)
        bands.append((label, n, round(100.0 * n / chars, 1) if chars else 0.0))
    long_pages = sorted(((r, st["screens"]) for r, st in styles.items() if st.get("screens", 0) > LONG_PAGE_SCREENS),
                        key=lambda x: -x[1])
    small_pages = sorted(((r, st["minSize"]) for r, st in styles.items()
                          if st.get("minSize") is not None and st["minSize"] < SIZE_BANDS[0][1]), key=lambda x: x[1])
    worst = sorted(((r, round(100.0 * st["lowChars"] / st["chars"], 1)) for r, st in styles.items()
                    if st.get("chars") and st.get("lowChars")), key=lambda x: -x[1])
    return {"chars": chars, "sizes": sizes, "bands": bands, "colors": colors, "color_groups": color_groups(colors),
            "low_contrast_pct": round(100.0 * low_chars / chars, 1) if chars else 0.0, "worst_contrast": worst,
            "long_pages": long_pages, "small_pages": small_pages, "pages": len(styles),
            "screens": sorted(st.get("screens", 0) for st in styles.values())}


def format_style_report(styles):
    """Markdown lines for the crawl report. Pure."""
    sm = summarize_styles(styles)
    out = ["\n## Style baseline (measured; nothing here is flagged yet)",
           f"{sm['pages']} pages, {sm['chars']} characters of visible text.", "", "### Text size (share of all text)"]
    out += [f"- {label}: {pct}%" for label, _, pct in sm["bands"]]
    if sm["chars"]:
        top = sorted(sm["sizes"].items(), key=lambda kv: -kv[1])[:8]
        out.append("- most used sizes: " + ", ".join(f"{k:g}px {round(100.0 * v / sm['chars'], 1)}%" for k, v in top))
    else:
        out.append("- no text measured")
    out.append(f"- pages with text under {SIZE_BANDS[0][1]}px: " +
               (", ".join(f"{r} ({m:g}px)" for r, m in sm["small_pages"][:12]) or "none"))
    out += ["", "### Text colours (share of all text)"]
    if sm["chars"]:
        topc = sorted(sm["colors"].items(), key=lambda kv: -kv[1])[:10]
        out += [f"- {h}: {round(100.0 * n / sm['chars'], 1)}%" for h, n in topc]
    else:
        out.append("- none")
    if sm["color_groups"]:
        out.append("- near-duplicate colours (the same colour written more than one way): " +
                   "; ".join(" / ".join(h for h, _ in grp) for grp in sm["color_groups"][:8]))
    else:
        out.append("- near-duplicate colours: none")
    out += ["", f"### Contrast (target {CONTRAST_TARGET} or more)",
            f"- {sm['low_contrast_pct']}% of text is below the target",
            "- worst pages: " + (", ".join(f"{r} ({p}%)" for r, p in sm["worst_contrast"][:8]) or "none")]
    scr = sm["screens"]
    out += ["", "### Page length (screens tall)",
            f"- median {scr[len(scr) // 2]:g}, longest {scr[-1]:g}" if scr else "- none",
            f"- pages over {LONG_PAGE_SCREENS} screens ({len(sm['long_pages'])} of {sm['pages']}): " +
            (", ".join(f"{r} ({s:g})" for r, s in sm["long_pages"][:15]) or "none")]
    return out

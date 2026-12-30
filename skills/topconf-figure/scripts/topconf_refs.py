"""Find published figures to learn from, put them side by side, and read the style of one of them in numbers.

    python topconf_refs.py find  --type pipeline --about "graph pooling topology" [--look tex] [--venue neurips] [-n 6]
    python topconf_refs.py sheet 2510.27607:1 2602.11534:1 -o refs.png         fetch, crop and lay out: one look for all of them
    python topconf_refs.py crop  2510.27607 1 -o ref.png                       one figure; a local PDF works as well as an arXiv id
    python topconf_refs.py style 2510.27607 1                                  its fonts, sizes, line widths and colours at printed size

The index (assets/refs.json) holds what was seen in each figure, not the pictures. Fetching needs arxiv.org and pymupdf.
Learn how such a figure explains; do not trace it, and do not reuse its drawings.
"""
from __future__ import annotations
import argparse, collections, json, math, os, pathlib, re, sys, tempfile, time, urllib.request

_HERE = pathlib.Path(__file__).resolve().parent
TYPES = "pipeline lanes loop contrast concept example mixed stack graph geometry flow tree film samples scene hardware map mech signals landscape heat curves bars scatter dist dots stats scaling table embed".split()
_CAP = re.compile(r"^\s*(?:Figure|Fig\.?|FIGURE|FIG\.?)\s*([A-Z]?\.?\d+)\s*(?:[:.|–—-]|$)")


# ---------------------------------------------------------------- the index
def index():
    d = json.loads((_HERE.parent / "assets" / "refs.json").read_text(encoding="utf-8")); return [dict(zip(d["fields"], r)) for r in d["rows"]]


def _w(s): return [re.sub(r"(ations?|ings?|ed|es|s)$", "", w) for w in re.findall(r"[a-z]{4,}", s.lower()) if w not in ("with", "from", "that", "this", "using", "based", "towards", "learning", "model", "models", "deep", "large")]


def find(type=None, about="", look=None, venue=None, n=6, min_q=4):
    """Best matches, one figure per paper. Type and look weigh most, then the topic, then how well the figure was rated."""
    R = index(); df = collections.Counter(w for r in R for w in set(_w(r["title"] + " " + r["area"]))); N = len(R); q = set(_w(about)); types = set(re.split(r"[,\s]+", type)) if type else set(); out = []
    if types - set(TYPES): raise SystemExit(f"unknown type {sorted(types - set(TYPES))}; known: {' '.join(TYPES)}")
    for r in R:
        if r["q"] < min_q or (types and r["type"] not in types): continue
        t = set(_w(r["title"] + " " + r["area"])); s = 2.2 * sum(math.log(N / (1 + df[w])) for w in q & t) / (1 + sum(math.log(N / (1 + df[w])) for w in q) or 1)
        s += (1.5 if look and r["look"] == look else 0) + (0.4 if venue and r["venue"].lower() == venue.lower() else 0) + 0.8 * (r["q"] - 3) + (0.3 if r["hues"] and r["hues"] <= 3 else 0); out.append((s, r))
    out.sort(key=lambda z: (-z[0], z[1]["id"])); seen, best = set(), []
    for s, r in out:
        if r["id"] in seen: continue
        seen.add(r["id"]); best.append(r)
        if len(best) == n: break
    return best


# ---------------------------------------------------------------- the papers
def _pdf(paper):
    p = pathlib.Path(str(paper))
    if p.suffix.lower() == ".pdf" and p.is_file(): return p
    m = re.search(r"\d{4}\.\d{4,5}(v\d+)?", str(paper))
    if not m: raise SystemExit(f"'{paper}' is neither a PDF nor an arXiv id")
    d = pathlib.Path(os.environ.get("TOPCONF_CACHE", pathlib.Path(tempfile.gettempdir()) / "topconf_refs")); d.mkdir(parents=True, exist_ok=True); f = d / f"{m.group(0)}.pdf"
    if not f.exists():
        q = urllib.request.Request(f"https://arxiv.org/pdf/{m.group(0)}", headers={"User-Agent": "topconf-figure (figure references)"})
        with urllib.request.urlopen(q, timeout=60) as r: b = r.read()
        if not b.startswith(b"%PDF"): raise SystemExit(f"arXiv did not return a PDF for {m.group(0)}")
        f.write_bytes(b); time.sleep(1.0)
    return f


def _lines(page):
    import pymupdf
    out = []
    for i, b in enumerate(page.get_text("dict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE)["blocks"]):
        for l in b.get("lines", []):
            sp = [s for s in l["spans"] if s["text"].strip()]
            if sp: out.append(dict(box=pymupdf.Rect(l["bbox"]), text="".join(s["text"] for s in l["spans"]), spans=sp, block=i, flat=abs(l["dir"][0] - 1) < .01, size=max(sp, key=lambda s: len(s["text"]))["size"]))
    return out


def locate(paper, fig):
    """(page, rectangle, caption, column width) of a figure: everything drawn between the text above and the caption."""
    import pymupdf
    pymupdf.TOOLS.mupdf_display_errors(False); doc = pymupdf.open(str(_pdf(paper))); P = [_lines(p) for p in list(doc)[:30]]; size = collections.Counter()
    for L in P[:9]:
        for l in L:
            if l["flat"]: size[round(l["size"], 1)] += len(l["text"])
    body = size.most_common(1)[0][0]; W = doc[0].rect.width; long = collections.Counter(round(l["box"].width / 3) * 3 for L in P[:9] for l in L if abs(l["size"] - body) < .3 and len(l["text"]) > 30)
    colw = max([w for w, c in long.items() if c >= max(3, .1 * sum(long.values()))] or [W * .7]); two = colw < .55 * W; best = None
    for n, L in enumerate(P):
        for i, c in enumerate(L):
            m = _CAP.match(c["text"])
            if not m or m.group(1).lstrip(".") != str(fig) or not c["flat"] or c["size"] > body + .6: continue
            cap = [c] + [l for l in L[i + 1:] if l["block"] == c["block"] and abs(l["size"] - c["size"]) < .7]; box = pymupdf.Rect(c["box"])
            for l in cap: box |= l["box"]
            page = doc[n]; mid = (box.x0 + box.x1) / 2; wide = abs(mid - W / 2) < 12 or box.width > (1.15 if two else .72) * colw
            if wide: lo, hi = W * .06, W * .94
            elif not two: lo, hi = box.x0 - 10, box.x1 + 10                       # text flows around it
            elif mid > W / 2: lo, hi = max(box.x0 - 14, W / 2 - 4), max(box.x1, box.x0 + colw) + 8
            else: lo, hi = box.x0 - 14, min(max(box.x1, box.x0 + colw) + 8, W / 2 + 4)
            top = page.rect.height * .06
            for l in L:                                               # the figure starts below the last full line of running text
                b = l["box"]; text = abs(l["size"] - body) < .35 and b.width > .62 * min(colw, hi - lo) and len(l["text"]) > 25
                if b.y1 < box.y0 - 1 and min(b.x1, hi) > max(b.x0, lo) and l not in cap and (text or _CAP.match(l["text"])): top = max(top, b.y1)
            area = pymupdf.Rect(lo, top, hi, box.y0); hit = None
            things = [pymupdf.Rect(d["rect"]) for d in page.get_drawings() if d["rect"].width < W * .97] + [pymupdf.Rect(x["bbox"]) for x in page.get_image_info()]
            for r in things:
                if r.y1 <= area.y1 + 2 and r.y0 >= area.y0 - 2 and lo - 4 <= (r.x0 + r.x1) / 2 <= hi + 4 and max(r.width, r.height) > 1: hit = r if hit is None else hit | r
            if hit is None: continue
            for l in L:
                if l not in cap and l["box"].y1 <= area.y1 + 1 and l["box"].y0 >= area.y0 - 1 and lo - 2 <= (l["box"].x0 + l["box"].x1) / 2 <= hi + 2 and l["box"].intersects(hit + (-12, -12, 12, 12)): hit |= l["box"]
            hit = (hit & page.rect) + (-3, -3, 3, 3); hit.y1 = min(hit.y1, box.y0 - 0.5)
            if hit.width > 40 and hit.height > 20 and (best is None or hit.width * hit.height > best[1].width * best[1].height): best = (page, hit, " ".join(l["text"].strip() for l in cap), colw)
    if best is None: raise SystemExit(f"no Figure {fig} found in {paper}")
    best[0]._doc = doc; return best


def crop(paper, fig, out, dpi=220):
    page, box, cap, _ = locate(paper, fig); page.get_pixmap(clip=box, dpi=dpi).save(str(out)); return dict(file=str(out), inches=(round(box.width / 72, 2), round(box.height / 72, 2)), caption=cap)


def style(paper, fig):
    """What the figure is made of, at printed size. Colours are listed by the area or length they cover."""
    import pymupdf
    page, box, cap, _ = locate(paper, fig); hexa = lambda v: "#" + "".join(f"{round(max(0, min(1, k)) * 255):02X}" for k in v[:3]) if v else None
    T = [s for l in _lines(page) if box.contains((l["box"].tl + l["box"].br) / 2) for s in l["spans"]]; sizes = collections.Counter(); fonts = collections.Counter(); fill = collections.Counter(); line = collections.Counter(); lw = collections.Counter(); ink = collections.Counter(); round_ = square = 0
    for s in T: k = len(s["text"].strip()); sizes[round(s["size"], 1)] += k; fonts[re.sub(r"^[A-Z]{6}\+", "", s["font"])] += k; ink[f"#{s['color']:06X}"] += k
    for d in page.get_drawings():
        r = pymupdf.Rect(d["rect"]) & box
        if r.is_empty and r.width + r.height < 1: continue
        if not box.contains(pymupdf.Point((d["rect"].x0 + d["rect"].x1) / 2, (d["rect"].y0 + d["rect"].y1) / 2)): continue
        if d.get("fill"): fill[hexa(d["fill"])] += r.width * r.height
        if d.get("color") and d.get("width"):
            line[hexa(d["color"])] += max(r.width, r.height)
            if d["width"] < 12: lw[round(d["width"], 2)] += max(r.width, r.height)               # older PyMuPDF reports some widths before scaling, in the hundreds
        if d.get("fill") and r.width > 20 and r.height > 9:
            kinds = [i[0] for i in d["items"]]; round_ += "c" in kinds; square += "re" in kinds or ("l" in kinds and "c" not in kinds)
    pick = lambda C, n=6: [k for k, v in C.most_common(n) if v > .02 * sum(C.values())]
    return dict(inches=(round(box.width / 72, 2), round(box.height / 72, 2)), fonts=pick(fonts, 3), sizes=sorted(pick(sizes, 5)), line_widths=sorted(pick(lw, 4)), fills=[c for c in pick(fill, 9) if c not in ("#FFFFFF", None)][:7], lines=pick(line), text_colours=pick(ink, 5), boxes=dict(rounded=round_, square=square), vector=bool(T or fill or line), caption=cap)


def sheet(refs, out, width=1500):
    """Several published figures on one page, each with its source."""
    from PIL import Image, ImageDraw
    A = []; tmp = pathlib.Path(tempfile.mkdtemp())
    for k, r in enumerate(refs):
        a, _, f = str(r).rpartition(":")
        try: crop(a, f, tmp / f"{k}.png", 200); A.append((r, Image.open(tmp / f"{k}.png").convert("RGB")))
        except (SystemExit, OSError) as e: print(f"  skipped {r}: {e}", file=sys.stderr)
    if not A: raise SystemExit("none of them could be fetched")
    y, x, row, R = 0, 0, [], []
    for r, a in A:                                                    # rows of about equal height
        row.append((r, a)); w = sum(b.width / b.height for _, b in row)
        if w > 3.0: R.append(row); row = []
    if row: R.append(row)
    pages = []
    for row in R:
        h = min(460, (width - 20 * (len(row) + 1)) / sum(b.width / b.height for _, b in row)); pages.append((row, h))
    S = Image.new("RGB", (width, int(sum(h + 48 for _, h in pages) + 16)), "#C9CDD3"); d = ImageDraw.Draw(S); y = 14
    for row, h in pages:
        x = 20
        for r, a in row: w = int(a.width / a.height * h); d.text((x, y), str(r), fill="#1F2328", font_size=17); S.paste(a.resize((w, int(h)), Image.LANCZOS), (x, y + 24)); x += w + 20
        y += int(h) + 48
    S.save(out); return str(out)


def main(a=None):
    for s in (sys.stdout, sys.stderr): getattr(s, "reconfigure", lambda **k: 0)(errors="backslashreplace")       # a GBK console cannot show every symbol
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q = p.add_subparsers(dest="do", required=True)
    f = q.add_parser("find"); f.add_argument("--type", help="one or more of: " + " ".join(TYPES)); f.add_argument("--about", default="", help="topic words in English"); f.add_argument("--look"); f.add_argument("--venue"); f.add_argument("-n", type=int, default=6); f.add_argument("--min-q", type=int, default=4)
    for n in ("crop", "style"): c = q.add_parser(n); c.add_argument("paper"); c.add_argument("fig"); c.add_argument("-o", "--out", default="ref.png")
    s = q.add_parser("sheet"); s.add_argument("refs", nargs="+", help="arXiv id or PDF, colon, figure number"); s.add_argument("-o", "--out", default="refs.png")
    a = p.parse_args(a)
    if a.do == "find":
        for r in find(a.type, a.about, a.look, a.venue, a.n, a.min_q): print(f"  {r['id']}:{r['fig']:<3s} {r['venue']} {r['year']}  {r['type']:9s} {r['look'] or '-':12s} {r['hues']} hues  finish {r['q']}/5  {r['title'][:86]}" + (f"  [{r['dev']}]" if r["dev"] else ""))
    elif a.do == "crop": print(json.dumps(crop(a.paper, a.fig, a.out), ensure_ascii=False))
    elif a.do == "style": print("\n".join(f"  {k}: {v}" for k, v in style(a.paper, a.fig).items()))
    else: print(sheet(a.refs, a.out))


if __name__ == "__main__": main()

"""Keep every round, compare drafts at one glance, and hand over the best round, which is not always the last one.

    python topconf_rounds.py sheet  a.png b.png c.png -o drafts.png            drafts side by side, one look
    python topconf_rounds.py keep   OUT --score 16 --fix 0 --note "..."        store OUT/fig.* as the next round
    python topconf_rounds.py best   OUT                                        put the best round back into OUT

Best: fewest FIX first, then the reviewer's score (or your own while there is no reviewer), then the later round.
"""
from __future__ import annotations
import argparse, json, pathlib, shutil, sys, time


def _log(out): return out / "rounds" / "log.json"


def _read(out): return json.loads(_log(out).read_text(encoding="utf-8")) if _log(out).exists() else []


def keep(out, score=None, fix=0, note="", stem="fig"):
    out = pathlib.Path(out); L = _read(out); n = len(L) + 1; d = out / "rounds" / str(n); d.mkdir(parents=True, exist_ok=True)
    got = [f for f in sorted(out.iterdir()) if f.is_file() and (f.stem == stem or f.name in ("proof.png", "contract.json", "caption.txt", "review.json"))]
    if not got: raise SystemExit(f"nothing named {stem}.* in {out}")
    for f in got: shutil.copy2(f, d / f.name)
    L.append(dict(round=n, score=score, fix=fix, note=note, at=time.strftime("%H:%M"), files=[f.name for f in got])); _log(out).write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
    return n


def best(out, restore=True):
    out = pathlib.Path(out); L = _read(out)
    if not L: raise SystemExit("no round kept yet")
    b = min(L, key=lambda r: (r["fix"], -(r["score"] if r["score"] is not None else -1), -r["round"]))
    if restore:
        for f in b["files"]: shutil.copy2(out / "rounds" / str(b["round"]) / f, out / f)
    return b, L


def sheet(files, out, width=1500, cols=None):
    """Drafts one below the other (wide figures) or side by side, each with its letter, at one common scale."""
    from PIL import Image, ImageDraw
    A = [Image.open(f).convert("RGB") for f in files]; wide = sum(a.width / a.height for a in A) / len(A) > 1.7; cols = cols or (1 if wide else min(3, len(A)))
    w = (width - 20 * (cols + 1)) // cols; A = [a.resize((w, round(a.height * w / a.width)), Image.LANCZOS) for a in A]; rows = [A[i:i + cols] for i in range(0, len(A), cols)]
    H = sum(max(a.height for a in r) + 44 for r in rows) + 20; S = Image.new("RGB", (width, H), "#C9CDD3"); d = ImageDraw.Draw(S); y = 20; k = 0
    for r in rows:
        for j, a in enumerate(r):
            x = 20 + j * (w + 20); d.text((x, y), f"{chr(65 + k)}   {pathlib.Path(files[k]).name}", fill="#1F2328", font_size=18); S.paste(a, (x, y + 26)); k += 1
        y += max(a.height for a in r) + 44
    S.save(out); return out


def main(a=None):
    for s in (sys.stdout, sys.stderr): getattr(s, "reconfigure", lambda **k: 0)(errors="backslashreplace")       # a GBK console cannot show every symbol
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q = p.add_subparsers(dest="do", required=True)
    s = q.add_parser("sheet"); s.add_argument("files", nargs="+"); s.add_argument("-o", "--out", required=True); s.add_argument("--cols", type=int)
    k = q.add_parser("keep"); k.add_argument("out"); k.add_argument("--score", type=float); k.add_argument("--fix", type=int, default=0); k.add_argument("--note", default=""); k.add_argument("--stem", default="fig")
    b = q.add_parser("best"); b.add_argument("out"); b.add_argument("--look", action="store_true", help="only say which one it is")
    a = p.parse_args(a)
    if a.do == "sheet": print(sheet(a.files, a.out, cols=a.cols))
    elif a.do == "keep": print(f"kept as round {keep(a.out, a.score, a.fix, a.note, a.stem)}")
    else:
        r, L = best(a.out, not a.look)
        for x in L: print(f"  {'*' if x is r else ' '} round {x['round']}: FIX {x['fix']}, score {x['score']}  {x['note']}")
        print(f"round {r['round']} is the best" + ("" if a.look else " and is back in place"))


if __name__ == "__main__": main()

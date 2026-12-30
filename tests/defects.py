"""One small figure, drawn once as it should be and then with one mistake at a time. Does the checker say so?

    python tests/defects.py                      the version in this repository
    python tests/defects.py path/to/scripts      another version of the library
"""
import contextlib, inspect, io, pathlib, re, sys, tempfile
getattr(sys.stdout, "reconfigure", lambda **k: 0)(errors="backslashreplace")            # a GBK console cannot show every symbol
LIB = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent / "skills/topconf-figure/scripts"); sys.path.insert(0, str(LIB))
import topconf
from topconf import Fig, Port, INK

PAPER = r"""An encoder $E_\theta$ maps each image to a code $z$. The retriever looks up the $k=5$ items of a memory bank that lie closest to $z$.
The memory bank is filled once and then kept frozen. The decoder reads the code $z$ together with the retrieved items and writes the answer $\hat{y}$.
A reconstruction loss is back-propagated to the encoder only. On our benchmark the accuracy is 81.5\%."""
CONTRACT = {
    "claim": "only the encoder learns; the memory stays frozen",
    "parts": [dict(id="img", name="Image", quote="maps each image to a code"), dict(id="enc", name="Encoder", show=[r"$E_\theta$"], quote=r"An encoder $E_\theta$ maps each image"),
              dict(id="mem", name="Memory bank", quote="The memory bank is filled once and then kept frozen"), dict(id="ret", name="Retriever", show=["$k=5$"], quote="The retriever looks up the $k=5$ items"),
              dict(id="dec", name="Decoder", quote="The decoder reads the code $z$"), dict(id="ans", name="Answer", show=[r"$\hat{y}$"], quote="writes the answer"), dict(id="loss", name="Loss", quote="A reconstruction loss is back-propagated")],
    "links": [{"from": "img", "to": "enc", "quote": "maps each image to a code"}, {"from": "enc", "to": "ret", "label": "$z$", "quote": "that lie closest to $z$"}, {"from": "mem", "to": "ret", "quote": "looks up the $k=5$ items of a memory bank"},
              {"from": ["enc", "ret"], "to": "dec", "quote": "reads the code $z$ together with the retrieved items"}, {"from": "dec", "to": "ans", "quote": "writes the answer"},
              {"from": "loss", "to": "enc", "quote": "back-propagated to the encoder only"}, {"from": "ans", "to": "loss", "quote": "A reconstruction loss"}],
    "order": ["img", "enc", "ret", "dec", "ans"], "values": [dict(show="k=5", quote="the $k=5$ items")]}


def draw(bug=None):
    """396 x 128 pt. Every mistake is one changed line."""
    is_ = lambda *k: bug in k; kw = dict(contract=CONTRACT, source=PAPER) if "contract" in inspect.signature(Fig.__init__).parameters else {}
    f = Fig("neurips", "full", height=150 if is_("headline") else 128, **kw); y = 24 if is_("headline") else 0
    img = f.box(6, 50 + y, 44, 28, "Image", "gray")
    enc = f.box(82, 50 + y, 58, 28, "Encoder", "blue", sub=r"$E_\theta$")
    mem = None if is_("part left out") else f.box(177, 8 + y, 72, 24, "Memory bank", "gray", sub="frozen")
    ret = f.box(184, 50 + (1.0 if is_("off by 1 pt") else 0) + y, 58, 28, {"part renamed": "Fusion hub"}.get(bug, "Retriever"), "purple", sub={"wrong number": "top 10"}.get(bug, "$k=5$"))
    dec = f.box(282, 50 + y, 52, 28, "Decoder", "orange")
    ans = f.box(352, 50 + y, 38, 28, "Answer", "gray", sub={"wrong symbol, the hat is gone": "$y$"}.get(bug, r"$\hat{y}$"))
    loss = f.box(300, 98 + y, 60, 20, "Loss", "red")
    if is_("arrow reversed"): f.link(ret, enc, label="$z$")
    elif not is_("arrow left out"): f.link(enc, ret, label={"wrong label": "$y$"}.get(bug, "$z$"))
    if mem and not is_("arrow to the wrong box"): f.link(mem, ret)
    if is_("arrow to the wrong box"): f.link(mem.r, dec.t, route="hv")
    f.link(img, enc); f.link(ret, dec); f.link(dec, ans)
    f.link(enc.port("b", 0.7), dec.port("b", 0.3), via=[(enc.x + 0.7 * enc.w, 88 + y), (dec.x + 0.3 * dec.w, 88 + y)], label="$z$", label_side="below")
    f.link(ans.b, loss.r, route="vh")
    f.link(loss, enc.port("b", 0.3), route="hv", style="dashed")
    # geometry
    if is_("text on text"): f.text(212, 92 + y, "retrieved items"); f.text(222, 94 + y, "nearest codes")
    if is_("text cut off"): f.text(388, 20 + y, "to the user")
    if is_("label too wide"): f.box(6, 98 + y, 40, 18, "Image encoder", "gray")
    if is_("type too small"): f.text(28, 90 + y, "one image", size=4.5)
    if is_("line through a box"): f.box(100, 100 + y, 40, 16, "Items", "gray")
    if is_("line through a word"): f.text(150, 108 + y, "gradient")
    if is_("arrow ends in the air"): f.links[0]["pts"][-1] = (enc.x - 3, enc.cy)
    if is_("slanted connector"): f.link(Port(28, 78 + y, "b", img), Port(60, 100 + y, "t"), via=[(40, 90 + y)])
    if is_("type too pale"): f.text(28, 90 + y, "one image", color="#C9CED6")
    if is_("boxes overlap"): f.box(300, 60 + y, 52, 28, "Reader", "orange")
    if is_("label across an edge"): f.band(4, 94 + y, 62, 26, "Data"); f.text(66, 112 + y, "one image", size=6.5)
    if is_("two labels that touch"): f.text(8, 96 + y, "one image", ha="left"); f.text(8 + f.measure("one image")[0] + 1.2, 96 + y, "per step", ha="left")
    if is_("six hues"):
        for i, c in enumerate(("#3F74B8", "#CF7420", "#3A8E58", "#7A5BBB", "#C8453C", "#B98A12", "#26868B")): f.dot(10 + 6 * i, 14 + y, 2, c)
    # content
    if is_("arrow that is not in the paper"): f.link(mem.r, dec.t, route="hv")
    if is_("part that is not in the paper"): r = f.box(282, 8 + y, 52, 24, "Reranker", "green"); f.link(mem, r)
    if is_("number that is not in the paper"): f.text(371, 44 + y, "83.2%")
    # form
    if is_("headline"): f.text(198, 10, "Overview of the Retrieval Framework", size=9.5, weight="bold")
    if is_("sentence in the figure"): f.text(8, 124 + y, "The encoder is trained with the loss while all of the items in the memory bank stay as they are", size=6, ha="left")
    if is_("wall of cards"):
        g = Fig("neurips", "full", height=150, **kw)
        for i in range(8): g.box(6 + 97 * (i % 4), 8 + 70 * (i // 4), 91, 62, "The encoder maps\neach image to a code\nand the retriever\nlooks up the items\nof the memory bank", "blue")
        return g
    if is_("too much text"):
        for i in range(9): f.text(8, 6 + 7 * i if i < 5 else 90 + 8 * (i - 5), "encoder retriever decoder memory bank image code answer loss items frozen reads writes", size=6, ha="left")
    return f


# mistake -> what the message about it must say; any other message does not count
BUGS = {"geometry": {"text on text": "text on text", "text cut off": "cut off by the canvas", "label too wide": "too wide for its box", "type too small": "goes below", "line through a box": "runs through 'Items'",
                     "line through a word": "runs through the text 'gradient'", "arrow ends in the air": "does not touch the edge", "slanted connector": "diagonal connector", "type too pale": "has contrast",
                     "boxes overlap": "lies on 'Reader'|'Reader' lies on", "off by 1 pt": " jog|nearly but not quite", "six hues": "hue families", "label across an edge": "lies across the edge of 'Data'", "two labels that touch": "read as one label"},
        "content": {"part left out": "part 'Memory bank' is not in the drawing", "part renamed": "'Fusion hub' is in neither", "part that is not in the paper": "'Reranker' is in neither", "arrow reversed": "points the other way",
                    "arrow left out": "Encoder -> Retriever: no arrow", "arrow to the wrong box": "Memory bank -> Retriever: no arrow", "arrow that is not in the paper": "Memory bank -> Decoder that the contract does not list",
                    "wrong label": "Encoder -> Retriever (carries|should carry)", "wrong symbol, the hat is gone": "without its hat", "wrong number": "the number 10 in", "number that is not in the paper": "the number 83.2 in"},
        "form": {"headline": "is a headline", "sentence in the figure": "is a sentence of", "wall of cards": "a wall of cards", "too much text": "characters of text"}}


def check(bug):
    out = pathlib.Path(tempfile.mkdtemp()) / "f.pdf"; f = draw(bug); links = [list(l["pts"]) for l in f.links]
    with contextlib.redirect_stdout(io.StringIO()): r = f.save(out)
    topconf.plt.close(f.fig); return r["issues"], r["notes"]


if __name__ == "__main__":
    base = check(None); print(f"topconf {topconf.__version__}\nas it should be: {len(base[0])} FIX, {len(base[1])} look", *(("   " + m) for m in base[0] + base[1]), sep="\n")
    clean = set(base[0] + base[1]); total = {}
    for kind, L in BUGS.items():
        hit = 0; print(f"\n{kind}")
        for b in L:
            i, n = check(b); i, n = [[m for m in M if m not in clean and re.search(L[b], m)] for M in (i, n)]; hit += bool(i or n)
            print(f"  {'FIX ' if i else 'look' if n else 'MISS'}  {b:32s} {(i + n + [''])[0][:120]}")
        total[kind] = (hit, len(L))
    print("\n" + ", ".join(f"{k} {a}/{b}" for k, (a, b) in total.items()))
    if "contract" in inspect.signature(Fig.__init__).parameters: sys.exit(0 if not base[0] and all(a == b for a, b in total.values()) else 1)

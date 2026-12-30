"""NeurIPS, full width (5.50 in): two lanes joined by one library.

Claim: limits set from venue templates and from measurements of accepted papers become checks that every new figure must pass.
Data: nothing is plotted. The counts are the ones in references/evidence.md; every small drawing is a schematic.
Contract: contract.json lists the parts and arrows with quotes from source.md; save() checks the drawing against both.

Shape: a sheet with a folded corner is a document, a rounded box is a step.
Colour: grey is built once, blue runs for every figure, red is the one relation the figure argues for.
"""
import pathlib, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

# ---------------------------------------------------------------- layout, in points
H = 169
X0, X1, NAME = 66, 376, 14                                        # left and right edge of all three rows; left edge of the lane names
ONCE, LIB, EACH = (7, 54), (70, 31), (122, 31)                    # top and height of each row
GAP, FORK, PAD = 15.5, 22, 5                                      # between neighbours; where a line splits in two; lane edge to its boxes
SMALL = 6.5                                                       # descriptions and line labels; names and counts are 7, lane names 7.5
MID, PEN, BLOCK = ONCE[0] + ONCE[1] / 2, TONES["white"]["line"], "#C9CFD6"      # main line of the upper lane; stroke and fill of the small drawings

f = Fig("neurips", "full", height=H, contract=OUT / "contract.json", source=OUT / "source.md")
for tone, top, bottom, mid, name in (("gray", ONCE[0] - PAD, sum(LIB) + PAD, MID, "Build once"), ("blue", EACH[0] - PAD, H - 2, EACH[0] + EACH[1] / 2, "Every figure")):
    f.band(2, top, f.W - 4, bottom - top, tone=tone); f.text(NAME, mid, name, 7.5, TONES[tone]["ink"], ha="left", weight="bold", role="title")

# ---------------------------------------------------------------- upper lane: built once
y = ONCE[0] + 4.8                                                 # the two sheets behind rise 4.8, so the pile is level with the sample
papers = f.sheet(X0, y, 76, 2 * (MID - y), "Accepted papers\n29,427", "ICML, NeurIPS, ICRA\n2025 and 2026", copies=3)
sample = f.sheet(papers.x1 + GAP, ONCE[0], 66, ONCE[1], "Stratified sample\n1,079 papers", va="top")
for i, s in enumerate(["random, by topic", "top-scored", "well-presented", "award, most cited"]):      # the strata, bars of equal size: no counts implied
    y = ONCE[0] + 19.9 + 8 * i; f.rect(sample.x + 3, y, 60, 7.4, "#EBEEF1", r=1, z=3.5); f.text(sample.x + 6, y + 3.3, s, SMALL, MUTED, ha="left", box=sample)

x = sample.x1 + FORK; ways = []
for (y, h), name, count, what in zip(split(ONCE[0], sum(ONCE), 2, gap=6), ("Measure", "Read"),
                                     ("3,244 figures", "2,043 figures"), ("text size, line width, fonts", "types, looks, what works")):
    n = f.box(x, y, X1 - x, h, tone="gray", fill="white", name=name); ways.append(n)
    f.block(x + 6, n.cy, name, box=n); f.block(x + 40, n.cy, count, what, box=n)

# ---------------------------------------------------------------- lower lane: run for every figure
cols = split(X0, X1, [48, 48, 54, 56, 42], gap=GAP); y, h = EACH
contract = f.sheet(cols[0][0], y, cols[0][1], h, "Contract", "parts, links,\nquotes", tone="blue")
artist, checks, review = (f.box(*c0, h, name, "blue", sub=sub, fill="white") for c0, name, sub in zip([(c[0], y, c[1]) for c in cols[1:4]], ("Figure artist", "Checks", "Figure critic"),
                          ("sub-agent,\nprint size", "geometry, form,\ncontract", "reads the picture\nbefore the paper")))
result = f.bind("result", f.sheet(cols[4][0], y, cols[4][1], h, "PDF and\ncaption", tone="blue"))

# ---------------------------------------------------------------- the library: one compartment straight above each box of the lower lane
lib = f.box(8, LIB[0], X1 - 8, LIB[1], tone=dict(TONES["gray"], line=PEN), fill="white", r=4, name="Rules and parts library", lw=0.8)
f.block(NAME, lib.cy, "Rules and\nparts library", box=lib); f.line([(59, lib.y + 5), (59, lib.y1 - 5)], TONES["gray"]["mid"], 0.6, z=4)
cell = f.cells(lib, ["Figure types", "Part code", "Check script", "Sizes", "Palette"], centers=[n.cx for n in (contract, artist, checks, review, result)])
f.bind("code", cell["Part code"]); f.bind("script", cell["Check script"])       # compartments are not boxes, so the contract has to be told
gy = lib.y + 11                                                   # centre line of the small drawings, each about 12 high

w, g = 10.4, 2.6; x = cell["Figure types"].cx - (3 * w + 2 * g) / 2                         # three layouts: in a row, two lanes, one part enlarged
for i in range(3): f.rect(x + i * (w + g), gy - 6, w, 12, "white", PEN, r=1); f.rect(x + 1.45 + i * 2.8, gy - 1.4, 1.9, 2.8, BLOCK, z=4.1)
x += w + g; f.rect(x + 1.7, gy - 4.1, w - 3.4, 3.6, BLOCK, z=4.1); f.rect(x + 1.7, gy + 0.4, w - 3.4, 3.6, BLOCK, z=4.1)
x += w + g; f.rect(x + w / 2 - 1.5, gy - 4.2, 3, 2.6, BLOCK, z=4.1); f.rect(x + 1.7, gy - 0.4, w - 3.4, 4.6, BLOCK, z=4.1)
c = cell["Part code"].cx; f.icon("code", c - 6.5, gy - 6.5, 13, PEN, lw=0.7); f.line([(c + 1.2, gy - 4.3), (c - 1.2, gy + 4.3)], PEN, 0.7, z=5)
f.icon("list-checks", cell["Check script"].cx - 6.5, gy - 6.5, 13, PEN, lw=0.7)
c = cell["Sizes"].cx; f.rect(c - 12, gy - 6, 24, 6, "white", PEN, r=1); f.dim(c - 12, gy + 3.6, c + 12, gy + 3.6, "", color=PEN)
for i, k in enumerate(["blue", "orange", "green", "purple"]):     # pale on purpose: red stays the only strong colour
    for j, q in enumerate(["mid", "fill"]): f.rect(cell["Palette"].cx - 12.6 + i * 6.6, gy - 6 + j * 6.6, 5.4, 5.4, TONES[k][q], TONES[k]["mid"], 0.6, 0.8)

# ---------------------------------------------------------------- connectors
f.link(Port(papers.x1, MID, "r", papers), sample); f.fan(sample, ways)
f.merge([n.r for n in ways], lib.r, trunk=386.5)
for a, b in zip([contract, artist, checks, review], [artist, checks, review, result]): f.link(a, b)
f.merge([checks.b, review.b], artist.b, trunk=162.5, labels=["fix", "revise"], label_side="left", color=MUTED)
f.link(cell["Part code"], artist, label="parts")
f.link(cell["Check script"], checks, label="limits", color=OURS, lw=1.7, label_weight="bold", label_size=f.base)      # the claim: the only red thing in the figure

f.save(OUT / "fig.pdf", preview=OUT / "fig.png")

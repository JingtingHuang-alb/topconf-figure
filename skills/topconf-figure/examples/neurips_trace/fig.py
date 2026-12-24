"""NeurIPS, text width (5.50 in): one tool-using answer as a trace of cards, with a margin that says what each output does.

Claim: a wrong number passes unnoticed until the model prints the primes themselves.
Data: data.json, written by make_data.py, which runs the code. The words are written by hand to show the layout; they are not a model's output.
"""
import json, pathlib, re, sys
OUT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1] / "scripts"))
from topconf import *

d = json.loads((OUT / "data.json").read_text()); C, O = d["cells"], d["output"]; BAD, GOOD = "red", "green"; odd = re.compile(r"\b(" + "|".join(map(str, d["not_prime"])) + r")\b")
F = Fig("neurips", "full", height=199, look="line")
rows = [dict(who="Task", text="How many primes below 10,000 are palindromes?"),
        dict(who="Model", sub="turn 1", text=C["first"], tone="blue", mono=True, marks={"int(n**.5)": BAD}),
        dict(who="Python", text=O["first"], tone="gray", fill="#F3F4F6", mono=True, marks={O["first"]: BAD}),
        dict(who="Model", sub="turn 2", text="# 26 looks high: look at the primes first\n" + C["check"], tone="blue", mono=True),
        dict(who="Python", text=O["check"], tone="gray", fill="#F3F4F6", mono=True, marks={odd: BAD}),
        dict(who="Model", sub="turn 3", text=C["fixed"], tone="blue", mono=True, marks={"int(n**.5) + 1": GOOD}),
        dict(who="Python", text=O["fixed"], tone="gray", fill="#F3F4F6", mono=True, marks={O["fixed"]: GOOD}),
        dict(who="Answer", text="20", marks={"20": GOOD})]
N = F.turns(4, 4, 300, rows, who_w=33, gap=3.6)

# ---------------------------------------------------------------- margin: what each output does, level with its card
for k, ic, tone, s in ((2, "x", BAD, "Wrong, but nothing\nin it says so"), (4, "search", BAD, "Six of these are\nnot prime"), (6, "check", GOOD, "Correct once the\nrange is fixed")):
    c = TONES[tone]; F.icon(ic, N[k].x1 + 9, N[k].cy - 4.5, 9, color=c["line"], lw=1.1); F.text(N[k].x1 + 22, N[k].cy, s, 6.5, c["ink"], ha="left")
F.save(OUT / "fig.pdf", preview=OUT / "fig.png")

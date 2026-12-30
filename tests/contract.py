"""Ways of drawing one relation that the contract check must all understand. python tests/contract.py"""
import contextlib, io, pathlib, sys, tempfile
getattr(sys.stdout, "reconfigure", lambda **k: 0)(errors="backslashreplace")            # a GBK console cannot show every symbol
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "skills/topconf-figure/scripts"))
from topconf import Fig, Port, plt
from topconf_contract import Contract, Source, compare
P = lambda *names, **kw: [dict(id=n.lower().replace(" ", "_"), name=n, quote=n, **kw) for n in names]
L = lambda *pairs: [{"from": a, "to": b, "quote": "x"} for a, b in pairs]
out = pathlib.Path(tempfile.mkdtemp()) / "f.pdf"; bad = 0


def run(name, parts, links, draw, expect=(), source=None, notes=(), **more):
    """expect: words that the FIX lines must contain, one group each; none means the drawing is right."""
    global bad
    f = Fig("neurips", "full", height=120, contract=dict(claim="c", parts=parts, links=links, **more), source=source); draw(f)
    with contextlib.redirect_stdout(io.StringIO()): r = f.save(out)
    plt.close(f.fig); I = [i for i in r["issues"] if not i.startswith("contract:")]; ok = (not I) if not expect else all(any(e in i for i in I) for e in expect) and len(I) >= len(expect); ok &= all(any(e in i for i in r["notes"]) for e in notes)
    bad += not ok; print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + ("" if ok else "\n        " + "\n        ".join(I + ["look " + n for n in r["notes"]])))


def merge(f): a, b, c = f.box(8, 20, 60, 20, "Alpha"), f.box(8, 70, 60, 20, "Beta"), f.box(160, 45, 60, 20, "Gamma"); f.merge([a, b], c)
def fan(f): a, b, c = f.box(8, 45, 60, 20, "Gamma"), f.box(160, 20, 60, 20, "Alpha"), f.box(160, 70, 60, 20, "Beta"); f.fan(a, [b, c])
def through(f): a, b, c, o = f.box(8, 45, 60, 20, "Alpha"), f.box(80, 5, 60, 20, "Beta"), f.box(200, 45, 60, 20, "Gamma"), f.op(110, 55); f.link(a, o); f.link(b, o); f.link(o, c)
def branch(f): a, b, c = f.box(8, 20, 60, 20, "Alpha"), f.box(200, 20, 60, 20, "Beta"), f.box(120, 80, 60, 20, "Gamma"); f.link(a, b); f.link(Port(150, 30, "b"), c.t)
def join(f): a, b, c = f.box(8, 20, 60, 20, "Alpha"), f.box(200, 20, 60, 20, "Gamma"), f.box(120, 80, 60, 20, "Beta"); f.link(a, b); f.link(c.t, Port(150, 30, "b"))
def area(f): a = f.bind("alpha", f.area(8, 20, 60, 30)); f.dot(20, 30); f.dot(40, 40); f.text(38, 58, "Alpha"); b = f.box(160, 25, 60, 20, "Beta"); f.link(a, b)
def tokens(f): a = f.bind("alpha", f.tokens(8, 40, 5)); f.text(24, 54, "Alpha"); b = f.box(160, 33, 60, 20, "Beta"); f.link(a, b)
def inner(f): a = f.box(8, 20, 60, 20, "Alpha"); f.band(150, 10, 90, 60, "Beta"); c = f.box(160, 34, 40, 16, "in"); f.link(a.port("r", 0.9), c)
def circles(f): a, b = f.circle(30, 40, 9, "$x$", name="Alpha"), f.circle(120, 40, 9, "$y$", name="Beta"); f.text(30, 58, "Alpha"); f.text(120, 58, "Beta"); f.edge(a, b, bend=0.1)
def hand(f): a, b = f.box(8, 20, 60, 20, "Alpha"), f.box(160, 60, 60, 20, "Beta"); f.vec(68, 30, 160, 70); f.means(a, b)
def both(f): a, b = f.box(8, 20, 60, 20, "Alpha"), f.box(160, 20, 60, 20, "Beta"); f.link(a, b, head="both")
def group(f): a = f.box(8, 40, 60, 20, "Alpha"); b, c = f.box(160, 20, 50, 20, "Beta"), f.box(160, 60, 50, 20, "Gamma"); g = f.group([b, c], "Stage two"); f.link(a, g)
def chinese(f): a, b = f.box(8, 20, 60, 20, "编码器"), f.box(160, 20, 60, 20, "记忆库"); f.link(a, b)
def twice(f): a, b, c = f.box(8, 20, 60, 20, "Alpha"), f.box(160, 20, 60, 20, "Beta"), f.box(160, 60, 60, 20, "Beta"); f.fan(a, [b, c])
def nameless(f): a, b = f.bind("alpha", f.box(8, 20, 60, 20, "$x$")), f.box(160, 20, 60, 20, "Beta"); f.link(a, b)
def stage(f): f.band(4, 4, 300, 80, "Stage"); a, b, o = f.box(12, 40, 60, 20, "Alpha"), f.box(200, 40, 60, 20, "Beta"), f.op(130, 50); f.link(a, o); f.link(o, b)
def dash(f): a, b = f.box(8, 20, 60, 20, "Alpha"), f.box(160, 20, 60, 20, "Beta"); f.link(a, b, head="none", style="dashed")


print("one relation, many ways to draw it")
run("two sources joining in one trunk", P("Alpha", "Beta", "Gamma"), L(("alpha", "gamma"), ("beta", "gamma")), merge)
run("one source feeding two", P("Alpha", "Beta", "Gamma"), L(("gamma", "alpha"), ("gamma", "beta")), fan)
run("through an operator", P("Alpha", "Beta", "Gamma"), L(("alpha", "gamma"), ("beta", "gamma")), through)
run("a branch that leaves a line", P("Alpha", "Beta", "Gamma"), L(("alpha", "beta"), ("alpha", "gamma")), branch)
run("a branch that joins a line", P("Alpha", "Beta", "Gamma"), L(("alpha", "gamma"), ("beta", "gamma")), join)
run("a part made of loose shapes", P("Alpha", "Beta"), L(("alpha", "beta")), area)
run("a part made of tokens", P("Alpha", "Beta"), L(("alpha", "beta")), tokens)
run("an arrow to something inside a part", P("Alpha", "Beta"), L(("alpha", "beta")), inner)
run("circles and a curved edge", P("Alpha", "Beta"), L(("alpha", "beta")), circles)
run("an arrow drawn by hand", P("Alpha", "Beta"), L(("alpha", "beta")), hand)
run("an arrow with two heads", P("Alpha", "Beta"), L(("alpha", "beta"), ("beta", "alpha")), both)
run("an arrow to a whole region", P("Alpha") + P("Beta", "Gamma", region="two"), L(("alpha", "two")), group, regions=[dict(id="two", name="Stage two")])
run("Chinese labels, English paper", [dict(id="a", name="编码器", alias=["Encoder"], quote="the encoder"), dict(id="b", name="记忆库", alias=["Memory"], quote="the memory")], L(("a", "b")), chinese, source="the encoder reads the memory x")
run("a tie, not an arrow", P("Alpha", "Beta"), [dict(L(("alpha", "beta"))[0], line=True)], dash)
run("an operator inside a named region", P("Alpha", "Beta", region="stage"), L(("alpha", "beta")), stage, regions=[dict(id="stage", name="Stage")])
run("a part drawn twice on purpose", P("Alpha") + P("Beta", count=2), L(("alpha", "beta")), twice)
print("things that must be reported")
run("a second head that nobody asked for", P("Alpha", "Beta"), L(("alpha", "beta")), both, expect=["Beta -> Alpha that the contract does not list"])
run("a bound shape without its name", P("Alpha", "Beta"), L(("alpha", "beta")), nameless, expect=["its name is not written"])
run("a line without a head, where an arrow was asked for", P("Alpha", "Beta"), L(("alpha", "beta")), dash, notes=["drawn as a line without a head"])

print("quotes, names and what a reader saw")
S = Source("The en-\ncoder $E_{\\theta}$ maps \\emph{each image} to a code~$z$ \\cite{a,b}. It has 128 units; the rate is 0.5\\%.")
for q, want in (("encoder $E_\\theta$ maps each image", True), ("The encoder ... a code $z$", True), ("a code ... The encoder", False), ("the encoder maps every image", False), ("the rate is 0.5%", True), ("E_θ maps each image", True)):
    ok = S.has(q) == want; bad += not ok; print(f"  {'ok  ' if ok else 'FAIL'}  {'found' if want else 'refused'}: {q}")
from topconf_contract import _stands
for w, t, want in ((r"$\hat{z}_k$", "$z_k$", "accent"), ("$z_k$", r"$\hat{z}_k$", "accent"), ("$z_k$", "$z_{k+1}$", None), ("$K$", "$k$ steps", None), ("$K$", r"$\mathbf{K}$", "weight"), (r"$\hat{z}_k$", r"$\psi(\hat{z}_k)$", "yes"), ("$x$", "$f(x)$", "yes"), ("$k=5$", "top k = 5", "yes"), ("ẑ_k", r"code $\hat{z}_k$", "yes"), ("Qwen3", "LLM (Qwen3)", "yes")):
    ok = _stands(w, [t]) == want; bad += not ok; print(f"  {'ok  ' if ok else 'FAIL'}  {w} in {t}: {want}")
C = Contract(dict(parts=P("Image encoder", "Memory bank", "Decoder"), links=L(("image_encoder", "memory_bank"), ("memory_bank", "decoder"))))
r = compare(C, dict(parts=["Image Encoder", "memory banks", "Decoder"], links=[["image encoder", "Memory Bank", ""], ["Decoder", "Memory bank", ""], ["Image encoder", "Decoder", ""]]))
ok = r["ok"] == 1 and len(r["misread"]) == 1 and len(r["extra"]) == 1 and not r["lost"]; bad += not ok; print(f"  {'ok  ' if ok else 'FAIL'}  one link read right, one the wrong way round, one that is not there {'' if ok else r}")
C = Contract(dict(parts=P("Alpha", "Beta") + [dict(id="g", name="Left diagram", quote="x", silent=True)], links=[dict(l, label=t) for l, t in zip(L(("alpha", "beta"), ("alpha", "g")), (r"$\sigma_1$", ""))]))
r = compare(C, dict(parts=["Alpha", "⊙", "Beta"], links=[["Alpha", "⊙", "σ_i"], ["⊙", "Beta", ""]]))
ok = r["ok"] == 1 and not r["lost"] and not r["misread"] and not r["extra"] and r.get("open") == 1; bad += not ok; print(f"  {'ok  ' if ok else 'FAIL'}  through a circled dot, and past a part without a printed name {'' if ok else r}")
from topconf_check import _say
old, sys.stdout = sys.stdout, io.TextIOWrapper(io.BytesIO(), encoding="gbk"); crash = 0
try: _say("  FIX  '\u015c^(k)' is not in the drawing")
except UnicodeError: crash = 1
sys.stdout = old; bad += crash; print(f"  {'FAIL' if crash else 'ok  '}  a GBK console gets a symbol's code instead of a crash")
print(f"{bad} failed"); sys.exit(1 if bad else 0)

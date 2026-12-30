"""The contract of a figure, and three checks against it.

A contract lists what the figure must show: regions, parts and links, each with a stable id and the sentence of the
paper it rests on. It is written BEFORE drawing. Three things are then compared with it:

    the paper      python topconf_contract.py source  contract.json paper.txt     is every quote really in the paper?
    the drawing    f = Fig(..., contract="contract.json", source="paper.txt")      f.save() compares parts, links, labels, numbers
    the reader     python topconf_contract.py compare contract.json seen.json      what someone read off the picture alone

The format, with every field that is understood (only parts need all of id, name and quote):

    {"claim": "...",
     "regions": [{"id": "train", "name": "Training", "weight": 2}],
     "parts":   [{"id": "enc", "name": "Encoder", "region": "train", "show": ["$E_\\theta$"], "quote": "...", "alias": ["Image encoder"]}],
     "links":   [{"from": "enc", "to": "dec", "label": "$z$", "quote": "..."}],
     "order":   ["enc", "dec"],
     "values":  [{"show": "k = 5", "quote": "..."}],
     "must":    [{"id": "m1", "say": "only the encoder is trained", "quote": "..."}],
     "skip":    ["data augmentation: section 4 covers it"]}
"""
from __future__ import annotations
import difflib, json, pathlib, re, sys, unicodedata

_CJK = re.compile(r"[\u3400-\u9fff]")
_GREEK = {n: c for n, c in zip("alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi pi rho sigma tau upsilon phi varphi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Phi Psi Omega".split(),
                              "α β γ δ ε ε ζ η θ θ ι κ λ μ ν ξ π ρ σ τ υ φ φ χ ψ ω Γ Δ Θ Λ Ξ Π Σ Φ Ψ Ω".split())}


# ---------------------------------------------------------------- text
def plain(s):
    """LaTeX, Markdown and PDF text reduced to one comparable form."""
    s = unicodedata.normalize("NFKC", str(s)); s = re.sub(r"-\s*\n\s*(?=[a-z])", "", s)
    s = re.sub(r"\\(?:cite\w*|ref|eqref|autoref|cref|label|footnote)\*?(?:\[[^\]]*\])*\{[^{}]*\}", " ", s)
    s = re.sub(r"\\(?:emph|text\w*|math\w+|bm|boldsymbol|operatorname\*?|(?:wide)?(?:hat|tilde)|bar|overline|vec|mbox|left|right|big|Big|xspace|noindent|smallskip|quad|qquad|item|paragraph|noindent)\b\s*", " ", s)
    s = re.sub(r"\\([A-Za-z]+)", lambda m: _GREEK.get(m.group(1), m.group(1)), s)
    for a, b in ("‘’`´", "'"), ("“”„", '"'), ("–—−‐‑", "-"):
        for c in a: s = s.replace(c, b)
    s = re.sub(r"''", '"', s); s = re.sub(r"[$\\{}~*_^]|\\[,;:! ]", " ", s); s = re.sub(r"\s*([()\[\],.;:+=<>|/-])\s*", r"\1", s)
    return re.sub(r"\s+", " ", s).strip().lower()


_ACCENT = {"hat": "hat", "widehat": "hat", "tilde": "tilde", "widetilde": "tilde", "bar": "bar", "overline": "bar", "vec": "vec", "dot": "dot"}
_WEIGHT = {"mathbf": "bold", "bm": "bold", "boldsymbol": "bold", "textbf": "bold", "mathcal": "cal", "mathscr": "cal", "mathbb": "bb"}
_SILENT = "mathrm text textrm mathsf mathtt operatorname textnormal textit emph mathit left right big Big bigl bigr displaystyle limits".split()


def _math(t):
    """A formula with accents, weights and indices kept: \\hat{\\mathbf{z}}_k -> hat(bold(z))_{k}. A hat makes another quantity, so it must survive."""
    def group(i):
        while i < len(t) and t[i] == " ": i += 1
        if i >= len(t): return "", i
        if t[i] == "{":
            d, j = 1, i + 1
            while j < len(t) and d: d += {"{": 1, "}": -1}.get(t[j], 0); j += 1
            return t[i + 1:j - 1], j
        m = re.match(r"\\[A-Za-z]+\s*(?:\{[^{}]*\})?|\\.", t[i:]); return (m.group(0), i + m.end()) if m else (t[i], i + 1)
    out, i, idx = "", 0, {}

    def flush():
        s = "".join(f"{k}{{{idx[k]}}}" for k in "_^" if k in idx); idx.clear(); return s
    while i < len(t):
        c = t[i]
        if c in "_^": g, i = group(i + 1); idx[c] = _math(g); continue
        if c == " " or c in "{}": i += 1; continue
        out += flush(); m = re.match(r"\\([A-Za-z]+|.)", t[i:])
        if m:
            k = m.group(1); i += m.end()
            if k in _ACCENT or k in _WEIGHT: g, i = group(i); out += f"{_ACCENT.get(k) or _WEIGHT[k]}({_math(g)})"
            elif k in _SILENT or k in ",;:! ": pass
            else: out += _GREEK.get(k, k)
            continue
        out += {"′": "'", "−": "-"}.get(c, c); i += 1
    return out + flush()


def symbol(s):
    """A label with its formulas in comparable form and its words in lower case: 'Code $\\hat{z}_k$' and 'code ẑ_k' both give 'code hat(z)_{k}'."""
    s = unicodedata.normalize("NFKD", str(s)); s = re.sub("([A-Za-z\u0370-\u03ff])([\u0302\u0303\u0304\u0305\u0307\u20d7])", lambda m: "$\\" + {"\u0302": "hat", "\u0303": "tilde", "\u0304": "bar", "\u0305": "bar", "\u0307": "dot", "\u20d7": "vec"}[m.group(2)] + "{" + m.group(1) + "}$", s)
    out = []
    for k, p in enumerate(re.split(r"(?<!\\)\$", s)):
        if k % 2: out.append(_math(p))
        else:
            p = re.sub(r"([_^])(\([^()\s]*\))", r"\1{\2}", re.sub(r"\\([A-Za-z]+)", lambda m: _GREEK.get(m.group(1), m.group(1)), p)); p = re.sub(r"[A-Za-z]{2,}", lambda m: m.group(0).lower(), p); out.append(re.sub(r"([_^])(\w+)", r"\1{\2}", re.sub(r"\s*([=<>+,])\s*", r"\1", p)))
    return re.sub(r"\s+", " ", re.sub(r"(?<=[)}\w]) (?=[_^]\{)", "", "".join(out))).strip()


def _bare(s, weights=True):
    """symbol() without its weights (bold, script), and without its accents too when weights is False."""
    for k in ("bold", "cal", "bb") + (() if weights else ("hat", "tilde", "bar", "vec", "dot")):
        while re.search(rf"\b{k}\(([^()]*(?:\([^()]*\)[^()]*)*)\)", s): s = re.sub(rf"\b{k}\(([^()]*(?:\([^()]*\)[^()]*)*)\)", r"\1", s)
    return s


_LEFT = r"(?<![\w{])" + "".join(rf"(?<!{k}\()" for k in ("bold", "cal", "bb", "hat", "tilde", "bar", "vec", "dot"))        # not inside another symbol


def _stands(want, texts):
    """How a symbol stands in some labels: 'yes', 'weight' (only bold or script differs), 'accent' (a hat, tilde or bar differs) or None."""
    for name, f in (("yes", lambda s: s), ("weight", _bare), ("accent", lambda s: _bare(s, False))):
        w = f(symbol(want))
        if w and any(re.search((_LEFT if re.match(r"\w", w) else "") + re.escape(w) + (r"(?![\w_^])" if re.search(r"\w$", w) else ""), f(symbol(t))) for t in texts): return name
    return None


def _key(s):
    """A name without spaces, hyphens, plurals and bold: 'Tool encoders' = 'tool-encoder'. Hats and the case of single letters stay: z_k is not \\hat z_k, k is not K."""
    w = re.findall(r"[A-Za-z0-9\u0370-\u03ff\u3400-\u9fff]+", _bare(symbol(s)).replace("*", " star ")); return "".join(re.sub(r"(?<=[a-z]{3})s$", "", k.lower() if len(k) > 1 else k) for k in w)


def _words(s, math=False): return [w for w in re.findall(r"[a-z]{4,}", plain(s if math else re.sub(r"\$[^$]*\$", " ", str(s))))]


def _stem(w): return re.sub(r"(ations?|ings?|ed|es|s|ers?|ors?|al|ly|ments?|ions?|e)$", "", w)


class Source:
    def __init__(self, text):
        self.raw = text; self.p = plain(text); self.squash = re.sub(r"\s", "", self.p); self.stems = {_stem(w) for w in _words(text, True)}; self.cjk = bool(_CJK.search(text))

    @classmethod
    def load(cls, x):
        if x is None or isinstance(x, Source): return x
        s = str(x)
        if len(s) < 1000 and "\n" not in s and pathlib.Path(s).is_file():
            if s.lower().endswith(".pdf"):
                import subprocess
                s = subprocess.run(["pdftotext", s, "-"], capture_output=True, text=True).stdout
            else: s = pathlib.Path(s).read_text(encoding="utf-8", errors="replace")
        return cls(s)

    def has(self, quote):
        """Is this passage in the paper, word for word? An ellipsis stands for left-out words."""
        at = 0
        for piece in re.split(r"\.\.\.|…|\[…\]", str(quote)):
            q = re.sub(r"\s", "", plain(piece)).strip('.,;:"\'')
            if not q: continue
            i = self.squash.find(q, at)
            if i < 0: return False
            at = i + len(q)
        return at > 0

    def nearest(self, quote):
        q = plain(quote); S = [k.strip() for k in re.split(r"(?<=[.;:?!])", self.p) if len(k.strip()) > 12]
        if not S: return ""
        w = set(q.split()); S = sorted(S, key=lambda k: -len(w & set(k.split())) / (len(set(k.split())) ** 0.3 + 1))[:12]
        return max(S, key=lambda k: difflib.SequenceMatcher(None, q, k).ratio())

    def knows(self, label):
        """Share of a label's content words that the paper uses at all (1 when there is nothing to look up)."""
        w = _words(label); return 1.0 if not w else sum(_stem(k) in self.stems for k in w) / len(w)


# ---------------------------------------------------------------- the contract itself
class Contract:
    def __init__(self, d):
        self.d = d; L = lambda k: [dict(x) if isinstance(x, dict) else x for x in d.get(k) or []]
        self.regions, self.parts, self.values, self.must, self.order, self.skip = L("regions"), L("parts"), L("values"), L("must"), list(d.get("order") or []), L("skip"); self.links = []
        for l in L("links"):                        # "from" and "to" may be lists: one entry for each pair
            A = l["from"] if isinstance(l["from"], list) else [l["from"]]; B = l["to"] if isinstance(l["to"], list) else [l["to"]]
            self.links += [dict(l, **{"from": a, "to": b}) for a in A for b in B]
        self.name = {x["id"]: x.get("name", x["id"]) for x in self.regions + self.parts if "id" in x}

    @classmethod
    def load(cls, x):
        if x is None or isinstance(x, Contract): return x
        return cls(x if isinstance(x, dict) else json.loads(pathlib.Path(x).read_text(encoding="utf-8")))

    def shape(self):
        """Mistakes in the contract as such."""
        out = []; ids = [x.get("id") for x in self.regions + self.parts]
        if not self.parts: out.append("no parts: list what the figure shows")
        for i in sorted({i for i in ids if ids.count(i) > 1 and i}): out.append(f"id '{i}' is used twice")
        for p in self.parts:
            if not p.get("id") or not p.get("name"): out.append(f"a part without id or name: {json.dumps(p, ensure_ascii=False)[:60]}")
            elif not p.get("quote"): out.append(f"part '{p['name']}' has no quote: which sentence of the paper says it exists?")
            if p.get("region") and p["region"] not in ids: out.append(f"part '{p.get('name')}' is in region '{p['region']}', which is not listed")
        for l in self.links:
            for k in ("from", "to"):
                if l[k] not in ids: out.append(f"link {l['from']} -> {l['to']}: '{l[k]}' is not the id of a part or region")
            if not l.get("quote"): out.append(f"link {self.name.get(l['from'], l['from'])} -> {self.name.get(l['to'], l['to'])} has no quote")
        for i in self.order:
            if i not in ids: out.append(f"order names '{i}', which is not listed")
        touched = {l[k] for l in self.links for k in ("from", "to")}
        for p in self.parts:
            if self.links and p.get("id") not in touched and p.get("region") not in touched and not p.get("alone"): out.append(f"part '{p.get('name')}' has no link: say what feeds it, or mark it \"alone\": true")
        return out

    def against(self, src):
        """Quotes that the paper does not contain."""
        src = Source.load(src); out = []
        for kind, X in ("part", self.parts), ("link", self.links), ("value", self.values), ("must", self.must):
            for x in X:
                q = x.get("quote")
                if q and not src.has(q):
                    who = x.get("name") or x.get("show") or x.get("say") or f"{self.name.get(x.get('from'), x.get('from'))} -> {self.name.get(x.get('to'), x.get('to'))}"
                    out.append(f"{kind} '{_cut(who)}': its quote is not in the paper. You wrote '{_cut(q, 70)}'; nearest: '{_cut(src.nearest(q), 110)}'")
        return list(dict.fromkeys(out))


def _cut(s, n=34):
    s = str(s).replace("\n", " "); return s if len(s) <= n else s[:n - 1] + "…"


# ---------------------------------------------------------------- the drawing against the contract
def _shape(x):
    """Nodes in whatever a part-drawing call returned."""
    if x is None: return []
    if hasattr(x, "_tc_node"): return [x._tc_node]
    if hasattr(x, "node") and hasattr(x, "side"): return _shape(x.node)
    if hasattr(x, "x1") and hasattr(x, "y1"): return [x]
    if isinstance(x, dict): return [n for v in x.values() for n in _shape(v)]
    if isinstance(x, (list, tuple, set)): return [n for v in x for n in _shape(v)]
    return [n for k in ("bars", "cells", "box", "nodes") if hasattr(x, k) for n in _shape(getattr(x, k))]


def _span(N): return min(n.x for n in N), min(n.y for n in N), max(n.x1 for n in N), max(n.y1 for n in N)


def _near(p, seg):
    (x0, y0), (x1, y1) = seg; dx, dy = x1 - x0, y1 - y0; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - x0) * dx + (p[1] - y0) * dy) / L)); return ((p[0] - x0 - t * dx) ** 2 + (p[1] - y0 - t * dy) ** 2) ** 0.5


class Drawn:
    """Which drawn shapes stand for which part, and which part leads to which."""
    def __init__(self, F, C):
        self.F, self.C = F, C; self.own = {k: list(v) for k, v in F.bound.items()}; self.auto = []
        taken = {id(n) for v in self.own.values() for n in v}
        for p in C.parts + C.regions:                                      # a box that carries the part's own name needs no bind()
            if p["id"] in self.own: continue
            keys = {_key(k) for k in [p.get("name", ""), p["id"], *(p.get("alias") or [])] if _key(k)}
            hit = [n for n in F.nodes + F.groups if id(n) not in taken and _key(getattr(n, "name", "")) in keys]
            if hit: self.own[p["id"]] = hit; self.auto.append(p["id"]); taken |= {id(n) for n in hit}
        every = {_key(k) for p in C.parts + C.regions for k in [p.get("name", ""), *(p.get("alias") or [])]}
        for p in C.parts:                                                  # or one box whose label begins with it: "Accepted papers / 29,427"
            if p["id"] in self.own: continue
            for w in [symbol(k).split() for k in [p.get("name", ""), *(p.get("alias") or [])] if k]:
                hit = [n for n in F.nodes if id(n) not in taken and n.kind == "box" and w and symbol(n.name).split()[:len(w)] == w and _key(n.name) not in every]
                if len(hit) == 1: self.own[p["id"]] = hit; self.auto.append(p["id"]); taken.add(id(hit[0])); break
        self.flows = self._flows()

    def who(self, n):
        """The id a shape belongs to: itself bound, or the smallest bound part around it. A region does not own what merely stands in it."""
        if n is None: return None
        for k, v in self.own.items():
            if any(n is m for m in v): return k
        best = None; parts = {p["id"] for p in self.C.parts}
        for k, v in self.own.items():
            if not v or k not in parts: continue
            x0, y0, x1, y1 = _span(v)
            if n.x >= x0 - 0.6 and n.y >= y0 - 0.6 and n.x1 <= x1 + 0.6 and n.y1 <= y1 + 0.6:
                a = (x1 - x0) * (y1 - y0)
                if best is None or a < best[0]: best = (a, k)
        return best[1] if best else None

    def _flows(self):
        """Directed edges between ids. A branch that leaves or joins a line takes that line's end; shapes that stand for no part are passed through."""
        raw = [dict(f) for f in self.F.flows if f["head"] != "none"]; E = []
        self.plain = {frozenset((self.who(f["a"]), self.who(f["b"]))) for f in self.F.flows if f["head"] == "none"}      # lines without a head tie two things together
        for f in raw:
            for k, side in (("a", 0), ("b", -1)):
                if f[k] is None and f.get("pts"):
                    p = f["pts"][side]; host = next((g for g in raw if g is not f and g.get("pts") and g[k] is not None and any(_near(p, s) < 0.6 for s in zip(g["pts"], g["pts"][1:]))), None)
                    if host: f[k] = host[k]
            for a, b in ([(f["a"], f["b"])] if f["head"] == "end" else [(f["b"], f["a"])] if f["head"] == "start" else [(f["a"], f["b"]), (f["b"], f["a"])]): E.append((a, b, f))
        own = {}
        for a, b, _ in E:
            for n in (a, b):
                if n is not None and id(n) not in own: own[id(n)] = self.who(n)
        out, seen = [], set(); nxt = {}
        for a, b, f in E:
            if a is not None: nxt.setdefault(id(a), []).append((b, f))
        for a, b, f in E:
            src = own.get(id(a)) if a is not None else None
            if a is not None and src is None: continue                     # starts at an unnamed shape: reached from its own source
            todo, been = [(b, [f])], set()
            while todo:
                n, via = todo.pop()
                t = own.get(id(n)) if n is not None else None
                if n is None or t is not None:
                    if (src, t, id(via[0])) not in seen: seen.add((src, t, id(via[0]))); out.append(dict(a=src, b=t, via=via, node=n))
                    continue
                if id(n) in been: continue
                been.add(id(n)); more = nxt.get(id(n), [])
                if not more: out.append(dict(a=src, b=None, via=via, node=n))
                todo += [(m, via + [g]) for m, g in more]
        return out


def check_contract(F, T=None):
    """(issues, notes, head) for a canvas that carries a contract. T: every label with its box, the ones inside plots included."""
    C, S = F.contract, F.source; iss, notes = [f"contract: {m}" for m in C.shape()], []; D = Drawn(F, C); nm = lambda i: C.name.get(i, i or "?")
    if S: iss += [f"contract: {m}" for m in C.against(S)]
    T = T or [(d, F._bbox(d)) for d in F.texts if d["s"].strip()]; every = " ".join(d["s"] for d, _ in T)
    cjk = any(_CJK.search(d["s"]) for d, _ in T)
    # parts
    got = [p for p in C.parts if D.own.get(p["id"])]
    for p in C.parts:
        N = D.own.get(p["id"])
        if not N: iss.append(f"part '{p['name']}' is not in the drawing: label a box with that name, or f.bind('{p['id']}', shape)"); continue
        if p["id"] in D.auto and len(N) > 1 and len(N) != p.get("count", 1): notes.append(f"part '{p['name']}' is drawn {len(N)} times: bind() all of them if that is meant, or set \"count\"")
        x0, y0, x1, y1 = _span(N)
        near = [d["s"] for d, b in T if b.x1 > x0 - 16 and b.x0 < x1 + 16 and b.y1 > y0 - 16 and b.y0 < y1 + 16]; one = _key(" ".join(near)); named = [p["name"], *(p.get("alias") or [])]
        if not p.get("silent") and not any(_stands(k, near) in ("yes", "weight") or (len(_key(k)) > 3 and _key(k) in one) for k in named): iss.append(f"part '{p['name']}' is drawn but its name is not written on or beside it")
        for s in p.get("show") or []:
            how = _stands(s, near)
            if how == "accent": iss.append(f"'{s}' stands with '{p['name']}' without its hat, tilde or bar: that is another quantity")
            elif how == "weight": notes.append(f"'{s}' at '{p['name']}' is set in another weight or script than in the contract")
            elif how is None: (notes if _stands(s, [d["s"] for d, _ in T]) in ("yes", "weight") else iss).append(f"'{s}' should stand with '{p['name']}'")
    for r in C.regions:
        if r.get("name") and _key(r["name"]) not in _key(every) and not D.own.get(r["id"]): iss.append(f"region '{r['name']}' is not in the drawing")
    # links
    have = {}
    for f in D.flows: have.setdefault((f["a"], f["b"]), []).append(f)
    want = {(l["from"], l["to"]) for l in C.links}; region = {p["id"]: p.get("region") for p in C.parts}
    alike = lambda a, b: [(x, y) for x, y in have if x and y and (x == a or region.get(x) == a) and (y == b or region.get(y) == b)]
    ok = 0
    for l in C.links:
        a, b = l["from"], l["to"]; hit = have.get((a, b)) or [g for k in alike(a, b) for g in have[k]]
        if not hit and frozenset((a, b)) in D.plain:
            ok += 1
            if not l.get("line"): notes.append(f"{nm(a)} -> {nm(b)} is drawn as a line without a head; if it is only a tie, say \"line\": true in the contract")
            continue
        if not hit:
            back = (b, a) in have and (b, a) not in want
            iss.append(f"link {nm(a)} -> {nm(b)}: " + ("the arrow points the other way" if back else "no arrow in the drawing goes there")); continue
        ok += 1; s = l.get("label")
        if s:
            close = False
            for d, bx in T:
                if _stands(s, [d["s"]]) not in ("yes", "weight"): continue
                c = ((bx.x0 + bx.x1) / 2, (bx.y0 + bx.y1) / 2); reach = 9 + max(bx.width, bx.height) / 2
                close |= any(_near(c, seg) < reach for g in hit for v in g["via"] if v.get("pts") for seg in zip(v["pts"], v["pts"][1:]))
            says = [v["rec"]["label"]["s"] for g in hit for v in g["via"] if v.get("rec") and v["rec"].get("label")]
            if not close and says: iss.append(f"link {nm(a)} -> {nm(b)} carries '{_cut(says[0])}' instead of '{s}'")
            elif not close and _stands(s, [d["s"] for d, _ in T]) not in ("yes", "weight"): iss.append(f"link {nm(a)} -> {nm(b)} should carry '{s}'")
            elif not close: notes.append(f"'{s}' is written, but not beside the arrow {nm(a)} -> {nm(b)}")
    covered = lambda x, y: any((l["from"] == x or l["from"] == region.get(x)) and (l["to"] == y or l["to"] == region.get(y)) for l in C.links)
    for (a, b), g in have.items():
        if a and b and a != b and not covered(a, b): iss.append(f"an arrow {nm(a)} -> {nm(b)} that the contract does not list: remove it, or add the link with its quote")
        elif (a is None) != (b is None):
            n = g[0]["node"] if b is None else g[0]["via"][0]["a"]; notes.append(f"an arrow {'from' if a else 'into'} '{nm(a or b)}' {'ends at' if a else 'starts at'} {repr(_cut(n.name)) if n is not None and getattr(n, 'name', '') else 'nothing the contract knows'}")
    # shapes and words that nobody asked for
    for n in F.nodes:
        if n.kind != "box" or D.who(n) or not re.search(r"[A-Za-z\u3400-\u9fff]{3}", re.sub(r"\$[^$]*\$", "", n.name)): continue
        inside = any(m is not n and n.x >= m.x - 0.6 and n.y >= m.y - 0.6 and n.x1 <= m.x1 + 0.6 and n.y1 <= m.y1 + 0.6 for m in F.nodes)
        lost = S is not None and not cjk and S.knows(n.name) < 0.5
        if lost: iss.append(f"'{_cut(n.name)}' is in neither the contract nor the paper")
        elif not inside: notes.append(f"'{_cut(n.name)}' is not in the contract")
    if S and cjk == S.cjk:
        odd = list(dict.fromkeys(_cut(d["s"], 40) for d, _ in T if d["role"] not in ("axes", "tag") and _words(d["s"]) and S.knows(d["s"]) < 0.5))
        if odd: notes.append("words the paper does not use: " + "; ".join(repr(o) for o in odd[:8]))
    # numbers
    vals = " ".join(plain(v.get("show", "")) for v in C.values); lone = lambda k, s: re.search(rf"(?<![\d.]){re.escape(k)}(?![\d]|\.\d)", s)
    for d, _ in T:
        if d["role"] in ("tag", "axes") or (d["box"] is not None and d["box"].kind == "badge"): continue
        for k in re.findall(r"(?<![A-Za-z\d.])\d+(?:[.,]\d+)?", plain(re.sub(r"[_^]\{[^}]*\}|[_^]\w", " ", d["s"]))):
            if lone(k, vals) or (S and lone(k, S.p)): continue
            big = "." in k or len(k) > 2 or "%" in d["s"]
            (iss if big else notes).append(f"the number {k} in '{_cut(d['s'])}' is in neither the contract's values nor the paper")
    # reading order
    seq = [(i, _span(D.own[i])) for i in C.order if D.own.get(i)]
    for (i, p), (j, q) in zip(seq, seq[1:]):
        if q[2] < p[0] + 1 and q[1] < p[3] - 1 and q[3] > p[1] + 1: notes.append(f"'{nm(j)}' comes after '{nm(i)}' in the contract but stands to its left")
    head = f"contract: {len(got)}/{len(C.parts)} parts, {ok}/{len(C.links)} links" + (f", {len(C.must)} statements for the reviewer to judge" if C.must else "")
    return list(dict.fromkeys(iss)), list(dict.fromkeys(notes)), head


# ---------------------------------------------------------------- the reader against the contract
def compare(C, seen):
    """What a reader took from the picture alone, against the contract. seen: {"parts": [...names], "links": [["A", "B", "label"], ...]}."""
    P = {p["id"]: [p["name"], *(p.get("alias") or [])] for p in C.parts + C.regions}; twin = {}
    for p in C.parts: twin.setdefault(_key(p["name"]), []).append(p["id"])
    twin = {i: v for v in twin.values() for i in v}; out = dict(lost=[], misread=[], extra=[], ok=0)

    W = lambda s: {w.lower() if len(w) > 1 else w for w in re.findall(r"[A-Za-z0-9\u0370-\u03ff\u3400-\u9fff]+", _bare(symbol(s)))}

    def match(s):
        """The part a printed label means. Whole words count: 'MLLM G' is the MLLM, not the LLM; of several fitting names the longest wins."""
        k, w = _key(s), W(s); best = (0.0, None)
        for i, names in P.items():
            for n in names:
                m, v = _key(n), W(n)
                if m == k: r = 1.0
                elif m.lower() == k.lower(): r = 0.97
                elif v and w and (v <= w or w <= v): r = 0.75 + 0.2 * min(len(m), len(k)) / max(len(m), len(k), 1) + (0.03 if k.lower().startswith(m.lower()) else 0)      # a box's first words are its name, the rest explains
                else: r = difflib.SequenceMatcher(None, m, k).ratio() * 0.95 if min(len(m), len(k)) >= 5 else 0.0
                if r > best[0]: best = (r, i)
        return best[1] if best[0] >= 0.72 else None

    for p in C.parts:                                                      # a printed heading that is only listed under "show" names the part as well
        P[p["id"]] += [s for s in p.get("show") or [] if re.search(r"[A-Za-z]{3}", re.sub(r"\$[^$]*\$", "", s))]
    names = [match(p if isinstance(p, str) else p.get("name", "")) for p in seen.get("parts", [])]; mute = {p["id"] for p in C.parts if p.get("silent")}      # parts without a printed name cannot be matched by name
    for p in C.parts:
        if not set(twin[p["id"]]) & set(names) and p["id"] not in mute: out["lost"].append(f"the reader did not find '{p['name']}'")
    region = {p["id"]: p.get("region") for p in C.parts}
    E = {}
    for l in seen.get("links", []):
        a, b, t = (l[0], l[1], l[2] if len(l) > 2 else "") if isinstance(l, (list, tuple)) else (l["from"], l["to"], l.get("label", "")); E[(match(a) or a, match(b) or b)] = (a, b, t or "")
    known = {p["id"] for p in C.parts + C.regions}; via = {}
    for (a, b), x in E.items():                                            # a sign such as a circled dot is no part: what goes in comes out behind it
        if a in known and b not in known: via.setdefault(b, []).append((a, x))
    for (b, c), x in list(E.items()):
        if b not in known and c in known:
            for a, y in via.get(b, []): E.setdefault((a, c), (y[0], x[1], x[2] or y[2]))
    want = [(l["from"], l["to"]) for l in C.links]; same = lambda x, y: x == y or y in twin.get(x, ()) or region.get(x) == y or region.get(y) == x; used = set()
    for l in C.links:
        a, b = l["from"], l["to"]; hit = [e for e in E if same(e[0], a) and same(e[1], b)]; back = [e for e in E if same(e[0], b) and same(e[1], a) and e not in want]
        if hit:
            out["ok"] += 1; used |= set(hit); said = [E[e][2] for e in hit if E[e][2]]
            loose = lambda t: re.sub(r"_\{\w\}", "_", _bare(symbol(t)))                   # one row read as 'sigma_i' for 'sigma_1' is no mistake
            if l.get("label") and said and not any(_stands(l["label"], [t]) in ("yes", "weight") or loose(l["label"]) == loose(t) for t in said): out["misread"].append(f"on {C.name[a]} -> {C.name[b]} the reader saw '{said[0]}', the contract says '{l['label']}'")
        elif back: out["misread"].append(f"{C.name[a]} -> {C.name[b]} was read the other way round"); used |= set(back)
        elif {a, b} & mute: out["open"] = out.get("open", 0) + 1
        else: out["lost"].append(f"the reader did not see {C.name[a]} -> {C.name[b]}")
    out["extra"] = [f"the reader saw {x[0]} -> {x[1]}, which the contract does not have" for e, x in E.items() if e not in used and e[0] != e[1] and e[0] in known and e[1] in known]
    return out


def main(a):
    for s in (sys.stdout, sys.stderr): getattr(s, "reconfigure", lambda **k: 0)(errors="backslashreplace")       # a GBK console cannot show every symbol
    if len(a) == 3 and a[0] == "source":
        C = Contract.load(a[1]); m = C.shape() + C.against(a[2])
        for k in m: print("  FIX  " + k)
        print(f"{len(C.parts)} parts, {len(C.links)} links, {len(m)} problems"); return 1 if m else 0
    if len(a) == 3 and a[0] == "compare":
        C = Contract.load(a[1]); r = compare(C, json.loads(pathlib.Path(a[2]).read_text(encoding="utf-8")))
        for k in "misread", "lost", "extra":
            for m in r[k]: print(f"  {k:8s}" + m)
        print(f"{r['ok']}/{len(C.links)} links read as meant" + (f", {r['open']} touch a part without a printed name: look for yourself" if r.get("open") else "")); return 1 if r["misread"] or r["lost"] else 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))

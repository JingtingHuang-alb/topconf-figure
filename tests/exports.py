"""Every example, exported to .svg, .pptx and .drawio: does it open, is every label there, does every connector hold on to real shapes?

    python tests/exports.py [example ...]
"""
import contextlib, io, os, pathlib, re, runpy, sys, tempfile, xml.dom.minidom as dom
getattr(sys.stdout, "reconfigure", lambda **k: 0)(errors="backslashreplace")            # a GBK console cannot show every symbol
ROOT = pathlib.Path(__file__).resolve().parent.parent / "skills/topconf-figure"; sys.path.insert(0, str(ROOT / "scripts"))
import topconf
from topconf import Fig
from topconf_export import runs
import shutil
WORK = pathlib.Path(tempfile.mkdtemp()); bad = 0; got = []


def save(self, path, **k):
    self.fig.canvas.draw(); got.append(self); return dict(issues=[], notes=[])


Fig.save = save; topconf.finish = lambda *a, **k: None
for d in sorted((ROOT / "examples").iterdir()):
    if not (d / "fig.py").exists() or (sys.argv[1:] and d.name not in sys.argv[1:]): continue
    t = WORK / "skills" / "topconf-figure" / "examples" / d.name; shutil.copytree(d, t); here = os.getcwd(); os.chdir(t); got.clear()
    src = (t / "fig.py").read_text(encoding="utf-8")
    if not (WORK / "skills/topconf-figure/scripts").exists(): shutil.copytree(ROOT / "scripts", WORK / "skills/topconf-figure/scripts"); shutil.copytree(ROOT / "assets", WORK / "skills/topconf-figure/assets")
    with contextlib.redirect_stdout(io.StringIO()): runpy.run_path("fig.py", run_name="__main__")
    os.chdir(here)
    if not got: print(f"  --    {d.name}: a results plot, nothing to export"); continue
    F = got[-1]; msg = []; want = {re.sub(r"\s", "", "".join(r[0] for r in runs(k[0]))) for q in F.prims if q["kind"] == "text" for k in q["lines"] if k[0].strip()}
    for ext in ("svg", "pptx", "drawio"):
        f = WORK / f"{d.name}.{ext}"; F.export(f)
        if ext == "pptx":
            from pptx import Presentation
            sl = Presentation(str(f)).slides[0]; xml = sl._element.xml; ids = re.findall(r'<p:cNvPr id="(\d+)"', xml); text = re.sub(r"\s", "", "".join(re.findall(r"<a:t>([^<]*)</a:t>", xml)))
            if len(ids) != len(set(ids)): msg.append("pptx: ids repeat")
            if set(re.findall(r'<a:(?:st|end)Cxn id="(\d+)"', xml)) - set(ids): msg.append("pptx: a connector is glued to nothing")
            free = sum(q["kind"] == "link" for q in F.prims); glued = len(re.findall("<p:cxnSp", xml))
        else:
            raw = f.read_text(encoding="utf-8"); dom.parseString(raw.encode()); text = re.sub(r"\s", "", re.sub(r"<[^>]+>", "", raw if ext == "svg" else raw.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')))
            if ext == "svg":
                ids = re.findall(r'\bid="([^"]+)"', raw)
                if len(ids) != len(set(ids)): msg.append("svg: ids repeat")
            else:
                ids = re.findall(r'<mxCell id="([^"]+)"', raw)
                if len(ids) != len(set(ids)) or set(re.findall(r'(?:source|target)="([^"]+)"', raw)) - set(ids): msg.append("drawio: an edge without its shape")
        if ext != "drawio":
            import html
            lost = [w for w in want if w not in html.unescape(text)]
            if lost: msg.append(f"{ext}: {len(lost)} labels missing, e.g. {lost[0]!r}")
    bad += bool(msg); print(f"  {'FAIL' if msg else 'ok'}  {d.name}: {len(want)} labels, {free} connector pieces, {glued} of them native in PowerPoint" + "".join("\n        " + m for m in msg)); topconf.plt.close("all")
print(f"{bad} failed"); sys.exit(1 if bad else 0)

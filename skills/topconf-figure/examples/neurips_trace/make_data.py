"""Runs the code cells of the example trace and stores what they print. The dialogue around them is written by hand; the outputs are not. Standard library only."""
import contextlib, io, json, pathlib

COUNT = """print(sum(is_prime(n) and str(n) == str(n)[::-1]
          for n in range(2, 10_000)))"""
CELLS = {"first": """def is_prime(n):
    return all(n % k for k in range(2, int(n**.5)))
""" + COUNT,
         "check": "print([n for n in range(2, 30) if is_prime(n)])",
         "fixed": """def is_prime(n):
    return all(n % k for k in range(2, int(n**.5) + 1))
""" + COUNT}
env, out = {}, {}
for k, c in CELLS.items():
    b = io.StringIO()
    with contextlib.redirect_stdout(b): exec(c, env)
    out[k] = b.getvalue().strip()
true = [n for n in range(2, 30) if sum(n % k == 0 for k in range(1, n + 1)) == 2]; wrong = [n for n in eval(out["check"]) if n not in true]
print(out, "| not prime:", wrong); pathlib.Path(__file__).with_name("data.json").write_text(json.dumps(dict(cells=CELLS, output=out, not_prime=wrong), indent=1))

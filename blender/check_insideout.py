"""Finds closed pieces whose faces point inwards (they render black or hollow in the engine).

usage: blender/run.sh blender/check_insideout.py -- <mechs/klinge | enemies/colossus | ...> [builder ...]
Without builder names every public function that takes one argument `b` is tried.
"""
import collections
import importlib
import inspect
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index("--") + 1:]
folder, name = args[0].split("/")
for p in (HERE, os.path.join(HERE, "lib"), os.path.join(HERE, folder)):
    sys.path.insert(0, p)
from aegis import geo  # noqa: E402

mod = importlib.import_module(name)
source = open(mod.__file__).read().splitlines()
plain_add = geo.Build.add
bad = collections.Counter()


def add(self, *a, **k):
    p = plain_add(self, *a, **k)
    edges = collections.Counter(frozenset((f[i], f[(i + 1) % len(f)])) for f in p["f"] for i in range(len(f)))
    if p["f"] and all(c == 2 for c in edges.values()):
        v = np.asarray(p["v"], float)
        v = v - v.mean(0)
        vol = sum(np.dot(v[f[0]], np.cross(v[f[i]], v[f[i + 1]])) for f in p["f"] for i in range(1, len(f) - 1))
        if vol < 0:
            fr = inspect.currentframe().f_back
            while fr and fr.f_code.co_filename != mod.__file__:
                fr = fr.f_back
            bad[fr.f_lineno if fr else 0] += 1
    return p


geo.Build.add = add
builders = args[1:] or [n for n, f in vars(mod).items() if inspect.isfunction(f) and f.__module__ == name
                        and list(inspect.signature(f).parameters)[:1] == ["b"]
                        and all(q.default is not q.empty for q in list(inspect.signature(f).parameters.values())[1:])]
total = 0
for fn in builders:
    bad.clear()
    getattr(mod, fn)(geo.Build(fn))
    total += sum(bad.values())
    for line, c in sorted(bad.items()):
        print("INSIDE-OUT %s.%s line %d x%d  %s" % (name, fn, line, c, source[line - 1].strip()[:90]))
print("INSIDE-OUT total %s: %d in %d builders" % (name, total, len(builders)))

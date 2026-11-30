"""Отвечают ли моторные нейроны (поворот, ход, крыло, песня) на самку - полный мозг."""
import numpy as np
from cc_common import load, CC_GROUPS
CC_GROUPS.update({
    "dna_L": {"type": "^DNa0[12]$", "side": "L"}, "dna_R": {"type": "^DNa0[12]$", "side": "R"},
    "fwd": {"type": "^DNg(97|100)$", "side": None}, "gf": {"type": "^DNp01$", "side": None},
    "dpr1": {"type": "^dPR1$", "side": None}, "vpr6": {"type": "^vPR6$", "side": None},
    "tn1a": {"type": "^TN1a_.*$", "side": None},
    "cva_L": {"type": "^ORN_(DA1|DL3)$", "side": "L"}, "cva_R": {"type": "^ORN_(DA1|DL3)$", "side": "R"},
    "loom_L": {"type": "^(LPLC2|LC4)$", "side": "L"}, "loom_R": {"type": "^(LPLC2|LC4)$", "side": "R"},
})
cfg, con, b = load(plastic=False)
G = ["p1", "dna_L", "dna_R", "fwd", "pip10", "dpr1", "vpr6", "tn1a", "gf", "m6"]
def run(inp, steps=40, opto=None, keep=False):
    if not keep: b.reset_state()
    tr = []
    for _ in range(steps):
        b.step(dict(inp))
        if opto:
            for g, v in opto.items(): b.r[b.groups[g]] = v
        tr.append([b.group_mean(g) for g in G])
    return np.array(tr)
rest = run({}, 100)
mu, sd = rest[20:].mean(0), rest[20:].std(0) + 1e-6
print("покой mean:", dict(zip(G, np.round(mu, 5))))
print("покой std :", dict(zip(G, np.round(sd, 5))))
S = {"самка слева": {"lc10a_L": 1, "fem_pher": 0}, "самка справа": {"lc10a_R": 1},
     "самка впереди": {"lc10a_L": 1, "lc10a_R": 1}, "касание+впереди": {"lc10a_L": 1, "lc10a_R": 1, "fem_pher": 1},
     "cVA слева": {"cva_L": 1}, "cVA справа": {"cva_R": 1},
     "угроза слева": {"loom_L": 1}, "угроза справа": {"loom_R": 1}}
for name, inp in S.items():
    m = run(inp)[10:].mean(0)
    z = (m - mu) / sd
    print(f"{name:16s} " + " ".join(f"{g}={v:.4f}(z{zz:+.0f})" for g, v, zz in zip(G, m, z)))
m = run({}, opto={"p1": 1.0})[10:].mean(0)
print(f"{'P1 включён':16s} " + " ".join(f"{g}={v:.4f}(z{zz:+.0f})" for g, v, zz in zip(G, m, (m - mu) / sd)))

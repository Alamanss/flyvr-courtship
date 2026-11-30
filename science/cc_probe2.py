"""Пилот 2: сила влияния грибовидного тела на P1 и мишени M6."""
import time, numpy as np
from cc_common import load
cfg, con, b = load(plastic=False)
types = con.neurons["type"].astype(str).to_numpy()
W = con.W.tocsc()
m6 = con.groups["m6"]
col = W[:, m6].toarray().sum(1)
top = np.argsort(-np.abs(col))[:12]
print("мишени M6 (вес со знаком):", [(types[i], round(float(col[i]), 3)) for i in top])
p1 = con.groups["p1"]
Wr = con.W.tocsr()
inp = np.asarray(abs(Wr[p1]).sum(0)).ravel()
top = np.argsort(-inp)[:15]
print("главные входы P1:", [(types[i], round(float(inp[i]), 3)) for i in top])

def run(inputs, steps=60, opto=None):
    b.reset_state()
    for _ in range(steps):
        b.step(dict(inputs))
        if opto:
            for g, v in opto.items():
                b.r[b.groups[g]] = v
    return b.group_mean("p1"), b.group_mean("m6"), b.group_mean("pmp2"), b.group_mean("pip10")
for S in [1.0, 3.0]:
    base = {"lc10a_L": S, "lc10a_R": S, "fem_pher": S, "cva": S}
    for name, opto in {"норма": None, "MBON все 0": {"mbon": 0.0}, "MBON все 1": {"mbon": 1.0},
                       "M6=1": {"m6": 1.0}, "KCg=0": {"kcg": 0.0}}.items():
        p, m, pm, pi = run(base, opto=opto)
        print(f"S={S} {name:12s} P1={p:.4f} M6={m:.3f} pMP2={pm:.4f} pIP10={pi:.4f}")

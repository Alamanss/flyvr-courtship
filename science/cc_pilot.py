"""Пилот: отвечает ли P1 на самку, и влияет ли на P1 выход грибовидного тела (M6)."""
import time
import numpy as np
from cc_common import load

t0 = time.time()
cfg, con, b = load(plastic=False)
print(f"загрузка {time.time()-t0:.0f} c")
for g in ["lc10a_L", "lc10a_R", "fem_pher", "cva", "asp13", "m6", "p1", "pip10", "song_vnc", "pmp2", "kcg", "mbon", "pam"]:
    print(f"  {g:9s} {len(con.groups.get(g, [])):5d}")

# MBON01 -> ... -> P1: сколько путей длины 1-3 (по |W|)
import scipy.sparse as sps
W = abs(con.W).tocsr()
p1 = con.groups["p1"]
def reach(src, hops=3):
    v = np.zeros(con.n, np.float32); v[src] = 1
    out = []
    for h in range(hops):
        v = W @ v
        out.append(float(v[p1].sum()))
    return out
for g in ["m6", "lc10a_L", "fem_pher", "cva", "asp13"]:
    print(f"  вход в P1 от {g}: хопы 1..3 = {['%.3g' % x for x in reach(con.groups[g])]}")

def run(inputs, steps=30, opto=None):
    b.reset_state()
    for _ in range(steps):
        inp = dict(inputs)
        b.step(inp)
        if opto:
            for g, v in opto.items():
                b.r[b.groups[g]] = v
    return {g: b.group_mean(g) for g in ["p1", "m6", "pip10", "song_vnc", "pmp2", "asp13", "kcg"]}

S = 1.0
conds = {
    "покой": {},
    "самка (зрение)": {"lc10a_L": S, "lc10a_R": S},
    "самка (феромон)": {"fem_pher": S},
    "самка (зрение+феромон)": {"lc10a_L": S, "lc10a_R": S, "fem_pher": S},
    "спарившаяся (+cVA)": {"lc10a_L": S, "lc10a_R": S, "fem_pher": S, "cva": S},
    "только cVA": {"cva": S},
}
for name, inp in conds.items():
    r = run(inp)
    print(f"{name:24s} " + " ".join(f"{k}={v:.4f}" for k, v in r.items()))
base = {"lc10a_L": S, "lc10a_R": S, "fem_pher": S, "cva": S}
for name, opto in {"M6 выкл": {"m6": 0.0}, "M6 вкл": {"m6": 1.0}}.items():
    r = run(base, opto=opto)
    print(f"{'спарившаяся, ' + name:24s} " + " ".join(f"{k}={v:.4f}" for k, v in r.items()))
print(f"всего {time.time()-t0:.0f} c")

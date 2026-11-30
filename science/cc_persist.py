"""Залипание M6: остаётся ли активность после ухода cVA (полный мозг, исходные веса)."""
from cc_common import load
import numpy as np
cfg, con, b = load(extra={"brain": {"backend": "scipy"}}, plastic=False)
MATED = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0, "cva": 1.0}
VIRGIN = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0}
b.reset_state()
kc = con.groups["kc"]
def show(tag):
    print(f"{tag:22s} m6={b.group_mean('m6'):.3f} kc_sum={float(b.r[kc].sum()):.3f} asp13={b.group_mean('asp13'):.4f} p1={b.group_mean('p1'):.4f}", flush=True)
for t in range(30): b.step(dict(MATED))
show("mated 3s")
for t in range(10): b.step(dict(VIRGIN))
show("virgin +1s")
for t in range(30): b.step(dict(VIRGIN))
show("virgin +4s")
for t in range(30): b.step({})
show("alone +3s")

"""Веса «обученного самца» для VR: обучение на полном мозге (как train_pot, муха 0, 5 мин, отказ каждые 10 с),
затем срез KC->MBON под подсеть и запись в web/data/subnet.json (поле WpTrained)."""
import json, math, sys
from pathlib import Path
import numpy as np
from cc_common import load

cfg, con, b = load(plastic=False)
xp = b.xp
DT, TRAIN, EVERY = b.step_dt, 300.0, 10.0
MATED = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0, "cva": 1.0}
b.seed_streams(0); b.reset_weights(); b.reset_state()
base, pulse = None, 0
for t in range(int(TRAIN / DT)):
    inp = dict(MATED)
    if t % int(EVERY / DT) == int(EVERY / DT) - 1:
        pulse = int(1.0 / DT)
    if pulse > 0:
        inp["asp13"] = 1.0; pulse -= 1
    b.step(inp)
    dan = b.r[b.dans]
    base = dan * 1.0 if base is None else base + (dan - base) * (DT / cfg["plasticity"]["baseline_tau"])
    dm = b.A @ (dan - base).clip(0.0, None)
    dW = b.lr * xp.outer(dm, b.trace) + (b.Wp0 - b.Wp) * (DT / (3 * 3600 / math.log(2)))
    b.Wp = (b.Wp + dW * b.mask).clip(b.w_min, b.w_max)
print("сдвиг весов", b.weight_drift())
idx = np.load(Path(__file__).with_name("results") / "subnet_index.npy")
kc_all, mb_all = np.asarray(con.groups["kc"]), np.asarray(con.groups["mbon"])
kc_sel = np.flatnonzero(np.isin(kc_all, idx)); mb_sel = np.flatnonzero(np.isin(mb_all, idx))
Wt = b.xp.numpy(b.Wp)[np.ix_(mb_sel, kc_sel)]
p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "web" / "data" / "subnet.json"
d = json.loads(p.read_text(encoding="utf-8"))
assert len(d["Wp0"]) == Wt.size, (len(d["Wp0"]), Wt.size)
d["WpTrained"] = np.round(Wt, 5).ravel().tolist()
d["meta"]["trained"] = "полный мозг, 5 мин со спарившейся самкой, отказ каждые 10 с (импульс 1 с в PAM01), правило усиления"
p.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
print("записано", p, p.stat().st_size / 2**20, "МБ")

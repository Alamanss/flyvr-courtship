"""Контроль к выключению пути cVA -> P1: столько же случайных возбуждающих нейронов, активных со спарившейся самкой,
но не из набора exc50. Пишет results/sets/rand32.json."""
import json, os
from pathlib import Path
import numpy as np

os.environ.setdefault("CC_GAIN", "6")
from cc_common import load

RES = Path(__file__).parent / "results"
cfg, con, b = load(plastic=False)
b.reset_state()
for _ in range(60):
    b.step({"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0, "cva": 1.0})
r = b.r; r = np.asarray(r.cpu().numpy() if hasattr(r, "cpu") else r)
exc = set(json.loads((RES / "sets" / "exc50.json").read_text())["idx"])
sens = set(np.concatenate([np.asarray(con.groups[g]) for g in ("cva", "lc10a_L", "lc10a_R", "fem_pher")]).tolist())
pool = [j for j in np.flatnonzero((con.neurons["sign"].to_numpy() > 0) & (r > 0.05)) if j not in exc and j not in sens]
idx = np.random.default_rng(0).choice(pool, len(exc), replace=False).tolist()
(RES / "sets" / "rand32.json").write_text(json.dumps({"idx": [int(i) for i in idx], "pool": len(pool)}), encoding="utf-8")
print("пул", len(pool), "выбрано", len(idx))

"""Возбуждающий путь cVA -> P1: какие типы нейронов несут основную часть вклада и что будет, если их выключить.

Вклад нейрона в вход P1 = средний вес W[P1, j] * (r_спарившаяся - r_девственная). Типы сортируются по сумме
положительного вклада; выключаются (смещение -100, как в контролях) главные типы, дающие 50% и 80% вклада.
Пишет results/cva_exc_types.json, results/sets/exc50.json, exc80.json и results/cva_exc_lesion.jsonl.
"""
import json, os
from pathlib import Path
import numpy as np

os.environ.setdefault("CC_GAIN", "6")
from cc_common import load

RES = Path(__file__).parent / "results"
cfg, con, b = load(plastic=False)
gain = cfg["brain"]["gain"]
p1 = np.asarray(con.groups["p1"]); pip10 = np.asarray(con.groups["pip10"])
VIRGIN = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0}
SC = {"virgin": VIRGIN, "mated": dict(VIRGIN, cva=1.0), "cva_only": {"cva": 1.0},
      "far_virgin": {"lc10a_L": 0.5, "lc10a_R": 0.5}, "far_mated": {"lc10a_L": 0.5, "lc10a_R": 0.5, "cva": 0.5}}
BIAS0 = b.bias * 1.0


def arr(x):
    return np.asarray(x.cpu().numpy() if hasattr(x, "cpu") else x, np.float64)


def run(inp, off=None):
    b.bias = BIAS0 * 1.0
    if off is not None and len(off):
        b.bias[b._idx(np.asarray(off))] = -100.0
    b.reset_state()
    for _ in range(60):
        b.step(dict(inp))
        if off is not None and len(off):
            b.r[b._idx(np.asarray(off))] = 0.0
    return arr(b.r).copy()


rv, rm = run(SC["virgin"]), run(SC["mated"])
d = rm - rv
W = con.W.tocsr()
wp1 = np.asarray(W[p1].mean(0)).ravel() * gain
c = wp1 * d
typ = con.neurons["type"].astype(str).to_numpy()
pos = np.flatnonzero(c > 0)
by = {}
for j in pos:
    by.setdefault(typ[j] or f"body{j}", []).append(int(j))
tot = float(c[pos].sum())
types = sorted(by, key=lambda t: -c[by[t]].sum())
table, cum, sets = [], 0.0, {}
for t in types:
    s = float(c[by[t]].sum()); cum += s
    table.append({"type": t, "n": len(by[t]), "share": s / tot, "cum": cum / tot})
    for lvl in (0.5, 0.8):
        key = f"exc{int(lvl * 100)}"
        if key not in sets and cum / tot >= lvl:
            sets[key] = [j for tt in types[:types.index(t) + 1] for j in by[tt]]
(RES / "cva_exc_types.json").write_text(json.dumps(table[:40], indent=1, ensure_ascii=False), encoding="utf-8")
for key, idx in sets.items():
    (RES / "sets" / f"{key}.json").write_text(json.dumps({"idx": idx}), encoding="utf-8")
print("типы, несущие возбуждение cVA -> P1:")
for r in table[:12]:
    print(f"  {r['type']:<14} n={r['n']:<3} доля {r['share']:.2f} накопл. {r['cum']:.2f}")
print({k: len(v) for k, v in sets.items()}, "нейронов")

out = RES / "cva_exc_lesion.jsonl"; out.write_text("", encoding="utf-8")
for key in ("none", "exc50", "exc80"):
    off = sets.get(key)
    rec = {"lesion": key, "n_off": 0 if off is None else len(off)}
    for name, inp in SC.items():
        r = run(inp, off)
        rec[name] = {"p1": round(float(r[p1].mean()), 4), "pip10": round(float(r[pip10].mean()), 4)}
    r0 = run({}, off); rec["rest_active"] = float((r0 > 0.01).mean())
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    with open(out, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

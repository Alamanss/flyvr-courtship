"""Насколько надо усилить тормозной вход cVA -> P1, чтобы самец предпочитал девственную самку (как живые самцы).

Набор «реле»: тормозные нейроны (GABA/глутамат), которые cVA возбуждает и которые прямо синаптируют на P1
(results/cva_paths.json). Их синапсы на P1 умножаются на k; всё остальное в мозге не меняется.
Контроль: другие тормозные входы P1, на которые cVA не влияет; их усиление подобрано так, чтобы при спарившейся
самке они добавляли P1 столько же торможения, сколько реле (то же количество торможения, но не от cVA).
Пишет results/sets/{relay,ctrl}.json и results/cva_inh_sweep.jsonl.
"""
import json, os
from pathlib import Path
import numpy as np

os.environ.setdefault("CC_GAIN", "6")
from cc_common import cc_config, get_connectome, add_p1, scale_p1_inputs, Brain

HERE = Path(__file__).parent
RES = HERE / "results"; (RES / "sets").mkdir(parents=True, exist_ok=True)
VIRGIN = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0}
MATED = dict(VIRGIN, cva=1.0)

cfg = cc_config()
con = get_connectome(cfg, "full", verbose=False)
add_p1(con)
W0 = con.W.tocsr().copy()
gain = cfg["brain"]["gain"]
p1 = np.asarray(con.groups["p1"])
paths = json.loads((RES / "cva_paths.json").read_text(encoding="utf-8"))


def arr(x):
    return np.asarray(x.cpu().numpy() if hasattr(x, "cpu") else x, np.float64)


def run(b, inp, steps=60):
    b.reset_state()
    for _ in range(steps):
        b.step(dict(inp))
    return arr(b.r).copy()


def build(idx=None, k=1.0):
    con.W = W0.copy()
    if idx is not None and k != 1.0:
        scale_p1_inputs(con, idx, k)
    b = Brain(con, cfg, plastic=False, seed=0)
    b.groups["p1"] = b._idx(p1)
    return b


b = build()
r0, rv, rm = run(b, {}), run(b, VIRGIN), run(b, MATED)
wp1 = np.asarray(W0[p1].mean(0)).ravel() * gain
sign = con.neurons["sign"].to_numpy()
d = rm - rv
relay = np.asarray(paths["inh_relay"], int)
ctrl = np.flatnonzero((sign < 0) & (wp1 < 0) & (np.abs(d) < 1e-3) & (rm > 1e-3))
inh_r = float((np.abs(wp1[relay]) * rm[relay]).sum())
inh_c = float((np.abs(wp1[ctrl]) * rm[ctrl]).sum())
print(f"реле {len(relay)} нейронов, торможение P1 при спарившейся {inh_r:.4f}; контроль {len(ctrl)} нейронов, {inh_c:.4f}")
(RES / "sets" / "relay.json").write_text(json.dumps({"idx": relay.tolist()}), encoding="utf-8")
(RES / "sets" / "ctrl.json").write_text(json.dumps({"idx": ctrl.tolist(), "match": inh_r / max(inh_c, 1e-12)}), encoding="utf-8")

out = RES / "cva_inh_sweep.jsonl"
out.write_text("", encoding="utf-8")
grp = {g: np.asarray(con.groups[g]) for g in ("pip10", "dna_L", "dna_R")}
for which in ("relay", "ctrl"):
    for k in (1.0, 1.5, 2.0, 3.0, 4.0, 6.0):
        if which == "relay":
            idx, kk = relay, k
        else:
            idx, kk = ctrl, 1.0 + (k - 1.0) * inh_r / max(inh_c, 1e-12)
        b = build(idx, kk)
        r0, rv, rm = run(b, {}), run(b, VIRGIN), run(b, MATED)
        rL = run(b, {"lc10a_L": 1.0})
        rec = {"set": which, "k": k, "k_applied": kk, "rest_active": float((r0 > 0.01).mean()),
               "p1_virgin": float(rv[p1].mean()), "p1_mated": float(rm[p1].mean()),
               "pip10_virgin": float(rv[grp["pip10"]].mean()), "pip10_mated": float(rm[grp["pip10"]].mean()),
               "dna_lat": float(rL[grp["dna_L"]].mean() - rL[grp["dna_R"]].mean())}
        rec["mated_over_virgin"] = rec["p1_mated"] / max(rec["p1_virgin"], 1e-9)
        print(json.dumps(rec), flush=True)
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")

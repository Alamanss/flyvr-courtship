"""Баланс DC1 (aSP-f, возбуждающие) и LC1 (тормозные) на входе P1 - по Clowney et al. 2015: у живых самцов cVA через
DA1 включает и DC1, и LC1, и в сумме P1 тормозится. Группы - по синонимам в аннотации MaleCNS.
1) вклад каждой группы в вход P1 с девственной и спарившейся самкой; 2) усиление синапсов LC1 -> P1 в k раз.
Пишет results/dc1_lc1.json, results/sets/lc1.json, results/dc1_lc1_sweep.jsonl."""
import json, os
from pathlib import Path
import numpy as np
import pandas as pd

os.environ.setdefault("CC_GAIN", "6")
from cc_common import cc_config, get_connectome, add_p1, scale_p1_inputs, Brain, ROOT

RES = Path(__file__).parent / "results"
cfg = cc_config(); con = get_connectome(cfg, "full", verbose=False); add_p1(con)
W0 = con.W.tocsr().copy(); gain = cfg["brain"]["gain"]
p1 = np.asarray(con.groups["p1"]); pip10 = np.asarray(con.groups["pip10"])
ann = pd.read_feather(ROOT / "data/full/body-annotations-male-cns-v1.0-minconf-0.5.feather", columns=["bodyId", "synonyms"])
syn = dict(zip(ann["bodyId"].astype(np.int64), ann["synonyms"].astype(str)))
s = con.neurons["bodyId"].map(syn).fillna("").to_numpy()
sign = con.neurons["sign"].to_numpy(); typ = con.neurons["type"].astype(str).to_numpy(); nt = con.neurons["nt"].astype(str).to_numpy()
G = {"DC1 (aSP-f)": np.flatnonzero(np.char.find(s.astype(str), "DC1") >= 0),
     "LC1": np.flatnonzero(np.char.find(s.astype(str), "Ruta 2010: LC1") >= 0),
     "aSP8 (aSP-k)": np.flatnonzero(np.char.find(s.astype(str), "aSP8") >= 0)}
VIRGIN = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0}
SC = {"virgin": VIRGIN, "mated": dict(VIRGIN, cva=1.0), "cva_only": {"cva": 1.0}}


def arr(x):
    return np.asarray(x.cpu().numpy() if hasattr(x, "cpu") else x, np.float64)


def scenes(b):
    out = {}
    for name, inp in SC.items():
        b.reset_state()
        for _ in range(60):
            b.step(dict(inp))
        out[name] = arr(b.r).copy()
    return out


b = Brain(con, cfg, plastic=False, seed=0)
r = scenes(b)
wp1 = np.asarray(W0[p1].mean(0)).ravel() * gain
rep = {}
for g, idx in G.items():
    rep[g] = {"n": int(len(idx)), "types": sorted(set(typ[idx])),
              "nt": {k: int(v) for k, v in zip(*np.unique(nt[idx], return_counts=True))},
              "n_to_p1": int((wp1[idx] != 0).sum()),
              **{f"input_to_p1_{sc}": float((wp1[idx] * r[sc][idx]).sum()) for sc in SC},
              **{f"rate_{sc}": float(r[sc][idx].mean()) for sc in SC}}
    print(g, json.dumps(rep[g], ensure_ascii=False))
(RES / "dc1_lc1.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
lc1_inh = [int(j) for j in G["LC1"] if sign[j] < 0]
(RES / "sets" / "lc1.json").write_text(json.dumps({"idx": lc1_inh}), encoding="utf-8")
print("тормозных LC1:", len(lc1_inh), sorted(set(typ[lc1_inh])))

out = RES / "dc1_lc1_sweep.jsonl"; out.write_text("", encoding="utf-8")
for k in (1, 2, 4, 8, 16):
    con.W = W0.copy()
    if k != 1:
        scale_p1_inputs(con, lc1_inh, k)
    b = Brain(con, cfg, plastic=False, seed=0)
    rr = scenes(b)
    rec = {"k": k, **{sc: {"p1": round(float(rr[sc][p1].mean()), 4), "pip10": round(float(rr[sc][pip10].mean()), 4)} for sc in SC}}
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    with open(out, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

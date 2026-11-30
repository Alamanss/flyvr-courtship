"""Потолок P1 - свойство мозга или нашей нормировки? Полный мозг, разные нормировки и масштабы связей.
Аргументы: alpha (1 = как сейчас, 0.5 = корень, 0 = без нормировки) и список gain."""
import gc, sys, json, time
import numpy as np, torch
from cc_common import CC_GROUPS, cc_config, add_p1, get_connectome, Brain

alpha = float(sys.argv[1]); gains = [float(x) for x in sys.argv[2:]]
CC_GROUPS.update({
    "dna_L": {"type": "^DNa0[12]$", "side": "L"}, "dna_R": {"type": "^DNa0[12]$", "side": "R"},
    "gf": {"type": "^DNp01$", "side": None}, "dpr1": {"type": "^dPR1$", "side": None},
    "tn1a": {"type": "^TN1a_.*$", "side": None},
    "cva_L": {"type": "^ORN_(DA1|DL3)$", "side": "L"}, "cva_R": {"type": "^ORN_(DA1|DL3)$", "side": "R"},
    "loom_L": {"type": "^(LPLC2|LC4)$", "side": "L"}, "loom_R": {"type": "^(LPLC2|LC4)$", "side": "R"}})
norm = {"normalize": "in_abs_sum"} if alpha == 1 else ({"normalize": "none"} if alpha == 0 else {"normalize": "power", "norm_alpha": alpha})
cfg = cc_config({"connectome": norm})
t0 = time.time()
con = get_connectome(cfg, "full", verbose=False); add_p1(con)
print(f"alpha={alpha}: сборка {time.time()-t0:.0f} c", flush=True)
for gain in gains:
    cfg["brain"]["gain"] = gain
    b = Brain(con, cfg, plastic=False, seed=0); b.groups["p1"] = b._idx(con.groups["p1"])
    def run(inp, steps=40, opto=None):
        b.reset_state()
        for _ in range(steps):
            b.step(dict(inp))
            if opto:
                for g, v in opto.items(): b.r[b.groups[g]] = v
        return {g: round(b.group_mean(g), 4) for g in ["p1", "pip10", "dpr1", "tn1a", "dna_L", "dna_R", "gf"]}, b.stats()
    rest, st = run({}, 60)
    fem, _ = run({"lc10a_L": 1, "lc10a_R": 1, "fem_pher": 1}, 60)
    left, _ = run({"lc10a_L": 1, "fem_pher": 1}, 40)
    loom, _ = run({"loom_L": 1}, 20)
    p1on, _ = run({}, 30, {"p1": 1.0})
    rec = {"alpha": alpha, "gain": gain, "rest_active": round(st["active"], 4), "rest_sat": round(st["saturated"], 4),
           "rest": rest, "female": fem, "left": left, "loom_gf": loom["gf"], "p1on": p1on}
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    with open("results/norm_probe.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    del b; gc.collect(); torch.cuda.empty_cache()

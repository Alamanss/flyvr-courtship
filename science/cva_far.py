"""Где возникает лишнее крыло у спарившейся самки: вдали (видно + cVA, без контакта) или в контакте.
Для силы тормозного реле k = 1, 2, 3 (набор results/sets/relay.json). Пишет results/cva_far.jsonl."""
import json, os
from pathlib import Path
import numpy as np

os.environ.setdefault("CC_GAIN", "6")
from cc_common import cc_config, get_connectome, add_p1, scale_p1_inputs, Brain

RES = Path(__file__).parent / "results"
cfg = cc_config(); con = get_connectome(cfg, "full", verbose=False); add_p1(con)
W0 = con.W.tocsr().copy()
p1 = np.asarray(con.groups["p1"]); pip10 = np.asarray(con.groups["pip10"])
relay = json.loads((RES / "sets" / "relay.json").read_text(encoding="utf-8"))["idx"]
SC = {
    "far_virgin": {"lc10a_L": 0.5, "lc10a_R": 0.5},
    "far_mated": {"lc10a_L": 0.5, "lc10a_R": 0.5, "cva": 0.5},
    "cva_only": {"cva": 1.0},
    "touch_virgin": {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0},
    "touch_mated": {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0, "cva": 1.0},
}
out = RES / "cva_far.jsonl"; out.write_text("", encoding="utf-8")
for k in (1.0, 2.0, 3.0):
    con.W = W0.copy()
    if k != 1.0:
        scale_p1_inputs(con, relay, k)
    b = Brain(con, cfg, plastic=False, seed=0)
    rec = {"k": k}
    for name, inp in SC.items():
        b.reset_state()
        for _ in range(60):
            b.step(dict(inp))
        r = b.r; r = np.asarray(r.cpu().numpy() if hasattr(r, "cpu") else r)
        rec[name] = {"p1": round(float(r[p1].mean()), 4), "pip10": round(float(r[pip10].mean()), 4)}
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    with open(out, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

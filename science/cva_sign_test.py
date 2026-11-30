"""Знак нейронов с неизвестным медиатором ('unclear'): по умолчанию flycraft считает их возбуждающими.
Варианты: (а) только LC1 AVLP743m тормозные (как остальные LC1, Clowney 2015); (б) все 'unclear' = 0; (в) все = -1.
P1 и pIP10 с девственной, спарившейся самкой и одним cVA. Пишет results/cva_sign_test.jsonl."""
import json, os
from pathlib import Path
import numpy as np
import scipy.sparse as sp

os.environ.setdefault("CC_GAIN", "6")
from cc_common import cc_config, get_connectome, add_p1, Brain

RES = Path(__file__).parent / "results"
cfg = cc_config(); con = get_connectome(cfg, "full", verbose=False); add_p1(con)
W0 = con.W.tocsr().copy()
p1 = np.asarray(con.groups["p1"]); pip10 = np.asarray(con.groups["pip10"])
nt = con.neurons["nt"].astype(str).str.lower().to_numpy(); typ = con.neurons["type"].astype(str).to_numpy()
unclear = np.flatnonzero(nt == "unclear")
print("нейронов с медиатором unclear:", len(unclear), "из", con.n)
VIRGIN = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0}
SC = {"virgin": VIRGIN, "mated": dict(VIRGIN, cva=1.0), "cva_only": {"cva": 1.0}}


def with_pre_scale(idx, f):
    d = np.ones(con.n, np.float32); d[idx] = f
    return (W0 @ sp.diags(d)).tocsr()


VARIANTS = {"как есть": None, "LC1 AVLP743m = торм.": (np.flatnonzero(typ == "AVLP743m"), -1.0),
            "все unclear = 0": (unclear, 0.0), "все unclear = торм.": (unclear, -1.0)}
out = RES / "cva_sign_test.jsonl"; out.write_text("", encoding="utf-8")
for name, v in VARIANTS.items():
    con.W = W0.copy() if v is None else with_pre_scale(*v)
    b = Brain(con, cfg, plastic=False, seed=0)
    rec = {"variant": name}
    b.reset_state()
    for _ in range(60):
        b.step({})
    r0 = b.r; r0 = np.asarray(r0.cpu().numpy() if hasattr(r0, "cpu") else r0)
    rec["rest_active"] = float((r0 > 0.01).mean())
    for sc, inp in SC.items():
        b.reset_state()
        for _ in range(60):
            b.step(dict(inp))
        r = b.r; r = np.asarray(r.cpu().numpy() if hasattr(r, "cpu") else r)
        rec[sc] = {"p1": round(float(r[p1].mean()), 4), "pip10": round(float(r[pip10].mean()), 4)}
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    with open(out, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

"""Raw synapse counts from DC1/aSP-f and LC1 lateral-horn types onto P1 neurons (Section 3.7 of the preprint).

Reads the MaleCNS v1.0 files directly (no model needed):
  body-annotations-male-cns-v1.0-minconf-0.5.feather, connectome-weights-male-cns-v1.0-minconf-0.5-traced-only.feather
P1 = male pC1 types with fru/dsx co-expression. Writes results/synapse_counts.json.
Usage: python synapse_counts.py [folder with the MaleCNS feather files]
"""
import json, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).parent
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / "flycraft" / "data" / "full"
GROUPS = {
    "DC1/aSP-f": ["LH001m", "LH002m", "LH003m", "LH006m", "LH008m", "PVLP205m", "AVLP753m", "SLP160"],
    "LC1, predicted GABAergic": ["LH004m", "LH007m"],
    "LC1, transmitter unclear (AVLP743m)": ["AVLP743m"],
    "silenced set (5 types)": ["LH003m", "LH008m", "PVLP205m", "AVLP738m", "AVLP013"],
}
ann = pd.read_feather(DATA / "body-annotations-male-cns-v1.0-minconf-0.5.feather", columns=["bodyId", "type", "fruDsx"])
p1 = ann[ann["type"].astype(str).str.startswith("pC1_") & ann["fruDsx"].astype(str).str.startswith("coexpress")]
ids = set(p1["bodyId"].astype("int64"))
# 25.6 million rows: read only the needed columns and keep only rows onto P1 before converting to pandas
import pyarrow as pa, pyarrow.compute as pc, pyarrow.feather as pf
t = pf.read_table(DATA / "connectome-weights-male-cns-v1.0-minconf-0.5-traced-only.feather",
                  columns=["body_post", "weight", "type_pre"], memory_map=True)
w = t.filter(pc.is_in(t["body_post"], value_set=pa.array(sorted(ids), type=t["body_post"].type))).to_pandas()
del t
x = w.merge(p1[["bodyId", "type"]].rename(columns={"bodyId": "body_post", "type": "p1type"}), on="body_post")
tot, tot_type = x["weight"].sum(), x.groupby("p1type")["weight"].sum()
out = {"p1_neurons": len(ids), "p1_types": int(p1["type"].nunique()), "p1_input_synapses": int(tot), "groups": {}}
for name, types in GROUPS.items():
    y = x[x["type_pre"].isin(types)]
    share = (100 * y.groupby("p1type")["weight"].sum() / tot_type).dropna().sort_values(ascending=False)
    out["groups"][name] = {"types": types, "synapses_onto_p1": int(y["weight"].sum()),
                           "percent_of_p1_input": round(100 * y["weight"].sum() / tot, 2),
                           "max_percent_for_one_p1_type": round(float(share.iloc[0]), 1) if len(share) else 0.0,
                           "p1_type_with_max": share.index[0] if len(share) else None}
    print(f"{name:38s} {out['groups'][name]['synapses_onto_p1']:6d} synapses  "
          f"{out['groups'][name]['percent_of_p1_input']:5.2f}% of P1 input  "
          f"(max {out['groups'][name]['max_percent_for_one_p1_type']}% in {out['groups'][name]['p1_type_with_max']})")
(HERE / "results" / "synapse_counts.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

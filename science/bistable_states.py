"""Which neurons differ between the two stable states of the gain-6 network with a mated female (Section 3.7).

Uses the seeds found by pip10_probe.py: high-pIP10 state (seeds 0, 1, 6) and low-pIP10 state (seeds 4, 5).
Writes results/bistable_states.json: group means in both states and the types with the largest difference.
"""
import collections, json, os
from pathlib import Path
import numpy as np

os.environ.setdefault("CC_GAIN", "6")
from cc_common import load

RES = Path(__file__).parent / "results"
cfg, con, b = load(plastic=False)
MATED = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0, "cva": 1.0}
HIGH, LOW = (0, 1, 6), (4, 5)


def run(seed, steps=100):
    b.seed_streams(seed); b.reset_state()
    for _ in range(steps):
        b.step(dict(MATED))
    r = b.r
    return np.asarray(r.cpu().numpy() if hasattr(r, "cpu") else r, np.float64).copy()


hi = np.mean([run(s) for s in HIGH], 0); lo = np.mean([run(s) for s in LOW], 0)
d = hi - lo
typ = con.neurons["type"].astype(str).to_numpy(); nt = con.neurons["nt"].astype(str).to_numpy()
stim = set(np.concatenate([np.asarray(con.groups[g]) for g in ("lc10a_L", "lc10a_R", "fem_pher", "cva")]).tolist())
big = np.flatnonzero(np.abs(d) > 0.2)
by = collections.defaultdict(list)
for j in big:
    by[typ[j] or "(untyped)"].append(j)
top = sorted(by.items(), key=lambda kv: -abs(d[kv[1]].sum()))[:15]
out = {"seeds_high": HIGH, "seeds_low": LOW, "n_neurons": int(con.n),
       "n_diff_gt_0.05": int((np.abs(d) > 0.05).sum()), "n_diff_gt_0.2": int(len(big)),
       "n_diff_gt_0.2_not_stimulated": int(sum(1 for j in big if j not in stim)),
       "groups": {g: {"high": round(float(hi[np.asarray(con.groups[g])].mean()), 4),
                      "low": round(float(lo[np.asarray(con.groups[g])].mean()), 4)}
                  for g in ("p1", "pip10", "m6", "kc", "fwd")},
       "top_types": [{"type": t, "n": len(v), "nt": nt[v[0]], "mean_diff_high_minus_low": round(float(d[v].mean()), 2),
                      "rate_high": round(float(hi[v].mean()), 2), "rate_low": round(float(lo[v].mean()), 2)} for t, v in top]}
(RES / "bistable_states.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in out.items() if k != "top_types"}))
for t in out["top_types"]:
    print(f"  {t['type']:14s} n={t['n']:3d} {t['nt']:14s} high {t['rate_high']:.2f}  low {t['rate_low']:.2f}")

"""Вырезать из полного MaleCNS рабочую подсеть для VR (браузер) и сохранить в web/data/subnet.json.

Отбор: нейроны, заметно активные хотя бы в одной сцене (покой, девственная самка, спарившаяся,
спарившаяся + дофамин aSP13, P1 включён), плюс все именованные группы. Входы от отброшенных
нейронов заменяются постоянной добавкой (среднее по сценам) - это упрощение демо, проверяется
сравнением подсети с полным мозгом (печатается в конце).
"""
import json, sys, time
from pathlib import Path
import numpy as np, pandas as pd, scipy.sparse as sp
from cc_common import load, ROOT

N_MAX = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
LAYER = int(sys.argv[2]) if len(sys.argv) > 2 else 700
t0 = time.time()
cfg, con, b = load(extra={"brain": {"backend": "scipy"}}, plastic=False)
print(f"загрузка {time.time()-t0:.0f} c", flush=True)
MATED = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0, "cva": 1.0}
VIRGIN = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0}
SCENES = {"rest": ({}, None), "virgin": (VIRGIN, None), "mated": (MATED, None),
          "mated_da": ({**MATED, "asp13": 1.0}, None), "p1_on": ({}, "p1"),
          "left": ({"lc10a_L": 1.0, "fem_pher": 1.0}, None), "right": ({"lc10a_R": 1.0, "fem_pher": 1.0}, None),
          "cva_left": ({"cva_L": 1.0}, None), "cva_right": ({"cva_R": 1.0}, None),
          "loom_left": ({"loom_L": 1.0}, None), "loom_right": ({"loom_R": 1.0}, None)}
STEPS = 40
mx = np.zeros(con.n, np.float32)
final = {}
for name, (inp, opto) in SCENES.items():
    b.reset_state()
    for _ in range(STEPS):
        b.step(dict(inp))
        if opto:
            b.r[b.groups[opto]] = 1.0
        mx = np.maximum(mx, b.r)
    final[name] = b.r.copy()
    print(f"  сцена {name}: p1={b.group_mean('p1'):.4f} m6={b.group_mean('m6'):.4f} pip10={b.group_mean('pip10'):.4f}", flush=True)

named = ["lc10a_L", "lc10a_R", "fem_pher", "cva", "asp13", "m6", "p1", "pip10", "song_vnc", "pmp2",
         "dna_L", "dna_R", "fwd", "gf", "dpr1", "vpr6", "tn1a", "cva_L", "cva_R", "loom_L", "loom_R"]
force = np.zeros(con.n, bool)
for g in named:
    force[con.groups[g]] = True
is_kc = np.zeros(con.n, bool); is_kc[con.groups["kc"]] = True
mated_r = final["mated"]
kc_all0 = np.asarray(con.groups["kc"])
kc_on = kc_all0[np.argsort(-mated_r[kc_all0])[:300]]
kc_on = kc_on[mated_r[kc_on] > 0]
force[kc_on] = True
force[np.asarray(con.groups["mbon"])] = True
dan_all = np.concatenate([np.asarray(con.groups["pam"]), np.asarray(con.groups["ppl1"])])
force[dan_all] = True
# входы активных KC (проекционные нейроны), активные в сцене mated
Wc = b.W.tocsr()
pre_kc = np.unique(Wc[kc_on].indices)
force[pre_kc[mated_r[pre_kc] > 1e-4]] = True
# отбор по вкладу: слой за слоем назад от выходов (моторика, песня, P1, M6) - кто реально подаёт им сигнал
R = np.stack([final[k] for k in final])                  # сцены x нейроны
rmax = R.max(0)
Wabs = abs(Wc).tocsr()
targets = np.zeros(con.n, bool)
for g in ["dna_L", "dna_R", "fwd", "gf", "pip10", "dpr1", "vpr6", "tn1a", "p1", "m6"]:
    targets[con.groups[g]] = True
sel = force.copy()
frontier = targets.copy()
for layer in range(5):
    rows = np.flatnonzero(frontier)
    contrib = np.asarray(Wabs[rows].sum(0)).ravel() * rmax   # сколько j подаёт в текущий слой
    contrib[sel] = 0
    top = np.argsort(-contrib)[:LAYER]
    top = top[contrib[top] > 1e-6]
    newm = np.zeros(con.n, bool); newm[top] = True
    sel |= newm
    frontier = newm
    print(f"  слой {layer+1}: +{len(top)} нейронов", flush=True)
cand = (~sel) & (mx > 1e-4)
order = np.argsort(-mx * cand)
n_free = max(0, N_MAX - int(sel.sum()))
sel[order[:n_free]] = sel[order[:n_free]] | cand[order[:n_free]]
idx = np.flatnonzero(sel)
print(f"отобрано {len(idx)} нейронов (из них KC {int(is_kc[idx].sum())})", flush=True)

# матрица связей подсети (как в модели: знак, нормировка, gain) и постоянная добавка извне
Wst = b.W.tocsr()
sub = Wst[idx][:, idx].tocsr()
outside = np.ones(con.n, bool); outside[idx] = False
ext = np.zeros(len(idx), np.float32)
NATURAL = ["rest", "virgin", "mated", "left", "right"]   # добавка извне - только по естественным сценам
for name in NATURAL:
    ext += (Wst[idx][:, outside] @ final[name][outside]).astype(np.float32)
ext /= len(NATURAL)
bias = b.bias[idx].astype(np.float32)

# KC->MBON (пластичный блок) для отобранных KC и MBON
kc_all, mb_all = np.asarray(con.groups["kc"]), np.asarray(con.groups["mbon"])
kc_sel = np.flatnonzero(np.isin(kc_all, idx)); mb_sel = np.flatnonzero(np.isin(mb_all, idx))
Wp0 = np.asarray(b.Wp0)[np.ix_(mb_sel, kc_sel)]
pos_of = {g: i for i, g in enumerate(idx)}
KC_TOTAL = len(kc_all)
kc_local = np.array([pos_of[g] for g in kc_all[kc_sel]], np.int32)
mb_local = np.array([pos_of[g] for g in mb_all[mb_sel]], np.int32)
valL, valR = np.asarray(b.val_L)[mb_sel], np.asarray(b.val_R)[mb_sel]
dans_all = np.asarray(con.dans)
dan_sel = np.flatnonzero(np.isin(dans_all, idx))
Adan = np.asarray(b.A)[np.ix_(mb_sel, dan_sel)]
dan_local = np.array([pos_of[g] for g in dans_all[dan_sel]], np.int32)

# координаты сом
ann = pd.read_feather(ROOT / "data/full/body-annotations-male-cns-v1.0-minconf-0.5.feather",
                      columns=["bodyId", "somaLocation"]).drop_duplicates("bodyId").set_index("bodyId")
ids = con.neurons["bodyId"].to_numpy()[idx]
P = np.full((len(idx), 3), np.nan, np.float32)
for i, bid in enumerate(ids):
    loc = ann["somaLocation"].get(bid, None)
    if loc is not None and not (isinstance(loc, float)) and len(loc) == 3:
        P[i] = loc
ok = ~np.isnan(P[:, 0])
c, s = np.nanmean(P[ok], 0), np.nanmax(np.abs(P[ok] - np.nanmean(P[ok], 0)))
P = (P - c) / s
types = con.neurons["type"].astype(str).to_numpy()[idx]
groups_out = {}
for g in named + ["kcg", "mbon", "pam"]:
    gi = np.flatnonzero(np.isin(idx, con.groups[g]))
    groups_out[g] = gi.tolist()
    cen = np.nanmean(P[gi][~np.isnan(P[gi][:, 0])], 0) if (~np.isnan(P[gi][:, 0])).any() else np.zeros(3)
    miss = gi[np.isnan(P[gi][:, 0])]
    rng = np.random.default_rng(len(g))
    P[miss] = cen + rng.normal(0, 0.05, (len(miss), 3))
rest_nan = np.isnan(P[:, 0])
P[rest_nan] = np.random.default_rng(1).normal(0, 0.3, (int(rest_nan.sum()), 3))
P = np.clip(P, -1, 1)

# проверка: подсеть против полного мозга
def sim_sub(inp, steps=STEPS, opto=None):
    r = np.zeros(len(idx), np.float32)
    I = np.zeros(len(idx), np.float32)
    for g, v in inp.items():
        I[groups_out[g]] += v
    a = b.dt / b.tau
    for _ in range(steps * b.substeps):
        x = sub @ r + I + bias + ext
        x[mb_local] += Wp0 @ r[kc_local]
        r = r + a * (np.clip(x, 0, 1) - r)
        m = r[kc_local].sum() / KC_TOTAL if len(kc_local) else 0
        if m > b.kc_target > 0:
            r[kc_local] *= b.kc_target / m
        if opto:
            r[groups_out[opto]] = 1.0
    return {g: float(r[groups_out[g]].mean()) for g in CHK}
CHK = ["p1", "m6", "pip10", "dna_L", "dna_R", "fwd", "gf", "dpr1", "tn1a"]
check = {}
for name, (inp, opto) in SCENES.items():
    full = {g: float(final[name][con.groups[g]].mean()) for g in CHK}
    subr = sim_sub(inp, opto=opto)
    check[name] = {"full": full, "sub": subr}
    print(f"  проверка {name}: " + " ".join(f"{g} {full[g]:.4f}/{subr[g]:.4f}" for g in full), flush=True)

out = {
    "meta": {"source": "MaleCNS v1.0 (Janelia/Google, Cell 2026), модель flycraft", "n": int(len(idx)),
             "dt": b.dt, "tau": b.tau, "substeps": b.substeps, "kc_target": b.kc_target,
             "note": "входы от неотобранных нейронов заменены постоянной добавкой ext"},
    "types": types.tolist(),
    "pos": np.round(P, 3).ravel().tolist(),
    "bias": np.round(bias + ext, 5).tolist(),
    "W": {"indptr": sub.indptr.tolist(), "indices": sub.indices.tolist(), "data": np.round(sub.data, 5).tolist()},
    "kc": kc_local.tolist(), "mbon": mb_local.tolist(),
    "Wp0": np.round(Wp0, 5).ravel().tolist(), "valL": valL.tolist(), "valR": valR.tolist(),
    "dan": dan_local.tolist(), "A": np.round(Adan, 5).ravel().tolist(),
    "learn": {"lr": float(b.lr), "w_min": float(b.w_min), "w_max": float(b.w_max), "trace_tau": cfg["plasticity"]["trace_tau"],
              "baseline_tau": cfg["plasticity"]["baseline_tau"], "kc_total": int(KC_TOTAL)},
    "groups": groups_out, "check": check,
}
dst = Path(__file__).resolve().parents[1] / "web" / "data" / "subnet.json"
dst.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
np.save(Path(__file__).with_name("results") / "subnet_index.npy", idx)
print(f"сохранено {dst} ({dst.stat().st_size/2**20:.1f} МБ), nnz {sub.nnz}, всего {time.time()-t0:.0f} c")

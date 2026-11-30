"""Через какие нейроны запах спарившейся самки (cVA) доходит до P1 и есть ли среди них тормозные.

Полный мозг при силе связей CC_GAIN (по умолчанию 6). Две сцены: девственная самка (зрение + контактный феромон) и
спарившаяся (то же + cVA). Разница активности d_j = r_mated - r_virgin. Вклад нейрона j в вход P1 =
средний по P1 вес W[P1, j] * d_j. Пишет results/cva_paths.json и печатает главных «проводников».
"""
import json, os, sys
from collections import deque
from pathlib import Path
import numpy as np

os.environ.setdefault("CC_GAIN", "6")
from cc_common import load

HERE = Path(__file__).parent
cfg, con, b = load(plastic=False)
xp = b.xp
gain = cfg["brain"]["gain"]
VIRGIN = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0}
MATED = dict(VIRGIN, cva=1.0)


def scene(inp, steps=60):
    b.reset_state()
    for _ in range(steps):
        b.step(dict(inp))
    r = b.r
    return np.asarray(r.cpu().numpy() if hasattr(r, "cpu") else r, np.float64).copy()


rv, rm = scene(VIRGIN), scene(MATED)
d = rm - rv
p1 = np.asarray(con.groups["p1"])
W = con.W.tocsr()
wp1 = np.asarray(W[p1].mean(0)).ravel() * gain        # средний входной вес P1 от каждого нейрона (со знаком)
contrib = wp1 * d
nt = con.neurons["nt"].astype(str).to_numpy()
typ = con.neurons["type"].astype(str).to_numpy()
sign = con.neurons["sign"].to_numpy()

# расстояние (в синапсах) от ORN cVA по графу связей
cva = np.asarray(con.groups["cva"])
Wt = W.T.tocsr()          # строки = пресинаптический нейрон
dist = np.full(con.n, -1); dist[cva] = 0
q = deque(cva.tolist())
while q:
    u = q.popleft()
    if dist[u] >= 4:
        continue
    for v in Wt.indices[Wt.indptr[u]:Wt.indptr[u + 1]]:
        if dist[v] < 0:
            dist[v] = dist[u] + 1; q.append(v)


def row(j):
    return {"idx": int(j), "type": typ[j], "nt": nt[j], "sign": float(sign[j]), "d_rate": float(d[j]),
            "w_to_p1": float(wp1[j]), "contrib": float(contrib[j]), "hops_from_cva": int(dist[j])}


order = np.argsort(contrib)
top_neg = [row(j) for j in order[:20] if contrib[j] < 0]
top_pos = [row(j) for j in order[::-1][:20] if contrib[j] > 0]
# тормозные нейроны, которые cVA возбуждает и которые сами тормозят P1 напрямую
inh_relay = [int(j) for j in np.flatnonzero((sign < 0) & (d > 1e-3) & (wp1 < 0))]
# все тормозные нейроны, которые cVA возбуждает (для контроля «тормозить всё, что видит cVA»)
inh_cva = [int(j) for j in np.flatnonzero((sign < 0) & (d > 1e-3))]
out = {
    "gain": gain, "p1_virgin": float(rv[p1].mean()), "p1_mated": float(rm[p1].mean()),
    "sum_pos": float(contrib[contrib > 0].sum()), "sum_neg": float(contrib[contrib < 0].sum()),
    "n_active_diff": int((np.abs(d) > 1e-3).sum()),
    "inh_relay": inh_relay, "inh_relay_types": sorted({typ[j] for j in inh_relay}),
    "inh_cva_n": len(inh_cva), "inh_cva": inh_cva,
    "top_neg": top_neg, "top_pos": top_pos,
}
(HERE / "results" / "cva_paths.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"P1 девственная {out['p1_virgin']:.4f}, спарившаяся {out['p1_mated']:.4f}")
print(f"вклад cVA в вход P1: возбуждение {out['sum_pos']:+.4f}, торможение {out['sum_neg']:+.4f}")
print(f"тормозное реле cVA->P1 (прямое): {len(inh_relay)} нейронов, типы {out['inh_relay_types']}")
print(f"тормозных нейронов, возбуждаемых cVA: {len(inh_cva)}")
print("главные возбуждающие:")
for r in top_pos[:12]:
    print(f"  {r['type']:<16}{r['nt']:<14} d={r['d_rate']:+.4f} w={r['w_to_p1']:+.4f} вклад={r['contrib']:+.5f} шагов от cVA={r['hops_from_cva']}")
print("главные тормозные:")
for r in top_neg[:12]:
    print(f"  {r['type']:<16}{r['nt']:<14} d={r['d_rate']:+.4f} w={r['w_to_p1']:+.4f} вклад={r['contrib']:+.5f} шагов от cVA={r['hops_from_cva']}")
sys.stdout.flush()

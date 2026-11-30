"""Почему ответ pIP10 в одной и той же сцене получался разным (0.025 и 0.105).
reset_state обнуляет активность полностью, поэтому остаётся шум. Проверка: одна сцена, 8 зёрен шума, ход во времени.
Пишет results/pip10_probe.json."""
import json, os
from pathlib import Path
import numpy as np

os.environ.setdefault("CC_GAIN", "6")
from cc_common import load

RES = Path(__file__).parent / "results"
cfg, con, b = load(plastic=False)
p1 = np.asarray(con.groups["p1"]); pip = np.asarray(con.groups["pip10"])
VIRGIN = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0}
SC = {"virgin": VIRGIN, "mated": dict(VIRGIN, cva=1.0)}
T = 300                      # шагов мира по 0.1 с = 30 с


def arr(x):
    return np.asarray(x.cpu().numpy() if hasattr(x, "cpu") else x, np.float64)


out = {"n_pip10": int(len(pip)), "runs": []}
for noise in (cfg["brain"]["noise"], 0.0):
    b.noise = noise
    for name, inp in SC.items():
        for seed in range(8 if noise else 1):
            b.seed_streams(seed); b.reset_state()
            tr_pip, tr_p1, each = [], [], None
            for t in range(T):
                b.step(dict(inp))
                if t % 10 == 9:
                    r = arr(b.r); tr_pip.append(float(r[pip].mean())); tr_p1.append(float(r[p1].mean())); each = r[pip]
            rec = {"noise": noise, "scene": name, "seed": seed, "pip10_6s": tr_pip[5], "pip10_30s": tr_pip[-1],
                   "p1_6s": tr_p1[5], "p1_30s": tr_p1[-1], "pip10_min": min(tr_pip[3:]), "pip10_max": max(tr_pip[3:]),
                   "pip10_cells_30s": [round(float(x), 3) for x in each], "pip10_trace": [round(x, 4) for x in tr_pip]}
            out["runs"].append(rec)
            print(f"noise {noise:<5} {name:<7} seed {seed}: pIP10 6с {rec['pip10_6s']:.4f} 30с {rec['pip10_30s']:.4f} "
                  f"[{rec['pip10_min']:.4f}..{rec['pip10_max']:.4f}]  P1 6с {rec['p1_6s']:.4f} 30с {rec['p1_30s']:.4f}  "
                  f"клетки {rec['pip10_cells_30s']}", flush=True)
(RES / "pip10_probe.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

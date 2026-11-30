"""Сводка ядра cc3: поведение (CI/SI), шкала силы связей, доза обучения -> results/summary_extra.md, fig_extra.png."""
import glob, json, os
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
D = HERE / "results" / "kaggle_cc3"
rng = np.random.default_rng(0)


def read(pattern):
    rows = []
    for f in sorted(glob.glob(str(D / "**" / pattern), recursive=True)):
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if line.startswith("{") and '"seed"' in line:
                rows.append(json.loads(line))
    return rows


def boot(x, n=5000):
    x = np.asarray(x, float)
    if len(x) < 2:
        return (np.nan, np.nan)
    m = rng.choice(x, (n, len(x))).mean(1)
    return tuple(np.percentile(m, [2.5, 97.5]))


def fmt(x):
    lo, hi = boot(x)
    return f"{np.mean(x):.2f} [{lo:.2f}, {hi:.2f}]"


L = ["# Дополнительные опыты (ядро cc3): поведение, сила связей, доза обучения", ""]

# 1. Поведение
L += ["## 1. Индекс брачного поведения (CI) и индекс подавления (SI)", "",
      "CI — доля времени брачного поведения за 120 с теста: самка ближе 0.3 и в пределах ±60° впереди, или крыло > 0.3.",
      "SI = 1 − CI(обученный) / CI(наивный той же мухи). Живые мухи: SI ≈ 40–50% (Zhao et al. 2018).", ""]
beh = {}
for g in (2, 6):
    rows = read(f"beh_g{g}.jsonl")
    if not rows:
        continue
    by = {(r["seed"], r["cond"]): r for r in rows}
    seeds = sorted({r["seed"] for r in rows})
    L += [f"### Сила связей ×{g} (мух: {len(seeds)})", "", "| Самка | CI наивный | CI обученный | CI без KC | SI (обученный) | SI (без KC) |", "|---|---|---|---|---|---|"]
    for fem in ("mated", "virgin"):
        ci = {c: [by[(s, c)][f"{fem}_CI"] for s in seeds if (s, c) in by] for c in ("sham", "train_pot", "noKC")}
        si = [1 - by[(s, "train_pot")][f"{fem}_CI"] / by[(s, "sham")][f"{fem}_CI"] for s in seeds
              if (s, "train_pot") in by and (s, "sham") in by and by[(s, "sham")][f"{fem}_CI"] > 0]
        si_k = [1 - by[(s, "noKC")][f"{fem}_CI"] / by[(s, "sham")][f"{fem}_CI"] for s in seeds
                if (s, "noKC") in by and (s, "sham") in by and by[(s, "sham")][f"{fem}_CI"] > 0]
        beh[(g, fem)] = si
        name = "оплодотворённая" if fem == "mated" else "виргинная"
        L.append(f"| {name} | {fmt(ci['sham'])} | {fmt(ci['train_pot'])} | {fmt(ci['noKC'])} | "
                 f"{fmt(np.array(si) * 100)}% | {fmt(np.array(si_k) * 100)}% |")
    L.append("")

# 2. Шкала силы связей: P1 обученного / наивного (cc_experiment, пауза 0)
L += ["## 2. Сила связей: доходит ли память до P1", "", "| ×gain | мух | P1 оплодотворённая (обуч./контроль) | тяга MB (обуч./контроль) |", "|---|---|---|---|"]
scan = {}
for g in (3, 4, 5):
    rows = read(f"gscan_g{g}.jsonl")
    by = {(r["seed"], r["cond"]): r for r in rows if r.get("rest_s", 0) == 0}
    seeds = sorted({s for s, _ in by})
    p1 = [by[(s, "train_pot")]["mated_p1"] / by[(s, "sham")]["mated_p1"] for s in seeds if (s, "train_pot") in by and (s, "sham") in by]
    av = [by[(s, "train_pot")]["mated_avoid"] / by[(s, "sham")]["mated_avoid"] for s in seeds if (s, "train_pot") in by and (s, "sham") in by]
    if p1:
        scan[g] = np.array(p1)
        L.append(f"| {g} | {len(p1)} | {fmt(p1)} | {fmt(av)} |")
L += ["", "Для сравнения: ×2 — P1 0.95, ×6 — P1 0.65 (основные серии по 12 мух).", ""]

# 3. Доза обучения при ×6
L += ["## 3. Доза обучения (×6): P1 обученного / контроля", "", "| Обучение | мух | P1 (обуч./контроль) |", "|---|---|---|"]
dose = {}
for T in (60, 120, 600):
    rows = read(f"dose_g6_{T}.jsonl")
    by = {(r["seed"], r["cond"]): r for r in rows if r.get("rest_s", 0) == 0}
    seeds = sorted({s for s, _ in by})
    p1 = [by[(s, "train_pot")]["mated_p1"] / by[(s, "sham")]["mated_p1"] for s in seeds if (s, "train_pot") in by and (s, "sham") in by]
    if p1:
        dose[T] = np.array(p1)
        L.append(f"| {T // 60} мин | {len(p1)} | {fmt(p1)} |")
L += ["| 5 мин | 12 | 0.65 [0.62, 0.67] (основная серия) |", ""]

out = HERE / "results" / "summary_extra.md"
out.write_text("\n".join(L), encoding="utf-8")
print("\n".join(L))

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    labels, vals = [], []
    for g in (2, 6):
        for fem in ("mated", "virgin"):
            if (g, fem) in beh:
                labels.append(f"×{g}\n{'оплодотв.' if fem == 'mated' else 'виргин.'}"); vals.append(np.array(beh[(g, fem)]) * 100)
    if vals:
        ax[0].bar(range(len(vals)), [v.mean() for v in vals], color=["#4fd1ff", "#a78bfa", "#4ade80", "#e5f06a"][:len(vals)])
        for i, v in enumerate(vals):
            ax[0].scatter(np.full(len(v), i) + rng.uniform(-0.15, 0.15, len(v)), v, s=8, color="k", zorder=3)
        ax[0].axhspan(40, 50, color="#ff5c7a", alpha=0.15, label="живые мухи 40–50%")
        ax[0].set_xticks(range(len(vals)), labels); ax[0].set_ylabel("SI, %"); ax[0].legend(fontsize=8)
        ax[0].set_title("Индекс подавления брачного поведения", fontsize=10)
    gs = sorted({2: 0.95, 6: 0.65, **{g: v.mean() for g, v in scan.items()}}.items())
    ax[1].plot([g for g, _ in gs], [v for _, v in gs], "o-", color="#4ade80")
    ax[1].axhline(1, color="k", lw=0.6, ls="--"); ax[1].set_xlabel("сила связей (gain)"); ax[1].set_ylabel("P1 обуч./контроль")
    ax[1].set_title("Когда память доходит до P1", fontsize=10)
    ds = sorted({300: 0.65, **{T: v.mean() for T, v in dose.items()}}.items())
    ax[2].plot([T / 60 for T, _ in ds], [v for _, v in ds], "o-", color="#a78bfa")
    ax[2].axhline(1, color="k", lw=0.6, ls="--"); ax[2].set_xlabel("обучение, мин"); ax[2].set_ylabel("P1 обуч./контроль")
    ax[2].set_title("Доза обучения (×6)", fontsize=10)
    fig.tight_layout(); fig.savefig(HERE / "results" / "fig_extra.png", dpi=150)
    print("рисунок:", HERE / "results" / "fig_extra.png")
except Exception as e:
    print("рисунок не построен:", e)

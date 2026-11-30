"""Сводка cc4: поведение при выключенном пути cVA -> P1 (aSP-f/DC1 и др.) против целого мозга (cc3) и контроля.
-> results/summary_cc4.md, results/fig_cc4.png"""
import glob, json
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
R = HERE / "results"
rng = np.random.default_rng(0)


def read(pattern):
    rows = []
    for f in sorted(glob.glob(str(R / pattern), recursive=True)):
        for line in open(f, encoding="utf-8"):
            if line.startswith("{") and '"seed"' in line:
                rows.append(json.loads(line))
    return rows


def boot(x, n=5000):
    x = np.asarray(x, float)
    if len(x) < 2:
        return np.nan, np.nan
    m = rng.choice(x, (n, len(x))).mean(1)
    return tuple(np.percentile(m, [2.5, 97.5]))


def fmt(x, pct=False):
    x = np.asarray(x, float) * (100 if pct else 1)
    lo, hi = boot(x)
    u = "%" if pct else ""
    return f"{x.mean():.{0 if pct else 2}f}{u} [{lo:.{0 if pct else 2}f}, {hi:.{0 if pct else 2}f}]"


MODELS = {"целый мозг": read("kaggle_cc3/**/beh_g6.jsonl"),
          "путь cVA->P1 выключен (32 нейрона)": read("kaggle_cc4/**/off50_*.jsonl"),
          "контроль: 32 случайных возбуждающих": read("kaggle_cc4/**/rand32.jsonl")}
L = ["# cc4: путь cVA -> P1 и предпочтение виргинных самок (×6, 12 мух)", "",
     "Выключены 32 нейрона, несущие половину возбуждения cVA -> P1: LH003m, LH008m, PVLP205m (aSP-f / DC1), AVLP738m (pIP-e),",
     "AVLP013. Контроль — столько же случайных возбуждающих нейронов, активных со оплодотворённой самкой.", "",
     "## Наивный самец: кого предпочитает", "",
     "| Модель | CI оплодотворённая | CI виргинная | CI виргин. − оплодотв. | рядом: оплодотв. / виргин. | крыло: оплодотв. / виргин. |",
     "|---|---|---|---|---|---|"]
pref, si_tab = {}, {}
for name, rows in MODELS.items():
    by = {(r["seed"], r["cond"]): r for r in rows}
    seeds = sorted({r["seed"] for r in rows})
    sh = [by[(s, "sham")] for s in seeds if (s, "sham") in by]
    if not sh:
        continue
    diff = [r["virgin_CI"] - r["mated_CI"] for r in sh]
    pref[name] = np.array(diff)
    L.append(f"| {name} | {fmt([r['mated_CI'] for r in sh])} | {fmt([r['virgin_CI'] for r in sh])} | {fmt(diff)} | "
             f"{np.mean([r['mated_near'] for r in sh]):.2f} / {np.mean([r['virgin_near'] for r in sh]):.2f} | "
             f"{np.mean([r['mated_wing'] for r in sh]):.2f} / {np.mean([r['virgin_wing'] for r in sh]):.2f} |")
    si_tab[name] = {}
    for fem in ("mated", "virgin"):
        for c in ("train_pot", "noKC"):
            v = [1 - by[(s, c)][f"{fem}_CI"] / by[(s, "sham")][f"{fem}_CI"] for s in seeds
                 if (s, c) in by and (s, "sham") in by and by[(s, "sham")][f"{fem}_CI"] > 0]
            if v:
                si_tab[name][(fem, c)] = np.array(v)
L += ["", "Живые самцы проявляют брачное поведение к виргинной больше, чем за оплодотворённой (cVA снижает привлекательность; Ejima 2007).", "",
      "## Обучение на отказах сохраняется? (индекс подавления SI)", "",
      "| Модель | SI оплодотворённая | SI виргинная | SI без KC: оплодотв. / виргин. |", "|---|---|---|---|"]
for name, t in si_tab.items():
    g = lambda k: fmt(t[k], True) if k in t else "—"
    L.append(f"| {name} | {g(('mated', 'train_pot'))} | {g(('virgin', 'train_pot'))} | "
             f"{g(('mated', 'noKC'))} / {g(('virgin', 'noKC'))} |")
L += ["", "Живые мухи: SI 40–50% (Zhao et al. 2018).", ""]
(R / "summary_cc4.md").write_text("\n".join(L), encoding="utf-8")
print("\n".join(L))

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    names = list(pref)
    short = ["целый", "без пути\ncVA→P1", "контроль"][:len(names)]
    for i, n in enumerate(names):
        v = pref[n]
        ax[0].bar(i, v.mean(), color=["#9aa4b2", "#4ade80", "#a78bfa"][i])
        ax[0].scatter(np.full(len(v), i) + rng.uniform(-0.15, 0.15, len(v)), v, s=8, color="k", zorder=3)
    ax[0].axhline(0, color="k", lw=0.6)
    ax[0].set_xticks(range(len(names)), short); ax[0].set_ylabel("CI виргинная − CI оплодотворённая")
    ax[0].set_title("Наивный самец: > 0 = предпочитает виргинную", fontsize=10)
    w = 0.38
    for i, n in enumerate(names):
        for j, fem in enumerate(("mated", "virgin")):
            v = si_tab[n].get((fem, "train_pot"))
            if v is not None:
                ax[1].bar(i + (j - 0.5) * w, v.mean() * 100, w, color=["#4fd1ff", "#e5f06a"][j],
                          label=(["оплодотворённая", "виргинная"][j] if i == 0 else None))
    ax[1].axhspan(40, 50, color="#ff5c7a", alpha=0.15, label="живые мухи 40–50%")
    ax[1].set_xticks(range(len(names)), short); ax[1].set_ylabel("SI, %"); ax[1].legend(fontsize=8)
    ax[1].set_title("Подавление брачного поведения после отказов", fontsize=10)
    fig.tight_layout(); fig.savefig(R / "fig_cc4.png", dpi=150)
    print("рисунок:", R / "fig_cc4.png")
except Exception as e:
    print("рисунок не построен:", e)

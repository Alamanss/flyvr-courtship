"""Сводка опыта «обучение на отказах»: таблица (results/summary.md) и рисунок (results/fig_cc.png).

Сравнение попарное: каждая муха (seed) против своего же контроля sham при той же паузе.
Меры: avoid - тяга избегания грибовидного тела к оплодотворённой самке (считывание flycraft),
m6 - ответ MBON01 (M6) на оплодотворённую самку, p1 - активность P1.
Удержание памяти: (avoid(пауза) - sham) / (avoid(0) - sham) для train_pot.
"""
import glob, json, os, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
TAG = os.environ.get("CC_TAG", "")          # "" = серия gain 2; "g6" = серия gain 6 (results/kaggle_g6)
if TAG == "g6":
    files = sorted(glob.glob(str(HERE / "results" / "kaggle_g6" / "**" / "*.jsonl"), recursive=True))
else:
    files = [str(HERE / "results" / "cc_local.jsonl")] + sorted(glob.glob(str(HERE / "results" / "kaggle" / "out" / "*.jsonl")))
rows = []
for f in files:
    if not os.path.exists(f):
        continue
    for line in open(f, encoding="utf-8"):
        if line.strip():
            rows.append(json.loads(line))
if not rows:
    sys.exit("нет данных")
# одна запись на (seed, cond, rest): берём последнюю
key = {}
for r in rows:
    key[(r["seed"], r["cond"], r["rest_s"])] = r
rows = list(key.values())
seeds = sorted({r["seed"] for r in rows})
conds = ["sham", "train_pot", "train_dep", "noKC", "noKCg", "noASP13", "shufDA"]
names = {"sham": "контроль (без самки)", "train_pot": "отказы, усиление (Zhao 2018)", "train_dep": "отказы, ослабление",
         "noKC": "без клеток Кеньона", "noKCg": "без KC γ", "noASP13": "без aSP13 (PAM01)", "shufDA": "перемешанная карта дофамина"}
rests = sorted({r["rest_s"] for r in rows})
get = lambda s, c, t, m: key.get((s, c, t), {}).get(m)
rng = np.random.default_rng(0)


def boot(x, n=5000):
    x = np.asarray(x, float)
    if len(x) < 2:
        return (np.nan, np.nan)
    m = rng.choice(x, (n, len(x))).mean(1)
    return tuple(np.percentile(m, [2.5, 97.5]))


def ratio(c, t, m, female="mated"):
    v = []
    for s in seeds:
        a, b = get(s, c, t, f"{female}_{m}"), get(s, "sham", t, f"{female}_{m}")
        if a is not None and b:
            v.append(a / b)
    return np.array(v)


lines = ["# Обучение на отказах на модели MaleCNS: сводка", "",
         f"Мух (seeds): {len(seeds)} ({', '.join(map(str, seeds))}). Обучение 5 мин модельного времени, отказ каждые 10 с "
         "(импульс дофамина в PAM01/aSP13 на 1 с). Тест 20 с. Отношение = условие / контроль той же мухи; "
         "в скобках 95% бутстреп-интервал по мухам.", "",
         "## Сразу после обучения (пауза 0)", "",
         "| Условие | n | Избегание оплодотворённой (×) | Ответ M6 (×) | P1 (×) | Избегание виргинной | сдвиг весов |",
         "|---|---|---|---|---|---|---|"]
for c in conds:
    av, m6, p1 = ratio(c, 0.0, "avoid"), ratio(c, 0.0, "m6"), ratio(c, 0.0, "p1")
    if not len(av):
        continue
    vv = [get(s, c, 0.0, "virgin_avoid") for s in seeds if get(s, c, 0.0, "virgin_avoid") is not None]
    dr = [get(s, c, 0.0, "drift") for s in seeds if get(s, c, 0.0, "drift") is not None]
    f = lambda x: f"{x.mean():.2f} [{boot(x)[0]:.2f}, {boot(x)[1]:.2f}]"
    lines.append(f"| {names[c]} | {len(av)} | {f(av)} | {f(m6)} | {f(p1)} | {np.mean(vv):.3f} | {np.mean(dr):.3f} |")

lines += ["", "## Забывание (усиление, train_pot)", "", "| Пауза | Удержание избегания | Литература (Zhao 2018: ~100% к 1 ч, ~50% к 3 ч) |", "|---|---|---|"]
ret = {}
for t in rests:
    v = []
    for s in seeds:
        a0, s0 = get(s, "train_pot", 0.0, "mated_avoid"), get(s, "sham", 0.0, "mated_avoid")
        at, st = get(s, "train_pot", t, "mated_avoid"), get(s, "sham", t, "mated_avoid")
        if None not in (a0, s0, at, st) and a0 != s0:
            v.append((at - st) / (a0 - s0))
    if v:
        ret[t] = np.array(v)
        lines.append(f"| {t/3600:.1f} ч | {np.mean(v)*100:.0f}% [{boot(v)[0]*100:.0f}, {boot(v)[1]*100:.0f}] | |")
lines += ["", "Примечание: постоянная забывания τ подобрана по одной точке литературы (50% к 3 ч), поэтому кривая - "
          "калибровка, а не независимое предсказание."]
out = HERE / "results" / f"summary{('_' + TAG) if TAG else ''}.md"
out.write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(13, 4))
    show = [c for c in conds if len(ratio(c, 0.0, "avoid"))]
    # при gain 6 тяга грибовидного тела к самке - сближение (знак другой), поэтому подпись другая
    t_av = "Тяга грибовидного тела к оплодотворённой самке" if TAG == "g6" else "Избегание оплодотворённой самки"
    for i, (m, title) in enumerate([("avoid", t_av), ("m6", "Ответ M6 (MBON01) на cVA")]):
        vals = [ratio(c, 0.0, m) for c in show]
        ax[i].bar(range(len(show)), [v.mean() for v in vals], color=["#888", "#4ade80", "#ff5c7a", "#a78bfa", "#c4b5fd", "#e5f06a", "#5b8cff"][:len(show)])
        for j, v in enumerate(vals):
            ax[i].scatter(np.full(len(v), j) + rng.uniform(-0.15, 0.15, len(v)), v, s=10, color="k", zorder=3)
        ax[i].axhline(1, color="k", lw=0.6, ls="--")
        ax[i].set_xticks(range(len(show)), [names[c] for c in show], rotation=35, ha="right", fontsize=8)
        ax[i].set_title(title + " (× к контролю)", fontsize=10)
    if ret:
        ts = sorted(ret)
        ax[2].errorbar([t / 3600 for t in ts], [ret[t].mean() * 100 for t in ts],
                       yerr=[[ret[t].mean() * 100 - boot(ret[t])[0] * 100 for t in ts], [boot(ret[t])[1] * 100 - ret[t].mean() * 100 for t in ts]],
                       marker="o", color="#4ade80", label="модель")
        ax[2].scatter([1, 3], [100, 50], marker="x", color="k", s=60, label="Zhao 2018 (примерно)")
        ax[2].set_xlabel("пауза, ч"); ax[2].set_ylabel("удержание, %"); ax[2].set_ylim(0, 110); ax[2].legend(fontsize=8)
        ax[2].set_title("Забывание", fontsize=10)
    fig.tight_layout()
    fig_path = HERE / "results" / f"fig_cc{('_' + TAG) if TAG else ''}.png"
    fig.savefig(fig_path, dpi=150)
    print("рисунок:", fig_path)
except Exception as e:
    print("рисунок не построен:", e)

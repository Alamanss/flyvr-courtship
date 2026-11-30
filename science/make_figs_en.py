"""English versions of the figures for the preprint: runs copies of the analysis scripts with English labels and
writes results/fig_*_en.png. The original Russian figures and summaries are restored afterwards by rerunning the
original scripts (analyze.py, analyze_extra.py, analyze_cc4.py)."""
import os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
PY = sys.executable
COMMON = [
    ("живые мухи 40–50%", "living flies 40–50%"),
    ("P1 обуч./контроль", "P1 trained / sham"),
]
JOBS = {
    "analyze.py": [
        ('"контроль (без самки)"', '"sham (no female)"'),
        ('"отказы, усиление (Zhao 2018)"', '"rejection, potentiation (Zhao 2018)"'),
        ('"отказы, ослабление"', '"rejection, depression"'),
        ('"без клеток Кеньона"', '"KCs silenced"'),
        ('"без KC γ"', '"γ KCs silenced"'),
        ('"без aSP13 (PAM01)"', '"PAM01 (aSP13) silenced"'),
        ('"перемешанная карта дофамина"', '"shuffled DAN map"'),
        ('"Тяга грибовидного тела к оплодотворённой самке"', '"MB drive towards mated female"'),
        ('"Избегание оплодотворённой самки"', '"Aversive MB drive (mated female)"'),
        ('"Ответ M6 (MBON01) на cVA"', '"M6 (MBON01) response to cVA"'),
        ('" (× к контролю)"', '" (× sham)"'),
        ('label="модель"', 'label="model"'),
        ('"Zhao 2018 (примерно)"', '"Zhao 2018 (approx.)"'),
        ('"пауза, ч"', '"rest, h"'), ('"удержание, %"', '"retention, %"'), ('"Забывание"', '"Forgetting"'),
        ("f\"fig_cc{('_' + TAG) if TAG else ''}.png\"", "f\"fig_cc{('_' + TAG) if TAG else ''}_en.png\""),
    ],
    "analyze_extra.py": [
        ("'оплодотв.' if fem == 'mated' else 'виргин.'", "'mated' if fem == 'mated' else 'virgin'"),
        ('"Индекс подавления брачного поведения"', '"Courtship suppression index"'),
        ('"сила связей (gain)"', '"coupling strength (gain)"'),
        ('"Когда память доходит до P1"', '"Memory reaching P1"'),
        ('"обучение, мин"', '"training, min"'), ('"Доза обучения (×6)"', '"Training duration (gain 6)"'),
        ('"fig_extra.png"', '"fig_extra_en.png"'),
    ],
    "analyze_cc4.py": [
        ('["целый", "без пути\\ncVA→P1", "контроль"]', '["intact", "cVA→P1\\nsilenced", "random\\nsilenced"]'),
        ('"CI виргинная − CI оплодотворённая"', '"CI virgin − CI mated"'),
        ('"Наивный самец: > 0 = предпочитает виргинную"', '"Naive male: > 0 = prefers virgin"'),
        ('["оплодотворённая", "виргинная"]', '["mated", "virgin"]'),
        ('"Подавление брачного поведения после отказов"', '"Suppression after rejection"'),
        ('"fig_cc4.png"', '"fig_cc4_en.png"'),
    ],
}
runs = [("analyze.py", {"CC_TAG": ""}), ("analyze.py", {"CC_TAG": "g6"}), ("analyze_extra.py", {}), ("analyze_cc4.py", {})]
for script, extra in runs:
    s = (HERE / script).read_text(encoding="utf-8")
    for a, b in JOBS[script] + COMMON:
        if a not in s:
            print("WARN missing:", script, a[:50])
        s = s.replace(a, b)
    tmp = HERE / f"_en_{script}"
    tmp.write_text(s, encoding="utf-8")
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", **extra}
    r = subprocess.run([PY, str(tmp)], cwd=HERE, env=env, capture_output=True, text=True, encoding="utf-8")
    print(script, extra, "->", (r.stdout.strip().splitlines() or ["?"])[-1], r.stderr[-300:])
    tmp.unlink()
# restore Russian summaries (the English copies rewrote the .md files with the same data)
for script, extra in runs:
    subprocess.run([PY, str(HERE / script)], cwd=HERE, env={**os.environ, "PYTHONIOENCODING": "utf-8", **extra},
                   capture_output=True, text=True, encoding="utf-8")
print("done")

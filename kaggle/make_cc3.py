"""Ядро Kaggle cc3: (1) поведение CI/SI при gain 2 и 6, 12 мух; (2) шкала gain 3-5; (3) доза обучения при gain 6.
Запуск: python kaggle/make_cc3.py -> kaggle/cc3/{run.py, kernel-metadata.json}"""
import base64, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; FC = ROOT.parent / "flycraft"; SC = ROOT / "science"; OUT = Path(__file__).with_name("cc3")
OUT.mkdir(exist_ok=True)
files = {f"flycraft/{n}": FC / n for n in ["brain.py", "load_connectome.py", "growth.py", "config.yaml",
                                           "data/mbon_labels_v2.yaml", "data/mbon_valence.yaml"]}
files.update({f"flyvr/science/{n}": SC / n for n in ["cc_common.py", "cc_experiment.py", "cc_behavior.py"]})
embed = "\n".join(f'    {k!r}: {base64.b64encode(p.read_bytes()).decode()!r},' for k, p in files.items())
script = r'''"""flyvr cc3: поведение (CI/SI) при gain 2 и 6; шкала gain 3-5; доза обучения при gain 6."""
import base64, os, shutil, subprocess, sys, time
from pathlib import Path
WORK = Path("/kaggle/working"); OUT = WORK / "out"; OUT.mkdir(exist_ok=True)
def log(m):
    line = f"[{time.strftime('%H:%M:%S')}] {m}"; print(line, flush=True)
    with open(OUT / "run.log", "a", encoding="utf-8") as f: f.write(line + "\n")
EMBED = {
__EMBED__
}
for rel, b64 in EMBED.items():
    p = WORK / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(base64.b64decode(b64))
full = WORK / "flycraft" / "data" / "full"; full.mkdir(parents=True, exist_ok=True)
for d, _, fs in os.walk("/kaggle/input", followlinks=True):
    for f in fs:
        if f.endswith(".feather") and not (full / f).exists():
            (full / f).symlink_to(Path(d) / f)
log(subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip())
SCI = WORK / "flyvr" / "science"; PY = sys.executable
def env(g): return {**os.environ, "PYTHONIOENCODING": "utf-8", "CC_GAIN": str(g)}
t = time.time()
r = subprocess.run([PY, "-u", "-W", "ignore", "-c", "from cc_common import load; load(plastic=False)"], cwd=SCI, env=env(2), capture_output=True, text=True)
log(f"сборка мозга: код {r.returncode}, {(time.time()-t)/60:.1f} мин")
SEEDS = [str(s) for s in range(12)]
S4 = ["0", "1", "2", "3"]
jobs = [
    ("beh_g2", [[PY, "-u", "-W", "ignore", "cc_behavior.py", "--seeds", *SEEDS, "--out", str(OUT / "beh_g2.jsonl")]], 2),
    ("beh_g6", [[PY, "-u", "-W", "ignore", "cc_behavior.py", "--seeds", *SEEDS, "--out", str(OUT / "beh_g6.jsonl")]], 6),
    ("gscan", [[PY, "-u", "-W", "ignore", "cc_experiment.py", "--seeds", *S4, "--conds", "sham", "train_pot",
                "--rests", "0", "--test_s", "20", "--out", str(OUT / f"gscan_g{g}.jsonl"), "#GAIN", str(g)] for g in (3, 4, 5)], None),
    ("dose", [[PY, "-u", "-W", "ignore", "cc_experiment.py", "--seeds", *S4, "--conds", "sham", "train_pot",
               "--rests", "0", "--test_s", "20", "--train_s", str(T), "--out", str(OUT / f"dose_g6_{T}.jsonl")] for T in (60, 120, 600)], 6),
]
def run_job(name, cmds, gain):
    with open(OUT / f"{name}.log", "w", encoding="utf-8") as fo:
        for c in cmds:
            g = gain
            if "#GAIN" in c:
                i = c.index("#GAIN"); g = float(c[i + 1]); c = c[:i]
            subprocess.run(c, cwd=SCI, env=env(g), stdout=fo, stderr=subprocess.STDOUT)
import threading
th = [threading.Thread(target=run_job, args=j) for j in jobs]
for x in th: x.start()
for x in th: x.join()
shutil.rmtree(WORK / "flycraft", ignore_errors=True); shutil.rmtree(WORK / "flyvr", ignore_errors=True)
log("готово: " + ", ".join(f"{x.name} {x.stat().st_size}" for x in sorted(OUT.glob("*.jsonl"))))
'''.replace("__EMBED__", embed)
(OUT / "run.py").write_text(script, encoding="utf-8")
(OUT / "kernel-metadata.json").write_text(json.dumps({
    "id": "<kaggle-user>/flyvr-courtship-behavior", "title": "flyvr courtship behavior",
    "code_file": "run.py", "language": "python", "kernel_type": "script", "is_private": True,
    "enable_gpu": True, "enable_internet": False, "dataset_sources": ["<kaggle-user>/flycraft-malecns"]}, indent=2), encoding="utf-8")
print("ok", (OUT / "run.py").stat().st_size)

"""Ядро Kaggle cc4: поведение (CI/SI) при gain 6, когда выключен главный возбуждающий путь cVA -> P1 (32 нейрона,
results/sets/exc50.json), и контроль - 32 случайных возбуждающих нейрона (rand32.json). 12 мух.
Запуск: python kaggle/make_cc4.py -> kaggle/cc4/{run.py, kernel-metadata.json}"""
import base64, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; FC = ROOT.parent / "flycraft"; SC = ROOT / "science"; OUT = Path(__file__).with_name("cc4")
OUT.mkdir(exist_ok=True)
files = {f"flycraft/{n}": FC / n for n in ["brain.py", "load_connectome.py", "growth.py", "config.yaml",
                                           "data/mbon_labels_v2.yaml", "data/mbon_valence.yaml"]}
files.update({f"flyvr/science/{n}": SC / n for n in ["cc_common.py", "cc_behavior.py",
                                                     "results/sets/exc50.json", "results/sets/rand32.json"]})
embed = "\n".join(f'    {k!r}: {base64.b64encode(p.read_bytes()).decode()!r},' for k, p in files.items())
script = r'''"""flyvr cc4: поведение при выключенном пути cVA -> P1 (gain 6) и контроль."""
import base64, os, shutil, subprocess, sys, threading, time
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
def env(off): return {**os.environ, "PYTHONIOENCODING": "utf-8", "CC_GAIN": "6", "CC_OFF_SET": str(SCI / "results" / "sets" / off)}
t = time.time()
r = subprocess.run([PY, "-u", "-W", "ignore", "-c", "from cc_common import load; load(plastic=False)"], cwd=SCI, env=env("exc50.json"), capture_output=True, text=True)
log(f"сборка мозга: код {r.returncode}, {(time.time()-t)/60:.1f} мин")
A = [str(s) for s in range(6)]; B = [str(s) for s in range(6, 12)]
jobs = [
    ("off50_a", "exc50.json", A, ["sham", "train_pot", "noKC"]),
    ("off50_b", "exc50.json", B, ["sham", "train_pot", "noKC"]),
    ("rand32", "rand32.json", A + B, ["sham", "train_pot"]),
]
def run_job(name, off, seeds, conds):
    with open(OUT / f"{name}.log", "w", encoding="utf-8") as fo:
        subprocess.run([PY, "-u", "-W", "ignore", "cc_behavior.py", "--seeds", *seeds, "--conds", *conds,
                        "--out", str(OUT / f"{name}.jsonl")], cwd=SCI, env=env(off), stdout=fo, stderr=subprocess.STDOUT)
    log(f"{name} готово")
th = [threading.Thread(target=run_job, args=j, name=j[0]) for j in jobs]
for x in th: x.start()
for x in th: x.join()
shutil.rmtree(WORK / "flycraft", ignore_errors=True); shutil.rmtree(WORK / "flyvr", ignore_errors=True)
log("готово: " + ", ".join(f"{x.name} {x.stat().st_size}" for x in sorted(OUT.glob("*.jsonl"))))
'''.replace("__EMBED__", embed)
(OUT / "run.py").write_text(script, encoding="utf-8")
(OUT / "kernel-metadata.json").write_text(json.dumps({
    "id": "<kaggle-user>/flyvr-cva-pathway", "title": "flyvr cva pathway",
    "code_file": "run.py", "language": "python", "kernel_type": "script", "is_private": True,
    "enable_gpu": True, "enable_internet": False, "dataset_sources": ["<kaggle-user>/flycraft-malecns"]}, indent=2), encoding="utf-8")
print("ok", (OUT / "run.py").stat().st_size)

"""Ядро Kaggle для серии при gain 6: мухи 0-11, все условия (как cc1, но CC_GAIN=6).
Запуск: python kaggle/make_cc2.py  ->  kaggle/cc2/{run.py, kernel-metadata.json}"""
import base64, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; FC = ROOT.parent / "flycraft"; SC = ROOT / "science"; OUT = Path(__file__).with_name("cc2")
OUT.mkdir(exist_ok=True)
files = {f"flycraft/{n}": FC / n for n in ["brain.py", "load_connectome.py", "growth.py", "config.yaml",
                                           "data/mbon_labels_v2.yaml", "data/mbon_valence.yaml"]}
files.update({f"flyvr/science/{n}": SC / n for n in ["cc_common.py", "cc_experiment.py"]})
embed = "\n".join(f'    {k!r}: {base64.b64encode(p.read_bytes()).decode()!r},' for k, p in files.items())
script = r'''"""flyvr на Kaggle: обучение на отказах на полном MaleCNS при силе связей gain = 6, мухи 0-11."""
import base64, os, subprocess, sys, time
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
SCI = WORK / "flyvr" / "science"; ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "CC_GAIN": "6"}
t = time.time()
r = subprocess.run([sys.executable, "-u", "-W", "ignore", "-c", "from cc_common import load; load(plastic=False)"], cwd=SCI, env=ENV, capture_output=True, text=True)
log(f"сборка мозга: код {r.returncode}, {(time.time()-t)/60:.1f} мин | {(r.stdout + r.stderr).strip().splitlines()[-1:]}")
groups = [list(range(0, 6)), list(range(6, 12))]
procs = []
for i, seeds in enumerate(groups):
    fo = open(OUT / f"cc_g6_k{i}.log", "w", encoding="utf-8")
    procs.append((subprocess.Popen([sys.executable, "-u", "-W", "ignore", "cc_experiment.py", "--seeds", *map(str, seeds),
                                    "--train_s", "300", "--test_s", "20", "--out", str(OUT / f"cc_g6_k{i}.jsonl")],
                                   cwd=SCI, env=ENV, stdout=fo, stderr=subprocess.STDOUT), fo))
for p, fo in procs:
    p.wait(); fo.close()
# рабочие копии кода и символьные ссылки на данные не выгружаем обратно
import shutil
shutil.rmtree(WORK / "flycraft", ignore_errors=True); shutil.rmtree(WORK / "flyvr", ignore_errors=True)
log("готово: " + ", ".join(f"{x.name} {x.stat().st_size}" for x in OUT.glob("*.jsonl")))
'''.replace("__EMBED__", embed)
(OUT / "run.py").write_text(script, encoding="utf-8")
(OUT / "kernel-metadata.json").write_text(json.dumps({
    "id": "<kaggle-user>/flyvr-courtship-conditioning-g6", "title": "flyvr courtship conditioning g6",
    "code_file": "run.py", "language": "python", "kernel_type": "script", "is_private": True,
    "enable_gpu": True, "enable_internet": False, "dataset_sources": ["<kaggle-user>/flycraft-malecns"]}, indent=2), encoding="utf-8")
print("ok", (OUT / "run.py").stat().st_size)

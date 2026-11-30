"""Поведенческий опыт: индекс ухаживания (CI) и индекс подавления (SI) на полном мозге, как у живых мух.

Самец - полный MaleCNS; поведение читается ТОЛЬКО с нейронов (то же считывание, что в VR-стенде web/brain.js):
  поворот = (DNa01/02 слева - справа)/эталон + асимметрия тяги MBON левого и правого грибовидного тела/эталон;
  ход = базовая скорость WALK + DNg97/100/эталон; крыло = pIP10/эталон.
Эталоны - ответы этой же модели в стандартных сценах (как _calibrate в браузере).
Протокол (Siegel & Hall 1979; Zhao et al. 2018): обучение 300 с (как cc_experiment: train_pot / sham / noKC),
затем тест TEST_S с в круглой арене со спарившейся (cVA) или девственной самкой, пластичность в тесте выключена.
CI = доля времени, когда самец ухаживает: (расстояние < 0.3 и самка в пределах ±60° впереди) или крыло > 0.3.
SI = 1 - CI(обученный) / CI(наивный той же мухи).
"""
import argparse, json, math, os, time
import numpy as np
import torch
from cc_common import load

ap = argparse.ArgumentParser()
ap.add_argument("--seeds", type=int, nargs="+", default=[0])
ap.add_argument("--train_s", type=float, default=300.0)
ap.add_argument("--rej_every", type=float, default=10.0)
ap.add_argument("--test_s", type=float, default=120.0)
ap.add_argument("--conds", nargs="+", default=["sham", "train_pot", "noKC"])
ap.add_argument("--out", default="results/behavior.jsonl")
args = ap.parse_args()

cfg, con, b = load(plastic=False)
xp = b.xp
DT = b.step_dt
WALK = 0.3
GAIN = cfg["brain"]["gain"]
OFF = []
if os.environ.get("CC_OFF_SET"):      # постоянно выключенные нейроны (опыт с путём cVA -> P1, раздел 3.6)
    OFF = json.loads(open(os.environ["CC_OFF_SET"], encoding="utf-8").read())["idx"]
    b.bias[b._idx(np.asarray(OFF))] = -100.0
BIAS0 = b.bias * 1.0
MATED = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0, "cva": 1.0}
valL, valR = b.val_L, b.val_R


def mean(g):
    return float(b.r[b.groups[g]].mean())


def mb_sides():
    u = b.Wp @ b.r[b.kc]
    return float(-(valL * u).sum()), float(-(valR * u).sum())


def silence(groups):
    b.bias = BIAS0 * 1.0
    for g in groups:
        b.bias[b.groups[g]] = -100.0
        b.r[b.groups[g]] = 0.0


def scene(inp, steps=40, clamp=None):
    b.reset_state()
    for _ in range(steps):
        b.step(dict(inp))
        if clamp:
            b.r[b.groups[clamp]] = 1.0


def calibrate():
    ref = {}
    scene({"lc10a_L": 1}); dL, fL = mean("dna_L"), mean("fwd")
    scene({"lc10a_R": 1}); dR, fR = mean("dna_R"), mean("fwd")
    scene({"lc10a_L": 1, "lc10a_R": 1, "fem_pher": 1}); fF = mean("fwd"); avV = sum(mb_sides())
    scene(MATED); avM = sum(mb_sides())
    scene({}, clamp="p1"); ref["pip10"] = max(1e-5, mean("pip10"))
    ref["dna"] = max(1e-5, dL, dR); ref["fwd"] = max(1e-3, fL, fR, fF)
    ref["avoid"] = max(1e-3, abs(avM), abs(avV))
    return ref


def train(cond, seed):
    """Как cc_experiment.run_phase: sham - без самки и без отказов; иначе спарившаяся самка + отказы."""
    b.seed_streams(seed); b.reset_weights(); b.reset_state()
    off = ("kc",) if cond == "noKC" else ()
    silence(off)
    inputs = {} if cond == "sham" else MATED
    steps, every = int(round(args.train_s / DT)), int(round(args.rej_every / DT))
    base, pulse = None, 0
    for t in range(steps):
        inp = dict(inputs)
        if cond != "sham" and t % every == every - 1:
            pulse = int(round(1.0 / DT))
        if pulse > 0:
            inp["asp13"] = 1.0; pulse -= 1
        b.step(inp)
        dan = b.r[b.dans]
        base = dan * 1.0 if base is None else base + (dan - base) * (DT / cfg["plasticity"]["baseline_tau"])
        dm = b.A @ (dan - base).clip(0.0, None)
        dW = b.lr * xp.outer(dm, b.trace) + (b.Wp0 - b.Wp) * (DT / (3 * 3600 / math.log(2)))
        b.Wp = (b.Wp + dW * b.mask).clip(b.w_min, b.w_max)
    silence(())
    return b.weight_drift()


def test(cva, seed, ref):
    """Замкнутый цикл в круглой арене радиуса 1. Самка медленно бродит; самец - только нейроны."""
    rng = np.random.default_rng(10_000 + seed)
    b.reset_state()
    mx, mz, mh = rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(-math.pi, math.pi)
    fx, fz, fh = rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(-math.pi, math.pi)
    n = int(round(args.test_s / DT))
    court = near = wing_s = p1_s = 0.0
    for _ in range(n):
        dx, dz = fx - mx, fz - mz
        fwx, fwz = -math.sin(mh), -math.cos(mh)
        bear = math.atan2(dx * fwz - dz * fwx, dx * fwx + dz * fwz)          # + = слева
        d = math.hypot(dx, dz)
        vis = math.exp(-max(0.0, d - 0.08) / 0.45) * (0.35 + 0.65 * max(0.0, math.cos(bear * 0.6)))
        side = min(1.0, max(0.0, 0.5 + 0.5 * math.sin(bear)))
        c = cva * math.exp(-max(0.0, d - 0.05) / 0.5)
        inp = {"lc10a_L": 2 * vis * side, "lc10a_R": 2 * vis * (1 - side), "fem_pher": 1.0 if d < 0.14 else 0.0}
        if c:
            inp["cva"] = c; inp["cva_L"] = c * math.sin(bear); inp["cva_R"] = -c * math.sin(bear)
        b.step(inp)
        aL, aR = mb_sides()
        turn = (mean("dna_L") - mean("dna_R")) / ref["dna"] + (aR - aL) / ref["avoid"]
        turn = max(-1.0, min(1.0, turn))
        fwd = max(0.0, min(1.0, WALK + mean("fwd") / ref["fwd"]))
        wing = max(0.0, min(1.0, mean("pip10") / ref["pip10"]))
        # кинематика самца (как в стенде) и самки (медленное блуждание)
        mh += turn * 4 * DT
        mx += -math.sin(mh) * fwd * 0.8 * DT; mz += -math.cos(mh) * fwd * 0.8 * DT
        fh += rng.normal(0, 0.6) * DT ** 0.5
        fx += -math.sin(fh) * 0.05 * DT; fz += -math.cos(fh) * 0.05 * DT
        for who in ("m", "f"):
            x, z = (mx, mz) if who == "m" else (fx, fz)
            r = math.hypot(x, z)
            if r > 0.93:
                x, z = x * 0.93 / r, z * 0.93 / r
                if who == "m":
                    mh = math.atan2(x, z)                 # у стенки развернуться к центру арены
                else:
                    fh += math.pi
            if who == "m": mx, mz = x, z
            else: fx, fz = x, z
        courting = (d < 0.3 and abs(bear) < math.pi / 3) or wing > 0.3
        court += courting; near += d < 0.3; wing_s += wing; p1_s += mean("p1")
    return {"CI": court / n, "near": near / n, "wing": wing_s / n, "p1": p1_s / n}


os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
t0 = time.time()
ref = calibrate()
print(json.dumps({"gain": GAIN, "ref": ref, "sec": round(time.time() - t0, 1)}), flush=True)
for seed in args.seeds:
    for cond in args.conds:
        t1 = time.time()
        drift = train(cond, seed)
        Wtr = b.Wp * 1.0
        rec = {"gain": GAIN, "seed": seed, "cond": cond, "drift": drift, "train_s": args.train_s, "test_s": args.test_s}
        for fem, cva in (("mated", 1.0), ("virgin", 0.0)):
            b.Wp = Wtr * 1.0
            for k, v in test(cva, seed, ref).items():
                rec[f"{fem}_{k}"] = v
        rec["sec"] = round(time.time() - t1, 1)
        print(json.dumps(rec), flush=True)
        with open(args.out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")

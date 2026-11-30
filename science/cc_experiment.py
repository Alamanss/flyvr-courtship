"""Обучение на отказах (courtship conditioning) на модели MaleCNS.

Протокол (по Zhao et al. 2018, eLife 7:e31425; Siegel & Hall 1979):
  обучение: самец со спарившейся самкой (зрение LC10a + контактный феромон + cVA), каждые
            REJ_EVERY с - отказ самки -> импульс дофамина в aSP13 (PAM01, отсек γ5) на 1 с;
  контроль: та же длительность в одиночестве (sham);
  пауза:    REST с (веса возвращаются к исходным с постоянной TAU_REC, формула в закрытом виде);
  тест:     спарившаяся (и отдельно девственная) самка, TEST с.
Правило KC->MBON считается здесь (brain.py не меняется): дофамин по отсекам из коннектома
dm = A @ (DAN - базовая линия)+, dW = SIGN * lr * dm x след(KC), SIGN = +1 усиление (Zhao 2018)
или -1 ослабление (стандартное правило flycraft).
Меры теста: avoid = -(тяга MB к самке) [считывание flycraft], m6 = активность MBON01, p1 = активность P1.
"""
import argparse, json, math, time
import numpy as np
import torch
from cc_common import load

ap = argparse.ArgumentParser()
ap.add_argument("--seeds", type=int, nargs="+", default=[0])
ap.add_argument("--train_s", type=float, default=300.0)
ap.add_argument("--rej_every", type=float, default=10.0)
ap.add_argument("--rests", type=float, nargs="+", default=[0.0, 1800.0, 3600.0, 10800.0])
ap.add_argument("--test_s", type=float, default=30.0)
ap.add_argument("--tau_rec", type=float, default=3 * 3600 / math.log(2))  # 50% к 3 ч (Zhao 2018)
ap.add_argument("--lr_mult", type=float, default=1.0)
ap.add_argument("--conds", nargs="+", default=["sham", "train_pot", "train_dep", "noKC", "noKCg", "noASP13", "shufDA"])
ap.add_argument("--out", default="results/cc_main.jsonl")
args = ap.parse_args()

cfg, con, b = load(plastic=False)
xp = b.xp
DT = b.step_dt
MATED = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0, "cva": 1.0}
VIRGIN = {"lc10a_L": 1.0, "lc10a_R": 1.0, "fem_pher": 1.0}
A0 = b.A * 1.0
n_dan = A0.shape[1]

BIAS0 = b.bias * 1.0

def silence_on(groups):
    """Выключение группы на каждом подшаге: большой отрицательный сдвиг (вход не может её поднять)."""
    b.bias = BIAS0 * 1.0
    for g in groups:
        b.bias[b.groups[g]] = -100.0
        b.r[b.groups[g]] = 0.0

def run_phase(seconds, inputs, learn, sign=1.0, pulses=False, off=()):
    steps = int(round(seconds / DT))
    every = int(round(args.rej_every / DT))
    base = None
    pulse_left = 0
    silence_on(off)
    for t in range(steps):
        inp = dict(inputs)
        if pulses and t % every == every - 1:
            pulse_left = int(round(1.0 / DT))
        if pulse_left > 0:
            inp["asp13"] = 1.0
            pulse_left -= 1
        b.step(inp)
        if learn:
            dan = b.r[b.dans]
            base = dan * 1.0 if base is None else base + (dan - base) * (DT / cfg["plasticity"]["baseline_tau"])
            dm = b.A @ (dan - base).clip(0.0, None)
            dW = sign * b.lr * args.lr_mult * xp.outer(dm, b.trace)
            dW = dW + (b.Wp0 - b.Wp) * (DT / args.tau_rec)
            b.Wp = (b.Wp + dW * b.mask).clip(b.w_min, b.w_max)
    silence_on(())

def rest(seconds):
    k = math.exp(-seconds / args.tau_rec)
    b.Wp = b.Wp0 + (b.Wp - b.Wp0) * k
    b.reset_state()

def test(inputs):
    steps = int(round(args.test_s / DT))
    acc = {"avoid": 0.0, "m6": 0.0, "p1": 0.0}
    b.reset_state()
    for t in range(steps):
        b.step(dict(inputs))
        L, R = b.mb_drive()
        acc["avoid"] += -(L + R)
        acc["m6"] += b.group_mean("m6")
        acc["p1"] += b.group_mean("p1")
    return {k: v / steps for k, v in acc.items()}

import os
os.makedirs(os.path.dirname(args.out), exist_ok=True)
for seed in args.seeds:
    for cond in args.conds:
        t0 = time.time()
        b.seed_streams(seed)
        b.reset_weights(); b.reset_state()
        b.A = A0[torch.randperm(A0.shape[0], generator=torch.Generator().manual_seed(seed)).to(A0.device)] \
            if cond == "shufDA" else A0
        if cond == "sham":
            run_phase(args.train_s, {}, learn=True, sign=1.0, pulses=False)
        else:
            sign = -1.0 if cond == "train_dep" else 1.0
            off = {"noKCg": ("kcg",), "noKC": ("kc",), "noASP13": ("asp13",)}.get(cond, ())
            run_phase(args.train_s, MATED, learn=True, sign=sign, pulses=True, off=off)
        drift = b.weight_drift()
        Wtr = b.Wp * 1.0
        for rest_s in args.rests:
            b.Wp = Wtr * 1.0
            rest(rest_s)
            rec = {"seed": seed, "cond": cond, "rest_s": rest_s, "drift": drift}
            rec.update({"mated_" + k: v for k, v in test(MATED).items()})
            rec.update({"virgin_" + k: v for k, v in test(VIRGIN).items()})
            rec["sec"] = round(time.time() - t0, 1)
            rec.update({k: getattr(args, k) for k in ["train_s", "rej_every", "test_s", "tau_rec", "lr_mult"]})
            print(json.dumps(rec, ensure_ascii=False), flush=True)
            with open(args.out, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

"""Общие настройки опыта «обучение на отказах» (courtship conditioning) на модели MaleCNS.

Модель мозга и загрузчик берутся из flycraft БЕЗ изменений (только импорт).
Здесь лишь добавляются группы нейронов ухаживания и памяти.
"""
import copy
import sys
from pathlib import Path

FLYCRAFT = Path(__file__).resolve().parents[2] / "flycraft"
sys.path.insert(0, str(FLYCRAFT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from load_connectome import load_config, get_connectome, ROOT  # noqa: E402
from brain import Brain  # noqa: E402

# Группы ухаживания. Определения - операциональные, записаны в docs (см. README науки).
CC_GROUPS = {
    # зрение на самку: LC10a левого/правого глаза
    "lc10a_L": {"type": "^LC10a$", "side": "L"},
    "lc10a_R": {"type": "^LC10a$", "side": "R"},
    # контактные феромоны самки -> восходящие нейроны vAB3 (AN09B017*) и PPN1 (AN05B102*)
    "fem_pher": {"type": "^(AN09B017[efg]|AN05B102a)$", "side": None},
    # cVA (феромон спарившейся самки): Or67d -> DA1, Or65a -> DL3
    "cva": {"type": "^ORN_(DA1|DL3)$", "side": None},
    # aSP13 = PAM-γ5 (PAM01), M6 = MBON-γ5β'2a (MBON01)
    "asp13": {"type": "^PAM01.*$", "side": None},
    "m6": {"type": "^MBON01$", "side": None},
    # моторика песни и ухаживания (для чтения)
    "pip10": {"type": "^pIP10$", "side": None},
    "song_vnc": {"type": "^(dPR1|vPR6|vPR9_.*|TN1a_.*)$", "side": None},
    "pmp2": {"type": "^pMP2$", "side": None},
    "kcg": {"type": "^KCg.*$", "side": None},
    # моторика для считывания поведения (без ручных правил)
    "dna_L": {"type": "^DNa0[12]$", "side": "L"}, "dna_R": {"type": "^DNa0[12]$", "side": "R"},
    "fwd": {"type": "^DNg(97|100)$", "side": None},
    "gf": {"type": "^DNp01$", "side": None},
    "dpr1": {"type": "^dPR1$", "side": None}, "vpr6": {"type": "^vPR6$", "side": None},
    "tn1a": {"type": "^TN1a_.*$", "side": None},
    # латерализованные входы: cVA по антеннам, угроза (надвигающийся объект) по глазам
    "cva_L": {"type": "^ORN_(DA1|DL3)$", "side": "L"}, "cva_R": {"type": "^ORN_(DA1|DL3)$", "side": "R"},
    "loom_L": {"type": "^(LPLC2|LC4)$", "side": "L"}, "loom_R": {"type": "^(LPLC2|LC4)$", "side": "R"},
}
# P1 = самцовые pC1 с коэкспрессией fru и dsx (P1 - подмножество кластера pC1 у самца)
P1_RULE = "pC1_* с fruDsx = coexpress_*"


def cc_config(extra: dict | None = None) -> dict:
    cfg = load_config()
    cfg = copy.deepcopy(cfg)
    cfg["neuron_groups"].update(CC_GROUPS)
    # сенсорные группы задаются только стимулом
    cfg["connectome"]["drop_incoming"] = list(cfg["connectome"]["drop_incoming"]) + ["fem_pher", "cva", "cva_L", "cva_R"]
    # обучение по отсекам из коннектома: дофамин, реально выпущенный DAN (teach=network)
    cfg["plasticity"]["rule"] = "compartment"
    cfg["plasticity"]["teach"] = "network"
    # масштаб связей (brain.gain): flycraft = 2; для брачного поведения проверено 6 (results/norm_probe.jsonl)
    import os
    if os.environ.get("CC_GAIN"):
        cfg["brain"]["gain"] = float(os.environ["CC_GAIN"])
    if extra:
        for k, v in extra.items():
            cfg[k].update(v)
    return cfg


def add_p1(con) -> np.ndarray:
    """Индексы P1 (группа добавляется в con.groups['p1'])."""
    ann = pd.read_feather(ROOT / "data/full/body-annotations-male-cns-v1.0-minconf-0.5.feather",
                          columns=["bodyId", "type", "fruDsx"])
    ann = ann[ann["type"].astype(str).str.startswith("pC1_") &
              ann["fruDsx"].astype(str).str.startswith("coexpress")]
    ids = set(ann["bodyId"].astype(np.int64))
    idx = np.flatnonzero(con.neurons["bodyId"].isin(ids).to_numpy())
    con.groups["p1"] = idx
    return idx


def scale_p1_inputs(con, pre_idx, k):
    """Умножить синапсы выбранных пресинаптических нейронов НА P1 в k раз (остальные связи не трогаются)."""
    import scipy.sparse as sp
    W = con.W.tocsr().copy()
    p1 = np.asarray(con.groups["p1"])
    sel = np.zeros(con.n, bool); sel[np.asarray(pre_idx, int)] = True
    for i in p1:
        a, b = W.indptr[i], W.indptr[i + 1]
        m = sel[W.indices[a:b]]
        W.data[a:b][m] *= k
    con.W = W
    return con


def load(extra=None, plastic=True, seed=0):
    """Опыт с торможением P1 (раздел 3.6): CC_P1_SCALE=k и CC_P1_SET=путь к json со списком индексов
    ('idx') - эти нейроны действуют на P1 в k раз сильнее."""
    import json, os
    cfg = cc_config(extra)
    con = get_connectome(cfg, "full", verbose=False)
    add_p1(con)
    if os.environ.get("CC_P1_SCALE") and os.environ.get("CC_P1_SET"):
        idx = json.loads(Path(os.environ["CC_P1_SET"]).read_text(encoding="utf-8"))["idx"]
        scale_p1_inputs(con, idx, float(os.environ["CC_P1_SCALE"]))
    b = Brain(con, cfg, plastic=plastic, seed=seed)
    b.groups["p1"] = b._idx(con.groups["p1"])
    return cfg, con, b

"""JSON-подсеть -> компактный двоичный формат: <name>.json (мета) + <name>.bin (массивы подряд).
Индексы связей - Uint16, если нейронов < 65536, иначе Int32. Запуск: python pack_subnet.py in.json out_basename"""
import json, sys
from pathlib import Path
import numpy as np
src, base = Path(sys.argv[1]), Path(sys.argv[2])
d = json.loads(src.read_text(encoding="utf-8"))
n = d["meta"]["n"]
arrays = {
    "pos": np.asarray(d["pos"], np.float32), "bias": np.asarray(d["bias"], np.float32),
    "indptr": np.asarray(d["W"]["indptr"], np.int32),
    "indices": np.asarray(d["W"]["indices"], np.uint16 if n < 65536 else np.int32),
    "data": np.asarray(d["W"]["data"], np.float32),
    "Wp0": np.asarray(d["Wp0"], np.float32), "A": np.asarray(d["A"], np.float32),
}
if "WpTrained" in d:
    arrays["WpTrained"] = np.asarray(d["WpTrained"], np.float32)
layout, off, chunks = {}, 0, []
for k, a in arrays.items():
    pad = (-off) % 4                                   # выравнивание под Float32/Int32
    if pad: chunks.append(b"\0" * pad); off += pad
    layout[k] = {"dtype": str(a.dtype), "offset": off, "length": int(a.size)}
    chunks.append(a.tobytes()); off += a.nbytes
meta = {k: v for k, v in d.items() if k not in ("pos", "bias", "W", "Wp0", "A", "WpTrained")}
meta["bin"] = base.name + ".bin"; meta["layout"] = layout
base.with_suffix(".bin").write_bytes(b"".join(chunks))
base.with_suffix(".json").write_text(json.dumps(meta, separators=(",", ":")), encoding="utf-8")
print(base.with_suffix(".json").stat().st_size / 2**20, "МБ мета;", off / 2**20, "МБ массивы")

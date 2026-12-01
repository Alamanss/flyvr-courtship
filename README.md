# Learning from rejection in a whole-connectome model of the male *Drosophila* nervous system

Code, raw results and an interactive demo for the preprint of the same name (A. Seitkoparov, 2026).

A rate model built from the complete male *Drosophila* central nervous system connectome (MaleCNS v1.0, Berg et al.
2026, *Cell*; 164,273 neurons, 10.3 million connections) is tested on **courtship conditioning**: males that are
rejected by a mated female later court less (Siegel & Hall 1979). Rejection is modeled as a dopamine pulse into PAM01
(aSP13) neurons; plasticity is restricted to KC→MBON synapses and routed by the measured DAN→MBON synapse counts.
Behavior is read **only from identified neurons** (descending, song and giant-fiber neurons).

**Live demo:** https://flyvr-courtship.vercel.app — a 7,360- or 40,000-neuron subnetwork of the same model drives a male
fly in the browser (desktop or VR headset); you play the female or move the flies by hand.

## Main results

| | Result | Where |
|---|---|---|
| Circuit requirements | Learning needs Kenyon cells, γ-lobe KCs and PAM01; it collapses with a shuffled dopamine map | `results/summary.md`, `summary_g6.md` |
| Coupling strength | At the default gain memory stays inside the mushroom body; at gain 6 it reaches the courtship neurons P1 (−35%), gradually with gain | `summary_g6.md`, `summary_extra.md` |
| Behavior (closed-loop arena, 12 noise seeds) | Courtship index falls by 23% towards mated and 59% towards virgin females; 40–50% towards mated females in living flies (Zhao et al. 2018) | `summary_extra.md` |
| A mismatch, localized | The naive model male prefers mated females. 32 neurons, mostly aSP-f/DC1, carry half of the cVA→P1 excitation; silencing them removes it and reverses the preference | `summary_cc4.md`, `paper_numbers.md` |
| Synapse counts | DC1 types make 4,578 synapses onto P1, the GABAergic LC1 types 716 | `synapse_counts.json` |
| A limitation | At gain 6 with cVA the network is bistable and recurrently drives afferent neurons | `pip10_probe.json`, `bistable_states.json` |

Seeds are noise realizations of one network, not individual flies: intervals describe numerical robustness.

## Repository

- `science/` — experiments and analyses. See [`science/README.md`](science/README.md) for the map from scripts to
  the sections and tables of the preprint.
- `science/results/` — raw outputs of every series (`*.jsonl`), summaries (`*.md`, in Russian), figures
  (`fig_*_en.png` with English labels) and the neuron sets used for silencing (`sets/`).
- `kaggle/` — scripts that package the 12-seed series as Kaggle GPU kernels.
- `web/` — the browser/WebXR demo (three.js, no build step) with the two exported subnetworks in `web/data/`.

## What can be reproduced from this repository

- **All tables and figures from the raw outputs**, without the model:
  `python analyze.py`, `CC_TAG=g6 python analyze.py`, `python analyze_extra.py`, `python analyze_cc4.py`,
  `python paper_numbers.py` (needs numpy and matplotlib).
- **Synapse counts** from the public MaleCNS v1.0 files: `python synapse_counts.py <folder with the feather files>`.
- **The demo**: `python -m http.server 8234 --directory web`, then open `http://localhost:8234`
  (`?net=full` for the 40,000-neuron subnetwork).
- **Re-running the simulations** additionally needs the author's rate-model framework *flycraft* (imported unchanged
  by `science/cc_common.py`) and the MaleCNS v1.0 connectome files from Janelia. The framework is public:
  `git clone https://github.com/Alamanss/malecns-odor-learning flycraft` next to this repository.

## Data and licenses

- Code: MIT (see `LICENSE`).
- Connectome-derived data in `web/data/` and `science/results/`: derived from MaleCNS v1.0
  (Berg et al. 2026, *Cell*, https://doi.org/10.1016/j.cell.2026.08.015), CC BY 4.0. Please cite the original.

## Author

Alaman Seitkoparov, Almaty Technological University. The web demo was developed within a student group project.

---

### Кратко по-русски

Модель нервной системы самца дрозофилы, построенная по коннектому (164 тыс. нейронов), проверена на обучении на
отказах: после отказов оплодотворённой самки самец проявляет меньше брачного поведения, как живые мухи. В репозитории
лежат код опытов, все сырые результаты и демо в браузере: https://flyvr-courtship.vercel.app

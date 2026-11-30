# flyvr — learning from rejection in a male *Drosophila* connectome model, observed in VR

**Live testbed:** https://flyvr-courtship.vercel.app (desktop browser or Meta Quest Browser)

A rate model built from the complete male *Drosophila* central nervous system connectome
(MaleCNS v1.0, Berg et al. 2026, Cell; 164,273 neurons) is tested on **courtship conditioning**: males that
are rejected by a mated female later court less (Siegel & Hall 1979). In a WebXR testbed a person plays the
female, or moves the flies by hand, while a real-time subnetwork of the same connectome drives the male.
Behavior is read **only from identified neurons** (descending, song and giant-fiber neurons); there are no
hand-written behavioral rules.

## Main results (details in `science/results/*.md`)
| | Result |
|---|---|
| Plasticity sign | Only potentiation of KC→MBON (as in Zhao et al. 2018) reproduces the direction of learning |
| Circuit requirements | Learning needs Kenyon cells, γ-lobe KCs and PAM01 (aSP13); it collapses with a shuffled dopamine map |
| Coupling strength | At gain 6 memory reaches the courtship neurons P1 (−35%) and generalizes to females without cVA |
| Behavior (arena, 12 model flies) | Courtship suppression 59% / 23% after training (living flies: 40–50%) |
| A mismatch, localized | The naive model male prefers mated females; 32 neurons (mostly aSP-f/DC1) carry the excess cVA→P1 drive; silencing them reverses the preference in all 12 model flies |

## Repository
- `web/` — the WebXR testbed (three.js, no build step). Serve the folder with any static server, e.g.
  `python -m http.server 8234 --directory web`, and open `http://localhost:8234` (`?net=full` for the
  40,000-neuron mode). Modes: "I am the female" / "Experimenter (hands)", one or two females, optogenetic panel
  including the cVA→P1 (DC1) neurons, recording to CSV.
- `web/data/` — two subnetworks exported from the full model and validated against it:
  7,360 neurons at gain 2 (`subnet.json`) and 40,000 neurons at gain 6 (`full.json` + `full.bin`).
- `science/` — experiments on the full connectome model:
  `cc_experiment.py` (learning protocol and controls), `cc_behavior.py` (closed-loop courtship index),
  `cva_*.py` (cVA→P1 pathway analysis), `export_subnet.py` / `pack_subnet.py` (browser subnetworks),
  `analyze*.py` (tables and figures). Results and figures are in `science/results/`.
- `kaggle/` — scripts that package the experiments as Kaggle GPU kernels.

The `science/` scripts use the author's rate-model framework **flycraft** (imported unchanged; it will be
published separately) and the MaleCNS v1.0 connectome files from Janelia (`body-annotations-...feather`,
`connectome-weights-...feather`), which are not included here.

## Data and licenses
- Code: MIT (see `LICENSE`).
- Connectome-derived data in `web/data/` and `science/results/`: derived from MaleCNS v1.0
  (Berg et al. 2026, *Cell*, https://doi.org/10.1016/j.cell.2026.08.015), CC BY 4.0. Please cite the original.

## Author
Alaman Seitkoparov. The VR testbed was developed within a student group project.

---

### Кратко по-русски
VR-стенд, где самцом дрозофилы управляет модель, построенная по коннектому его нервной системы, а человек
играет самку или переносит мух руками. Модель проверена на обучении на отказах: после отказов оплодотворённой
самки самец проявляет меньше брачного поведения, как живые мухи. Стенд открывается в браузере и в шлеме Meta Quest:
https://flyvr-courtship.vercel.app

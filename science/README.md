# science/ — experiments and analyses

Comments inside the scripts and the generated summaries are in Russian; this page maps them to the preprint.
All simulation scripts import `cc_common.py`, which loads the author's *flycraft* rate model (expected next to this
repository in a folder named `flycraft`: https://github.com/Alamanss/malecns-odor-learning) and the MaleCNS v1.0 files. `CC_GAIN` sets the coupling strength (default 2; the paper also uses 6).

## Simulations (need flycraft + MaleCNS)

| Script | What it does | Preprint |
|---|---|---|
| `cc_common.py` | neuron groups (P1, LC10a, PAM01/aSP13, M6, cVA ORNs, song and descending neurons), model loading | 2.1–2.2 |
| `cc_experiment.py` | training with rejections, rest, test; controls (depression, KCs / γ KCs / PAM01 silenced, shuffled DAN map) | 2.3–2.4, 3.1–3.3, 3.5 |
| `cc_norm_probe.py` | scan of input normalization and gain | 2.5, Table 2 |
| `cc_behavior.py` | closed-loop arena, courtship index and suppression index; `CC_OFF_SET` silences a neuron set | 2.6, 3.6, 3.7 |
| `cva_paths.py` | contribution of every neuron to the cVA-evoked change in P1 input | 2.7, 3.7 |
| `cva_exc_lesion.py` | types carrying 50% / 80% of the excitation; P1 responses with them silenced | 3.7 |
| `cva_dc1_lc1.py` | DC1 vs LC1 input to P1; scaling LC1→P1 | 3.7 |
| `cva_inh_sweep.py`, `cva_sign_test.py`, `cva_far.py` | scaling cVA-driven inhibition; sign of neurons with unclear transmitter; distance scenes | 3.7 |
| `make_rand_set.py` | control set of 32 random excitatory neurons | 2.7 |
| `pip10_probe.py`, `bistable_states.py` | two stable states with a mated female and the neurons that differ | 3.7 |
| `export_subnet.py`, `pack_subnet.py`, `save_trained.py` | extract, validate and pack the browser subnetworks | 2.1, 3.8 |
| `cc_pilot.py`, `cc_probe2.py`, `cc_persist.py`, `cc_motor_probe.py` | early diagnostics | — |

## Analyses (no model needed)

| Script | Output | Preprint |
|---|---|---|
| `analyze.py` (`CC_TAG=g6` for gain 6) | `results/summary.md`, `summary_g6.md`, `fig_cc*.png` | Tables 1 and 3, Figures 1–2 |
| `analyze_extra.py` | `results/summary_extra.md`, `fig_extra.png` | Table 4, Figure 3 |
| `analyze_cc4.py` | `results/summary_cc4.md`, `fig_cc4.png` | Table 5, Figure 4 |
| `paper_numbers.py` | `results/paper_numbers.md` | numbers quoted in 3.6–3.7 |
| `synapse_counts.py` | `results/synapse_counts.json` (needs only the MaleCNS files) | 3.7 |
| `make_figs_en.py` | English-labelled copies of the figures (`fig_*_en.png`) | Figures 1–4 |

## Raw outputs in `results/`

- `cc_local.jsonl`, `kaggle/out/*.jsonl` — gain 2, 12 seeds. `kaggle_g6/out/*.jsonl` — gain 6, 12 seeds.
- `kaggle_cc3/out/` — behavior at gains 2 and 6 (`beh_g*.jsonl`), gain scan 3–5, training duration.
- `kaggle_cc4/out/` — behavior with the 32 cVA→P1 neurons silenced (`off50_*.jsonl`) and the random control.
- `norm_probe.jsonl` — normalization and gain scan. `cva_*.json(l)`, `dc1_lc1*.json(l)` — pathway analysis.
- `sets/` — indices of the silenced neuron sets (indices into the flycraft neuron table, which follows the order of
  the MaleCNS annotation file after filtering).

In the summaries, «оплодотворённая» = mated female, «виргинная» = virgin female, «мух» = seeds.

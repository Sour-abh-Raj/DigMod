# Quickstart Guide — DigMod

This guide gets you running the DICE component of DigMod in ~30 minutes with no proprietary software.

**For full reproduction (MESSAGEix + GCAM), see [REPRODUCIBILITY.md](REPRODUCIBILITY.md).**

---

## Prerequisites

- Python 3.10 or higher
- Conda or Miniconda (recommended)
- Git

No GAMS, MESSAGEix, or GCAM licence required for DICE-only use.

---

## Step 1 — Clone and Environment

```bash
git clone https://github.com/Sour-abh-Raj/DigMod.git
cd DigMod
conda env create -f environment.yml
conda activate digmod
```

---

## Step 2 — Run the Baseline DICE Scan

```bash
cd code/DICE
python dice_base.py --mode scan --r_range 0.0 2.0 --steps 201
```

**Expected runtime:** ~30 minutes on a modern laptop  
**Expected output:**
```
Scanning r from 0.00 to 2.00 (201 steps)...
r* identified at: 0.82 (T_dig > T_base at 2100)
Results written to: ../../data/results/dice_scan_results.json
```

---

## Step 3 — Run the Sobol Sensitivity Analysis

```bash
python dice_base.py --mode sobol --N_base 2048 --k 8
```

**Expected runtime:** ~30 minutes (N=20,480 evaluations)  
**Expected output:** ST(r) ≈ 0.681, ST(η_max) ≈ 0.30

---

## Step 4 — Generate Figure 3

```bash
python render_figure3.py
```

Outputs: `../../data/results/digmod_final/figure3_jevons_threshold.{pdf,png,svg}`

---

## Step 5 — Reproduce Table 1 and Table 2

```bash
python generate_manuscript_artifacts.py
```

Outputs: `table1_final.json`, `table2_final.json`

---

## Verifying Your Results

| Output | Expected value |
|--------|---------------|
| r* | 0.82 |
| T_base(2100) | 3.557°C |
| SCC_base(2020) | $10.4/tCO₂ |
| ST(r) | 0.681 |
| ST(η_max) | 0.30 |

---

## Common Issues

**Import error for SALib**  
```bash
pip install SALib==1.4.7
```

**Memory error during Sobol**  
Reduce `--N_base` to 512 (results will be less stable but qualitatively consistent).

**L-BFGS-B convergence warning**  
Expected for some parameter combinations; results remain valid as all 5 multi-starts are attempted.

---

## Next steps

- [ARCHITECTURE.md](ARCHITECTURE.md) — DigMod module technical documentation
- [MODELS.md](MODELS.md) — IAM implementation details
- [REPRODUCIBILITY.md](REPRODUCIBILITY.md) — Full MESSAGEix + GCAM reproduction

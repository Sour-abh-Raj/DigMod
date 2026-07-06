# DigMod

**Cross-IAM Framework for Representing Digitalization in Integrated Assessment Models**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.XXXXXXX.svg)](https://doi.org/10.5281/zenodo.XXXXXXX)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0009--1026--5081-green.svg)](https://orcid.org/0009-0009-1026-5081)

---

## Overview

DigMod is a four-channel endogenous digitalization module that extends three Integrated Assessment Models (DICE, MESSAGEix, GCAM) with explicit AI/digitalization dynamics. The framework identifies a **Jevons threshold** (r* = 0.82) — the rebound elasticity above which AI-driven efficiency gains lead to net emissions increases — and demonstrates a **SCC paradox** in which social costs of carbon rise even as temperatures fall.

### Principal Findings

| Finding | Value | Models |
|---------|-------|--------|
| Jevons threshold r* | **0.82** | DICE + MESSAGEix + GCAM |
| SCC change from digitalization | **+0.1% to +5.7%** | DICE (5 scenarios) |
| Cross-IAM rebound bracket (η=0.35) | **[−0.055, 1.0]** | GCAM all-sector; MESSAGEix |
| France dispatch bias (LP) | **14.03×** | MESSAGEix LP |
| France dispatch bias (empirical) | **14.18×** | ENTSO-E validation |
| France break-even carbon price | **$5.9/tCO₂** | Bridge Theorem T4 |
| India break-even carbon price | **$62.4/tCO₂** | Bridge Theorem T4 |
| Logit backfire threshold | **η < 0.175** | GCAM electricity sector |
| Sobol sensitivity: r dominance | **ST(r) = 0.681** | DICE Sobol (N=20,480) |

---

## Repository Structure

```
DigMod/
├── code/
│   ├── DICE/               # DICEDigital implementation (Python)
│   │   └── dice_base.py    # Main DICE + DigMod model
│   ├── MESSAGEix/          # MESSAGEix LP experiments
│   ├── GCAM/               # GCAM configuration files
│   └── DigMod/             # Core DigMod module (standalone)
├── data/
│   ├── results/            # Numerical outputs from all campaigns
│   └── inputs/             # Country parameters, calibration data
├── docs/
│   ├── QUICKSTART.md       # Get running in 30 minutes (DICE only)
│   ├── REPRODUCIBILITY.md  # Full reproduction guide
│   ├── ARCHITECTURE.md     # DigMod module documentation
│   ├── MODELS.md           # IAM implementation details
│   ├── FAQ.md              # Common questions
│   └── CITATION_GUIDE.md   # How to cite this work
├── papers/
│   └── paper1/             # Paper One artifacts
├── curriculum/             # IAM learning materials (10 chapters)
├── research_institute/     # Research program infrastructure
├── supplementary/          # Supplementary Information for paper
├── CITATION.cff            # Machine-readable citation metadata
├── CHANGELOG.md            # Version history
├── CONTRIBUTING.md         # Contribution guidelines
├── CODE_OF_CONDUCT.md      # Community standards
├── environment.yml         # Conda environment
├── requirements.txt        # Python dependencies
└── LICENSE                 # MIT License
```

---

## Quickstart (DICE Only — No Proprietary Software)

```bash
git clone https://github.com/Sour-abh-Raj/DigMod.git
cd DigMod
conda env create -f environment.yml
conda activate digmod

# Run baseline DICE scan (~30 min)
cd code/DICE
python dice_base.py --mode scan --r_range 0.0 2.0 --steps 201
```

Expected output: r* = 0.82 at 2100 temperature intersection.

For full reproduction (MESSAGEix, GCAM) see [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md).

---

## DigMod Module — Four Channels

### Channel 1: TFP Enhancement
```
A_dig(t) = A_base(t) × (1 + α_D × min(KD(t)/K(t), 1)^φ_D)
```
Parameters: α_D = 0.15, φ_D = 0.5

### Channel 2: Energy Efficiency
```
σ_dig(t) = σ_base(t) × (1 − β_D × η_eff × (1 − r))
```
Parameters: β_D = 0.3, η_max = 0.25

### Channel 3: ICT Energy Overhead
```
E_ICT(t) = ε_D × KD(t)
```
Parameter: ε_D = 0.05

### Channel 4: Rebound (Jevons)
```
r ∈ [0, 2]   (scanned; r* = 0.82 marks backfire threshold)
```

### Digital Capital Trajectory
```
KD[t+1] = (1 − δ_D)^Δt × KD[t] + g_KD × Δt × KD[t]
```
Parameters: δ_D = 0.15, g_KD = 0.08

---

## Dispatch Bias Formula

For fuel-attribution basis:
```
bias = EF_marginal / EF_avg
```

**Carbon pricing necessary condition:**
```
p_C > p_C* = p_DICE / bias
```

| Country | Dispatch bias | Break-even p_C* |
|---------|--------------|-----------------|
| France  | 14.03×       | $5.9/tCO₂       |
| Germany | 1.57× (LP), 2.72–2.76× (empirical) | $30.5/tCO₂ |
| India   | —            | $62.4/tCO₂      |

---

## Software Requirements

| Component | Version | License |
|-----------|---------|---------|
| Python | 3.10+ | PSF |
| NumPy | 1.24+ | BSD |
| SciPy | 1.11+ | BSD |
| pandas | 2.0+ | BSD |
| matplotlib | 3.7+ | PSF |
| SALib | 1.4.7 | MIT |
| GAMS | 54.1.0 | **Proprietary** |
| MESSAGEix | 3.x | Apache 2.0 |
| GCAM | 9.1 | ECT License |
| CPLEX | 22.1 | **Proprietary** |

For DICE-only reproduction, only the open-source Python stack is required.

---

## Citation

If you use DigMod, please cite:

```bibtex
@article{raj2026digmod,
  title   = {Cross-IAM Framework for Representing Digitalization in 
             Integrated Assessment Models},
  author  = {Raj, Sourabh},
  journal = {Environmental Research Letters},
  year    = {2026},
  note    = {Under review},
  url     = {https://github.com/Sour-abh-Raj/DigMod}
}
```

Or use the [CITATION.cff](CITATION.cff) file (GitHub renders it automatically).

---

## Author

**Sourabh Raj**  
Indian Institute of Management Sambalpur  
ORCID: [0009-0009-1026-5081](https://orcid.org/0009-0009-1026-5081)

*This research received no external funding.*

---

## License

[MIT License](LICENSE) — free to use, modify, and distribute with attribution.

Zenodo DOI will be assigned upon paper acceptance.

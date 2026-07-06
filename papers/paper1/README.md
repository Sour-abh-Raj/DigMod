# Paper One — Cross-IAM Framework for Representing Digitalization in IAMs

**Status:** Under review at Environmental Research Letters  
**Manuscript version:** v2.1 (frozen 2026-07-06)  
**Submission readiness:** 72% — minor polish required

---

## What is in this directory

This directory contains the supplementary information and computational artifacts for Paper One. The main manuscript is **not committed** to this repository prior to peer review acceptance.

Upon acceptance:
- Main manuscript PDF will be added here
- Supplementary Information PDF will be added here
- DOI and journal link will be updated

---

## Computational Artifacts

The numerical results underlying the paper's claims can be reproduced using the code in `../../code/`. Key outputs:

| Artifact | File | Claim |
|----------|------|-------|
| r* = 0.82 | `../../data/results/figure3_final.json` | Jevons threshold |
| T(2100) = 3.557°C | `../../data/results/table1_final.json` | DICE calibration |
| ΔSCC = +0.1–5.7% | `../../data/results/table2_final.json` | SCC paradox |
| ST(r) = 0.681 | `../../data/results/sobol_final.json` | Sobol sensitivity |

---

## Supplementary Information

The full Supplementary Information (§S1–§S8) documenting all model equations, calibration procedures, and reproducibility protocols is available in the local project at `06_outputs/supplementary/SUPPLEMENTARY_INFORMATION_P1.md`. It will be added to this directory upon paper acceptance.

---

## Figures

| Figure | Status | Location |
|--------|--------|----------|
| Figure 1 (DigMod architecture) | PENDING | Author creates schematic |
| Figure 2 (Sobol bar chart) | PENDING | Render from data/results/ |
| Figure 3 (Jevons threshold) | COMPLETE | data/results/figure3_jevons_threshold.{pdf,png,svg} |
| Figure 4 (Cross-IAM bracket) | PENDING | Author creates diagram |
| Figure 5 (Country carbon prices) | PENDING | Render from Table 3 data |
| Figure 6 (LP vs ENTSO-E scatter) | PENDING | Render from validation data |

---

## Submission checklist

See main project at `06_outputs/manuscript/SUBMISSION_FREEZE_P1.md` for the full checklist.

**Outstanding author-action items:**
1. Create Figures 1, 2, 4, 5, 6
2. Swap abstract to 229-word version
3. Verify word count ≤5,000
4. Verify $83/tCO₂ source for Bridge Theorem T4
5. Extract GCAM Logit λ exponents
6. Add this GitHub URL to data/code availability statements

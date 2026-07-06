# Changelog

All notable changes to DigMod are documented here.  
Format: [Semantic Versioning](https://semver.org/). Dates are YYYY-MM-DD.

---

## [Unreleased]

### Added
- Release engineering infrastructure

---

## [0.9.0] — 2026-07-06 — Submission Candidate

**Status:** Paper One submitted to Environmental Research Letters (under review)

### Scientific results (frozen)

- r* = 0.82 — Jevons threshold confirmed across DICE fine scan (201 steps, Δr = 0.01) and cross-IAM bracket [−0.055, 1.0]
- SCC paradox: ΔSCC = +0.1% to +5.7% while ΔT < 0 in 3/5 scenarios (DICEDigital)
- Dispatch bias: France 14.03× (LP) vs. 14.18× (ENTSO-E, 1.1% error); Germany 1.57× (LP) vs. 2.72–2.76× (empirical)
- Break-even carbon prices: France $5.9/tCO₂, Germany $30.5/tCO₂ (empirical), India $62.4/tCO₂
- GCAM η-sweep: Logit backfire at η < 0.175 (electricity sector, SSP2)
- Sobol sensitivity: ST(r) = 0.681, ST(η_max) = 0.30, N = 20,480 evaluations

### Computational campaigns (complete)

- DICE EXP-001 to EXP-ADV: ~30 scenarios + Sobol (N=20,480, k=8 parameters)
- MESSAGEix F01–F03, M06–M08: 5 LP experiments (France, Germany, USA, India)
- GCAM G01–G07: 14 scenarios (η ∈ {0.10, 0.20, 0.35, 0.50, 0.65} + sector decomp, isolated-DB protocol)

### Blocking items resolved

- B1: Figure 3 (Jevons threshold) generated: figure3_jevons_threshold.{pdf,png,svg}
- B2: Table 1 (DICE calibration) populated: T(2100)=3.557°C, SCC=$10.4/tCO₂
- B3: Table 2 (SCC paradox) populated: 5 scenarios, ΔT and ΔSCC computed
- B4: Table 4 (GCAM η-sweep) populated: corrected η_crit=0.175
- B5: Citation fix: "(Acemoglu et al. 2022)" → "(Creutzig et al. 2022)"
- B6: EU ETS citation: ICAP (2024) added to §3.2 and §4.2
- B7: India carbon price citation: World Bank (2024) added to §3.2

---

## [0.5.0] — 2026-06-15 — Research Complete

**Status:** All IAM campaigns complete; manuscript in revision.

### Added
- DICEDigital implementation (KD-based, not logistic D(t))
- MESSAGEix LP experiments for France, Germany, India, USA
- GCAM G01–G04 campaigns (pre-isolated-DB)
- ENTSO-E validation (France + Germany, N=8,760)
- Sobol analysis with N_base=2,048

---

## [0.1.0] — 2026-04-01 — Laboratory

**Status:** Proof of concept; DICE only.

### Added
- Initial DICEDigital four-channel module
- Rebound parameter scan r ∈ [0, 2]
- Basic calibration against Nordhaus (2017) DICE baseline

---

[Unreleased]: https://github.com/Sour-abh-Raj/DigMod/compare/v0.9.0...HEAD
[0.9.0]: https://github.com/Sour-abh-Raj/DigMod/releases/tag/v0.9.0
[0.5.0]: https://github.com/Sour-abh-Raj/DigMod/releases/tag/v0.5.0
[0.1.0]: https://github.com/Sour-abh-Raj/DigMod/releases/tag/v0.1.0

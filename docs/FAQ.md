# Frequently Asked Questions

## Scientific Questions

**Q: What is the Jevons threshold r* = 0.82?**  
A: r* is the rebound elasticity above which AI-driven energy efficiency gains cause net emissions increases. When r < 0.82, efficiency savings exceed consumption rebounds and temperatures fall. When r > 0.82, the Jevons backfire effect dominates and temperatures rise despite efficiency improvements.

**Q: What is the SCC paradox?**  
A: In DICEDigital, we find that the social cost of carbon (SCC) rises (+0.1% to +5.7%) even while temperatures fall (ΔT < 0) in 3 of 5 scenarios. The mechanism: TFP enhancement raises economic output, which raises baseline emissions at the σ_base rate, signalling higher abatement costs even though σ_dig (efficiency channel) reduces actual temperatures. The asymmetry arises because DICE's abatement cost coefficients are anchored to σ_base.

**Q: Is r* = 0.82 robust?**  
A: Yes. r* = 0.82 is identical for both discount rates tested (ρ = 1.5% and ρ = 2.5%), confirming it is discount-rate-independent. The ±50% parameter perturbation sensitivity analysis (Table S10 in SI) shows r* varies between 0.74 and 0.89 across all tested perturbations.

**Q: What is η and how does it differ from r?**  
A: η is the efficiency parameter — the fraction of energy productivity gain achievable through digitalization (η_max = 0.25 means up to 25% efficiency gain). r is the rebound elasticity — how much of that efficiency gain is eroded by consumption increases. They are orthogonal: η controls the size of the efficiency gain, r controls how much of it rebounds as consumption.

**Q: Why is there a gap between the Germany LP result (1.57×) and empirical (2.72–2.76×)?**  
A: The LP model assumes perfect dispatch flexibility. Germany's grid has significant inflexibility constraints (must-run coal, nuclear contracts, grid stability requirements) that the LP cannot capture. This 73% gap is a known limitation documented in §S4.5 of the Supplementary Information. France shows no such gap (LP: 14.03×, empirical: 14.18×, 1.1% error) because its grid is more nuclear-dominated and the LP's merit order assumption is valid.

**Q: What is the dispatch bias and why does it matter?**  
A: Dispatch bias = EF_marginal / EF_avg — the ratio of the marginal generator's emission factor to the average grid emission factor. When this ratio is high (France: 14×), the marginal carbon cost is much higher than what average carbon prices signal, meaning that carbon prices must be proportionally higher to change dispatch decisions. This creates a carbon pricing necessary condition: p_C > p_C* = p_DICE / bias.

---

## Reproducibility Questions

**Q: Can I reproduce Figure 3 without GAMS or GCAM?**  
A: Yes. Figure 3 requires only the DICE Python implementation. See [QUICKSTART.md](QUICKSTART.md).

**Q: What proprietary software is required for full reproduction?**  
A: GAMS 54.1.0 + CPLEX 22.1 (for MESSAGEix), and GCAM 9.1 (C++ build). DICE-only reproduction requires only open-source Python.

**Q: What is the isolated-DB protocol for GCAM?**  
A: GCAM's technology competition (Logit function) is stateful — running consecutive AEEI scenarios in the same database causes state contamination. The isolated-DB protocol creates a fresh database for each η scenario. This adds ~2 hours of runtime but is mandatory for valid cross-scenario comparison.

**Q: What random seed is used?**  
A: `numpy.random.default_rng(42)` throughout all stochastic components.

---

## Code Questions

**Q: Where is the main DigMod implementation?**  
A: `code/DICE/dice_base.py` contains the full DICEDigital implementation with all four channels. `code/DigMod/digitalization_module.py` is a standalone version of the DigMod module.

**Q: How do I add a new country to the dispatch bias analysis?**  
A: See §S4 in the Supplementary Information for the LP formulation. You need: hourly generation mix (ENTSO-E format), fuel emission factors, and availability factors. Then follow the MESSAGEix LP setup in `code/MESSAGEix/`.

**Q: Why is there no analytic formula for r*?**  
A: An analytic formula was derived but found to give r* ≈ 0.58 at the central parameters, inconsistent with the DICE scan value of 0.82. The discrepancy arises because DICE's damage function introduces a non-linearity that invalidates the linearisation used in the analytic derivation. The scan result (0.82) is authoritative.

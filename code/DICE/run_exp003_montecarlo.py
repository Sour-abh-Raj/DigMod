"""
EXP-003: Monte Carlo uncertainty analysis for DICE-Digital.
Hypothesis: rebound rate and digital efficiency are the dominant uncertainty sources.
Method: Latin Hypercube Sampling over 5 key parameters, 500 draws.
"""
import sys
import numpy as np
sys.path.insert(0, r'C:\Users\soura\Documents\Papers\explore-iam\03_model_environment\DICE')
sys.path.insert(0, r'C:\Users\soura\Documents\Papers\explore-iam\03_model_environment\shared')

from dice_base import DICEParameters, DICEDigital
from digitalization_module import DigModParameters, DigitalizationModule

N_SAMPLES = 500
SEED = 42

# Parameter ranges for LHS: (min, max) based on literature
PARAM_RANGES = {
    'rebound':      (0.10, 1.00),   # Full range: Grubler optimistic → Romero max
    'phi_D_max':    (0.03, 0.35),   # Digital efficiency max: conservative → aggressive
    'alpha_D':      (0.01, 0.08),   # TFP-boost multiplier (alpha_D in DICEDigital)
    'epsilon_ICT':  (0.02, 0.15),   # ICT energy overhead per T$ KD
    'gKD':          (0.04, 0.14),   # Digital capital growth rate (incl. AI acceleration)
}

def run_digital_scenario(rebound, phi_D_max, alpha_D, epsilon_ICT, gKD):
    """Run DICEDigital with given parameters, return T(2100) and trajectory."""
    p = DICEParameters()
    dig_params = {
        'rebound': rebound,
        'dig_efficiency_max': phi_D_max,
        'alpha_D': alpha_D,
        'epsilon_D': epsilon_ICT,   # ICT energy overhead per T$ KD
        'gKD': gKD,                  # Digital capital growth rate
    }
    model = DICEDigital(p, dig_params=dig_params)
    sim = model.simulate_digital()
    return sim['tatm'][-1], sim['tatm']

def run_baseline():
    """Run baseline (no digitalization) DICE."""
    from dice_base import DICEParameters, DICEModel
    p = DICEParameters()
    model = DICEModel(p)
    sim = model.simulate()
    return sim['tatm'][-1], sim['tatm']

def latin_hypercube_sample(n_samples, param_ranges, seed=42):
    """Simple Latin Hypercube Sampling without scipy dependency."""
    rng = np.random.default_rng(seed)
    keys = list(param_ranges.keys())
    d = len(keys)
    # Permuted LHS
    lhs = np.zeros((n_samples, d))
    for i in range(d):
        perm = rng.permutation(n_samples)
        lhs[:, i] = (perm + rng.uniform(size=n_samples)) / n_samples
    # Scale to ranges
    result = {}
    for i, key in enumerate(keys):
        lo, hi = param_ranges[key]
        result[key] = lo + lhs[:, i] * (hi - lo)
    return result

print("=" * 65)
print("EXP-003: Monte Carlo Uncertainty Analysis — DICE-Digital")
print("=" * 65)
print(f"Parameters: {N_SAMPLES} Latin Hypercube samples")
print(f"Ranges: {PARAM_RANGES}")
print()

# Baseline
T_base_2100, T_base_traj = run_baseline()
print(f"Baseline T(2100) = {T_base_2100:.3f}C\n")

# Sample
samples = latin_hypercube_sample(N_SAMPLES, PARAM_RANGES, seed=SEED)

# Run all scenarios
dT_results = np.zeros(N_SAMPLES)
T_2100_results = np.zeros(N_SAMPLES)

print(f"Running {N_SAMPLES} simulations...")
for i in range(N_SAMPLES):
    r = samples['rebound'][i]
    phi = samples['phi_D_max'][i]
    alpha = samples['alpha_D'][i]
    eps = samples['epsilon_ICT'][i]
    gkd = samples['gKD'][i]
    T_2100, _ = run_digital_scenario(r, phi, alpha, eps, gkd)

    T_2100_results[i] = T_2100
    dT_results[i] = T_2100 - T_base_2100

print("Done.\n")

# Summary statistics
print("=" * 65)
print("EXP-003 RESULTS: Delta T(2100) distribution under digitalization")
print("=" * 65)
pct = np.percentile(dT_results, [2.5, 10, 25, 50, 75, 90, 97.5])
print(f"  Mean:          {dT_results.mean():+.3f}C")
print(f"  Std dev:       {dT_results.std():.3f}C")
print(f"  2.5th pct:     {pct[0]:+.3f}C")
print(f"  10th pct:      {pct[1]:+.3f}C")
print(f"  25th pct:      {pct[2]:+.3f}C")
print(f"  Median:        {pct[3]:+.3f}C")
print(f"  75th pct:      {pct[4]:+.3f}C")
print(f"  90th pct:      {pct[5]:+.3f}C")
print(f"  97.5th pct:    {pct[6]:+.3f}C")
print(f"  Min:           {dT_results.min():+.3f}C")
print(f"  Max:           {dT_results.max():+.3f}C")
print(f"\n  Pr(dT < 0):    {(dT_results < 0).mean():.1%}  [net climate benefit]")
print(f"  Pr(dT > 0):    {(dT_results > 0).mean():.1%}  [net climate harm]")
print(f"  Pr(dT < -0.1): {(dT_results < -0.1).mean():.1%}  [meaningful benefit]")
print(f"  Pr(dT > 0.1):  {(dT_results > 0.1).mean():.1%}  [meaningful harm]")

# Sensitivity analysis — correlation with each parameter
print("\n" + "=" * 65)
print("PARAMETER SENSITIVITY (Spearman rank correlation with dT)")
print("=" * 65)
from scipy.stats import spearmanr
for pname, vals in samples.items():
    rho, pval = spearmanr(vals, dT_results)
    direction = "(higher rebound -> higher T)" if rho > 0 else "(higher -> lower T)"
    print(f"  {pname:<15}: rho = {rho:+.3f}  p = {pval:.3e}  {direction}")

# Rebound-conditional analysis
print("\n" + "=" * 65)
print("CONDITIONAL ON REBOUND RATE:")
print("=" * 65)
r_vals = samples['rebound']
for lo, hi, label in [(0.0, 0.3, "Low (<30%)"), (0.3, 0.6, "Medium (30-60%)"),
                       (0.6, 0.8, "High (60-80%)"), (0.8, 1.01, "Romero range (>80%)")]:
    mask = (r_vals >= lo) & (r_vals < hi)
    if mask.sum() > 5:
        sub = dT_results[mask]
        print(f"  Rebound {label:25}: n={mask.sum():3d} | "
              f"mean dT = {sub.mean():+.3f}C | "
              f"Pr(benefit) = {(sub<0).mean():.0%}")

# Best/worst scenarios
best_idx = dT_results.argmin()
worst_idx = dT_results.argmax()
print("\n" + "=" * 65)
print("EXTREME SCENARIOS:")
print("=" * 65)
print("Best case (most benefit):")
for pname in samples:
    print(f"  {pname} = {samples[pname][best_idx]:.3f}")
print(f"  dT(2100) = {dT_results[best_idx]:+.3f}C")

print("\nWorst case (most harm):")
for pname in samples:
    print(f"  {pname} = {samples[pname][worst_idx]:.3f}")
print(f"  dT(2100) = {dT_results[worst_idx]:+.3f}C")

# Jevons threshold confirmation
print("\n" + "=" * 65)
print("JEVONS THRESHOLD ANALYSIS:")
print("=" * 65)
for threshold in [0.7, 0.8, 0.85, 0.9, 0.95]:
    mask = r_vals > threshold
    if mask.sum() > 5:
        sub = dT_results[mask]
        benefit_prob = (sub < 0).mean()
        print(f"  Rebound > {threshold:.0%}: n={mask.sum():3d} | "
              f"Pr(net benefit) = {benefit_prob:.0%} | mean dT = {sub.mean():+.3f}C")

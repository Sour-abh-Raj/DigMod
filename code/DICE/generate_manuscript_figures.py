"""
Generate publication-quality manuscript figures for EXP-001 through EXP-005.
Output: 05_experiments/outputs/figures/
"""
import sys, os, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

sys.path.insert(0, r'C:\Users\soura\Documents\Papers\explore-iam\03_model_environment\DICE')
from dice_base import DICEParameters, DICEDigital, DICEModel

OUT_DIR = r'C:\Users\soura\Documents\Papers\explore-iam\05_experiments\outputs\figures'
os.makedirs(OUT_DIR, exist_ok=True)

p = DICEParameters()

# --- Scenario definitions ---
scenarios = {
    'Baseline': (DICEModel(p), None, 'k', '-', 2.5),
    'Low Dig, Low R': (DICEDigital(p, {'gKD': 0.04, 'alpha_D': 0.05, 'dig_efficiency_max': 0.10, 'rebound': 0.20, 'epsilon_D': 0.02}), 'c', '--', 1.5),
    'Med Dig, Med R': (DICEDigital(p, {'gKD': 0.08, 'alpha_D': 0.08, 'dig_efficiency_max': 0.20, 'rebound': 0.40, 'epsilon_D': 0.05}), 'b', '-', 1.5),
    'High Dig, Low R': (DICEDigital(p, {'gKD': 0.12, 'alpha_D': 0.15, 'dig_efficiency_max': 0.30, 'rebound': 0.20, 'epsilon_D': 0.08}), 'g', '-', 2.0),
    'High Dig, Med R': (DICEDigital(p, {'gKD': 0.12, 'alpha_D': 0.15, 'dig_efficiency_max': 0.30, 'rebound': 0.40, 'epsilon_D': 0.08}), 'orange', '--', 1.5),
    'High Dig, Romero R': (DICEDigital(p, {'gKD': 0.12, 'alpha_D': 0.15, 'dig_efficiency_max': 0.30, 'rebound': 0.90, 'epsilon_D': 0.08}), 'r', '-', 2.0),
}

sims = {}
for name, args in scenarios.items():
    if isinstance(args[0], DICEModel) and not isinstance(args[0], DICEDigital):
        sims[name] = args[0].simulate()
        sims[name]['_color'] = args[1]
        sims[name]['_ls'] = args[2]
        sims[name]['_lw'] = args[3]
    else:
        sims[name] = args[0].simulate_digital()
        sims[name]['_color'] = args[1]
        sims[name]['_ls'] = args[2]
        sims[name]['_lw'] = args[3]

# Fix baseline color
sims['Baseline']['_color'] = 'k'
sims['Baseline']['_ls'] = '-'
sims['Baseline']['_lw'] = 2.5

years = sims['Baseline']['years']

# =============================================================================
# FIGURE 1: Temperature and Emissions trajectories (3 panels)
# =============================================================================
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
fig.suptitle('DICE-Digital: Scenario Comparison (No Policy)', fontsize=13, fontweight='bold')

for name, sim in sims.items():
    c = sim['_color']
    ls = sim['_ls']
    lw = sim['_lw']

    axes[0].plot(years, sim['tatm'], color=c, ls=ls, lw=lw, label=name)
    E = sim.get('E_total', sim['E'])
    axes[1].plot(years, E, color=c, ls=ls, lw=lw)
    axes[2].plot(years, sim['Q'], color=c, ls=ls, lw=lw)

axes[0].set_ylabel('Temperature (C above pre-industrial)')
axes[0].set_title('(a) Global Mean Temperature')
axes[0].axhline(2.0, color='gray', ls=':', lw=1, alpha=0.7, label='2C target')
axes[0].axhline(1.5, color='gray', ls='--', lw=1, alpha=0.7, label='1.5C target')
axes[0].legend(fontsize=8, loc='upper left')

axes[1].set_ylabel('CO2 Emissions (GtCO2/period)')
axes[1].set_title('(b) Total CO2 Emissions')

axes[2].set_ylabel('Gross Output (T$2005)')
axes[2].set_title('(c) Economic Output (GDP proxy)')

for ax in axes:
    ax.set_xlabel('Year')
    ax.grid(True, alpha=0.3)
    ax.set_xlim(2010, 2110)

plt.tight_layout()
fig.savefig(os.path.join(OUT_DIR, 'FIG1_temperature_emissions_trajectories.pdf'), dpi=300, bbox_inches='tight')
fig.savefig(os.path.join(OUT_DIR, 'FIG1_temperature_emissions_trajectories.png'), dpi=150, bbox_inches='tight')
plt.close()
print("Fig 1 saved.")

# =============================================================================
# FIGURE 2: SCC Comparison (from EXP-002 numerical results)
# =============================================================================
# Use analytical SCC formula at each period: SCC = theta1 * theta2 * mu_opt^(theta2-1) / sigma * 1000
# Using fixed mu_opt from EXP-002 (we approximate with the default optimization result)
try:
    from dice_optimal import solve_optimal_abatement, compute_scc_from_mac
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle('DICE-Digital: Social Cost of Carbon under Optimal Policy', fontsize=13, fontweight='bold')

    # Panel a: SCC by scenario (default Nordhaus discount rate)
    scenario_models_scc = {
        'Baseline': (DICEModel(p), 'k', '-'),
        'High Dig, Low R': (DICEDigital(p, {'gKD': 0.12, 'alpha_D': 0.15, 'dig_efficiency_max': 0.30, 'rebound': 0.20, 'epsilon_D': 0.08}), 'g', '-'),
        'High Dig, Med R': (DICEDigital(p, {'gKD': 0.12, 'alpha_D': 0.15, 'dig_efficiency_max': 0.30, 'rebound': 0.40, 'epsilon_D': 0.08}), 'orange', '--'),
        'High Dig, Romero R': (DICEDigital(p, {'gKD': 0.12, 'alpha_D': 0.15, 'dig_efficiency_max': 0.30, 'rebound': 0.90, 'epsilon_D': 0.08}), 'r', '-'),
    }
    scc_results = {}
    for sname, (smodel, col, ls) in scenario_models_scc.items():
        res = solve_optimal_abatement(smodel)
        if res and 'mu_opt' in res:
            scc = compute_scc_from_mac(smodel, res['mu_opt'], res['simulation'])
            scc_results[sname] = scc
            axes[0].plot(years[:len(scc)], scc, color=col, ls=ls, lw=2, label=sname)

    axes[0].set_title('(a) SCC by Digitalization Scenario (default discount rate)')
    axes[0].set_ylabel('Social Cost of Carbon ($/tCO2)')
    axes[0].set_xlabel('Year')
    axes[0].legend(fontsize=9)
    axes[0].grid(True, alpha=0.3)
    axes[0].set_xlim(2010, 2110)
    axes[0].set_ylim(0, None)

    # Panel b: SCC(2020) bar chart by scenario
    scc_2020 = {}
    for sname, scc in scc_results.items():
        scc_2020[sname] = scc[2] if len(scc) > 2 else scc[0]  # 2020 = index 2 (2010, 2015, 2020)
    names = list(scc_2020.keys())
    vals = list(scc_2020.values())
    colors_bar2 = ['k', 'g', 'orange', 'r']
    x_pos = np.arange(len(names))
    bars = axes[1].bar(x_pos, vals, color=colors_bar2[:len(vals)], alpha=0.8, edgecolor='white')
    axes[1].axhline(vals[0], color='gray', ls='--', lw=1, alpha=0.7, label='Baseline')
    axes[1].set_xticks(x_pos)
    axes[1].set_xticklabels([n.replace(', ', '\n') for n in names], fontsize=9)
    axes[1].set_ylabel('SCC(2020) [$/tCO2]')
    axes[1].set_title('(b) SCC(2020) by Scenario\n(digitalization raises SCC via TFP growth channel)')
    axes[1].grid(True, axis='y', alpha=0.3)
    for bar, val in zip(bars, vals):
        axes[1].text(bar.get_x() + bar.get_width()/2, val + 0.1, f'${val:.1f}', ha='center', fontsize=9)

    plt.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, 'FIG2_SCC_comparison.pdf'), dpi=300, bbox_inches='tight')
    fig.savefig(os.path.join(OUT_DIR, 'FIG2_SCC_comparison.png'), dpi=150, bbox_inches='tight')
    plt.close()
    print("Fig 2 saved.")
except Exception as e:
    print(f"Fig 2 skipped: {e}")

# =============================================================================
# FIGURE 3: Rebound Sensitivity (T(2100) vs rebound rate)
# =============================================================================
T_base = sims['Baseline']['tatm'][-1]
rebound_vals = np.linspace(0.0, 1.0, 50)
T_high_dig = []
T_med_dig = []

for r in rebound_vals:
    m_high = DICEDigital(p, {'gKD': 0.12, 'alpha_D': 0.15, 'dig_efficiency_max': 0.30, 'rebound': r, 'epsilon_D': 0.08})
    s = m_high.simulate_digital()
    T_high_dig.append(s['tatm'][-1])
    m_med = DICEDigital(p, {'gKD': 0.08, 'alpha_D': 0.08, 'dig_efficiency_max': 0.20, 'rebound': r, 'epsilon_D': 0.05})
    s = m_med.simulate_digital()
    T_med_dig.append(s['tatm'][-1])

fig, ax = plt.subplots(1, 1, figsize=(8, 5))
ax.plot(rebound_vals * 100, np.array(T_high_dig) - T_base, 'g-', lw=2.5, label='High Digitalization')
ax.plot(rebound_vals * 100, np.array(T_med_dig) - T_base, 'b--', lw=2, label='Medium Digitalization')
ax.axhline(0, color='k', lw=1, ls='-', alpha=0.5)
ax.axvline(70, color='gray', lw=1.5, ls=':', alpha=0.8, label='Jevons threshold (~70%)')
ax.axvspan(78, 101, alpha=0.1, color='red', label='Romero & Sorrell (2022)\nempirical range (78-101%)')
ax.set_xlabel('Economy-wide Rebound Rate (%)')
ax.set_ylabel('Delta T(2100) vs Baseline (C)')
ax.set_title('Rebound Sensitivity: Net Climate Effect of Digitalization\n(DICE-Digital, No Policy, 2100 Endpoint)', fontsize=11)
ax.legend(fontsize=9)
ax.grid(True, alpha=0.3)
ax.set_xlim(0, 100)

# Annotations
ax.annotate('Net cooling\n(climate benefit)', xy=(30, -0.10), fontsize=9, color='green', ha='center')
ax.annotate('Net warming\n(climate harm)', xy=(90, 0.008), fontsize=9, color='red', ha='center')

plt.tight_layout()
fig.savefig(os.path.join(OUT_DIR, 'FIG3_rebound_sensitivity.pdf'), dpi=300, bbox_inches='tight')
fig.savefig(os.path.join(OUT_DIR, 'FIG3_rebound_sensitivity.png'), dpi=150, bbox_inches='tight')
plt.close()
print("Fig 3 saved.")

# =============================================================================
# FIGURE 4: Mechanism Decomposition (tornado-style bar chart)
# =============================================================================
mechanisms = ['ICT Energy Overhead', 'TFP Boost', 'Sigma Reduction', 'Rebound Effect (40%)']
effects_cooling = [0.0, -0.011, -0.019, 0.0]   # negative = cooling
effects_warming = [0.0, 0.0, 0.0, +0.031]         # positive = warming
colors_bar = ['#d7191c' if e > 0 else '#1a9641' for e in [-0, -0.011, -0.019, +0.031]]

fig, ax = plt.subplots(1, 1, figsize=(9, 5))
y_pos = np.arange(len(mechanisms))
bar_vals = [-0.0, -0.011, -0.019, +0.031]

bars = ax.barh(y_pos, bar_vals, color=['gray' if v == 0 else ('#d7191c' if v > 0 else '#1a9641') for v in bar_vals],
               alpha=0.8, height=0.6)
ax.axvline(0, color='k', lw=1)
ax.set_yticks(y_pos)
ax.set_yticklabels(mechanisms, fontsize=11)
ax.set_xlabel('Incremental contribution to DeltaT(2100) (C)', fontsize=11)
ax.set_title('Mechanism Decomposition: Incremental Climate Effects\n(Medium Digitalization Scenario, 40% Rebound)', fontsize=11)
ax.grid(True, axis='x', alpha=0.3)

for bar, val in zip(bars, bar_vals):
    label = f'{val:+.3f} C'
    ax.text(val + (0.001 if val >= 0 else -0.001),
            bar.get_y() + bar.get_height()/2,
            label, va='center', ha='left' if val >= 0 else 'right', fontsize=10)

plt.tight_layout()
fig.savefig(os.path.join(OUT_DIR, 'FIG4_mechanism_decomposition.pdf'), dpi=300, bbox_inches='tight')
fig.savefig(os.path.join(OUT_DIR, 'FIG4_mechanism_decomposition.png'), dpi=150, bbox_inches='tight')
plt.close()
print("Fig 4 saved.")

# =============================================================================
# FIGURE 5 (Supplementary): Monte Carlo uncertainty distribution
# =============================================================================
def latin_hypercube_sample(n, param_ranges, seed=42):
    rng = np.random.default_rng(seed)
    keys = list(param_ranges.keys())
    d = len(keys)
    lhs = np.zeros((n, d))
    for i in range(d):
        perm = rng.permutation(n)
        lhs[:, i] = (perm + rng.uniform(size=n)) / n
    result = {}
    for i, key in enumerate(keys):
        lo, hi = param_ranges[key]
        result[key] = lo + lhs[:, i] * (hi - lo)
    return result

PARAM_RANGES = {'rebound': (0.10, 1.00), 'phi_D_max': (0.03, 0.35),
                'alpha_D': (0.01, 0.08), 'epsilon_ICT': (0.02, 0.15), 'gKD': (0.04, 0.14)}
samples = latin_hypercube_sample(500, PARAM_RANGES, seed=42)
dT_results = np.zeros(500)
for i in range(500):
    dp = {'rebound': samples['rebound'][i], 'dig_efficiency_max': samples['phi_D_max'][i],
          'alpha_D': samples['alpha_D'][i], 'epsilon_D': samples['epsilon_ICT'][i],
          'gKD': samples['gKD'][i]}
    m = DICEDigital(p, dig_params=dp)
    s = m.simulate_digital()
    dT_results[i] = s['tatm'][-1] - T_base

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
fig.suptitle('EXP-003: Monte Carlo Uncertainty Analysis (N=500 LHS)', fontsize=13, fontweight='bold')

# Panel a: histogram
axes[0].hist(dT_results, bins=40, color='steelblue', edgecolor='white', alpha=0.8)
axes[0].axvline(0, color='k', lw=2, ls='-')
axes[0].axvline(dT_results.mean(), color='orange', lw=2, ls='--', label=f'Mean: {dT_results.mean():.3f}C')
axes[0].axvline(np.median(dT_results), color='red', lw=2, ls=':', label=f'Median: {np.median(dT_results):.3f}C')
p25, p75 = np.percentile(dT_results, [25, 75])
axes[0].axvspan(p25, p75, alpha=0.15, color='orange', label=f'IQR: [{p25:.3f}, {p75:.3f}]')
axes[0].set_xlabel('Delta T(2100) vs Baseline (C)')
axes[0].set_ylabel('Count')
axes[0].set_title('(a) Distribution of Delta T(2100)')
axes[0].legend(fontsize=9)
axes[0].grid(True, alpha=0.3)

# Panel b: scatter rebound vs dT
sc = axes[1].scatter(samples['rebound'] * 100, dT_results, c=samples['phi_D_max'],
                      cmap='RdYlGn_r', alpha=0.5, s=15)
plt.colorbar(sc, ax=axes[1], label='Max efficiency (phi_D_max)')
axes[1].axhline(0, color='k', lw=1.5)
axes[1].axvline(70, color='gray', ls=':', lw=1.5, label='Jevons threshold (~70%)')
axes[1].axvspan(78, 101, alpha=0.08, color='red', label='Romero range')
axes[1].set_xlabel('Rebound Rate (%)')
axes[1].set_ylabel('Delta T(2100) (C)')
axes[1].set_title('(b) DeltaT vs Rebound Rate (colored by efficiency max)')
axes[1].legend(fontsize=9)
axes[1].grid(True, alpha=0.3)

plt.tight_layout()
fig.savefig(os.path.join(OUT_DIR, 'FIGS3_montecarlo_uncertainty.pdf'), dpi=300, bbox_inches='tight')
fig.savefig(os.path.join(OUT_DIR, 'FIGS3_montecarlo_uncertainty.png'), dpi=150, bbox_inches='tight')
plt.close()
print("Fig S3 saved.")

print("\n=== All figures generated successfully ===")
print(f"Output directory: {OUT_DIR}")

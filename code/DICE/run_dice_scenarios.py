"""
DICE Scenario Runner
Executes all digitalization scenarios and generates comparison outputs.
Run: python run_dice_scenarios.py
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from dice_base import DICEModel, DICEDigital, compare_scenarios

# Output directory
OUTPUT_DIR = Path("../../05_experiments/outputs/DICE")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --- Scenario Definitions ---

SCENARIOS = {
    "baseline": {
        "label": "Baseline (no digitalization)",
        "color": "black",
        "linestyle": "-",
        "digital": False,
        "params": {},
    },
    "dig_low_low_r": {
        "label": "Low Dig, Low Rebound",
        "color": "green",
        "linestyle": "--",
        "digital": True,
        "params": {
            "alpha_D": 0.05, "beta_D": 0.1, "rebound": 0.10,
            "epsilon_D": 0.02, "dig_efficiency_max": 0.10,
        },
    },
    "dig_med_med_r": {
        "label": "Med Dig, Med Rebound (Primary)",
        "color": "orange",
        "linestyle": "--",
        "digital": True,
        "params": {
            "alpha_D": 0.15, "beta_D": 0.3, "rebound": 0.40,
            "epsilon_D": 0.05, "dig_efficiency_max": 0.25,
        },
    },
    "dig_high_low_r": {
        "label": "High Dig, Low Rebound (Optimistic)",
        "color": "blue",
        "linestyle": "-.",
        "digital": True,
        "params": {
            "alpha_D": 0.25, "beta_D": 0.5, "rebound": 0.10,
            "epsilon_D": 0.08, "dig_efficiency_max": 0.40,
        },
    },
    "dig_high_high_r": {
        "label": "High Dig, High Rebound (Jevons)",
        "color": "red",
        "linestyle": ":",
        "digital": True,
        "params": {
            "alpha_D": 0.25, "beta_D": 0.5, "rebound": 0.70,
            "epsilon_D": 0.12, "dig_efficiency_max": 0.40,
        },
    },
}


def run_all_scenarios(savings_rate: float = 0.25) -> dict:
    """Run all scenarios and return results dict."""
    results = {}

    for scen_id, scen_cfg in SCENARIOS.items():
        print(f"Running: {scen_cfg['label']}...")
        if not scen_cfg["digital"]:
            model = DICEModel()
            result = model.simulate(savings_rate=savings_rate)
        else:
            model = DICEDigital(dig_params=scen_cfg["params"])
            result = model.simulate_digital(savings_rate=savings_rate)
        results[scen_id] = result
        T2100 = result['tatm'][-1]
        cum_E = result.get('E_total', result['E']).sum() * 5
        print(f"  T(2100)={T2100:.2f}°C | Cum. E={cum_E:.0f} GtCO2")

    return results


def generate_summary_table(results: dict) -> pd.DataFrame:
    """Generate summary table of key metrics."""
    rows = []
    for scen_id, result in results.items():
        E_total = result.get('E_total', result['E'])
        rows.append({
            "Scenario": SCENARIOS[scen_id]["label"],
            "T(2100) °C": round(result['tatm'][-1], 3),
            "Cum.E 2010-2100 (GtCO2)": round(E_total.sum() * 5, 0),
            "E(2050) GtCO2/yr": round(E_total[8], 2),  # Period 8 = 2050
            "E(2100) GtCO2/yr": round(E_total[-1], 2),
            "Peak ICT E (GtCO2/yr)": round(result.get('E_ICT', np.zeros(1)).max(), 3),
            "Max TFP boost": round(result.get('tfp_boost', np.ones(1)).max(), 3),
            "Max sigma reduction": round(result.get('sigma_reduction', np.zeros(1)).max(), 3),
        })
    return pd.DataFrame(rows)


def plot_all_scenarios(results: dict, save: bool = True):
    """Generate multi-panel comparison plot."""
    fig, axes = plt.subplots(2, 3, figsize=(16, 10))
    fig.suptitle('DICE-Digital: Scenario Comparison\nDigitalization as Endogenous IAM Driver',
                 fontsize=13, fontweight='bold')

    panels = [
        ('tatm', 'Global Temperature (°C above pre-industrial)', axes[0, 0], True),
        ('E_total_or_E', 'CO2 Emissions (GtCO2/yr)', axes[0, 1], False),
        ('Q', 'Gross Output (trillion $2005)', axes[0, 2], False),
        ('sigma_digital_or_sigma', 'Emissions Intensity (GtCO2/trillion$)', axes[1, 0], False),
        ('KD', 'Digital Capital Stock (trillion $)', axes[1, 1], False),
        ('E_ICT', 'ICT Sector Energy (GtCO2/yr)', axes[1, 2], False),
    ]

    for var, label, ax, add_lines in panels:
        for scen_id, result in results.items():
            cfg = SCENARIOS[scen_id]
            years = result['years']

            # Handle aliased variable names
            if var == 'E_total_or_E':
                data = result.get('E_total', result['E'])
            elif var == 'sigma_digital_or_sigma':
                data = result.get('sigma_digital', result.get('sigma',
                                  np.ones(len(years))))
            else:
                data = result.get(var, None)

            if data is not None:
                ax.plot(years, data, label=cfg['label'],
                        color=cfg['color'], linestyle=cfg['linestyle'],
                        linewidth=2 if scen_id == 'baseline' else 1.5)

        if add_lines:
            ax.axhline(1.5, color='green', alpha=0.4, linestyle=':', label='1.5°C target')
            ax.axhline(2.0, color='orange', alpha=0.4, linestyle=':', label='2.0°C target')

        ax.set_xlabel('Year')
        ax.set_ylabel(label)
        ax.legend(fontsize=7)
        ax.grid(True, alpha=0.3)
        ax.set_xlim(2010, 2110)

    plt.tight_layout()
    if save:
        path = OUTPUT_DIR / 'dice_scenario_comparison.png'
        plt.savefig(path, dpi=150, bbox_inches='tight')
        print(f"Saved: {path}")
    return fig


def plot_sensitivity_rebound(save: bool = True):
    """Sensitivity to rebound rate for high-digitalization scenario."""
    rebound_values = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    colors = plt.cm.RdYlGn_r(np.linspace(0, 1, len(rebound_values)))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle('Sensitivity to Rebound Rate (High Digitalization Scenario)', fontsize=12)

    base_model = DICEModel()
    base = base_model.simulate()

    for r, color in zip(rebound_values, colors):
        model = DICEDigital(dig_params={
            "alpha_D": 0.25, "beta_D": 0.5, "rebound": r,
            "epsilon_D": 0.08, "dig_efficiency_max": 0.40,
        })
        result = model.simulate_digital()
        label = f"Rebound={r:.0%}"
        ax1.plot(result['years'], result['tatm'], color=color, label=label, linewidth=1.5)
        ax2.plot(result['years'], result.get('E_total', result['E']),
                 color=color, label=label, linewidth=1.5)

    # Add baseline
    ax1.plot(base['years'], base['tatm'], 'k-', linewidth=2.5, label='Baseline')
    ax2.plot(base['years'], base['E'], 'k-', linewidth=2.5, label='Baseline')

    ax1.axhline(2.0, color='orange', alpha=0.5, linestyle='--')
    ax1.set_xlabel('Year')
    ax1.set_ylabel('Temperature (°C)')
    ax1.legend(fontsize=8)
    ax1.grid(True, alpha=0.3)

    ax2.set_xlabel('Year')
    ax2.set_ylabel('CO2 Emissions (GtCO2/yr)')
    ax2.legend(fontsize=8)
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    if save:
        path = OUTPUT_DIR / 'dice_sensitivity_rebound.png'
        plt.savefig(path, dpi=150, bbox_inches='tight')
        print(f"Saved: {path}")
    return fig


if __name__ == '__main__':
    print("=" * 60)
    print("DICE-Digital Scenario Runner")
    print("=" * 60)

    # Run all scenarios
    results = run_all_scenarios()

    # Summary table
    df = generate_summary_table(results)
    print("\n=== SUMMARY TABLE ===")
    print(df.to_string(index=False))
    df.to_csv(OUTPUT_DIR / 'dice_scenario_summary.csv', index=False)

    # Plots
    plot_all_scenarios(results)
    plot_sensitivity_rebound()

    print("\nDone. Check 05_experiments/outputs/DICE/ for outputs.")

"""
DICE 2013R+ Baseline Implementation
Replicates Nordhaus (2013/2017) DICE model in Python.
Reference: Nordhaus, W.D. (2013). DICE 2013R: Introduction and User's Manual.

Units (matching Nordhaus GAMS calibration):
  K  : trillion $2005
  L  : millions (converted to billions inside production function)
  Q  : trillion $2005/period
  E  : GtCO2/period
  mat: GtC
  tatm: °C above pre-industrial

Calibration bugs to avoid:
  - gA0, gsig0 are PER PERIOD (not per year); NO tstep multiply on cumsum of A
  - gsig0 is negative; delgsig must be POSITIVE so decline slows over time
  - K is already in trillions; no /1000 in production function
  - c1 = 0.098 (per period, not per year)
  - pback decline is per period: (1+gback)^t_period, no tstep
"""

import numpy as np
from scipy.optimize import minimize
from dataclasses import dataclass, field
from typing import Optional
import matplotlib.pyplot as plt


@dataclass
class DICEParameters:
    """DICE 2013R+ parameters — Nordhaus calibration (all rates per period unless noted)."""

    # Time horizon
    T: int = 19           # Number of periods (5-year steps: 2010–2100 = 18 steps → 19 points)
    tstep: float = 5.0    # Years per period

    # Preferences
    rho: float = 0.015    # Pure time preference rate (per year)
    alpha: float = 1.45   # Elasticity of marginal utility

    # Population (L in millions)
    L0: float = 6838.0    # 2010 population (millions)
    Lmax: float = 10500.0 # Asymptotic population (millions)
    lam: float = 0.134    # Population growth rate parameter (per year)

    # TFP (rates are PER PERIOD = per 5 years)
    A0: float = 3.8       # Initial TFP (calibrated for K in trillions, L in billions)
    gA0: float = 0.079    # Initial TFP growth rate per period
    delA: float = 0.006   # TFP growth rate decline per year

    # Capital
    gamma: float = 0.3    # Capital share
    delta_K: float = 0.1  # Capital depreciation per year (→ 0.9^5 ≈ 41% per period)
    K0: float = 135.0     # Initial capital (trillion $2005)

    # Emissions intensity (sigma in GtCO2 per trillion $2005)
    sigma0: float = 0.549  # Initial sigma (2010)
    gsig0: float = -0.010  # Initial sigma growth rate per year (negative = declining)
    delgsig: float = 0.001 # Rate at which gsig slows (per year, MUST BE POSITIVE)

    # Carbon cycle — 3-box (units: GtC)
    mat0: float = 830.4
    mu0: float = 1527.0
    ml0: float = 10010.0
    mateq: float = 588.0
    mueq: float = 1350.0
    mleq: float = 10000.0
    b12: float = 0.0881
    b23: float = 0.00250
    b11: float = field(init=False)
    b21: float = field(init=False)
    b22: float = field(init=False)
    b32: float = field(init=False)
    b33: float = field(init=False)

    # Climate (parameters are PER PERIOD = per 5 years)
    t2xco2: float = 3.2    # Equilibrium climate sensitivity
    tatm0: float = 0.8     # Initial temperature (°C above 1900)
    tocean0: float = 0.0068
    fco22x: float = 3.8    # Forcing from CO2 doubling (W/m²)
    c1: float = 0.098      # Atmospheric temp adjustment speed (per period)
    c3: float = 0.088      # Ocean-atmosphere heat exchange (per period)
    c4: float = 0.025      # Deep ocean adjustment speed (per period)

    # Other forcing (W/m²)
    forcoth0: float = 0.25
    forcoth1: float = 0.50

    # Damages
    a1: float = 0.0
    a2: float = 0.00267
    a3: float = 2.0

    # Abatement
    theta2: float = 2.6
    pback: float = 344.0   # 2010 backstop cost ($/tCO2)
    gback: float = -0.05   # Backstop cost decline per period
    limmu: float = 1.2

    def __post_init__(self):
        self.b11 = 1 - self.b12
        self.b21 = self.b12 * self.mateq / self.mueq
        self.b22 = 1 - self.b21 - self.b23
        self.b32 = self.b23 * self.mueq / self.mleq
        self.b33 = 1 - self.b32


class DICEModel:
    """DICE 2013R+ forward simulation model."""

    def __init__(self, params: Optional[DICEParameters] = None):
        self.p = params or DICEParameters()
        self.T = self.p.T
        self._precompute_exogenous()

    def _precompute_exogenous(self):
        """Precompute exogenous time paths."""
        p = self.p
        T = self.T
        t_arr = np.arange(T)

        # Population (millions)
        self.L = p.L0 * (p.Lmax / p.L0) ** (1 - np.exp(-p.lam * t_arr * p.tstep))

        # TFP — growth rates are PER PERIOD, so cumsum gives log(A/A0) directly.
        # gA0 declines at rate delA per year → per period: delA * tstep.
        # Shift so A[0] = A0 exactly (growth accumulates starting from period 1).
        gA_t = p.gA0 * np.exp(-p.delA * p.tstep * t_arr)
        cum_gA = np.concatenate([[0.0], np.cumsum(gA_t[:-1])])
        self.A = p.A0 * np.exp(cum_gA)

        # Emissions intensity — gsig0 is per year; multiply by tstep for per-period change.
        # delgsig is positive: sigma decline slows over time.
        gsig_t = p.gsig0 * np.exp(-p.delgsig * p.tstep * t_arr)  # per-year rates
        cum_gsig = np.concatenate([[0.0], np.cumsum(gsig_t[:-1])]) * p.tstep
        self.sigma = p.sigma0 * np.exp(cum_gsig)

        # Backstop cost (per period, NOT per year)
        self.pback_t = p.pback * (1 + p.gback) ** t_arr

        # Abatement cost level (theta1)
        self.theta1 = self.pback_t * self.sigma / (p.theta2 * 1000)

        # Other forcing (linear interpolation 2010→2100)
        self.forcoth = np.linspace(p.forcoth0, p.forcoth1, T)

    def _carbon_cycle(self, mat, mu, ml, E):
        """One 5-year step of the 3-box carbon cycle."""
        p = self.p
        mat_new = p.b11 * mat + p.b21 * mu + E
        mu_new  = p.b12 * mat + p.b22 * mu + p.b32 * ml
        ml_new  = p.b23 * mu + p.b33 * ml
        return mat_new, mu_new, ml_new

    def _forcing(self, mat, t):
        """Radiative forcing (W/m²)."""
        return self.p.fco22x * np.log2(mat / 588.0) + self.forcoth[min(t, self.T - 1)]

    def _damage(self, tatm):
        """Output-surviving fraction after climate damages."""
        p = self.p
        return 1.0 / (1.0 + p.a1 * tatm + p.a2 * tatm ** p.a3)

    def simulate(self, savings_rate: float = 0.25,
                 mu_path: Optional[np.ndarray] = None) -> dict:
        """
        Forward simulate DICE.

        Args:
            savings_rate: Constant savings fraction of net output.
            mu_path: Abatement fraction path [0, limmu]. None = zero abatement.

        Returns:
            Dict of time series arrays.
        """
        p = self.p
        T = self.T

        if mu_path is None:
            mu_path = np.zeros(T)
        mu_path = np.clip(mu_path, 0.0, p.limmu)

        K = np.zeros(T);      K[0] = p.K0
        Q = np.zeros(T);      Qnet = np.zeros(T)
        C = np.zeros(T);      E = np.zeros(T)
        mat = np.zeros(T);    mat[0] = p.mat0
        mu_c = np.zeros(T);   mu_c[0] = p.mu0
        ml = np.zeros(T);     ml[0] = p.ml0
        tatm = np.zeros(T);   tatm[0] = p.tatm0
        tocean = np.zeros(T); tocean[0] = p.tocean0
        damages = np.zeros(T)
        abat_cost = np.zeros(T)

        for t in range(T):
            # Production: K in trillions, L converted millions→billions
            Q[t] = self.A[t] * K[t] ** p.gamma * (self.L[t] / 1000.0) ** (1 - p.gamma)

            E[t] = self.sigma[t] * (1 - mu_path[t]) * Q[t]

            abat_cost[t] = self.theta1[t] * mu_path[t] ** p.theta2

            damages[t] = self._damage(tatm[t])

            Qnet[t] = Q[t] * damages[t] * (1 - abat_cost[t])

            C[t] = (1 - savings_rate) * Qnet[t]

            if t < T - 1:
                # Capital accumulation (delta_K is per year → compound over tstep years)
                K[t + 1] = (1 - p.delta_K) ** p.tstep * K[t] + p.tstep * savings_rate * Qnet[t]

                mat[t + 1], mu_c[t + 1], ml[t + 1] = self._carbon_cycle(mat[t], mu_c[t], ml[t], E[t])

                F = self._forcing(mat[t], t)
                tatm[t + 1] = (tatm[t] + p.c1 * (F - (p.fco22x / p.t2xco2) * tatm[t]
                                                   - p.c3 * (tatm[t] - tocean[t])))
                tocean[t + 1] = tocean[t] + p.c4 * (tatm[t] - tocean[t])

        return {
            'years': 2010 + np.arange(T) * p.tstep,
            'K': K, 'Q': Q, 'Qnet': Qnet, 'C': C,
            'E': E, 'mat': mat, 'tatm': tatm, 'tocean': tocean,
            'damages': damages, 'abat_cost': abat_cost,
            'mu': mu_path, 'L': self.L, 'A': self.A, 'sigma': self.sigma,
        }

    def welfare(self, result: dict) -> float:
        """Compute discounted welfare."""
        p = self.p
        T = self.T
        t_arr = np.arange(T)
        # Per-period discount factor (rho is per year)
        discount = (1 + p.rho) ** (-t_arr * p.tstep)
        C_pc = result['C'] / result['L'] * 1000  # Per capita (thousands $)
        C_pc = np.maximum(C_pc, 1e-10)
        if abs(p.alpha - 1.0) < 1e-9:
            U = np.log(C_pc)
        else:
            U = C_pc ** (1 - p.alpha) / (1 - p.alpha)
        return float(np.sum(result['L'] * U * discount * p.tstep))


class DICEDigital(DICEModel):
    """
    DICE-Digital: endogenous digitalization extension.

    New state variable: digital capital K_D (trillion $)
    Effects:
      1. TFP boost: A_digital = A_base * (1 + alpha_D * (KD/K)^phi_D)
      2. Sigma reduction: sigma_digital = sigma_base * (1 - beta_D * eff * (1-rebound))
      3. ICT energy overhead: extra emissions proportional to KD
    """

    def __init__(self, params: Optional[DICEParameters] = None,
                 dig_params: Optional[dict] = None):
        super().__init__(params)
        self.dp = {
            'KD0': 5.0,              # Initial digital capital (trillion $)
            'delta_D': 0.20,         # Digital capital depreciation (per year)
            'gKD': 0.08,             # Digital investment growth rate (per year)
            'alpha_D': 0.15,         # TFP sensitivity to digital capital ratio
            'phi_D': 0.5,            # Diminishing returns on TFP boost
            'beta_D': 0.3,           # Sigma reduction sensitivity
            'dig_efficiency_max': 0.25,  # Max fractional sigma reduction
            'rebound': 0.40,         # Rebound fraction (0=none, 1=full offset)
            'epsilon_D': 0.05,       # ICT energy overhead (GtCO2 / trillion$ KD / period)
            'dig_start_year': 2015,
            'dig_peak_year': 2050,
        }
        if dig_params:
            self.dp.update(dig_params)

    def _digital_capital(self) -> np.ndarray:
        """Compute digital capital stock trajectory."""
        p = self.p
        dp = self.dp
        T = self.T
        t_arr = np.arange(T)
        years = 2010 + t_arr * p.tstep
        t_peak = (dp['dig_peak_year'] - 2010) / p.tstep

        KD = np.zeros(T)
        KD[0] = dp['KD0']
        for t in range(T - 1):
            growth_rate = dp['gKD'] if t <= t_peak else dp['gKD'] * 0.5
            I_D = KD[t] * growth_rate * p.tstep
            KD[t + 1] = (1 - dp['delta_D']) ** p.tstep * KD[t] + I_D
        return KD

    def _dig_efficiency(self, year: float) -> float:
        """Ramp-up of digital efficiency (0 → dig_efficiency_max)."""
        dp = self.dp
        t0, t1 = dp['dig_start_year'], dp['dig_peak_year']
        if year <= t0:
            return 0.0
        if year >= t1:
            return dp['dig_efficiency_max']
        return dp['dig_efficiency_max'] * (year - t0) / (t1 - t0)

    def simulate_digital(self, savings_rate: float = 0.25,
                         mu_path: Optional[np.ndarray] = None) -> dict:
        """Forward simulate DICE-Digital."""
        p = self.p
        dp = self.dp
        T = self.T

        if mu_path is None:
            mu_path = np.zeros(T)
        mu_path = np.clip(mu_path, 0.0, p.limmu)

        KD = self._digital_capital()
        years = 2010 + np.arange(T) * p.tstep

        K = np.zeros(T);      K[0] = p.K0
        Q = np.zeros(T);      Qnet = np.zeros(T)
        C = np.zeros(T)
        E = np.zeros(T);      E_ICT = np.zeros(T)
        mat = np.zeros(T);    mat[0] = p.mat0
        mu_c = np.zeros(T);   mu_c[0] = p.mu0
        ml = np.zeros(T);     ml[0] = p.ml0
        tatm = np.zeros(T);   tatm[0] = p.tatm0
        tocean = np.zeros(T); tocean[0] = p.tocean0
        damages = np.zeros(T);  abat_cost = np.zeros(T)
        A_dig = np.zeros(T);    sigma_dig = np.zeros(T)

        for t in range(T):
            yr = years[t]
            # Digital TFP multiplier
            ratio = KD[t] / max(K[t], 1e-6)
            tfp_mult = 1.0 + dp['alpha_D'] * min(ratio, 1.0) ** dp['phi_D']
            A_dig[t] = self.A[t] * tfp_mult

            # Digital sigma reduction (net of rebound)
            eff = self._dig_efficiency(yr)
            net_eff = eff * (1.0 - dp['rebound'])
            sigma_dig[t] = self.sigma[t] * (1.0 - dp['beta_D'] * net_eff)
            sigma_dig[t] = max(sigma_dig[t], 0.0)

            # Production
            Q[t] = A_dig[t] * K[t] ** p.gamma * (self.L[t] / 1000.0) ** (1 - p.gamma)

            # Sectoral emissions
            E[t] = sigma_dig[t] * (1.0 - mu_path[t]) * Q[t]

            # ICT energy overhead (GtCO2 equivalent)
            E_ICT[t] = dp['epsilon_D'] * KD[t]

            abat_cost[t] = self.theta1[t] * mu_path[t] ** p.theta2
            damages[t] = self._damage(tatm[t])

            # ICT cost as fraction of output (rough approximation)
            ict_frac = dp['epsilon_D'] * KD[t] / max(Q[t], 1e-6) * 0.01
            Qnet[t] = Q[t] * damages[t] * (1 - abat_cost[t]) * (1 - ict_frac)

            C[t] = (1 - savings_rate) * Qnet[t]

            if t < T - 1:
                K[t + 1] = (1 - p.delta_K) ** p.tstep * K[t] + p.tstep * savings_rate * Qnet[t]

                E_total_t = E[t] + E_ICT[t]
                mat[t + 1], mu_c[t + 1], ml[t + 1] = self._carbon_cycle(mat[t], mu_c[t], ml[t], E_total_t)

                F = self._forcing(mat[t], t)
                tatm[t + 1] = (tatm[t] + p.c1 * (F - (p.fco22x / p.t2xco2) * tatm[t]
                                                   - p.c3 * (tatm[t] - tocean[t])))
                tocean[t + 1] = tocean[t] + p.c4 * (tatm[t] - tocean[t])

        return {
            'years': years,
            'K': K, 'KD': KD, 'Q': Q, 'Qnet': Qnet, 'C': C,
            'E': E, 'E_ICT': E_ICT, 'E_total': E + E_ICT,
            'mat': mat, 'tatm': tatm, 'tocean': tocean,
            'damages': damages, 'abat_cost': abat_cost,
            'mu': mu_path, 'L': self.L,
            'A_digital': A_dig, 'sigma_digital': sigma_dig,
            'tfp_boost': A_dig / self.A,
            'sigma_reduction': 1.0 - sigma_dig / np.maximum(self.sigma, 1e-12),
        }


def compare_scenarios(results: dict, labels: dict, save_path: Optional[str] = None):
    """Generate multi-panel scenario comparison plot."""
    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    fig.suptitle('DICE-Digital: Endogenous Digitalization Scenarios', fontsize=13, fontweight='bold')

    colors = {'baseline': 'black', 'dig_low_low_r': 'green', 'dig_med_med_r': 'orange',
              'dig_high_low_r': 'blue', 'dig_high_high_r': 'red'}
    styles = {'baseline': '-', 'dig_low_low_r': '--', 'dig_med_med_r': '--',
              'dig_high_low_r': '-.', 'dig_high_high_r': ':'}

    panels = [
        ('tatm', 'Temperature (°C above pre-industrial)', axes[0, 0]),
        ('E_or_Etotal', 'CO₂ Emissions (GtCO₂/period)', axes[0, 1]),
        ('Q', 'Gross Output (trillion $2005)', axes[0, 2]),
        ('sigma_or_sigdig', 'Emissions Intensity (GtCO₂/trillion$)', axes[1, 0]),
        ('KD', 'Digital Capital (trillion $)', axes[1, 1]),
        ('E_ICT', 'ICT Sector Energy (GtCO₂/period)', axes[1, 2]),
    ]

    for var, ylabel, ax in panels:
        for sid, res in results.items():
            if var == 'E_or_Etotal':
                data = res.get('E_total', res['E'])
            elif var == 'sigma_or_sigdig':
                data = res.get('sigma_digital', res['sigma'])
            else:
                data = res.get(var)
            if data is None:
                continue
            ax.plot(res['years'], data, label=labels.get(sid, sid),
                    color=colors.get(sid, 'gray'),
                    linestyle=styles.get(sid, '--'), linewidth=2)
        ax.set_ylabel(ylabel, fontsize=9)
        ax.set_xlabel('Year')
        ax.legend(fontsize=7)
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
    return fig


if __name__ == '__main__':
    print("=== DICE Baseline validation ===")
    m = DICEModel()
    r = m.simulate()
    print(f"Q(2010) = {r['Q'][0]:.1f} T$ (expect ~65-70)")
    print(f"E(2010) = {r['E'][0]:.1f} GtCO2 (expect ~32-36)")
    print(f"T(2100) = {r['tatm'][-1]:.2f} °C (expect ~3.5-4.5 no policy)")
    print(f"Cum E 2010-2100 = {r['E'].sum() * 5:.0f} GtCO2 (expect ~2000-3000)")

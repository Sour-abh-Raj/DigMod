"""
Generalized Digitalization Module (DigMod)
==========================================
A model-agnostic library of digitalization mechanisms for IAMs.

This module can be used with any IAM (DICE, MESSAGEix, GCAM, REMIND, WITCH)
by providing time-series multipliers, overhead demands, and flexibility parameters
that the host model applies to its own state variables.

Architecture
------------
DigMod is NOT a standalone IAM. It is a parameter generator that:
  1. Takes scenario assumptions (intensity, timing, policy)
  2. Returns time-series of multipliers and additive demands
  3. Is calibrated to empirical literature (IEA, Malmodin, Lange, Rolnick)

Eight mechanisms
----------------
1. Digital Capital Accumulation (K_D)
   - Tracks the stock of digital infrastructure and hardware
   - Has its own depreciation (faster than physical capital: ~20%/yr)
   - Source: investment data, Moore's Law extrapolation

2. ICT Energy Demand (e_ICT)
   - Direct energy consumption of digital infrastructure
   - Grows with K_D; offset by hardware efficiency improvements
   - Source: Malmodin & Lundén (2018); IEA Digitalization (2022)

3. AI / Large Compute Energy Demand (e_AI)
   - Additional energy from AI training + inference
   - Separate from general ICT; faster growth trajectory
   - Source: Patterson et al. (2022); IEA Electricity (2024)

4. Digital Efficiency Multiplier (φ_D)
   - Fraction reduction in sectoral energy intensity from digitalization
   - Applies to buildings, industry, transport separately or aggregate
   - Source: IEA (2022) sector estimates; Rolnick et al. (2022)

5. Rebound Effect (r)
   - Fraction of efficiency gain offset by behavioral/economic response
   - Direct + indirect components; income elasticity driven
   - Source: Sorrell (2007); Lange et al. (2020); Hilty & Aebischer (2015)

6. Smart Grid Demand Flexibility (f_SG)
   - Fraction of peak electricity demand made flexible by smart grid
   - Enables higher renewable penetration without storage
   - Source: Palensky & Dietrich (2011); IEA (2022)

7. Digital Twin Process Efficiency (φ_DT)
   - Efficiency improvement in industrial processes from digital twins
   - Applied to industrial energy demand specifically
   - Source: Grieves & Vickers (2017); various pilot studies

8. Technology Diffusion Curve (N_D)
   - S-curve (logistic) adoption model for each digitalization technology
   - Controls timing and penetration rate
   - Calibrated to historical ICT adoption rates

Mathematical Formulations
--------------------------
Digital capital:
    K_D(t+1) = (1 - δ_D)^Δt · K_D(t) + I_D(t)
    I_D(t) = K_D(t) · g_KD(t)                     [investment = growth × stock]

S-curve (logistic) adoption:
    N(t; t_mid, k) = N_max / (1 + exp(-k · (t - t_mid)))

ICT energy demand:
    E_ICT(t) = ε_ICT · K_D(t) · (1 - η_ICT)^t    [efficiency offset term]

AI energy demand:
    E_AI(t) = E_AI_0 · (1 + g_AI)^(t-t_0) · N_AI(t)

Net efficiency multiplier (after rebound):
    φ_net(t) = 1 - [φ_D(t) + φ_DT(t)] · N_D(t) · (1 - rebound)

Smart grid flexibility:
    f_SG(t) = f_max · N_SG(t)                      [fraction of peak demand flexible]

IAM integration points
-----------------------
In DICE:
    A_digital(t) = A_base(t) × (1 + α_D · (K_D/K)^φ)
    σ_digital(t) = σ_base(t) × φ_net(t)
    E_overhead(t) = E_ICT(t) + E_AI(t)

In MESSAGEix:
    demand_sector(t) *= φ_net(t)
    new_commodity: "ict_services" with electricity input = E_ICT(t) + E_AI(t)
    flexibility_parameter(t) += f_SG(t)

In GCAM:
    AEEI_sector(t) += φ_D(t) / tstep   [convert to annual AEEI increment]

References
----------
Malmodin, J. & Lundén, D. (2018). Sustainability, 10(9), 3027.
IEA (2022). Digitalization and Energy. Paris.
Sorrell, S. (2007). UKERC Technical Report TPA/2007/01.
Rolnick, D. et al. (2022). ACM Computing Surveys, 55(2).
Patterson, D. et al. (2022). Communications of the ACM, 65(4), 35-42.
Lange, S. et al. (2020). Ecological Economics, 176, 106760.
Palensky, P. & Dietrich, D. (2011). IEEE Trans. Industrial Informatics, 7(3).
Grieves, M. & Vickers, J. (2017). In Transdisciplinary Perspectives on Complex Systems.
"""

from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Tuple
import warnings


# ---------------------------------------------------------------------------
# Scenario Parameter Sets
# ---------------------------------------------------------------------------

# Predefined scenarios — override any subset of fields
SCENARIO_PRESETS = {

    "baseline": {
        "label": "Baseline (conventional IAM, no explicit digitalization)",
        "dig_intensity": 0.0,
        "ict_growth_rate": 0.0,
        "ai_growth_rate": 0.0,
        "ai_energy_base": 0.0,    # Zero AI overhead in baseline
        "efficiency_max": 0.0,
        "smart_grid_max": 0.0,
        "digital_twin_max": 0.0,
        "rebound": 0.0,
        "ict_energy_overhead": 0.0,
        "note": "Digitalization embedded in background AEEI; not modeled here",
    },

    "green_digitalization": {
        "label": "Green Digitalization — efficiency-first, renewable-powered ICT",
        "dig_intensity": 0.8,
        "ict_growth_rate": 0.06,      # ICT capital grows 6%/yr
        "ai_growth_rate": 0.10,
        "efficiency_max": 0.30,       # 30% sectoral efficiency gain at saturation
        "smart_grid_max": 0.20,       # 20% peak demand made flexible
        "digital_twin_max": 0.15,     # 15% industrial process efficiency
        "rebound": 0.20,              # Low rebound (strong carbon pricing)
        "ict_energy_overhead": 0.03,  # Low overhead (renewables-powered ICT)
        "note": "Best case: ICT powered by renewables, carbon pricing suppresses rebound",
    },

    "ai_acceleration": {
        "label": "AI Acceleration — rapid AI deployment, high energy demand",
        "dig_intensity": 1.0,
        "ict_growth_rate": 0.12,      # Very fast ICT/AI capital growth
        "ai_growth_rate": 0.12,       # AI compute grows 12%/yr (Bannour et al. 2025 upper bound: 11.3%/yr for 16.6x by 2050)
        "ai_energy_base": 0.25,       # Higher base: 0.05 GtCO2/yr × 5yr period (post-ChatGPT 2024 base)
        "efficiency_max": 0.25,       # Moderate efficiency gain
        "smart_grid_max": 0.15,
        "digital_twin_max": 0.20,
        "rebound": 0.35,
        "ict_energy_overhead": 0.12,  # High — AI training + inference
        "note": "AI-driven economy calibrated to Bannour et al. (2025): 16.6x AI emissions growth 2024-2050",
    },

    "high_rebound": {
        "label": "High Rebound — Jevons-consistent scenario",
        "dig_intensity": 0.7,
        "ict_growth_rate": 0.08,
        "ai_growth_rate": 0.12,
        "efficiency_max": 0.28,
        "smart_grid_max": 0.12,
        "digital_twin_max": 0.12,
        "rebound": 0.75,              # High rebound — consistent with Lange et al. (2020)
        "ict_energy_overhead": 0.08,
        "note": "Empirically-grounded worst case; macro rebound nearly offsets efficiency",
    },

    "smart_grid_expansion": {
        "label": "Smart Grid Expansion — demand flexibility priority",
        "dig_intensity": 0.6,
        "ict_growth_rate": 0.07,
        "ai_growth_rate": 0.08,
        "efficiency_max": 0.15,
        "smart_grid_max": 0.35,       # High smart grid penetration
        "digital_twin_max": 0.10,
        "rebound": 0.30,
        "ict_energy_overhead": 0.05,
        "note": "Emphasis on grid flexibility; enables higher renewable share",
    },

    "digital_twins": {
        "label": "Digital Twins — industry decarbonization focus",
        "dig_intensity": 0.65,
        "ict_growth_rate": 0.07,
        "ai_growth_rate": 0.10,
        "efficiency_max": 0.20,
        "smart_grid_max": 0.10,
        "digital_twin_max": 0.30,     # High industrial digital twin adoption
        "rebound": 0.25,
        "ict_energy_overhead": 0.06,
        "note": "Industrial sector prioritizes digital twins; reduces hard-to-abate emissions",
    },

    "remote_work": {
        "label": "Remote Work — behavioral digitalization, low capital intensity",
        "dig_intensity": 0.5,
        "ict_growth_rate": 0.04,
        "ai_growth_rate": 0.06,
        "efficiency_max": 0.12,       # Modest direct efficiency
        "smart_grid_max": 0.08,
        "digital_twin_max": 0.05,
        "rebound": 0.45,              # Moderate rebound from more non-work travel
        "ict_energy_overhead": 0.04,  # Higher home office energy
        "note": "Post-COVID remote work pattern; reduces transport but increases buildings demand",
    },

    "circular_digital_economy": {
        "label": "Circular Digital Economy — sharing, optimization, lifecycle",
        "dig_intensity": 0.75,
        "ict_growth_rate": 0.06,
        "ai_growth_rate": 0.09,
        "efficiency_max": 0.35,       # High — circular economy multiplier
        "smart_grid_max": 0.20,
        "digital_twin_max": 0.25,
        "rebound": 0.15,              # Low — sufficiency culture
        "ict_energy_overhead": 0.05,
        "note": "Digital enables circular economy; sufficiency reduces rebound",
    },

    "data_center_boom": {
        "label": "Data Center Boom — cloud expansion, large ICT footprint",
        "dig_intensity": 0.85,
        "ict_growth_rate": 0.15,      # Very fast data center growth
        "ai_growth_rate": 0.20,
        "efficiency_max": 0.20,
        "smart_grid_max": 0.10,
        "digital_twin_max": 0.10,
        "rebound": 0.40,
        "ict_energy_overhead": 0.18,  # Very high — data centers on fossil grid
        "note": "Unconstrained cloud/AI growth on fossil-heavy grid; net negative scenario",
    },

    "policy_constrained_ai": {
        "label": "Policy-Constrained AI — carbon price on ICT sector",
        "dig_intensity": 0.90,
        "ict_growth_rate": 0.10,
        "ai_growth_rate": 0.15,
        "efficiency_max": 0.35,
        "smart_grid_max": 0.25,
        "digital_twin_max": 0.25,
        "rebound": 0.20,              # Carbon price suppresses rebound
        "ict_energy_overhead": 0.06,  # Moderate — carbon price drives renewable ICT
        "note": "AI deployment subject to carbon pricing; incentivizes low-carbon compute",
    },
}


# ---------------------------------------------------------------------------
# Core DigMod Class
# ---------------------------------------------------------------------------

@dataclass
class DigModParameters:
    """Parameters for the Generalized Digitalization Module."""

    # ─── Digital Capital ───────────────────────────────────────────────────
    KD0: float = 10.0            # Initial digital capital stock (trillion $2020)
    delta_D: float = 0.20        # Digital capital depreciation rate (per year)
    g_KD_init: float = 0.08      # Initial digital investment growth rate (per year)
    g_KD_mature: float = 0.04    # Mature growth rate (after saturation)

    # ─── ICT Energy Demand ─────────────────────────────────────────────────
    epsilon_ICT: float = 0.05    # ICT energy per unit K_D (GtCO2/trillion$ per period)
    eta_ICT: float = 0.02        # Hardware energy efficiency improvement (per year)

    # ─── AI Energy Demand ──────────────────────────────────────────────────
    E_AI_0: float = 0.15         # AI energy in base year (GtCO2/period)
    g_AI: float = 0.12           # AI energy growth rate (per year, pre-saturation)
    AI_saturation_year: float = 2045  # When AI compute growth plateaus

    # ─── Digital Efficiency ────────────────────────────────────────────────
    phi_D_max: float = 0.25      # Max sectoral efficiency gain at full adoption (fraction)
    # Sector disaggregation (must sum to ≤ 1.0)
    phi_buildings: float = 0.35  # Buildings share of efficiency gain
    phi_industry: float = 0.35   # Industry share
    phi_transport: float = 0.20  # Transport share
    phi_other: float = 0.10      # Other sectors

    # ─── Smart Grid ────────────────────────────────────────────────────────
    f_SG_max: float = 0.15       # Max peak demand flexibility fraction
    SG_adoption_mid: float = 2040  # S-curve inflection year
    SG_adoption_k: float = 0.15   # S-curve steepness

    # ─── Digital Twins ─────────────────────────────────────────────────────
    phi_DT_max: float = 0.12     # Max industrial efficiency gain from digital twins
    DT_adoption_mid: float = 2045
    DT_adoption_k: float = 0.12

    # ─── Rebound ───────────────────────────────────────────────────────────
    rebound_direct: float = 0.20   # Direct rebound (within sector)
    rebound_indirect: float = 0.15 # Indirect rebound (cross-sector income effect)
    # Total rebound = rebound_direct + rebound_indirect

    # ─── Technology Diffusion ──────────────────────────────────────────────
    dig_adoption_mid: float = 2038  # S-curve mid-year for general digitalization
    dig_adoption_k: float = 0.18    # S-curve steepness
    dig_saturation_max: float = 0.85  # Maximum adoption fraction (0-1)

    # ─── Timing ────────────────────────────────────────────────────────────
    base_year: int = 2020
    end_year: int = 2100
    tstep: float = 5.0           # Model time step (years)

    @property
    def rebound_total(self) -> float:
        return self.rebound_direct + self.rebound_indirect

    @property
    def T(self) -> int:
        return int((self.end_year - self.base_year) / self.tstep) + 1

    @property
    def years(self) -> np.ndarray:
        return np.arange(self.base_year, self.end_year + self.tstep, self.tstep)[:self.T]


class DigitalizationModule:
    """
    Generalized Digitalization Module — model-agnostic parameter generator.

    Generates time-series of digitalization effects calibrated to empirical
    estimates, for integration into any IAM.

    Usage
    -----
    >>> p = DigModParameters()
    >>> dm = DigitalizationModule(p, scenario='green_digitalization')
    >>> ts = dm.compute_all()
    >>> # ts contains time-series for all mechanisms
    >>> # Plug into DICE:
    >>> sigma_digital = sigma_base * ts['phi_net']  # modified emissions intensity
    >>> E_overhead = ts['E_ICT'] + ts['E_AI']       # ICT energy overhead
    """

    def __init__(
        self,
        params: Optional[DigModParameters] = None,
        scenario: Optional[str] = None,
        overrides: Optional[Dict] = None,
    ):
        self.p = params or DigModParameters()

        # Apply scenario preset if given
        if scenario and scenario in SCENARIO_PRESETS:
            self._apply_preset(SCENARIO_PRESETS[scenario])

        # Apply manual overrides
        if overrides:
            for k, v in overrides.items():
                if hasattr(self.p, k):
                    setattr(self.p, k, v)

        self.scenario_name = scenario or 'custom'
        self._ts = None  # Cached time series

    def _apply_preset(self, preset: dict):
        """Map scenario preset to DigModParameters fields."""
        p = self.p
        intensity = preset.get('dig_intensity', 1.0)

        if 'efficiency_max' in preset:
            p.phi_D_max = preset['efficiency_max']
        if 'smart_grid_max' in preset:
            p.f_SG_max = preset['smart_grid_max']
        if 'digital_twin_max' in preset:
            p.phi_DT_max = preset['digital_twin_max']
        if 'rebound' in preset:
            total_r = preset['rebound']
            p.rebound_direct = total_r * 0.57    # ~57% direct, ~43% indirect (Sorrell 2007)
            p.rebound_indirect = total_r * 0.43
        if 'ict_energy_overhead' in preset:
            p.epsilon_ICT = preset['ict_energy_overhead']
        if 'ict_growth_rate' in preset:
            p.g_KD_init = preset['ict_growth_rate']
        if 'ai_growth_rate' in preset:
            p.g_AI = preset['ai_growth_rate']
        if 'ai_energy_base' in preset:
            p.E_AI_0 = preset['ai_energy_base']

        # Scale by intensity
        p.phi_D_max *= intensity
        p.phi_DT_max *= intensity
        p.f_SG_max *= intensity

    # ─── Utility: S-curve (logistic) ───────────────────────────────────────

    @staticmethod
    def scurve(years: np.ndarray, mid: float, k: float, cap: float = 1.0) -> np.ndarray:
        """
        Logistic adoption curve.

        N(t) = cap / (1 + exp(-k · (t - mid)))

        Parameters
        ----------
        years : time array
        mid : inflection year (50% adoption)
        k : steepness (larger = faster diffusion)
        cap : saturation level (default 1.0)
        """
        return cap / (1.0 + np.exp(-k * (years - mid)))

    # ─── Mechanism 1: Digital Capital ──────────────────────────────────────

    def digital_capital(self) -> np.ndarray:
        """
        Digital capital stock K_D(t).

        K_D(t+1) = (1 - δ_D)^Δt · K_D(t) + I_D(t)
        I_D(t) = K_D(t) · g_KD(t) · Δt

        Growth rate transitions from g_KD_init to g_KD_mature as
        digitalization adoption saturates.
        """
        p = self.p
        T = p.T
        years = p.years
        adoption = self.scurve(years, p.dig_adoption_mid, p.dig_adoption_k, p.dig_saturation_max)

        # Growth rate: interpolate between initial and mature
        g_KD = p.g_KD_init - (p.g_KD_init - p.g_KD_mature) * adoption

        KD = np.zeros(T)
        KD[0] = p.KD0
        for t in range(T - 1):
            I_D = KD[t] * g_KD[t] * p.tstep
            KD[t + 1] = (1 - p.delta_D) ** p.tstep * KD[t] + I_D

        return KD

    # ─── Mechanism 2: ICT Energy Demand ────────────────────────────────────

    def ict_energy_demand(self, KD: Optional[np.ndarray] = None) -> np.ndarray:
        """
        Direct ICT energy demand E_ICT(t).

        E_ICT(t) = ε_ICT · K_D(t) · (1 - η_ICT)^(t - t_0)

        Hardware efficiency improvements (η_ICT) partially offset the growth
        in digital capital. Malmodin & Lundén (2018) calibration:
        ~1,100 TWh in 2015 ≈ 0.4 GtCO2/yr at global avg. carbon intensity.
        IEA (2022): growing at ~6-8%/yr without efficiency policy.

        Returns GtCO2-equivalent energy demand per period.
        """
        p = self.p
        years = p.years
        if KD is None:
            KD = self.digital_capital()

        # Hardware efficiency improvement offsets energy growth
        t_rel = years - p.base_year
        efficiency_improvement = (1 - p.eta_ICT) ** t_rel

        return p.epsilon_ICT * KD * efficiency_improvement

    # ─── Mechanism 3: AI Energy Demand ─────────────────────────────────────

    def ai_energy_demand(self) -> np.ndarray:
        """
        AI-specific energy demand E_AI(t).

        Grows rapidly until saturation, then plateaus. The compute
        intensity of AI grows faster than general ICT due to training
        workload growth (historically 4x/year, but decelerating as
        efficiency improves).

        Calibration base: ~0.15 GtCO2/period in 2020 (Patterson et al., 2022;
        IEA data center estimates).

        E_AI(t) = E_AI_0 · (1 + g_AI)^(t-t_0) · saturation_factor(t)
        """
        p = self.p
        years = p.years
        t_rel = years - p.base_year

        # Exponential growth clipped by saturation
        raw_growth = p.E_AI_0 * (1 + p.g_AI) ** t_rel

        # Saturation after AI_saturation_year (efficiency and governance limit growth)
        sat_year = p.AI_saturation_year
        sat_level = p.E_AI_0 * (1 + p.g_AI) ** (sat_year - p.base_year)
        E_AI = np.where(years <= sat_year,
                        raw_growth,
                        sat_level * (1 + 0.02) ** (years - sat_year))  # 2%/yr post-saturation

        return E_AI

    # ─── Mechanism 4: Digital Efficiency Multiplier ─────────────────────────

    def digital_efficiency(self) -> Dict[str, np.ndarray]:
        """
        Sectoral digital efficiency multipliers (gross, before rebound).

        Returns dict with keys: 'aggregate', 'buildings', 'industry',
        'transport', 'other'.

        Each value is a fraction [0, phi_D_max] representing the efficiency
        improvement at each time period.

        Calibrated to IEA (2022):
          - Buildings: 10-20% via smart HVAC, building energy management systems
          - Industry: 5-15% via digital twins, process optimization
          - Transport: 10-15% via route optimization, EV smart charging
        """
        p = self.p
        years = p.years
        adoption = self.scurve(years, p.dig_adoption_mid, p.dig_adoption_k, p.dig_saturation_max)

        aggregate = p.phi_D_max * adoption

        return {
            'aggregate': aggregate,
            'buildings': aggregate * p.phi_buildings / (p.phi_buildings + p.phi_industry + p.phi_transport + p.phi_other) * p.phi_D_max * adoption / aggregate.clip(1e-9),
            'industry': p.phi_D_max * p.phi_industry * adoption,
            'transport': p.phi_D_max * p.phi_transport * adoption,
            'other': p.phi_D_max * p.phi_other * adoption,
        }

    # ─── Mechanism 5: Rebound Effect ───────────────────────────────────────

    def net_efficiency_multiplier(
        self,
        gross_efficiency: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        """
        Net energy efficiency multiplier after rebound.

        φ_net(t) = 1 - eff(t) · (1 - r_total)

        where r_total = rebound_direct + rebound_indirect.

        A multiplier of φ_net = 0.75 means energy demand is 75% of baseline
        (25% reduction, net of rebound).

        Empirical constraint (Lange et al. 2020): macro-level data suggests
        r_total approaches 1.0 (near full rebound historically). Modeled range:
        r_total ∈ [0.15, 1.0].

        Returns array where values < 1 indicate energy demand reduction.
        """
        p = self.p
        if gross_efficiency is None:
            gross_efficiency = self.digital_efficiency()['aggregate']

        net_savings = gross_efficiency * (1 - p.rebound_total)
        return 1.0 - net_savings

    # ─── Mechanism 6: Smart Grid Demand Flexibility ─────────────────────────

    def smart_grid_flexibility(self) -> np.ndarray:
        """
        Fraction of peak electricity demand made flexible by smart grid.

        f_SG(t) = f_SG_max · N_SG(t)

        where N_SG follows a logistic adoption curve.

        Interpretation: if f_SG = 0.15, then 15% of peak demand can be
        shifted in time (demand response). This:
        - Reduces required peaking capacity
        - Enables higher renewable share without storage
        - Reduces curtailment

        IAM integration: in MESSAGEix, increase the 'demand flexibility'
        parameter on the electricity supply node by f_SG(t).
        In GCAM, reduce the effective capacity factor requirement for
        baseload generation.

        Source: Palensky & Dietrich (2011) — 10-15% of peak; IEA (2022).
        """
        p = self.p
        years = p.years
        return self.scurve(years, p.SG_adoption_mid, p.SG_adoption_k, p.f_SG_max)

    # ─── Mechanism 7: Digital Twin Process Efficiency ───────────────────────

    def digital_twin_efficiency(self) -> np.ndarray:
        """
        Industrial process efficiency improvement from digital twins.

        Applied specifically to industrial sector energy demand.
        Additive with general digital efficiency (different mechanism).

        φ_DT(t) = φ_DT_max · N_DT(t)

        Source: Grieves & Vickers (2017); sector-specific pilot studies
        suggesting 5-15% energy reduction in industrial processes.
        Conservative central estimate: 8% at full adoption.
        """
        p = self.p
        years = p.years
        return self.scurve(years, p.DT_adoption_mid, p.DT_adoption_k, p.phi_DT_max)

    # ─── Mechanism 8: Diffusion Curve ───────────────────────────────────────

    def adoption_curve(self, tech: str = 'general') -> np.ndarray:
        """
        Technology adoption S-curve for specified technology.

        tech options: 'general', 'smart_grid', 'digital_twin', 'ai'
        """
        p = self.p
        years = p.years
        configs = {
            'general': (p.dig_adoption_mid, p.dig_adoption_k, p.dig_saturation_max),
            'smart_grid': (p.SG_adoption_mid, p.SG_adoption_k, 1.0),
            'digital_twin': (p.DT_adoption_mid, p.DT_adoption_k, 1.0),
            'ai': (2030, 0.25, 1.0),  # faster AI adoption
        }
        mid, k, cap = configs.get(tech, configs['general'])
        return self.scurve(years, mid, k, cap)

    # ─── Compute All Time Series ─────────────────────────────────────────────

    def compute_all(self) -> Dict[str, np.ndarray]:
        """
        Compute all mechanism time series.

        Returns dict with all digitalization effects, ready for IAM integration.

        Keys
        ----
        years            : time array
        KD               : digital capital stock [trillion $]
        E_ICT            : ICT energy demand [GtCO2/period]
        E_AI             : AI energy demand [GtCO2/period]
        E_overhead       : total ICT + AI overhead [GtCO2/period]
        phi_gross        : gross digital efficiency (fraction of baseline energy)
        phi_net          : net efficiency multiplier (1 = no change; <1 = savings)
        phi_buildings    : building sector efficiency
        phi_industry     : industrial sector efficiency
        phi_transport    : transport sector efficiency
        f_SG             : smart grid demand flexibility fraction
        phi_DT           : digital twin efficiency (industrial)
        adoption         : general digitalization adoption curve
        rebound_total    : total rebound fraction (scalar, scenario-dependent)
        """
        p = self.p
        KD = self.digital_capital()
        E_ICT = self.ict_energy_demand(KD)
        E_AI = self.ai_energy_demand()
        eff = self.digital_efficiency()
        phi_net = self.net_efficiency_multiplier(eff['aggregate'])
        f_SG = self.smart_grid_flexibility()
        phi_DT = self.digital_twin_efficiency()
        adoption = self.adoption_curve('general')

        self._ts = {
            'years': p.years,
            'KD': KD,
            'E_ICT': E_ICT,
            'E_AI': E_AI,
            'E_overhead': E_ICT + E_AI,
            'phi_gross': eff['aggregate'],
            'phi_net': phi_net,
            'phi_buildings': eff['buildings'],
            'phi_industry': eff['industry'],
            'phi_transport': eff['transport'],
            'f_SG': f_SG,
            'phi_DT': phi_DT,
            'adoption': adoption,
            'rebound_total': p.rebound_total,
            'scenario': self.scenario_name,
        }
        return self._ts

    def summary_table(self) -> str:
        """Print summary of key metrics at 2030, 2050, 2075, 2100."""
        if self._ts is None:
            self.compute_all()
        ts = self._ts
        years_check = [2030, 2050, 2075, 2100]
        years_arr = ts['years']

        lines = [f"\n{'='*65}",
                 f"DigMod Summary: {self.scenario_name}",
                 f"Rebound total: {ts['rebound_total']:.0%}",
                 f"{'='*65}",
                 f"{'Year':>6} {'KD(T$)':>8} {'E_ICT':>7} {'E_AI':>7} {'phi_net':>8} {'f_SG':>7} {'Adoption':>9}"]
        lines.append("-" * 65)
        for yr in years_check:
            idx = np.argmin(np.abs(years_arr - yr))
            lines.append(
                f"{yr:>6} {ts['KD'][idx]:>8.1f} {ts['E_ICT'][idx]:>7.3f} {ts['E_AI'][idx]:>7.3f} "
                f"{ts['phi_net'][idx]:>8.3f} {ts['f_SG'][idx]:>7.3f} {ts['adoption'][idx]:>9.3f}"
            )
        lines.append("=" * 65)
        return "\n".join(lines)

    def dice_integration_params(
        self,
        dice_sigma: np.ndarray,
        dice_A: np.ndarray,
        dice_K: np.ndarray,
        alpha_D: float = 0.15,
        phi_D_tfp: float = 0.5,
    ) -> Dict[str, np.ndarray]:
        """
        Convert DigMod outputs to DICE-compatible parameter modifications.

        Parameters
        ----------
        dice_sigma : baseline emissions intensity path [T,]
        dice_A : baseline TFP path [T,]
        dice_K : baseline capital path [T,]
        alpha_D : TFP sensitivity to digital capital ratio
        phi_D_tfp : diminishing returns exponent on TFP boost

        Returns
        -------
        dict with sigma_digital, A_digital, E_overhead (trimmed to min(T_dice, T_digmod))
        """
        if self._ts is None:
            self.compute_all()
        ts = self._ts
        T_mod = min(len(dice_sigma), len(ts['years']))

        KD = ts['KD'][:T_mod]
        K = dice_K[:T_mod]

        # TFP boost from digital capital
        ratio = np.clip(KD / np.maximum(K, 1e-6), 0, 1)
        tfp_mult = 1.0 + alpha_D * ratio ** phi_D_tfp
        A_digital = dice_A[:T_mod] * tfp_mult

        # Sigma modification from efficiency (net of rebound)
        sigma_digital = dice_sigma[:T_mod] * ts['phi_net'][:T_mod]

        return {
            'sigma_digital': sigma_digital,
            'A_digital': A_digital,
            'E_overhead': ts['E_overhead'][:T_mod],
            'f_SG': ts['f_SG'][:T_mod],
            'phi_net': ts['phi_net'][:T_mod],
            'TFP_multiplier': tfp_mult,
        }


# ---------------------------------------------------------------------------
# Scenario Factory
# ---------------------------------------------------------------------------

def build_scenario_library(
    base_year: int = 2020,
    end_year: int = 2100,
    tstep: float = 5.0,
) -> Dict[str, DigitalizationModule]:
    """
    Build all named scenarios and return as a dict.

    Returns
    -------
    dict of {scenario_name: DigitalizationModule}
    """
    library = {}
    for scen_name in SCENARIO_PRESETS:
        p = DigModParameters()
        p.base_year = base_year
        p.end_year = end_year
        p.tstep = tstep
        library[scen_name] = DigitalizationModule(params=p, scenario=scen_name)
    return library


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_against_literature(dm: DigitalizationModule) -> List[str]:
    """
    Check DigMod outputs against empirical constraints from literature.

    Returns list of warnings where outputs fall outside literature ranges.
    """
    if dm._ts is None:
        dm.compute_all()
    ts = dm._ts
    warnings_list = []
    p = dm.p

    # Malmodin & Lundén (2018): ICT ~1,100 TWh ≈ 0.4-0.5 GtCO2/yr in 2015
    # Our base: E_ICT(2020) ~ epsilon_ICT * KD0
    E_ICT_2020 = p.epsilon_ICT * p.KD0
    if not (0.2 <= E_ICT_2020 <= 2.0):
        warnings_list.append(
            f"E_ICT(base) = {E_ICT_2020:.2f} outside expected range 0.2-2.0 GtCO2/period. "
            f"Ref: Malmodin & Lundén (2018) ≈ 0.4-0.5 GtCO2/yr × tstep."
        )

    # Sorrell (2007): rebound 20-60% for most interventions
    r = p.rebound_total
    if r > 0.8:
        warnings_list.append(
            f"Rebound = {r:.0%} is above 80%. This approaches Jevons/takeback territory. "
            f"Empirical range: 20-60% (Sorrell 2007). Flag in manuscript."
        )

    # IEA (2022): max sectoral efficiency 10-20% by 2040
    phi_2040_idx = np.argmin(np.abs(ts['years'] - 2040))
    phi_2040 = ts['phi_gross'][phi_2040_idx]
    if phi_2040 > 0.35:
        warnings_list.append(
            f"phi_gross(2040) = {phi_2040:.0%} exceeds IEA (2022) upper bound of ~20-25% "
            f"by 2040. Consider capping or flagging as optimistic scenario."
        )

    if not warnings_list:
        warnings_list.append("All outputs within empirical literature ranges.")

    return warnings_list


if __name__ == '__main__':
    print("=" * 70)
    print("Generalized Digitalization Module — Scenario Validation")
    print("=" * 70)

    # Build all scenarios
    library = build_scenario_library()
    print(f"\nBuilt {len(library)} scenarios:")
    for name, dm in library.items():
        ts = dm.compute_all()
        label = SCENARIO_PRESETS[name]['label']
        E_OH_2050 = ts['E_overhead'][6]  # period 6 = 2050
        phi_2050 = ts['phi_net'][6]
        print(f"  {name:<30} E_overhead(2050)={E_OH_2050:.3f} GtCO2 | phi_net(2050)={phi_2050:.3f}")

    # Detailed print for primary scenario
    print("\n--- Primary scenario: green_digitalization ---")
    dm_green = library['green_digitalization']
    print(dm_green.summary_table())

    # Validate
    print("\n--- Literature validation checks ---")
    for name, dm in library.items():
        checks = validate_against_literature(dm)
        warnings_found = [c for c in checks if 'outside' in c or 'exceeds' in c or 'above' in c]
        if warnings_found:
            print(f"  {name}: {warnings_found[0]}")
        else:
            print(f"  {name}: OK")

# DigMod Architecture

**DigMod** is a four-channel endogenous digitalization module. It wraps around an existing IAM and modifies four model components to capture AI and ICT dynamics.

---

## Module Overview

```
DigMod
├── Channel 1: TFP Enhancement      A_dig = A_base × (1 + α_D × min(KD/K, 1)^φ_D)
├── Channel 2: Energy Efficiency     σ_dig = σ_base × (1 − β_D × η_eff × (1−r))
├── Channel 3: ICT Energy Overhead   E_ICT = ε_D × KD
└── Channel 4: Rebound (Jevons)      r ∈ [0, 2] — scanned parameter
```

---

## Channel 1 — TFP Enhancement

Digitalization raises total factor productivity:

```
A_dig(t) = A_base(t) × (1 + α_D × min(KD(t)/K(t), 1)^φ_D)
```

| Parameter | Value | Description |
|-----------|-------|-------------|
| α_D | 0.15 | TFP amplification at full digital saturation |
| φ_D | 0.5 | Curvature of TFP-KD relationship |

The saturation cap `min(KD/K, 1)` prevents unbounded TFP growth from digital capital accumulation.

---

## Channel 2 — Energy Efficiency

Digitalization reduces the emission intensity of output:

```
σ_dig(t) = σ_base(t) × (1 − β_D × η_eff × (1 − r))
```

where `η_eff = min(η_max × KD(t)/K(t), η_max)` is the realized efficiency gain.

| Parameter | Value | Description |
|-----------|-------|-------------|
| β_D | 0.3 | Efficiency sensitivity to digitalization |
| η_max | 0.25 | Maximum attainable efficiency gain |
| r | [0, 2] | Jevons rebound elasticity (scanned) |

**Critical observation:** When r > 1, the efficiency term reverses sign, increasing σ_dig above σ_base — this is the Jevons backfire condition.

---

## Channel 3 — ICT Energy Overhead

Digital infrastructure consumes additional energy:

```
E_ICT(t) = ε_D × KD(t)
```

| Parameter | Value | Description |
|-----------|-------|-------------|
| ε_D | 0.05 | ICT energy intensity (GtCO₂ per trillion USD digital capital) |

This term ensures that AI infrastructure has a direct energy cost, counteracting the efficiency gains.

---

## Channel 4 — Rebound (Jevons Parameter)

The rebound elasticity r is the central scanned parameter:

| r range | Interpretation | Climate outcome |
|---------|---------------|----------------|
| r = 0 | No rebound; full efficiency gains realized | Maximum cooling |
| 0 < r < 1 | Partial rebound; net efficiency gains | Net cooling |
| r = r* = 0.82 | Jevons threshold; exactly offsetting | Neutral (net zero ΔT) |
| r > 0.82 | Jevons backfire; efficiency gains exceed rebound | Net warming |
| r = 2 | Double backfire; consumption doubles | Strong net warming |

---

## Digital Capital Trajectory

```
KD[t+1] = (1 − δ_D)^Δt × KD[t] + g_KD × Δt × KD[t]
```

| Parameter | Value | Description |
|-----------|-------|-------------|
| δ_D | 0.15 | Digital capital depreciation rate (per year) |
| g_KD | 0.08 | Digital capital growth rate (per year) |
| KD(0) | 0.01 × K(0) | Initial digital capital (1% of physical) |
| Δt | 5 years | DICE time step |

This formulation tracks a discrete KD stock rather than a logistic saturation curve, ensuring compatibility with DICE's existing capital framework.

---

## SCC Computation Method

SCC is computed via the marginal abatement cost (MAC) method:

```
SCC = pback(t) × μ*(t)^(θ₂ − 1)
```

where:
- `pback(t)` = backstop cost path
- `μ*(t)` = optimal abatement fraction (from L-BFGS-B optimisation)
- `θ₂` = abatement cost exponent (= 2.6 in DICE 2019)

**Asymmetry mechanism (SCC paradox source):** Abatement cost coefficients use `theta1_base` (anchored to σ_base), while actual emissions use `σ_dig`. TFP raises Q → more baseline emissions → higher SCC signal via abatement cost, even though efficiency reduces actual temperatures.

---

## Optimal Abatement Solver

Uses L-BFGS-B with multi-start:

```python
n_starts = 5
rng = numpy.random.default_rng(42)
bounds = Bounds(0, 1.2)
options = {"ftol": 1e-12, "gtol": 1e-8, "maxiter": 2000}
```

---

## IAM-Specific Implementations

| IAM | DigMod implementation | Key mechanism |
|-----|-----------------------|---------------|
| DICE | KD-stock trajectory; 4-channel module in `dice_base.py` | Continuous Ramsey optimisation |
| MESSAGEix | AEEI override: `ε_new = ε_base × (1−η)` for positive AEEI | LP dispatch; country-level |
| GCAM | AEEI override via XML config; isolated-DB protocol | Technology competition via Logit |

---

## Cross-IAM Comparison

At η = 0.35 (efficiency fraction parameter):

| Model | r value | Sector | Note |
|-------|---------|--------|------|
| GCAM (all) | −0.055 | Economy-wide | Super-efficiency (Logit deploys renewables) |
| GCAM (elec) | 0.271 | Electricity only | Partial rebound |
| MESSAGEix | ~1.0 | Economy-wide | Upper bound: TFP raises consumption |
| DICE r* | 0.82 | Economy-wide | Threshold |

**Cross-IAM bracket:** [−0.055, 1.0] at η=0.35 — structural finding, not uncertainty interval.

"""
GCAM v9.1 Automation Framework
Phase Ω — Workstream B (GCAM NOW ACTIVE)
Verified installation: C:/gcam-v9.1-Windows-Release-Package/
All paths, versions, and compatibility notes from verified skill (2026-06-29).

Usage:
  python 03_model_environment/GCAM/gcam_automation.py --verify
  python 03_model_environment/GCAM/gcam_automation.py --run baseline
  python 03_model_environment/GCAM/gcam_automation.py --compare baseline digits_central
  python 03_model_environment/GCAM/gcam_automation.py --full-pipeline
"""

import os
import sys
import json
import subprocess
import argparse
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

try:
    import pandas as pd
    import numpy as np
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

# ── Verified paths (GCAM v9.1 on this system) ──────────────────────────────
GCAM_ROOT = Path("C:/gcam-v9.1-Windows-Release-Package")
GCAM_EXE  = GCAM_ROOT / "exe" / "gcam.exe"
QUERY_XML = GCAM_ROOT / "output" / "queries" / "Main_queries.xml"
DB_DIR    = GCAM_ROOT / "output"
DB_NAME   = "database_basexdb"

JAVA_HOME = Path("C:/Program Files/Eclipse Adoptium/jdk-25.0.3.9-hotspot")

# Rscript: try PATH first, fall back to known Windows location
_R_PATH_CANDIDATES = [
    "Rscript",
    "C:/Program Files/R/R-4.6.0/bin/Rscript.exe",
    "C:/Program Files/R/R-4.6.0/bin/x64/Rscript.exe",
]
R_SCRIPT = next(
    (r for r in _R_PATH_CANDIDATES
     if subprocess.run(["cmd", "/c", r, "--version"],
                       capture_output=True).returncode == 0),
    "Rscript"
)

PROJECT_DIR = Path(".")
SCENARIOS_DIR  = Path("03_model_environment/GCAM/scenarios")
RESULTS_DIR    = Path("04_experiments/results/gcam")
SESSION_R      = Path("03_model_environment/GCAM/gcam_session.R")
BIAS_R         = Path("03_model_environment/GCAM/compute_dispatch_bias_gcam.R")

# ── Scenario matrix ──────────────────────────────────────────────────────────
SCENARIO_CONFIGS = {
    "baseline": {
        "config_file": "configuration.xml",
        "alpha_D": 0.0,
        "eta_eff": 0.0,
        "sectors": [],
        "description": "GCAM 9.1 reference/baseline (SSP2-equivalent)",
    },
    "digits_central": {
        "config_file": "configuration_digits_central.xml",
        "alpha_D": 0.15,
        "eta_eff": 0.35,
        "sectors": ["electricity", "industry", "buildings", "transport"],
        "description": "AI digitalization alpha=0.15, eta=0.35, all sectors",
    },
    "digits_high": {
        "config_file": "configuration_digits_high.xml",
        "alpha_D": 0.25,
        "eta_eff": 0.35,
        "sectors": ["electricity", "industry", "buildings", "transport"],
        "description": "High AI digitalization alpha=0.25, eta=0.35",
    },
    "digits_elec_only": {
        "config_file": "configuration_digits_elec.xml",
        "alpha_D": 0.15,
        "eta_eff": 0.35,
        "sectors": ["electricity"],
        "description": "Digitalization electricity sector only",
    },
}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)


def verify_environment() -> bool:
    """Check GCAM v9.1 environment on this system."""
    checks = []

    # GCAM executable
    gcam_ok = GCAM_EXE.exists()
    checks.append(("gcam.exe (v9.1)", gcam_ok, str(GCAM_EXE) if gcam_ok else f"NOT FOUND at {GCAM_EXE}"))

    # Java 25
    java_exe = JAVA_HOME / "bin" / "java.exe"
    java_ok = java_exe.exists()
    checks.append(("Java 25 (Temurin)", java_ok, str(java_exe) if java_ok else f"NOT FOUND at {java_exe}"))

    # Rscript (use resolved R_SCRIPT path)
    try:
        r_result = subprocess.run([R_SCRIPT, "--version"], capture_output=True, text=True)
        r_ok = r_result.returncode == 0
        ver = r_result.stdout.strip() or r_result.stderr.strip()
    except FileNotFoundError:
        r_ok = False
        ver = "NOT FOUND"
    checks.append(("R (4.6.0)", r_ok, f"{R_SCRIPT}: {ver[:40]}" if r_ok else f"NOT FOUND — tried {R_SCRIPT}"))

    # GCAM output database (baseline already run)
    db_ok = (DB_DIR / DB_NAME).exists()
    checks.append(("database_basexdb", db_ok, "present" if db_ok else "NOT FOUND — run baseline first"))

    # Query XML
    q_ok = QUERY_XML.exists()
    checks.append(("Main_queries.xml", q_ok, "present" if q_ok else f"NOT FOUND at {QUERY_XML}"))

    # gcam_session.R
    session_ok = SESSION_R.exists()
    checks.append(("gcam_session.R", session_ok, "present" if session_ok else f"NOT FOUND at {SESSION_R}"))

    print("\nGCAM v9.1 Environment Check:")
    all_ok = True
    for name, status, detail in checks:
        mark = "OK" if status else "FAIL"
        print(f"  [{mark}] {name:30s}: {detail}")
        if not status:
            all_ok = False

    if all_ok:
        print("\nAll checks passed. GCAM v9.1 environment ready.")
    else:
        print("\nSome checks failed. See GCAM_ENVIRONMENT.md to resolve.")
    return all_ok


def run_scenario(scenario_name: str, timeout_minutes: int = 90) -> dict:
    """Run a GCAM scenario. Baseline uses existing configuration.xml."""
    cfg = SCENARIO_CONFIGS.get(scenario_name)
    if cfg is None:
        raise ValueError(f"Unknown scenario: {scenario_name}")

    config_file = GCAM_ROOT / "exe" / cfg["config_file"]
    if not config_file.exists():
        if scenario_name == "baseline":
            log.error(f"Baseline config not found at {config_file}")
            log.info("Run from terminal: cd C:/gcam-v9.1-Windows-Release-Package/exe && gcam.exe -C configuration.xml")
            return {"success": False, "error": "config not found"}
        else:
            log.error(f"Config not found: {config_file}")
            log.info(f"Must create scenario-specific config. See GCAM_SCENARIO_TEMPLATE.md")
            return {"success": False, "error": "config not found — scenario XML not yet built"}

    log.info(f"Launching GCAM {scenario_name}")
    log.info(f"  Config: {config_file}")

    env = os.environ.copy()
    env["PATH"] = str(JAVA_HOME / "bin") + ";" + str(JAVA_HOME / "bin" / "server") + ";" + env.get("PATH", "")

    start = datetime.now()
    result = subprocess.run(
        [str(GCAM_EXE), "-C", cfg["config_file"], "-Llog_conf.xml"],
        capture_output=True, text=True,
        timeout=timeout_minutes * 60,
        cwd=str(GCAM_ROOT / "exe"),
        env=env
    )
    elapsed = (datetime.now() - start).total_seconds()

    success = result.returncode == 0 and "Model exiting successfully" in result.stdout
    outcome = {
        "scenario": scenario_name,
        "start_time": start.isoformat(),
        "elapsed_seconds": elapsed,
        "returncode": result.returncode,
        "success": success,
        "gcam_exiting": "Model exiting successfully" in result.stdout,
        "periods_solved": result.stdout.count("Model solved normally"),
        "stdout_tail": result.stdout[-2000:],
    }

    if success:
        log.info(f"GCAM SUCCESS — {outcome['periods_solved']}/21 periods in {elapsed:.0f}s")
    else:
        log.error(f"GCAM FAILED (rc={result.returncode}) after {elapsed:.0f}s")
        log.error(result.stdout[-500:])

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = RESULTS_DIR / f"{scenario_name}_run_log.json"
    with open(log_path, "w") as f:
        json.dump(outcome, f, indent=2)

    return outcome


def extract_results(scenario_name: str) -> dict:
    """
    Extract GCAM results using the verified R session script.
    Runs gcam_session.R via Rscript (handles Java PATH and rgcam patch automatically).
    """
    log.info(f"Extracting results for: {scenario_name}")

    r_script = f"""
source('{SESSION_R.as_posix()}')
# Results already saved in gcam_session.R
cat("Extraction complete.\\n")
"""
    tmp_r = Path(RESULTS_DIR) / f"extract_{scenario_name}.R"
    tmp_r.parent.mkdir(parents=True, exist_ok=True)
    tmp_r.write_text(r_script)

    result = subprocess.run(
        [R_SCRIPT, str(tmp_r)],
        capture_output=True, text=True, timeout=300
    )
    success = result.returncode == 0
    log.info(f"  Extract: {'OK' if success else 'FAILED'}")
    if not success:
        log.error(result.stderr[-500:])

    return {"success": success, "output": result.stdout[-500:]}


def run_bias_analysis() -> dict:
    """Run compute_dispatch_bias_gcam.R to compute Theory B EF_avg proxy."""
    log.info("Computing GCAM dispatch bias proxy (EF_avg; Theory B comparison)")

    r_script = f"""
source('{SESSION_R.as_posix()}')
source('{BIAS_R.as_posix()}')
"""
    tmp_r = RESULTS_DIR / "run_bias_analysis.R"
    tmp_r.parent.mkdir(parents=True, exist_ok=True)
    tmp_r.write_text(r_script)

    result = subprocess.run(
        [R_SCRIPT, str(tmp_r)],
        capture_output=True, text=True, timeout=300
    )
    success = result.returncode == 0
    log.info(f"  Bias analysis: {'OK' if success else 'FAILED'}")
    return {"success": success, "output": result.stdout}


def compare_scenarios(baseline_name: str = "baseline",
                      scenario_name: str = "digits_central") -> dict:
    """Load CSV results from both scenarios and compute Theory A rebound."""
    if not HAS_PANDAS:
        return {"error": "pandas required — pip install pandas"}

    base_energy = RESULTS_DIR / f"gcam_ref_final_energy.csv"
    scen_energy = RESULTS_DIR / f"gcam_{scenario_name}_final_energy.csv"

    if not base_energy.exists() or not scen_energy.exists():
        return {"status": "CSVs not found — run extract_results() first"}

    baseline = pd.read_csv(base_energy)
    scenario = pd.read_csv(scen_energy)
    eta_eff = SCENARIO_CONFIGS.get(scenario_name, {}).get("eta_eff", 0.35)

    merged = baseline.merge(scenario, on=["region", "year"], suffixes=("_base", "_scen"))
    merged["eff_saving"] = merged["value_base"] * eta_eff
    merged["actual_change"] = merged["value_scen"] - merged["value_base"]
    merged["r_gcam"] = 1.0 - (merged["eff_saving"] + merged["actual_change"]) / merged["eff_saving"]

    by_year = merged.groupby("year").agg(
        e_base=("value_base", "sum"),
        e_scen=("value_scen", "sum"),
        eff_saving=("eff_saving", "sum"),
        actual_change=("actual_change", "sum"),
    ).reset_index()
    by_year["r_gcam"] = 1.0 - (by_year["eff_saving"] + by_year["actual_change"]) / by_year["eff_saving"]
    by_year["warming"] = by_year["r_gcam"] > 0.70

    result = {
        "r_gcam_mean_2030_2050": float(
            by_year[by_year["year"].between(2030, 2050)]["r_gcam"].mean()
        ),
        "r_star": 0.70,
        "theory_a_gcam_warming": bool(by_year["warming"].mean() > 0.5),
        "by_year": by_year.to_dict(orient="records"),
    }

    out_path = RESULTS_DIR / f"comparison_{baseline_name}_vs_{scenario_name}.json"
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)
    log.info(f"Comparison saved: {out_path}")
    log.info(f"GCAM Theory A: {'warming' if result['theory_a_gcam_warming'] else 'cooling'} "
             f"(mean r_gcam = {result['r_gcam_mean_2030_2050']:.3f}, r* = 0.70)")

    return result


def full_pipeline():
    """Run available scenarios and generate all analyses."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    if not verify_environment():
        print("Aborting — environment check failed.")
        return

    # Baseline is already run (verified). Extract results.
    print("\n[1/4] Extracting baseline results...")
    extract_results("baseline")

    # Bias analysis (Theory B EF_avg proxy)
    print("\n[2/4] Theory B bias proxy...")
    run_bias_analysis()

    # digits_central (if config exists)
    digits_config = GCAM_ROOT / "exe" / "configuration_digits_central.xml"
    if digits_config.exists():
        print("\n[3/4] Running digits_central scenario...")
        result = run_scenario("digits_central")
        if result["success"]:
            extract_results("digits_central")
            compare_scenarios("baseline", "digits_central")
    else:
        print("\n[3/4] digits_central config not yet built (see GCAM_SCENARIO_TEMPLATE.md)")

    print("\n[4/4] Done. Results in:", RESULTS_DIR)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="GCAM v9.1 Automation")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--run", metavar="SCENARIO")
    parser.add_argument("--extract", metavar="SCENARIO")
    parser.add_argument("--bias", action="store_true", help="Run Theory B EF_avg analysis")
    parser.add_argument("--compare", nargs=2, metavar=("BASE", "SCEN"))
    parser.add_argument("--full-pipeline", action="store_true")
    parser.add_argument("--list", action="store_true")

    args = parser.parse_args()

    if args.verify:
        verify_environment()
    elif args.list:
        for name, cfg in SCENARIO_CONFIGS.items():
            print(f"  {name:30s}: {cfg['description']}")
    elif args.run:
        run_scenario(args.run)
    elif args.extract:
        extract_results(args.extract)
    elif args.bias:
        run_bias_analysis()
    elif args.compare:
        compare_scenarios(args.compare[0], args.compare[1])
    elif args.full_pipeline:
        full_pipeline()
    else:
        parser.print_help()

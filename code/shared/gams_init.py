"""
GAMS/GAMSPy initialization module.
Import this BEFORE importing gamspy in any script.

Usage:
    from gams_init import setup_gams
    setup_gams()
    import gamspy as gp
"""
import os
import sys

GAMSPY_BASE = r"C:\Users\soura\AppData\Local\Python\pythoncore-3.11-64\Lib\site-packages\gamspy_base"
GAMS_EXE = os.path.join(GAMSPY_BASE, "gams.exe")


def setup_gams(gams_base: str = GAMSPY_BASE) -> str:
    """
    Configure GAMS environment for the current process.
    Must be called before importing gamspy.

    Returns the GAMS system directory.
    """
    if not os.path.exists(os.path.join(gams_base, "gams.exe")):
        raise FileNotFoundError(f"gams.exe not found in {gams_base}. Is GAMSPy installed?")

    # Python 3.8+ DLL search path — critical for Windows DLL loading
    os.add_dll_directory(gams_base)

    # Also set PATH for subprocess-based GAMS calls
    if gams_base not in os.environ.get("PATH", ""):
        os.environ["PATH"] = gams_base + os.pathsep + os.environ.get("PATH", "")

    # Set GAMS_SYSDIR so ixmp/MESSAGEix can find GAMS
    os.environ["GAMS_SYSDIR"] = gams_base

    # For MESSAGEix/ixmp compatibility (older GAMS API uses GAMS_DIR)
    os.environ["GAMS_DIR"] = gams_base

    return gams_base


def get_gams_version() -> str:
    """Return installed GAMS version string."""
    import subprocess
    result = subprocess.run(
        [GAMS_EXE, "?"],
        capture_output=True, text=True, timeout=10
    )
    for line in result.stdout.split("\n") + result.stderr.split("\n"):
        if "GAMS" in line and ("Release" in line or "version" in line.lower()):
            return line.strip()
    return "GAMS version unknown"


if __name__ == "__main__":
    sd = setup_gams()
    print(f"GAMS initialized: {sd}")
    print(get_gams_version())

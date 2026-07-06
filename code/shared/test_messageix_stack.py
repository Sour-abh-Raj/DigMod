"""
MESSAGEix verification test — confirms the full software stack is working:
  ixmp 3.11.1 + ixmp4 0.12.0 + message_ix 3.11.1 + GAMSPy 1.24.2 + pandas 3.0
"""
import os, warnings
warnings.filterwarnings('ignore')
from pathlib import Path

# DLL setup must come first
gams_base = r'C:\Users\soura\AppData\Local\Python\pythoncore-3.11-64\Lib\site-packages\gamspy_base'
os.add_dll_directory(gams_base)
os.environ['IXMP_GAMS_PATH'] = gams_base
if gams_base not in os.environ.get('PATH', ''):
    os.environ['PATH'] = gams_base + os.pathsep + os.environ.get('PATH', '')

import ixmp
import message_ix

print("=" * 60)
print("MESSAGEix Stack Verification")
print("=" * 60)
print(f"  ixmp:        {ixmp.__version__}")
print(f"  message_ix:  {message_ix.__version__}")
import gamspy
print(f"  gamspy:      {gamspy.__version__}")
import pandas as pd
print(f"  pandas:      {pd.__version__}")

db_path = Path.home() / ".local" / "share" / "ixmp4" / "databases" / "messageix_verify.sqlite"
db_path.parent.mkdir(parents=True, exist_ok=True)
if db_path.exists(): db_path.unlink()

try:
    import ixmp4.conf
    try: ixmp4.conf.settings.toml.remove_platform("messageix_verify")
    except: pass
except: pass

# [1] Create platform
print("\n[1] Creating SQLite platform...")
ixmp.config.add_platform('messageix_verify', 'ixmp4', ixmp4_name='messageix_verify',
                          dsn=f"sqlite:///{db_path}")
mp = ixmp.Platform(name='messageix_verify', backend='ixmp4')
print("    OK")

# [2] Create scenario (MESSAGE scheme — initializes all MESSAGEix sets/params)
print("[2] Creating MESSAGEix scenario (MESSAGE scheme)...")
scen = message_ix.Scenario(mp, model='Westeros', scenario='baseline',
                            version='new', scheme='MESSAGE', annotation='verify')
print(f"    OK: '{scen.model}' / '{scen.scenario}' v{scen.version}")

# [3] Verify indexsets were initialized
print("[3] Checking initialized sets...")
run = mp._backend.index[scen]
isets = [i.name for i in run.optimization.indexsets.list()]
print(f"    {len(isets)} indexsets: {sorted(isets)[:8]}...")
assert 'node' in isets, "Expected 'node' in indexsets"
assert 'technology' in isets
assert 'year' in isets

# [4] Add scalar sets
print("[4] Adding scalar sets (node, technology, year)...")
scen.check_out()
scen.add_set('technology', 'coal_ppl')
scen.add_set('technology', 'wind_ppl')
scen.add_set('year', 700)
scen.add_set('year', 710)
scen.add_set('node', 'Westeros')
scen.commit(comment='Added basic sets')
print("    OK")

# [5] Read back
print("[5] Reading back set data...")
run = mp._backend.index[scen]
node_iset = run.optimization.indexsets.get(name='node')
year_iset = run.optimization.indexsets.get(name='year')
tech_iset = run.optimization.indexsets.get(name='technology')
print(f"    node data: {node_iset.data}")
print(f"    year data: {year_iset.data}")
print(f"    technology data: {tech_iset.data}")
assert 'Westeros' in node_iset.data
assert 'coal_ppl' in tech_iset.data

# [6] GAMS detection
print("[6] Verifying GAMS...")
from ixmp.model.gams import gams_info
gi = gams_info()
print(f"    GAMS {gi.version} at {gi.system_dir}")
assert '54' in gi.version, f"Expected GAMS 54, got {gi.version}"

mp.close_db()
try:
    if db_path.exists(): db_path.unlink()
except PermissionError:
    pass  # SQLite file still locked on Windows; ignore

print()
print("=" * 60)
print("ALL TESTS PASSED")
print("ixmp + message_ix + GAMSPy stack is verified")
print("=" * 60)

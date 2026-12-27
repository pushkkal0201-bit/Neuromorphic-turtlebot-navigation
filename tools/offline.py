"""Run discovery in temporary copies to protect local recordings."""
import shutil, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    folders = sorted(d for d in root.glob('EXP[0-9]*') if d.is_dir())
    if not folders:
        raise SystemExit('No experiments found')
    for d in folders:
        shutil.copytree(d, Path(tmp)/d.name, ignore=shutil.ignore_patterns('__pycache__','results','.venv'))
    for d in folders:
        print(d.name,flush=True)
        subprocess.run([sys.executable,'-Bm','unittest','discover','-v'],cwd=Path(tmp)/d.name,check=True)
    for name in ['028','029']:
        d=Path(tmp)/('EXP'+name)
        subprocess.run([sys.executable,{'028':'wake028.py','029':'course029.py'}[name]],cwd=d,check=True)
        if (d/'reference/summary.csv').read_text()!=(d/'results/summary.csv').read_text():
            raise SystemExit('Reference mismatch '+name)

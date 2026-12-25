"""Run each item folder's tests on its own. Usage: python run_tests.py"""
import subprocess
import sys
from pathlib import Path

failed = []
for folder in sorted(Path(__file__).parent.glob("[0-9][0-9]-*")):
    print(folder.name, flush=True)
    if subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=folder).returncode:
        failed.append(folder.name)
sys.exit(f"failed: {failed}" if failed else 0)

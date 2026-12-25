"""Check that the copies of each shared file match, then test each folder on its own. Usage: python run_tests.py"""
import subprocess
import sys
from pathlib import Path

G2 = Path(__file__).parent
FOLDERS = sorted(G2.glob("[0-9][0-9]-*"))

failed = []
for pattern in ("bug-report-triage/**/*", "catalog/**/*", "agent.py", "api.py"):
    seen = {}
    for folder in FOLDERS:
        for path in folder.glob(pattern):
            if path.is_file() and "__pycache__" not in path.parts:
                name = path.relative_to(folder).as_posix()
                if seen.setdefault(name, path.read_bytes()) != path.read_bytes():
                    failed.append(f"copy of {name} differs in {folder.name}")
for folder in FOLDERS:
    print(folder.name, flush=True)
    if subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=folder).returncode:
        failed.append(folder.name)
sys.exit(f"failed: {failed}" if failed else 0)

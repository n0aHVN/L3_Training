"""Check that the copies of each shared file match, then test each folder on its own. Usage: python run_tests.py"""
import subprocess
import sys
from pathlib import Path

G3 = Path(__file__).parent
FOLDERS = sorted(G3.glob("[0-9][0-9]-*"))
SHARED = ("tools.py", "store.py", "service.py", "data/issues.json", "server.py", "transports.py", ".mcp.json",
          "host.py", "api.py", "claude_api.py")

failed, seen = [], {}
for folder in FOLDERS:
    for name in SHARED:
        path = folder / name
        if path.is_file() and seen.setdefault(name, path.read_bytes()) != path.read_bytes():
            failed.append(f"copy of {name} differs in {folder.name}")
for folder in FOLDERS:
    print(folder.name, flush=True)
    if subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=folder).returncode:
        failed.append(folder.name)
sys.exit(f"failed: {failed}" if failed else 0)

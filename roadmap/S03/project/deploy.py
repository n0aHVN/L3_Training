"""Đưa một phiên bản lên một môi trường.

Cách dùng: python deploy.py <phiên bản> <môi trường>
"""
import json
import sys
from pathlib import Path

version, env = sys.argv[1:]
file = Path(__file__).with_name("servers.json")
servers = json.loads(file.read_text(encoding="utf-8"))
servers[env] = version
file.write_text(json.dumps(servers, indent=2) + "\n", encoding="utf-8")
print(f"DEPLOYED {version} to {env}")

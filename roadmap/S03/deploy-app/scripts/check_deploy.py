"""Kiểm tra một lần deploy có đúng quy định không. Chỉ đọc servers.json, không ghi gì.

Cách dùng: python check_deploy.py <phiên bản> <môi trường>
"""
import json
import re
import sys
from pathlib import Path

ORDER = ["dev", "staging", "production"]


def check(version: str, env: str, servers: dict) -> str:
    if env not in ORDER:
        return f"REFUSED: environment must be one of {ORDER}"
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        return "REFUSED: version must look like 1.2.3"
    if env != "dev":
        previous = ORDER[ORDER.index(env) - 1]
        if servers[previous] != version:
            return f"REFUSED: {version} must run on {previous} first ({previous} has {servers[previous]})"
    return "OK"


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: check_deploy.py <version> <environment>")
    result = check(sys.argv[1], sys.argv[2], json.loads(Path("servers.json").read_text(encoding="utf-8")))
    print(result)
    sys.exit(result != "OK")

"""Three parallel sessions in three git worktrees, merged by one owner, compared with one agent doing all the work."""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from api import model_name
from grade import grade
from session import TASKS

ROOT = Path(__file__).resolve().parent
TRIALS = 3


# Run one git command in a folder and return its output.
def git(folder: Path, *args) -> str:
    done = subprocess.run(["git", "-c", "user.name=coordinator", "-c", "user.email=coordinator@example.invalid",
                           "-c", "core.autocrlf=false", *args], cwd=folder, capture_output=True, text=True,
                          encoding="utf-8")
    if done.returncode:
        raise RuntimeError(f"git {args[0]}: {done.stderr[:300]}")
    return done.stdout


# A new demo repository with one worktree and one branch per session. This repository is never touched.
def make_repo(base: Path, sessions: dict) -> Path:
    main = base / "main"
    shutil.copytree(ROOT / "project", main, ignore=shutil.ignore_patterns("__pycache__"))
    git(main, "init", "-q", "-b", "main")
    git(main, "add", ".")
    git(main, "commit", "-q", "-m", "Start: price.py, STYLE.md, shared test")
    for name in sessions:
        git(main, "worktree", "add", "-q", "-b", f"session/{name}", str(base / name))
    return main


# Files may have one owner only. Checked before any session starts.
def check_owners(sessions: dict) -> None:
    owned = [TASKS[t]["file"] for tasks in sessions.values() for t in tasks]
    if len(owned) != len(set(owned)):
        raise ValueError("two sessions own the same file")


# Start all sessions at once as separate processes, wait, and commit what each one wrote on its own branch.
def run_sessions(base: Path, sessions: dict, logs: Path) -> float:
    start = time.monotonic()
    running = {n: subprocess.Popen([sys.executable, "-B", str(ROOT / "session.py"), str(base / n),
                                    str(logs / f"{n}.jsonl"), *tasks]) for n, tasks in sessions.items()}
    for process in running.values():
        process.wait(timeout=200)
    seconds = round(time.monotonic() - start, 1)
    for name in sessions:
        git(base / name, "add", ".")
        git(base / name, "commit", "-q", "--allow-empty", "-m", f"{name}: work of this session")
    return seconds


# The integration owner: find collisions first, then merge one branch after another, then run the shared tests.
def integrate(main: Path, sessions: dict) -> dict:
    changed = {n: git(main, "diff", "--name-only", f"main...session/{n}").split() for n in sessions}
    everything = [f for files in changed.values() for f in files]
    collisions = sorted({f for f in everything if everything.count(f) > 1})
    outside = {n: f for n, files in changed.items() for f in files if f not in [TASKS[t]["file"] for t in sessions[n]]}
    if collisions or outside:
        return {"changed": changed, "collisions": collisions, "outside": outside, "merged": False, "shared_tests": False}
    for name in sessions:
        git(main, "merge", "-q", "--no-ff", "-m", f"Merge session/{name}", f"session/{name}")
    tests = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_shared.py"],
                           cwd=main, capture_output=True, timeout=60)
    return {"changed": changed, "collisions": [], "outside": {}, "merged": True, "shared_tests": tests.returncode == 0}


# Git marks its object files read only, which stops a normal delete on Windows.
def remove(folder: Path) -> None:
    def writable(function, path, _):
        os.chmod(path, stat.S_IWRITE)
        function(path)
    shutil.rmtree(folder, onerror=writable)


# One full run: repository, sessions, merge, grade. "keep" also saves the merged files and the branch history.
def one_run(label: str, sessions: dict) -> dict:
    check_owners(sessions)
    base, logs = Path(tempfile.mkdtemp(prefix="m01-")), ROOT / "runs" / label
    shutil.rmtree(logs, ignore_errors=True)
    logs.mkdir(parents=True)
    try:
        main = make_repo(base, sessions)
        seconds = run_sessions(base, sessions, logs)
        merge = integrate(main, sessions)
        files = {p.name: p.read_text(encoding="utf-8") for p in main.iterdir()
                 if p.name in [t["file"] for t in TASKS.values()]}
        for name, content in files.items():
            (logs / f"merged_{name}.txt").write_text(content, encoding="utf-8")
        (logs / "history.txt").write_text(git(main, "log", "--graph", "--oneline", "--all", "--name-only"),
                                          encoding="utf-8")
        stops = {n: json.loads((logs / f"{n}.jsonl").read_text(encoding="utf-8").splitlines()[-1]) for n in sessions}
        board = [{"session": n, "branch": f"session/{n}", "tasks": t, "owns": [TASKS[x]["file"] for x in t],
                  "changed": merge["changed"][n], "status": stops[n].get("status"), "tokens": stops[n].get("tokens")}
                 for n, t in sessions.items()]
        (logs / "board.json").write_text(json.dumps(board, indent=2) + "\n", encoding="utf-8")
        return {"run": label, "quality": grade((main / "price.py").read_text(encoding="utf-8"), files),
                "tokens": sum(b["tokens"] or 0 for b in board), "seconds": seconds, **merge}
    finally:
        remove(base)


# Means and the token multiple from all runs.
def summarize(rows: list) -> dict:
    mean = {}
    for kind in ("parallel", "single"):
        mine = [r for r in rows if r["run"].startswith(kind)]
        mean[kind] = {"quality": round(sum(r["quality"]["total"] for r in mine) / len(mine), 2),
                      "tokens": round(sum(r["tokens"] for r in mine) / len(mine)),
                      "seconds": round(sum(r["seconds"] for r in mine) / len(mine), 1)}
    return {"max_quality": 13, "mean": mean,
            "token_multiple": round(mean["parallel"]["tokens"] / mean["single"]["tokens"], 2), "runs": rows}


# Grade the saved files again without calling the model, after a change in grade.py.
def regrade(rows: list) -> list:
    price = (ROOT / "project" / "price.py").read_text(encoding="utf-8")
    for row in rows:
        saved = {t["file"]: ROOT / "runs" / row["run"] / f"merged_{t['file']}.txt" for t in TASKS.values()}
        row["quality"] = grade(price, {n: p.read_text(encoding="utf-8") for n, p in saved.items() if p.exists()})
    return rows


# Same tasks, same model, three trials each way. --regrade only grades the saved runs again.
def main():
    if "--regrade" in sys.argv:
        old = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
        model, rows = old["model"], regrade(old["runs"])
    else:
        model, rows = model_name(), []
        for trial in range(1, TRIALS + 1):
            rows.append(one_run(f"parallel-{trial}", {n: [n] for n in TASKS}))
            rows.append(one_run(f"single-{trial}", {"single": list(TASKS)}))
    report = {"model": model, **summarize(rows)}
    (ROOT / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for row in rows:
        print(row["run"], row["quality"], row["tokens"], row["seconds"], "shared tests:", row["shared_tests"])
    print(json.dumps({"mean": report["mean"], "token_multiple": report["token_multiple"]}))


if __name__ == "__main__":
    main()

"""One integration owner: find conflicts before merging, decide on evidence, log the decision, run the shared tests."""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from api import make_call, model_name
from workers import propose

ROOT = Path(__file__).resolve().parent


# Run one git command in the demo repository.
def git(repo: Path, *args, check=True) -> subprocess.CompletedProcess:
    done = subprocess.run(["git", "-c", "user.name=integration-owner", "-c", "user.email=owner@example.invalid",
                           "-c", "core.autocrlf=false", *args], cwd=repo, capture_output=True, text=True,
                          encoding="utf-8")
    if check and done.returncode:
        raise RuntimeError(f"git {args[0]}: {done.stderr[:300]}")
    return done


# Run the shared tests in a folder. Returns the names of the failing tests.
def failing(folder: Path) -> list:
    done = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=folder,
                          capture_output=True, text=True, timeout=60)
    return re.findall(r"FAILED \S+::(\w+)", done.stdout) or ([] if done.returncode == 0 else ["tests did not start"])


# Put a proposal on its own branch: the code file, and the unit line of API.md that both workers must edit.
def commit(repo: Path, branch: str, proposal: dict, start: str = "main") -> None:
    git(repo, "checkout", "-q", "-B", branch, start)
    (repo / proposal["file"]).write_text(proposal["code"], encoding="utf-8")
    (repo / "API.md").write_text(f"# Price API\n\nUnit of amount: {proposal['unit']}\n", encoding="utf-8")
    git(repo, "commit", "-qam", f"{branch}: amount in {proposal['unit']}")
    git(repo, "checkout", "-q", "main")


# Look for the three kinds of conflict on a trial branch. Nothing on main changes here.
def find_conflicts(repo: Path, a: dict, b: dict) -> list:
    conflicts = []
    # Factual: the two claims cannot both be true.
    if a["unit"] != b["unit"]:
        conflicts.append({"kind": "factual", "what": f"{a['worker']} says {a['unit']}, {b['worker']} says {b['unit']}"})
    # Textual: git itself cannot merge the two branches.
    git(repo, "checkout", "-q", "-B", "trial", a["worker"])
    if git(repo, "merge", "-q", b["worker"], check=False).returncode:
        files = git(repo, "diff", "--name-only", "--diff-filter=U").stdout.split()
        conflicts.append({"kind": "textual", "what": f"both branches edit the same line of {', '.join(files)}"})
        git(repo, "merge", "--abort")
    # Semantic: the code files do not overlap, so git would accept them, but they do not work together.
    git(repo, "checkout", "-q", b["worker"], "--", b["file"])
    if failed := failing(repo):
        conflicts.append({"kind": "semantic", "what": f"server.py and client.py together fail: {', '.join(failed)}"})
    git(repo, "reset", "-q", "--hard")
    git(repo, "checkout", "-q", "main")
    git(repo, "branch", "-q", "-D", "trial")
    return conflicts


# Decide by evidence: the response recorded from the running service. Never by majority or by tone.
def decide(proposals: list, recorded: dict) -> dict:
    cents = round(float(recorded["request"]["price"]) * 100)
    real = {cents: "cents", cents / 100: "dollars"}.get(recorded["response"]["amount"])
    winners = [p for p in proposals if p["unit"] == real]
    if not winners:
        return {"unit": None, "needs": "a person: no proposal agrees with the recorded response"}
    evidence = [{"worker": p["worker"], "unit": p["unit"], "source": p["source"], "quote": p["quote"]} for p in proposals]
    return {"unit": real, "winner": winners[0]["worker"], "source": winners[0]["source"], "evidence": evidence,
            "reason": f"The recorded response of the running service has amount {recorded['response']['amount']} for "
                      f"{recorded['request']['price']} dollars, so the unit is {real}, as in {winners[0]['source']}."}


# Merge the accepted branches, keep a tag to go back to, and run the shared tests on the result.
def merge(repo: Path, branches: list) -> list:
    git(repo, "tag", "before-merge")
    for branch in branches:
        git(repo, "merge", "-q", "--no-ff", "-m", f"Merge {branch}", branch)
    failed = failing(repo)
    if failed:
        git(repo, "reset", "-q", "--hard", "before-merge")  # rollback
    return failed


# Git marks its object files read only, which stops a normal delete on Windows.
def remove(folder: Path) -> None:
    def writable(function, path, _):
        os.chmod(path, stat.S_IWRITE)
        function(path)
    shutil.rmtree(folder, onerror=writable)


# The whole reconciliation. "ask" returns a worker's proposal, so tests can pass their own.
def reconcile(ask, repo: Path) -> dict:
    shutil.copytree(ROOT / "project", repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "Start")
    # The two workers run at the same time and do not see each other.
    with ThreadPoolExecutor(max_workers=2) as pool:
        proposals = list(pool.map(ask, ("server", "client")))
    report = {"owner": "integration-owner (reconcile.py)", "proposals": proposals}
    if not all(p["ok"] for p in proposals):
        return {**report, "status": "needs a person: a proposal has no usable evidence or code"}
    for p in proposals:
        commit(repo, p["worker"], p)
    report["conflicts"] = find_conflicts(repo, *proposals)
    report["decision"] = decide(proposals, json.loads((repo / "recorded_response.json").read_text(encoding="utf-8")))
    unit = report["decision"]["unit"]
    if not unit:
        return {**report, "status": f"needs {report['decision']['needs']}"}
    # The losing worker gets one more try, with the decision and the winning source, on top of the winner's branch.
    order = sorted(proposals, key=lambda p: p["unit"] != unit)
    commit(repo, order[0]["worker"], order[0])
    for p in order[1:]:
        if p["unit"] != unit:
            p = report["redone"] = ask(p["worker"], report["decision"]["reason"], report["decision"]["source"])
            if not p["ok"] or p["unit"] != unit:
                return {**report, "status": "needs a person: the redone work does not follow the decision"}
        commit(repo, p["worker"], p, start=order[0]["worker"])
    failed = merge(repo, [p["worker"] for p in order])
    report["shared_tests_failing"] = failed
    report["history"] = git(repo, "log", "--graph", "--oneline", "--all").stdout.splitlines()
    return {**report, "status": "merged, shared tests pass" if not failed else "rolled back, needs a person"}


# The real run. It keeps the merged files, the worker log and the conflict log.
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    call, model, log = make_call(), model_name(), []
    repo = Path(tempfile.mkdtemp(prefix="m03-"))
    (ROOT / "runs").mkdir(exist_ok=True)
    try:
        report = {"model": model, **reconcile(lambda name, *more: propose(call, model, name, log, *more), repo)}
        for name in ("server.py", "client.py", "API.md"):
            (ROOT / "runs" / f"merged_{name}.txt").write_text((repo / name).read_text(encoding="utf-8"), encoding="utf-8")
    finally:
        remove(repo)
    (ROOT / "runs" / "workers.jsonl").write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in log), encoding="utf-8")
    (ROOT / "conflict_log.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: report.get(k) for k in ("status", "conflicts", "decision", "shared_tests_failing")}, indent=2,
                     ensure_ascii=False))


if __name__ == "__main__":
    main()

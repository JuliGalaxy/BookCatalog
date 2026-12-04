"""Run from the repository root with Python 3 and JDK 17 on PATH."""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("source", type=Path)
parser.add_argument("evidence", type=Path)
parser.add_argument("cases", nargs="*")
args = parser.parse_args()
java_home = os.environ.get("BOOKCATALOG_JAVA_HOME")
java = str(Path(java_home) / "bin" / "java.exe") if java_home else "java"
javac = str(Path(java_home) / "bin" / "javac.exe") if java_home else "javac"
spec = Path("tests/cases.json")
cases = json.loads(spec.read_text(encoding="utf-8-sig"))
files = sorted(args.source.glob("*.java"))
args.evidence.mkdir(parents=True, exist_ok=True)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(command, stdin=""):
    return subprocess.run(command, input=stdin, encoding="utf-8",
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)

report = {"source": args.source.as_posix(), "sha256": {p.name: digest(p) for p in files},
          "requirements_sha256": digest(Path("process/requirements.txt")), "tests_sha256": digest(spec),
          "lines": {p.name: sum(bool(s.strip()) for s in p.read_text(encoding="utf-8").splitlines()) for p in files},
          "checks": []}
with tempfile.TemporaryDirectory() as out:
    for cmd in ([java, "-version"], [javac, "-version"],
                [javac, "--release", "17", "-encoding", "UTF-8", "-d", out, *map(str, files)]):
        result = run(cmd)
        report.setdefault("environment", []).append(dict(cmd=cmd, exit=result.returncode, stdout=result.stdout, stderr=result.stderr))
        if result.returncode:
            break
    else:
        for case in cases:
            if args.cases and case["id"] not in args.cases:
                continue
            cmd = [java, "-Dfile.encoding=UTF-8", "-cp", out, "Main"]
            result = run(cmd, case["stdin"])
            ok = result.returncode == 0 and result.stdout == case["stdout"] and not result.stderr
            report["checks"].append(dict(**case, command=cmd, actual=result.stdout, stderr=result.stderr,
                                         exit=result.returncode, passed=ok))
path = args.evidence / "run.json"
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
checks = report["checks"]
print(f"{path}: {sum(r['passed'] for r in checks)}/{len(checks)}")
raise SystemExit(0 if checks and all(r["passed"] for r in checks) else 1)

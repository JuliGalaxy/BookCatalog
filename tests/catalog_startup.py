"""Verify loading a file followed by commands on the same live process."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

java_home = os.environ.get("BOOKCATALOG_JAVA_HOME")
executable = "java.exe" if os.name == "nt" else "java"
java = str(Path(java_home) / "bin" / executable) if java_home else "java"
classes = sys.argv[1] if len(sys.argv) > 1 else "out"
output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("evidence/catalog-startup.json")
command = [java, "-Dfile.encoding=UTF-8", "-cp", classes, "Main"]
catalog = Path("tests/catalog-100.txt")
process = subprocess.Popen(
    command + ["--catalog", str(catalog)],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    text=True, encoding="utf-8",
)
loaded = [process.stdout.readline().rstrip("\r\n") for _ in range(100)]
process.stdin.write("find|Лев Толстой\nfind|Анна\nfind|Анна Каренина\nfind|Казаки\nlend|1\nreturn|1\nexit\n")
process.stdin.flush()
stdout, stderr = process.communicate(timeout=15)
expected = [f"ADDED {i}" for i in range(1, 101)] + [
    "1|Война и мир|Лев Толстой|AVAILABLE",
    "2|Анна Каренина|Лев Толстой|AVAILABLE",
    "3|Воскресение|Лев Толстой|AVAILABLE",
    "4|Казаки|Лев Толстой|AVAILABLE",
    "5|Смерть Ивана Ильича|Лев Толстой|AVAILABLE",
    "2|Анна Каренина|Лев Толстой|AVAILABLE",
    "2|Анна Каренина|Лев Толстой|AVAILABLE",
    "4|Казаки|Лев Толстой|AVAILABLE",
    "LENT 1",
    "RETURNED 1",
]
missing = subprocess.run(command + ["--catalog", "tests/no-such-file.txt"],
                         input="", text=True, encoding="utf-8", capture_output=True, timeout=15)
invalid = subprocess.run(command + ["--bad"], input="", text=True, encoding="utf-8",
                         capture_output=True, timeout=15)
with tempfile.TemporaryDirectory() as directory:
    sample = Path(directory) / "commands.txt"
    sample.write_text("add|A|B", encoding="utf-8")
    no_newline = subprocess.run(command + ["--catalog", str(sample)], input="find|B\nexit\n",
                                text=True, encoding="utf-8", capture_output=True, timeout=15)
    sample.write_text("exit\nadd|A|B\n", encoding="utf-8")
    early_exit = subprocess.run(command + ["--catalog", str(sample)], input="add|C|D\n",
                                text=True, encoding="utf-8", capture_output=True, timeout=15)
checks = [
    {"name": "load_and_continue", "passed": loaded + stdout.splitlines() == expected and not stderr and process.returncode == 0,
     "expected": expected, "actual": loaded + stdout.splitlines(), "stderr": stderr, "exit": process.returncode},
    {"name": "missing_file", "passed": missing.stdout == "" and missing.stderr == "Cannot read catalog: tests/no-such-file.txt\n",
     "actual": missing.stderr, "exit": missing.returncode},
    {"name": "invalid_arguments", "passed": invalid.stdout == "" and invalid.stderr == "Usage: java Main [--catalog path]\n",
     "actual": invalid.stderr, "exit": invalid.returncode},
    {"name": "file_without_final_newline", "passed": no_newline.stdout == "ADDED 1\n1|A|B|AVAILABLE\n" and not no_newline.stderr and no_newline.returncode == 0,
     "actual": no_newline.stdout, "stderr": no_newline.stderr, "exit": no_newline.returncode},
    {"name": "exit_inside_file", "passed": early_exit.stdout == "" and not early_exit.stderr and early_exit.returncode == 0,
     "actual": early_exit.stdout, "stderr": early_exit.stderr, "exit": early_exit.returncode},
]
report = {
    "command": command + ["--catalog", str(catalog)],
    "console_input": "find|Лев Толстой\nfind|Анна\nfind|Анна Каренина\nfind|Казаки\nlend|1\nreturn|1\nexit\n",
    "code_sha256": hashlib.sha256(Path("src/Main.java").read_bytes()).hexdigest(),
    "catalog_sha256": hashlib.sha256(catalog.read_bytes()).hexdigest(),
    "checks": checks,
}
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Catalog startup:", sum(c["passed"] for c in checks), "/", len(checks))
if not all(c["passed"] for c in checks):
    raise SystemExit(1)

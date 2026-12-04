#!/usr/bin/env python3
"""Deploy the latest main commit only after its GitHub Actions run succeeds."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request

REPOSITORY = "JuliGalaxy/BookCatalog"
ROOT = Path.home() / "bookcatalog"
API = f"https://api.github.com/repos/{REPOSITORY}"


def api_json(path):
    request = urllib.request.Request(
        API + path,
        headers={"User-Agent": "BookCatalog-deployer", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def execute(*args, **kwargs):
    return subprocess.run(args, check=True, timeout=120, **kwargs)


def main():
    sha = api_json("/git/ref/heads/main")["object"]["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Invalid commit identifier returned by GitHub")
    current = ROOT / "current"
    if current.is_symlink() and (current / "commit.txt").read_text().strip() == sha:
        print(f"Already deployed: {sha}")
        return
    result = api_json(f"/actions/workflows/ci-cd.yml/runs?head_sha={sha}&status=success&per_page=20")
    successful = any(
        item["head_sha"] == sha and item["status"] == "completed"
        and item["conclusion"] == "success" and item["event"] == "push"
        and item["head_branch"] == "main"
        for item in result["workflow_runs"]
    )
    if not successful:
        print(f"Waiting for successful CI on main: {sha}")
        return

    releases = ROOT / "releases"
    releases.mkdir(parents=True, exist_ok=True)
    release = releases / sha
    if not release.exists():
        with tempfile.TemporaryDirectory(prefix="bookcatalog-build-") as temporary:
            checkout = Path(temporary) / "checkout"
            execute("git", "clone", "--quiet", "--depth", "1", "--single-branch",
                    "--branch", "main", f"https://github.com/{REPOSITORY}.git", str(checkout))
            fetched = execute("git", "-C", str(checkout), "rev-parse", "HEAD",
                              capture_output=True, text=True).stdout.strip()
            if fetched != sha:
                print("Main changed while fetching; retry on the next timer run.")
                return
            staging = Path(tempfile.mkdtemp(prefix=".staging-", dir=releases))
            try:
                classes = staging / "classes"
                classes.mkdir()
                sources = sorted(str(path) for path in (checkout / "src").glob("*.java"))
                if not sources:
                    raise ValueError("No Java source files")
                execute("javac", "-encoding", "UTF-8", "--release", "17", "-d", str(classes), *sources)
                jar = staging / "book-catalog.jar"
                execute("jar", "--create", "--file", str(jar), "--main-class", "Main", "-C", str(classes), ".")
                smoke = execute("java", "-jar", str(jar), input="add|Book|Author\nfind|Author\nexit\n",
                                capture_output=True, text=True, encoding="utf-8")
                if smoke.stdout != "ADDED 1\n1|Book|Author|AVAILABLE\n" or smoke.stderr:
                    raise ValueError("Deployed JAR failed its smoke test")
                shutil.copyfile(checkout / "tests" / "catalog-100.txt", staging / "catalog-100.txt")
                (staging / "commit.txt").write_text(sha + "\n", encoding="ascii")
                shutil.rmtree(classes)
                staging.rename(release)
            finally:
                if staging.exists():
                    shutil.rmtree(staging)

    next_link = ROOT / "current.next"
    if next_link.is_symlink():
        next_link.unlink()
    next_link.symlink_to(Path("releases") / sha, target_is_directory=True)
    os.replace(next_link, current)
    print(f"Deployed verified commit: {sha}")


if __name__ == "__main__":
    main()

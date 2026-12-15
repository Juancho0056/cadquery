#!/usr/bin/env python3
"""Import the verified R13.04S ZIP into an authenticated checkout, preserving its paths."""
import argparse
import hashlib
import json
import shutil
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from verify_master import verify

EXPECTED = "518bf062d120dcc9346fc8b3c2c32d5e3305f07a2924cdd7464f375dc94d771c"
COUNT = 460
TOTAL = 296129168
BRANCH = "feature/capibara-blender-master"

def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--repo", type=Path, default=Path.cwd())
    p.add_argument("--verify-only", action="store_true")
    p.add_argument("--push", action="store_true", help="Commit and push on successful import")
    a = p.parse_args()
    if a.verify_only and a.push:
        p.error("--verify-only and --push are mutually exclusive")
    if sha(a.archive) != EXPECTED:
        raise SystemExit("ZIP SHA-256 mismatch; refusing to import a different revision")
    repo = a.repo.resolve()
    with zipfile.ZipFile(a.archive) as z, tempfile.TemporaryDirectory() as td:
        temp = Path(td)
        entries = [i for i in z.infolist() if not i.is_dir()]
        if len(entries) != COUNT or sum(i.file_size for i in entries) != TOTAL:
            raise SystemExit("Archive count or total size mismatch")
        records = {}
        casefold = set()
        for i in entries:
            rel = PurePosixPath(i.filename)
            if rel.is_absolute() or ".." in rel.parts or "\\" in i.filename or ":" in i.filename or not rel.parts or ".git" in (x.lower() for x in rel.parts) or stat.S_ISLNK(i.external_attr >> 16):
                raise SystemExit("Unsafe archive entry: " + i.filename)
            if i.filename.casefold() in casefold:
                raise SystemExit("Duplicate or case-conflicting entry: " + i.filename)
            casefold.add(i.filename.casefold())
            dest = temp.joinpath(*rel.parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(i) as src, dest.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            records[i.filename] = {"sha256": sha(dest), "bytes": i.file_size}
        print(f"Validated {len(records)} files and {TOTAL} bytes; ZIP SHA-256: {EXPECTED}")
        if a.verify_only:
            return
        if Path(git(repo, "rev-parse", "--show-toplevel")).resolve() != repo:
            raise SystemExit("Use the repository root in --repo")
        if git(repo, "branch", "--show-current") != BRANCH:
            raise SystemExit("Checkout " + BRANCH + " first")
        if "juancho0056/cadquery" not in git(repo, "remote", "get-url", "origin").lower():
            raise SystemExit("Unexpected origin repository")
        if git(repo, "status", "--porcelain"):
            raise SystemExit("Working tree must be clean")
        git(repo, "lfs", "version")
        git(repo, "lfs", "install", "--local")
        target = repo / "projects" / "capibara" / "master"
        for name, record in records.items():
            dest = target / name
            if dest.exists() and (not dest.is_file() or sha(dest) != record["sha256"]):
                raise SystemExit("Conflicting existing file: " + name)
        for name in records:
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(temp / name, dest)
        for name, record in records.items():
            if sha(target / name) != record["sha256"]:
                raise SystemExit("Copied file verification failed: " + name)
        manifest = target.parent / "reports" / "R13_04S_manifest.json"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps({"revision":"R13.04S","archive_sha256":EXPECTED,"file_count":COUNT,"uncompressed_bytes":TOTAL,"files":records}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        git(repo, "add", "--", "projects/capibara/master", "projects/capibara/reports/R13_04S_manifest.json")
        # Confirm all heavy files were actually staged as LFS pointers before committing.
        lfs_ext = {".npz",".obj",".3mf",".blend",".stl",".png",".zip",".step",".stp"}
        for name in records:
            if Path(name).suffix.lower() in lfs_ext:
                path = "projects/capibara/master/" + name
                pointer = git(repo, "show", ":" + path)
                if not pointer.startswith("version https://git-lfs.github.com/spec/v1\n") or ("oid sha256:" + records[name]["sha256"]) not in pointer:
                    raise SystemExit("LFS pointer validation failed: " + path)
            else:
                path = "projects/capibara/master/" + name
                staged = subprocess.check_output(["git", "-C", str(repo), "show", ":" + path])
                if hashlib.sha256(staged).hexdigest() != records[name]["sha256"]:
                    raise SystemExit("Staged byte verification failed: " + path)
        verify(target, manifest, repo)
        print("Master staged; exact file bytes and LFS pointers verified.")
        if a.push:
            git(repo, "commit", "-m", "chore(capibara): import verified R13.04S editable master")
            git(repo, "push", "origin", BRANCH)
            print("Published " + git(repo, "rev-parse", "HEAD"))
        else:
            print("Review staged changes; commit and push manually when ready.")

if __name__ == "__main__":
    main()

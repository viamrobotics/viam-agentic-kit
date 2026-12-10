#!/usr/bin/env python3
"""Publishes assisted setups to the bucket the Viam app reads: python3 tools/publish.py SOURCE FOLDER... [--merge] [--write COMMIT]

Without --write it only prints what a publish would change, comparing checksums with the public bucket, so it needs no
credential. Each folder (prod, staging or pr-N) gets SOURCE's skills/ and skill-index/, uncached, loses the files SOURCE
no longer has, and then .synced, which holds COMMIT. SOURCE's images go to the bucket root, where nothing is deleted: a
merge to main replaces a changed image, and a manual run only adds new names, since prod shows the same files.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BUCKET = "ai-assistant-assets"


def listing(prefix: str, delimiter: str = "") -> dict[str, str]:
    """{name: base64 MD5} of the bucket's objects under prefix, read with no credential."""
    objects, token = {}, ""
    while True:
        query = {"prefix": prefix, "delimiter": delimiter, "pageToken": token, "fields": "items(name,md5Hash),nextPageToken"}
        url = f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o?" + urllib.parse.urlencode({k: v for k, v in query.items() if v})
        with urllib.request.urlopen(url, timeout=60) as response:
            page = json.load(response)
        objects.update((o["name"], o.get("md5Hash", "")) for o in page.get("items", []))
        token = page.get("nextPageToken", "")
        if not token:
            return objects


def local(top: Path, prefix: str, pattern: str = "**/*") -> dict[str, str]:
    """{prefix + path: base64 MD5}, as listing() gives them, of the files under top that pattern matches."""
    found = {}
    for p in sorted(top.glob(pattern)):
        if p.is_symlink():  # the check refuses them too: gcloud would copy what one points at
            sys.exit(f"{p}: is a symlink, which the publish does not copy")
        if p.is_file():
            found[prefix + p.relative_to(top).as_posix()] = base64.b64encode(hashlib.md5(p.read_bytes()).digest()).decode()
    return found


def published(folder: str) -> dict[str, str]:
    """The folder's skills/ and skill-index/ in the bucket, named from the folder; its .synced is not among them."""
    return {n[len(folder) + 1:]: h for n, h in listing(f"{folder}/").items() if n.startswith((f"{folder}/skills/", f"{folder}/skill-index/"))}


def changes(mine: dict, theirs: dict) -> tuple[list, list, list]:
    """The names mine adds to theirs, changes and no longer has."""
    return [n for n in mine if n not in theirs], [n for n in mine if n in theirs and theirs[n] != mine[n]], sorted(theirs.keys() - mine.keys())


def summary(title: str, groups: dict[str, list], same: int) -> list[str]:
    return [f"#### {title}", *(f"- {label}: {', '.join(names)}" for label, names in groups.items() if names), f"- unchanged: {same}"]


def gcloud(*args: str, stdin: str | None = None) -> None:
    print("gcloud storage", *args, flush=True)
    subprocess.run(["gcloud", "storage", *args], input=stdin, text=True, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("source", type=Path, help="the assisted-setups folder")
    parser.add_argument("folders", nargs="+", help="the bucket's folders, in order: staging or pr-N, or with --merge staging and prod")
    parser.add_argument("--merge", action="store_true", help="a merge to main: may write prod, and replaces changed images")
    parser.add_argument("--write", metavar="COMMIT", help="publish, ending each folder with a .synced that holds COMMIT")
    args = parser.parse_args()
    if "prod" in args.folders and not args.merge:
        parser.error("only a merge to main publishes prod")
    src = args.source
    mine = {**local(src / "skills", "skills/"), **local(src / "skill-index", "skill-index/")}
    if not any(n.startswith("skill-index/") and n.lower().endswith(".json") for n in mine):  # the check refuses it too
        sys.exit(f"{src}/skill-index: has no card, so the publish would remove every setup")

    images = local(src / "images", "", "*")
    new, changed, _ = changes(images, listing("", "/"))  # the root's own files; nothing there is deleted
    kept = "keeps the bucket's (a manual run only adds new names)"
    report = summary("Bucket root", {"adds": new, "replaces" if args.merge else kept: changed}, len(images) - len(new) - len(changed))
    removals = {}
    for folder in args.folders:
        added, edited, removals[folder] = changes(mine, published(folder))
        report += summary(f"{folder}/", {"adds": added, "changes": edited, "removes": removals[folder]}, len(mine) - len(added) - len(edited))
    text = "\n".join(report) + "\n"
    print(text, flush=True)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(text)
    if not args.write:
        return 0
    if any(c in n for names in removals.values() for n in names for c in "*?[]"):  # gcloud rm would read them as wildcards
        sys.exit("the bucket holds a name with * ? [ or ] to remove: delete it in the Cloud console, then run again")

    upload = new + changed if args.merge else new
    if upload:  # before the skills that link them
        gcloud("cp", *([] if args.merge else ["--no-clobber"]), *(str(src / "images" / n) for n in upload), f"gs://{BUCKET}/")
    for folder, removed in removals.items():
        gcloud("cp", "--recursive", "--cache-control=no-store", str(src / "skills"), str(src / "skill-index"), f"gs://{BUCKET}/{folder}/")
        if removed:
            gcloud("rm", *(f"gs://{BUCKET}/{folder}/{n}" for n in removed))
        if published(folder) != mine:  # how gcloud names a copy is easy to get wrong; .synced then stays as it was
            sys.exit(f"gs://{BUCKET}/{folder}/ does not hold what was copied: run the publish again, or fix tools/publish.py")
        gcloud("cp", "--cache-control=no-store", "-", f"gs://{BUCKET}/{folder}/.synced", stdin=args.write + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

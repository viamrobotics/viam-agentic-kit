#!/usr/bin/env python3
"""Publishes assisted setups and app skills to the bucket the Viam app reads: python3 tools/publish.py KIT FOLDER... [--merge] [--write COMMIT]

Without --write it only prints what a publish would change, comparing checksums with the public bucket, so it needs no
credential. Each folder (prod, staging or pr-N) gets KIT's assisted-setups/skills/ and skill-index/, uncached, loses the
files KIT no longer has, and then .synced, which holds COMMIT. Then app-skills/COMMIT/ gets a full copy of KIT's
app-skills/, app-skills/current gets COMMIT, uncached, and of the other copies only the one current named before stays.
The setups' images go to the bucket root, where nothing is deleted: a merge to main replaces a changed image, and a
manual run only adds new names, since prod shows the same files.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from check import GROUPS  # the folders of app-skills/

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


def under(prefix: str) -> dict[str, str]:
    """listing(prefix), named from prefix."""
    return {n[len(prefix):]: h for n, h in listing(prefix).items()}


def pointer(name: str) -> str:
    """The commit a current names, read with no credential: the publish writes it uncached, so this is the latest."""
    with urllib.request.urlopen(f"https://storage.googleapis.com/{BUCKET}/{urllib.parse.quote(name)}", timeout=60) as response:
        return response.read().decode().strip()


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
    return {n: h for n, h in under(f"{folder}/").items() if n.startswith(("skills/", "skill-index/"))}


def stale(copies, current: str | None, previous: str | None) -> list[str]:
    """The copies of app skills a publish deletes: every one but those the pointer names now and named before it."""
    return sorted(set(copies) - {current, previous})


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
    parser.add_argument("kit", type=Path, help="the kit's folder")
    parser.add_argument("folders", nargs="+", help="the bucket's folders, in order: staging or pr-N, or with --merge staging and prod")
    parser.add_argument("--merge", action="store_true", help="a merge to main: may write prod, and replaces changed images")
    parser.add_argument("--write", metavar="COMMIT", help="publish COMMIT, the full id of the commit KIT holds")
    args = parser.parse_args()
    if "prod" in args.folders and not args.merge:
        parser.error("only a merge to main publishes prod")
    if args.write is not None and not re.fullmatch(r"[0-9a-f]{40}", args.write):
        parser.error("COMMIT is not a full commit id")  # it names the copy, which readers find by it
    src = args.kit / "assisted-setups"
    mine = {**local(src / "skills", "skills/"), **local(src / "skill-index", "skill-index/")}
    if not any(n.startswith("skill-index/") and n.lower().endswith(".json") for n in mine):  # the check refuses it too
        sys.exit(f"{src}/skill-index: has no card, so the publish would remove every setup")

    images = local(src / "images", "", "*")
    new, changed, _ = changes(images, listing("", "/"))  # the root's own files; nothing there is deleted
    kept = "keeps the bucket's (a manual run only adds new names)"
    report = summary("Bucket root", {"adds": new, "replaces" if args.merge else kept: changed}, len(images) - len(new) - len(changed))
    plans = {}
    groups = [args.kit / g for g in GROUPS if (args.kit / g).is_dir()]  # one the kit does not have yet is skipped
    copy = {n: h for g in groups for n, h in local(g, f"{g.name}/").items()}
    if not copy:  # the check refuses it too
        sys.exit(f"{args.kit / 'app-skills'}: has no skill, so app-skills/current would name an empty copy")
    for folder in args.folders:
        added, edited, removed = changes(mine, published(folder))
        report += summary(f"{folder}/", {"adds": added, "changes": edited, "removes": removed}, len(mine) - len(added) - len(edited))
        held = under(f"{folder}/app-skills/")  # current, and <copy>/<group>/... for each copy
        served = pointer(f"{folder}/app-skills/current") if "current" in held else None
        gone = stale({n.split("/")[0] for n in held if "/" in n}, args.write, served)
        was = {n[len(served) + 1:]: h for n, h in held.items() if served and n.startswith(served + "/")}
        new_files, edited_files, removed_files = changes(copy, was)
        report += summary(f"{folder}/app-skills/, compared with the copy it serves: {served or 'none yet'}",
                          {"adds": new_files, "changes": edited_files, "removes": removed_files, "deletes the copies": gone},
                          len(copy) - len(new_files) - len(edited_files))
        plans[folder] = removed, [f"app-skills/{n}" for n in held if "/" in n and n.split("/")[0] in gone]
    text = "\n".join(report) + "\n"
    print(text, flush=True)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(text)
    if not args.write:
        return 0
    if any(c in n for removed, leftovers in plans.values() for n in removed + leftovers for c in "*?[]"):  # gcloud rm reads them as wildcards
        sys.exit("the bucket holds a name with * ? [ or ] to remove: delete it in the Cloud console, then run again")

    upload = new + changed if args.merge else new
    if upload:  # before the skills that link them
        gcloud("cp", *([] if args.merge else ["--no-clobber"]), *(str(src / "images" / n) for n in upload), f"gs://{BUCKET}/")
    for folder, (removed, leftovers) in plans.items():
        gcloud("cp", "--recursive", "--cache-control=no-store", str(src / "skills"), str(src / "skill-index"), f"gs://{BUCKET}/{folder}/")
        if removed:
            gcloud("rm", *(f"gs://{BUCKET}/{folder}/{n}" for n in removed))
        if published(folder) != mine:  # how gcloud names a copy is easy to get wrong; .synced then stays as it was
            sys.exit(f"gs://{BUCKET}/{folder}/ does not hold what was copied: run the publish again, or fix tools/publish.py")
        gcloud("cp", "--cache-control=no-store", "-", f"gs://{BUCKET}/{folder}/.synced", stdin=args.write + "\n")

        # A copy's files never change, so they keep the bucket's caching. Every file is written again even when the copy
        # is there, since a failed run may have left it half-written, and current names it only once it is whole.
        gcloud("cp", "--recursive", *map(str, groups), f"gs://{BUCKET}/{folder}/app-skills/{args.write}/")
        written = under(f"{folder}/app-skills/{args.write}/")
        if written != copy:  # a file app-skills/ does not have stays, since the publish deletes nothing in a copy it writes
            extra = sorted(written.keys() - copy.keys())
            sys.exit(f"gs://{BUCKET}/{folder}/app-skills/{args.write}/ does not hold exactly app-skills/: "
                     + (f"delete {', '.join(extra)} there in the Cloud console, then " if extra else "")
                     + "run the publish again, or fix tools/publish.py")
        gcloud("cp", "--cache-control=no-store", "-", f"gs://{BUCKET}/{folder}/app-skills/current", stdin=args.write + "\n")
        if leftovers:  # a reader that read current just before still finds the copy it named
            gcloud("rm", *(f"gs://{BUCKET}/{folder}/{n}" for n in leftovers))
    return 0


if __name__ == "__main__":
    sys.exit(main())

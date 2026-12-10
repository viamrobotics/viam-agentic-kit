#!/usr/bin/env python3
"""Runs tools/publish.py against a made-up bucket: python3 tools/test_publish.py"""

import base64
import contextlib
import hashlib
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish  # noqa: E402

SOURCE = {"skills/a/SKILL.md": "a", "skills/a/notes.md": "notes", "skill-index/a.json": "{}",
          "images/cover.webp": "cover 2", "images/new.webp": "new"}
GS = "gs://ai-assistant-assets/"


def md5(text):
    return base64.b64encode(hashlib.md5(text.encode()).digest()).decode()


class Publish(unittest.TestCase):
    def publish(self, *args, bucket, copies=True):
        """Runs publish.py on SOURCE; returns what it printed and each gcloud command, with SOURCE's folder as SRC."""
        ran = []

        def run(command, input=None, **_):  # a gcloud that does what it is told, or with copies=False names copies wrong
            ran.append([a.replace(src, "SRC") for a in command[2:]] + ([input] if input else []))
            if command[2:4] == ["cp", "--recursive"] and copies:
                bucket.update({command[-1][len(GS):] + n: md5(t) for n, t in SOURCE.items() if not n.startswith("images/")})
            if command[2] == "rm":
                for url in command[3:]:
                    del bucket[url[len(GS):]]

        def listing(prefix, delimiter=""):
            return {n: h for n, h in bucket.items() if n.startswith(prefix) and not (delimiter and delimiter in n[len(prefix):])}

        with tempfile.TemporaryDirectory() as src:
            for name, text in SOURCE.items():
                (Path(src) / name).parent.mkdir(parents=True, exist_ok=True)
                (Path(src) / name).write_text(text)
            with mock.patch.object(publish, "listing", listing), mock.patch.object(publish.subprocess, "run", run), \
                    mock.patch.object(sys, "argv", ["publish.py", src, *args]), contextlib.redirect_stdout(io.StringIO()) as out:
                publish.main()
        return out.getvalue(), ran

    def test_preview(self):
        bucket = {"cover.webp": md5("cover 1"), "logo.png": md5("logo"), "pr-7/skills/a/SKILL.md": md5("a"),
                  "pr-7/skills/a/old.md": md5("old"), "pr-7/.synced": md5("before\n"), "prod/skills/a/SKILL.md": md5("prod")}
        printed, ran = self.publish("pr-7", bucket=dict(bucket))
        self.assertEqual(ran, [])
        self.assertIn("- keeps the bucket's (a manual run only adds new names): cover.webp\n", printed)
        self.assertIn("#### pr-7/\n- adds: skills/a/notes.md, skill-index/a.json\n- removes: skills/a/old.md\n- unchanged: 1\n", printed)
        printed, ran = self.publish("pr-7", "--write", "abc", bucket=bucket)
        self.assertEqual(ran, [["cp", "--no-clobber", "SRC/images/new.webp", GS],
                               ["cp", "--recursive", "--cache-control=no-store", "SRC/skills", "SRC/skill-index", GS + "pr-7/"],
                               ["rm", GS + "pr-7/skills/a/old.md"],
                               ["cp", "--cache-control=no-store", "-", GS + "pr-7/.synced", "abc\n"]])

    def test_merge(self):
        printed, ran = self.publish("--merge", "staging", "prod", "--write", "abc", bucket={"cover.webp": md5("cover 1")})
        self.assertIn("- adds: new.webp\n- replaces: cover.webp\n", printed)
        self.assertEqual(ran, [["cp", "SRC/images/new.webp", "SRC/images/cover.webp", GS]] + [
            command for folder in ("staging/", "prod/") for command in (
                ["cp", "--recursive", "--cache-control=no-store", "SRC/skills", "SRC/skill-index", GS + folder],
                ["cp", "--cache-control=no-store", "-", GS + folder + ".synced", "abc\n"])])

    def test_no_card(self):  # a branch from before the setups moved into the kit, or one that removes the last card
        bucket = {"staging/skills/a/SKILL.md": md5("a"), "staging/skill-index/a.json": md5("{}")}
        skills = {n: t for n, t in SOURCE.items() if not n.startswith("skill-index/")}
        for source in ({}, skills, {**skills, "skill-index/README.md": "not a card"}):
            with mock.patch.dict(SOURCE, source, clear=True), self.assertRaisesRegex(SystemExit, "has no card"):
                self.publish("staging", "--write", "abc", bucket=bucket)
        self.assertEqual(bucket, {"staging/skills/a/SKILL.md": md5("a"), "staging/skill-index/a.json": md5("{}")})

    def test_refuses(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.publish("prod", bucket={})  # a manual run never writes prod
        with self.assertRaisesRegex(SystemExit, "does not hold what was copied"):
            self.publish("staging", "--write", "abc", bucket={}, copies=False)
        bucket = {"staging/skills/a/x[1].md": md5("x")}  # left by another publisher
        with self.assertRaisesRegex(SystemExit, "Cloud console"):
            self.publish("staging", "--write", "abc", bucket=bucket)
        self.assertEqual(bucket, {"staging/skills/a/x[1].md": md5("x")})

    def test_newest(self):  # publish.yml's step that keeps a late or re-run merge from publishing over a newer main
        workflow = (Path(__file__).resolve().parent.parent / ".github/workflows/publish.yml").read_text()
        step = re.search(r"- id: newest\n +run: \|\n((?: {10}.*\n)+)", workflow)[1]
        for later, event, publishes in [({}, "push", True), ({"README.md": "2"}, "push", True), ({"assisted-setups/a": "3"}, "push", False),
                                        ({"tools/publish.py": "2"}, "push", False), ({"tools/publish.py": "2"}, "workflow_dispatch", True)]:
            with self.subTest(later=later, event=event), tempfile.TemporaryDirectory() as job:
                def git(*args):
                    return subprocess.run(["git", "-C", f"{job}/content", *args], check=True, capture_output=True, text=True).stdout.strip()

                def commit(files):  # returns the new commit
                    for path, text in ((Path(job, "content", name), text) for name, text in files.items()):
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text(text)
                    git("add", "-A")
                    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "c")
                    return git("rev-parse", "HEAD")

                subprocess.run(["git", "init", "-q", f"{job}/content"], check=True, capture_output=True)
                commit({"assisted-setups/a": "1", "tools/publish.py": "1", "README.md": "1"})
                merge = commit({"assisted-setups/a": "2"})
                git("update-ref", "refs/remotes/origin/main", commit(later))
                git("checkout", "-q", "--detach", merge)
                Path(job, "output").write_text("")
                subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", step], cwd=job, check=True, capture_output=True,
                               env={**os.environ, "EVENT": event, "GITHUB_OUTPUT": f"{job}/output"})
                self.assertEqual("publish=true" in Path(job, "output").read_text(), publishes)


if __name__ == "__main__":
    unittest.main()

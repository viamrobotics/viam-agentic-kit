#!/usr/bin/env python3
"""Runs tools/publish.py against a made-up bucket: python3 tools/test_publish.py"""

import base64
import contextlib
import hashlib
import io
import itertools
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

KIT = {"assisted-setups/skills/a/SKILL.md": "a", "assisted-setups/skills/a/notes.md": "notes", "assisted-setups/skill-index/a.json": "{}",
       "assisted-setups/images/cover.webp": "cover 2", "assisted-setups/images/new.webp": "new",
       "app-skills/mcp/b/SKILL.md": "b", "app-skills/mcp/b/references/x.md": "x", "app-skills/common/c/SKILL.md": "c"}
GS = "gs://ai-assistant-assets/"
A, B, C = "a" * 40, "b" * 40, "c" * 40  # commits
COPY = ["cp", "--recursive", "KIT/app-skills/mcp", "KIT/app-skills/common"]  # KIT has no app-skills/assistant, which the publish skips


def md5(text):
    return base64.b64encode(hashlib.md5(text.encode()).digest()).decode()


def workflow_step(workflow, step_id):
    """The run script of the step with that id in .github/workflows/<workflow>."""
    text = (Path(__file__).resolve().parent.parent / ".github/workflows" / workflow).read_text()
    return re.search(rf"- id: {step_id}\n +run: \|\n((?: {{10}}.*\n)+)", text)[1]


class Publish(unittest.TestCase):
    def publish(self, *args, bucket, copies=True):
        """Runs publish.py on KIT against bucket ({name: text}), which its gcloud changes; returns what it printed and each
        gcloud command, with KIT's folder as KIT."""
        ran = []

        def run(command, input=None, **_):  # a gcloud that does what it is told, or with copies=False names copies wrong
            ran.append([a.replace(kit, "KIT") for a in command[2:]] + ([input] if input else []))
            if command[2] == "rm":
                for url in command[3:]:
                    del bucket[url[len(GS):]]
                return
            *sources, target = [a for a in command[3:] if not a.startswith("--")]
            if sources == ["-"]:
                bucket[target[len(GS):]] = input
                return
            for source in map(Path, sources):  # a folder keeps its name under a target ending in /
                for f in [source] if source.is_file() else sorted(source.rglob("*")):
                    kept = source.name + "/" if copies else ""
                    name = target[len(GS):] + (f.name if f == source else kept + f.relative_to(source).as_posix())
                    if f.is_file() and not ("--no-clobber" in command and name in bucket):
                        bucket[name] = f.read_text()

        def listing(prefix, delimiter=""):
            return {n: md5(t) for n, t in bucket.items() if n.startswith(prefix) and not (delimiter and delimiter in n[len(prefix):])}

        with tempfile.TemporaryDirectory() as kit:
            for name, text in KIT.items():
                (Path(kit) / name).parent.mkdir(parents=True, exist_ok=True)
                (Path(kit) / name).write_text(text)
            with mock.patch.object(publish, "listing", listing), mock.patch.object(publish, "pointer", lambda n: bucket[n].strip()), \
                    mock.patch.object(publish.subprocess, "run", run), mock.patch.object(sys, "argv", ["publish.py", kit, *args]), \
                    mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""}), contextlib.redirect_stdout(io.StringIO()) as out:
                publish.main()
        return out.getvalue(), ran

    @contextlib.contextmanager
    def job(self):
        """A job's folder with a git repository in content/; yields git(*args), commit(files) and step(workflow, id, **env),
        which runs that step there and returns what it output, or None when it fails."""
        with tempfile.TemporaryDirectory() as job:
            def git(*args):
                return subprocess.run(["git", "-C", f"{job}/content", *args], check=True, capture_output=True, text=True).stdout.strip()

            def commit(files=()):  # returns the new commit
                for path, text in ((Path(job, "content", name), text) for name, text in dict(files).items()):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(text)
                git("add", "-A")
                git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "c")
                return git("rev-parse", "HEAD")

            def step(workflow, step_id, **env):
                Path(job, "output").write_text("")
                done = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", workflow_step(workflow, step_id)], cwd=job,
                                      capture_output=True, env={**os.environ, **env, "GITHUB_OUTPUT": f"{job}/output"})
                return None if done.returncode else Path(job, "output").read_text()

            subprocess.run(["git", "init", "-q", f"{job}/content"], check=True, capture_output=True)
            yield git, commit, step

    def test_preview(self):
        bucket = {"cover.webp": "cover 1", "logo.png": "logo", "pr-7/skills/a/SKILL.md": "a", "pr-7/skills/a/old.md": "old",
                  "pr-7/.synced": "before\n", "prod/skills/a/SKILL.md": "prod"}
        printed, ran = self.publish("pr-7", bucket=dict(bucket))
        self.assertEqual(ran, [])
        self.assertIn("- keeps the bucket's (a manual run only adds new names): cover.webp\n", printed)
        self.assertIn("#### pr-7/\n- adds: skills/a/notes.md, skill-index/a.json\n- removes: skills/a/old.md\n- unchanged: 1\n", printed)
        self.assertIn("#### pr-7/app-skills/, compared with the copy it serves: none yet\n"
                      "- adds: mcp/b/SKILL.md, mcp/b/references/x.md, common/c/SKILL.md\n- unchanged: 0\n", printed)
        printed, ran = self.publish("pr-7", "--write", A, bucket=bucket)
        self.assertEqual(ran, [["cp", "--no-clobber", "KIT/assisted-setups/images/new.webp", GS],
                               ["cp", "--recursive", "--cache-control=no-store", "KIT/assisted-setups/skills", "KIT/assisted-setups/skill-index",
                                GS + "pr-7/"],
                               ["rm", GS + "pr-7/skills/a/old.md"],
                               ["cp", "--cache-control=no-store", "-", GS + "pr-7/.synced", A + "\n"],
                               COPY + [GS + f"pr-7/app-skills/{A}/"],
                               ["cp", "--cache-control=no-store", "-", GS + "pr-7/app-skills/current", A + "\n"]])
        self.assertEqual({n: t for n, t in bucket.items() if n.startswith("pr-7/app-skills/")}, {
            f"pr-7/app-skills/{A}/mcp/b/SKILL.md": "b", f"pr-7/app-skills/{A}/mcp/b/references/x.md": "x",
            f"pr-7/app-skills/{A}/common/c/SKILL.md": "c", "pr-7/app-skills/current": A + "\n"})

    def test_merge(self):
        printed, ran = self.publish("--merge", "staging", "prod", "--write", A, bucket={"cover.webp": "cover 1"})
        self.assertIn("- adds: new.webp\n- replaces: cover.webp\n", printed)
        self.assertEqual(ran, [["cp", "KIT/assisted-setups/images/new.webp", "KIT/assisted-setups/images/cover.webp", GS]] + [
            command for folder in ("staging/", "prod/") for command in (
                ["cp", "--recursive", "--cache-control=no-store", "KIT/assisted-setups/skills", "KIT/assisted-setups/skill-index", GS + folder],
                ["cp", "--cache-control=no-store", "-", GS + folder + ".synced", A + "\n"],
                COPY + [GS + folder + f"app-skills/{A}/"],
                ["cp", "--cache-control=no-store", "-", GS + folder + "app-skills/current", A + "\n"])])

    def test_app_skills(self):  # writes the copy again, then current, then deletes copies but the two current names
        bucket = {"staging/app-skills/current": B + "\n", f"staging/app-skills/{B}/mcp/b/SKILL.md": "b 1",
                  f"staging/app-skills/{B}/mcp/gone/SKILL.md": "gone", f"staging/app-skills/{C}/mcp/b/SKILL.md": "b 0",
                  f"staging/app-skills/{A[:7]}/mcp/b/SKILL.md": "short id", f"staging/app-skills/{A}/mcp/b/SKILL.md": "b",  # half-written
                  "staging/app-skills/notes.txt": "not a copy"}
        printed, ran = self.publish("staging", "--write", A, bucket=bucket)
        self.assertIn(f"#### staging/app-skills/, compared with the copy it serves: {B}\n- adds: mcp/b/references/x.md, common/c/SKILL.md\n"
                      f"- changes: mcp/b/SKILL.md\n- removes: mcp/gone/SKILL.md\n- deletes the copies: {A[:7]}, {C}\n- unchanged: 0\n", printed)
        self.assertEqual(ran[-3:], [COPY + [GS + f"staging/app-skills/{A}/"],
                                    ["cp", "--cache-control=no-store", "-", GS + "staging/app-skills/current", A + "\n"],
                                    ["rm", GS + f"staging/app-skills/{C}/mcp/b/SKILL.md", GS + f"staging/app-skills/{A[:7]}/mcp/b/SKILL.md"]])
        self.assertEqual({n: t for n, t in bucket.items() if n.startswith("staging/app-skills/")}, {
            "staging/app-skills/current": A + "\n", f"staging/app-skills/{A}/mcp/b/SKILL.md": "b",
            f"staging/app-skills/{A}/mcp/b/references/x.md": "x", f"staging/app-skills/{A}/common/c/SKILL.md": "c",
            f"staging/app-skills/{B}/mcp/b/SKILL.md": "b 1", f"staging/app-skills/{B}/mcp/gone/SKILL.md": "gone",
            "staging/app-skills/notes.txt": "not a copy"})
        _, ran = self.publish("staging", "--write", A, bucket=bucket)  # again: current named A before, so B goes
        self.assertEqual(ran[-1], ["rm", GS + f"staging/app-skills/{B}/mcp/b/SKILL.md", GS + f"staging/app-skills/{B}/mcp/gone/SKILL.md"])

    def test_stale(self):  # for any copies and pointers, never the copy current names or named before
        names = [A, B, C, A[:7], A.upper(), ""]
        for copies in itertools.chain.from_iterable(itertools.combinations(names, n) for n in range(len(names) + 1)):
            for current, previous in itertools.product(names + [None], repeat=2):
                gone = publish.stale(copies + copies, current, previous)
                self.assertNotIn(current, gone)
                self.assertNotIn(previous, gone)
                self.assertEqual(set(gone), set(copies) - {current, previous})

    def test_no_card(self):  # a branch from before the setups moved into the kit, or one that removes the last card
        bucket = {"staging/skills/a/SKILL.md": "a", "staging/skill-index/a.json": "{}"}
        setups = {n: t for n, t in KIT.items() if "/skill-index/" not in n}
        for files in ({}, setups, {**setups, "assisted-setups/skill-index/README.md": "not a card"}):
            with mock.patch.dict(KIT, files, clear=True), self.assertRaisesRegex(SystemExit, "has no card"):
                self.publish("staging", "--write", A, bucket=bucket)
        self.assertEqual(bucket, {"staging/skills/a/SKILL.md": "a", "staging/skill-index/a.json": "{}"})

    def test_no_app_skill(self):  # a branch from before app-skills/ moved into the kit
        bucket = {"staging/app-skills/current": B + "\n", f"staging/app-skills/{B}/mcp/b/SKILL.md": "b"}
        with mock.patch.dict(KIT, {n: t for n, t in KIT.items() if not n.startswith("app-skills/")}, clear=True), \
                self.assertRaisesRegex(SystemExit, "has no skill"):
            self.publish("staging", "--write", A, bucket=bucket)
        self.assertEqual(bucket, {"staging/app-skills/current": B + "\n", f"staging/app-skills/{B}/mcp/b/SKILL.md": "b"})

    def test_refuses(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.publish("prod", bucket={})  # a manual run never writes prod
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.publish("staging", "--write", A[:7], bucket={})  # a copy is named by the full commit id
        with self.assertRaisesRegex(SystemExit, "does not hold what was copied"):
            self.publish("staging", "--write", A, bucket={}, copies=False)
        bucket = {"staging/app-skills/current": B + "\n", f"staging/app-skills/{A}/mcp/stray.md": "x"}
        with self.assertRaisesRegex(SystemExit, "does not hold exactly app-skills/: delete mcp/stray.md there in the Cloud console"):
            self.publish("staging", "--write", A, bucket=bucket)
        self.assertEqual(bucket["staging/app-skills/current"], B + "\n")  # unchanged
        for name in ("staging/skills/a/x[1].md", f"staging/app-skills/{C}/mcp/x[1].md"):  # left by another publisher
            with self.assertRaisesRegex(SystemExit, "Cloud console"):
                self.publish("staging", "--write", A, bucket={name: "x"})

    def test_newest(self):  # publish.yml's step that keeps a late or re-run publish from writing over a newer main
        merge = "push", "staging prod"
        for later, (event, folders), publishes in [
                ({}, merge, True), ({"README.md": "2"}, merge, True), ({"assisted-setups/a": "3"}, merge, False),
                ({"app-skills/a": "2"}, merge, False), ({"tools/publish.py": "2"}, merge, False),
                ({"tools/publish.py": "2"}, ("workflow_dispatch", "pr-7"), True),  # a preview's branch may be older than main
                (None, ("workflow_dispatch", "staging"), True), ({"README.md": "2"}, ("workflow_dispatch", "staging"), False)]:
            with self.subTest(later=later, event=event, folders=folders), self.job() as (git, commit, step):
                commit({"assisted-setups/a": "1", "app-skills/a": "1", "tools/publish.py": "1", "README.md": "1"})
                published = commit({"assisted-setups/a": "2"})
                git("update-ref", "refs/remotes/origin/main", published if later is None else commit(later))  # None: main is it
                git("checkout", "-q", "--detach", published)
                self.assertEqual("publish=true" in step("publish.yml", "newest", EVENT=event, FOLDERS=folders), publishes)

    def test_holds_main(self):  # check.yml's step that refuses a manual run to staging/ of a branch without main's newest commit
        with self.job() as (git, commit, step):
            old = commit()
            main = commit()
            git("update-ref", "refs/remotes/origin/main", main)
            git("checkout", "-q", "--detach", old)
            self.assertIsNone(step("check.yml", "content", HOLDS_MAIN="true"))
            self.assertEqual(step("check.yml", "content", HOLDS_MAIN="false"), f"commit={old}\n")
            git("checkout", "-q", "--detach", main)
            self.assertEqual(step("check.yml", "content", HOLDS_MAIN="true"), f"commit={main}\n")
            ahead = commit()
            self.assertEqual(step("check.yml", "content", HOLDS_MAIN="true"), f"commit={ahead}\n")


if __name__ == "__main__":
    unittest.main()

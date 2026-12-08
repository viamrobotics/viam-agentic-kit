#!/usr/bin/env python3
"""Installs every plugin in the catalog on Claude Code and on Codex: python3 tools/check_install.py

Fails when a plugin does not install, when a client does not list a skill that the plugin's folder holds,
or when the viam MCP server is not registered exactly once with every plugin installed. A plugin from
another repo only warns. Claude Code lists every skill folder whether or not the skill loads, so on Claude
Code this proves the install, not that each skill loads; Codex lists only the skills it loads, and
tools/check.py checks the skill files. Each client starts from an empty configuration directory, so your
own setup is left alone; nothing signs in and no model is called. Uses the claude and codex commands on
your PATH; CI pins their versions in .github/workflows/check.yml.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

VIAM = re.compile(r"viam\.(com|dev)")  # a Viam MCP server, as tools/check.py finds one


class Failed(Exception):
    pass


class Client:
    def __init__(self, home: Path):
        home.mkdir()
        self.home, self.env = home, {**os.environ, self.HOME: str(home)}

    def run(self, *args: str) -> str:
        """Runs the client with its own configuration, outside the kit so no project settings apply."""
        command = " ".join((self.COMMAND, *args))
        try:
            done = subprocess.run([self.COMMAND, *args], capture_output=True, text=True, env=self.env,
                                  cwd=self.home.parent, timeout=300)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise Failed(f"`{command}` fails: {e}") from None
        if done.returncode:
            said = (line.strip() for line in (done.stdout + done.stderr).splitlines())
            raise Failed(f"`{command}` fails: " + " ".join(s for s in said if s and not s.startswith("WARNING:")))
        return done.stdout


class Claude(Client):
    NAME, COMMAND, HOME = "Claude Code", "claude", "CLAUDE_CONFIG_DIR"

    def install(self, plugin: str) -> Path:
        """Installs the plugin and returns the folder Claude Code copied it to."""
        self.run("plugin", "install", plugin)
        path = next((p.get("installPath") for p in json.loads(self.run("plugin", "list", "--json")) if p["id"] == plugin), None)
        if not path:
            raise Failed(f"`claude plugin install {plugin}` reports no error, but `claude plugin list` does not list it")
        return Path(path)

    def skills(self, plugin: str) -> set[str]:
        listed = re.search(r"^\s*Skills \(\d+\)(.*)$", self.run("plugin", "details", plugin), re.M)
        return {s.strip() for s in listed[1].split(",")} - {""} if listed else set()

    def viam_servers(self) -> list[str]:
        servers = re.findall(r"^(\S+): (.*)$", self.run("mcp", "list"), re.M)
        return [name for name, rest in servers if name.rsplit(":", 1)[-1] == "viam" or VIAM.search(rest)]


class Codex(Client):
    NAME, COMMAND, HOME = "Codex", "codex", "CODEX_HOME"

    def install(self, plugin: str) -> Path:
        """Adds the plugin and returns the folder Codex copied it to. Codex skips catalog entries it does not
        understand, so a plugin counts only once codex plugin list shows it installed."""
        path = json.loads(self.run("plugin", "add", plugin, "--json"))["installedPath"]
        if plugin not in {p["pluginId"] for p in json.loads(self.run("plugin", "list", "--json"))["installed"]}:
            raise Failed(f"`codex plugin add {plugin}` reports no error, but `codex plugin list` does not show it installed")
        return Path(path)

    def skills(self, plugin: str) -> set[str]:
        # The rendered session prompt lists each skill as "- <plugin>:<skill>: <description>".
        prompt = json.loads(self.run("debug", "prompt-input"))
        text = "\n".join(c.get("text", "") for item in prompt for c in item.get("content") or [] if isinstance(c, dict))
        return set(re.findall(rf"^- {re.escape(plugin.split('@')[0])}:([\w-]+): ", text, re.M))

    def viam_servers(self) -> list[str]:
        servers = json.loads(self.run("mcp", "list", "--json"))
        return [s["name"] for s in servers if s["name"] == "viam" or VIAM.search(json.dumps(s.get("transport")))]


def check(kit: Path, clients) -> tuple[list[str], list[str]]:
    """Installs the kit's plugins on each client; returns (errors, warnings)."""
    catalog = json.loads((kit / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    at, errors, warnings = "@" + catalog["name"], [], []
    # Skips what tools/check.py reports, such as a null plugin list or a bare name; Codex refuses that catalog.
    entries = [(p["name"], p["source"]) for p in catalog.get("plugins") or [] if isinstance(p, dict)]
    # The kit's own plugins first, then the ones from other repos, which only warn.
    groups = [([(n, kit / s) for n, s in entries if isinstance(s, str)], errors),
              ([(n, None) for n, s in entries if not isinstance(s, str)], warnings)]
    for client in clients:
        try:
            client.run("plugin", "marketplace", "add", str(kit))
        except Failed as e:
            errors.append(f"{client.NAME}: {e}")
            continue
        for group, problems in filter(lambda g: g[0], groups):
            for name, folder in group:
                try:
                    copy = client.install(name + at)
                    listed = client.skills(name + at)
                except Failed as e:
                    problems.append(f"{client.NAME}: {name}: {e}")
                    continue
                print(f"{client.NAME}: {name} lists {', '.join(sorted(listed)) or 'no skills'}")
                # ponytail: a plugin from another repo is compared with the copy the client fetched, so a file
                # the client drops on the way goes unnoticed; clone its source here if that starts to matter.
                for skill in sorted({p.parent.name for p in (folder or copy).glob("skills/*/SKILL.md")} - listed):
                    problems.append(f"{client.NAME}: {name}: skill {skill} is in the plugin's folder but not listed")
            try:
                servers = client.viam_servers()
            except Failed as e:
                problems.append(f"{client.NAME}: {e}")
                continue
            if len(servers) != 1:
                problems.append(f"{client.NAME}: the viam MCP server is registered {len(servers)} times, "
                                f"not once: {', '.join(servers) or 'none'}")
    return errors, warnings


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        errors, warnings = check(Path(__file__).resolve().parent.parent, (Claude(Path(tmp, "claude")), Codex(Path(tmp, "codex"))))
    for kind, messages in (("warning", warnings), ("error", errors)):
        for message in messages:  # in CI, an annotation on the pull request
            print(f"::{kind}::{message}" if os.environ.get("GITHUB_ACTIONS") else f"{kind}: {message}")
    if not errors:
        print("Every plugin installs on Claude Code and Codex" + (", except as warned above." if warnings else "."))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

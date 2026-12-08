#!/usr/bin/env python3
"""Feeds tools/check_install.py output recorded from Claude Code and Codex: python3 tools/test_check_install.py

CI runs the real clients on the kit itself; this tests what the check makes of their output.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_install  # noqa: E402

VIAM = {"type": "http", "url": "https://app.viam.com/mcp"}
REMOTE = {"source": "git-subdir", "url": "https://github.com/viam-labs/remote.git", "path": "plugin"}
# What codex debug prompt-input renders, cut down to its list of skills
PROMPT = [{"type": "additional_tools", "tools": []}, {"type": "message", "role": "developer", "content": [
    {"type": "input_text", "text": "### Available skills\n- core:helper: Helps. (file: r0/helper/SKILL.md)\n- other:tips: Not core's."}]}]


def replay(client, outputs):
    """Has the client answer each command with its recorded output."""
    def run(*args):
        out = outputs[" ".join(args)]
        if isinstance(out, Exception):
            raise out
        return out if isinstance(out, str) else json.dumps(out)
    client.run = run
    return client


class CheckInstallTest(unittest.TestCase):
    def test_reports_what_a_client_does_not_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp)
            catalog = {"name": "viam", "plugins": [{"name": "core", "source": "./plugins/core"},
                                                   {"name": "skipped", "source": "./plugins/skipped"},
                                                   {"name": "remote", "source": REMOTE}]}
            for path in ("plugins/core/skills/helper/SKILL.md", "plugins/core/skills/tips/SKILL.md", "plugins/skipped/agents/a.md",
                         "fetched/skills/sim/SKILL.md", ".claude-plugin/marketplace.json"):  # fetched/: the remote plugin's copy
                (kit / path).parent.mkdir(parents=True, exist_ok=True)
                (kit / path).write_text(json.dumps(catalog) if path.endswith(".json") else "")
            added = f"plugin marketplace add {kit}"
            claude = replay(check_install.Claude(kit / "claude"), {
                added: "", "plugin install core@viam": "", "plugin install skipped@viam": "",
                "plugin install remote@viam": check_install.Failed("`claude plugin install remote@viam` fails: ✘ Failed to install plugin"),
                "plugin list --json": [{"id": "core@viam", "installPath": "/cache/core"},
                                       {"id": "skipped@viam", "installPath": "/cache/skipped"},
                                       {"id": "cc-plugin-verbs@builtin", "version": "unknown"}],
                "plugin details core@viam": "core 1.0.0\n\nComponent inventory\n  Skills (2)  helper, tips\n  Agents (0)\n",
                "plugin details skipped@viam": "skipped 1.0.0\n\nComponent inventory\n  Skills (0)\n  Agents (1)  a\n",
                "mcp list": "Checking MCP server health…\n\nplugin:core:viam: https://app.viam.com/mcp (HTTP) - ! Needs authentication\n",
            })
            codex = replay(check_install.Codex(kit / "codex"), {
                added: "", "plugin add core@viam --json": {"installedPath": "/cache/core"},
                "plugin add skipped@viam --json": {"installedPath": "/cache/skipped"},
                "plugin add remote@viam --json": {"installedPath": str(kit / "fetched")},
                "plugin list --json": {"installed": [{"pluginId": "core@viam"}, {"pluginId": "remote@viam"}]},
                "debug prompt-input": PROMPT,
                "mcp list --json": [{"name": "viam", "transport": VIAM}, {"name": "viam2", "transport": VIAM}],
            })
            errors, warnings = check_install.check(kit, (claude, codex))
        twice = "Codex: the viam MCP server is registered 2 times, not once: viam, viam2"
        self.assertEqual(errors, ["Codex: core: skill tips is in the plugin's folder but not listed",
                                  "Codex: skipped: `codex plugin add skipped@viam` reports no error, but `codex plugin list` "
                                  "does not show it installed", twice])
        self.assertEqual(warnings, ["Claude Code: remote: `claude plugin install remote@viam` fails: ✘ Failed to install plugin",
                                    "Codex: remote: skill sim is in the plugin's folder but not listed", twice])

    def test_skips_catalog_entries_it_cannot_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp)
            (kit / ".claude-plugin").mkdir()
            for plugins in (None, ["remote"]):  # tools/check.py reports both, and Codex refuses them
                (kit / ".claude-plugin/marketplace.json").write_text(json.dumps({"name": "viam", "plugins": plugins}))
                self.assertEqual(check_install.check(kit, ()), ([], []))


if __name__ == "__main__":
    unittest.main()

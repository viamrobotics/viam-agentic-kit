#!/usr/bin/env python3
"""Feeds tools/check.py one bad example per rule: python3 tools/test_check.py"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402

MCP = json.dumps({"mcpServers": {"viam": {"type": "http", "url": "https://app.viam.com/mcp"}}})
HELPER = "plugins/core/skills/helper/SKILL.md"
ALPHA = "app-skills/mcp/alpha/SKILL.md"
DELTA = "assisted-setups/skills/delta/SKILL.md"
CARD = "assisted-setups/skill-index/delta.json"
PAGE_2 = "assisted-setups/skill-index/delta-page-2.json"
FOLDER = "assisted-setups/skill-index/courses/delta/folder.json"
FOLDER_TEXT = "assisted-setups/skill-index/courses/delta/folder.md"
FOLDER_CARD = "assisted-setups/skill-index/courses/delta/page-3.json"
SHARED = "app-skills/assistant/shared-references/frame-config.md"
PICTURE = "https://storage.googleapis.com/ai-assistant-assets/delta.webp"


def skill(name, body="", extra="", description=None):
    return f"---\nname: {name}\ndescription: {description or f'Use for {name}.'}\n{extra}---\n\n{body}\n"


def manifest(name, version="1.0.0", **more):
    return json.dumps({"name": name, "version": version, "description": f"The {name} plugin.", "author": {"name": "Viam"}, **more})


def agent(body):
    return f"---\nname: planner\ndescription: Plans.\n---\n\n{body}\n"


def card(**changes):
    """A setup's index file; a change to None leaves the field out."""
    entry = {"id": "delta", "name": "Delta", "skillReference": "delta", "description": "Set up delta.", "path": "skills/delta",
             "assistedSetupMessage": "Launch skill delta", "coverImage": PICTURE, "difficulty": "beginner", "features": ["Frames"],
             "requiresTools": ["call_machine_api"],
             "requirements": {"hardware": ["An arm"]}, "auto_triggers": [{"question": "Set up delta?", "fragment_ids": None,
                                                                           "models": [{"api": "rdk:component:arm", "model": "x:delta:arm"}]}],
             "unknownField": 1, **changes}
    return json.dumps({key: value for key, value in entry.items() if value is not None})


def catalog(*sources):
    return json.dumps({"name": "viam", "owner": {"name": "Viam"}, "plugins": [{"name": n, "source": s} for n, s in sources]})


# A small kit that passes: two plugins, a skill in each app-skills group and an assisted setup with three cards, one in a folder.
GOOD = {
    ".claude-plugin/marketplace.json": catalog(("core", "./plugins/core"), ("sim", "./plugins/sim"),
                                               ("remote", {"source": "git-subdir", "url": "https://github.com/viam-labs/remote.git",
                                                           "path": "plugin"})),
    "plugins/core/.claude-plugin/plugin.json": manifest("core"),
    "plugins/core/.mcp.json": MCP,
    HELPER: skill("helper", "`retrieve_skill` with `name` `alpha` and `path` `references/notes.md`.\n\n"
                            "Call `retrieve_skill` with `name` `gamma`, then `retrieve_skill` with `path` `references/notes.md` "
                            "and `name` `alpha`. `retrieve_skill` takes the name of a skill and, for a file, a path: `SKILL.md`.\n\n"
                            'Call retrieve_skill with name "gamma". Later, the path "references/notes.md" option loads alpha\'s notes.'),
    "plugins/core/skills/helper/scripts/run.py": 'tools = ["mcp__viam__list_machines"]\n',
    "plugins/core/agents/planner.md": agent("Follow `helper`. See skill://viam/alpha/references/notes.md."),
    "plugins/sim/.claude-plugin/plugin.json": manifest("sim"),
    "plugins/sim/.mcp.json": MCP,
    "plugins/sim/skills/sim-tips/SKILL.md": skill("sim-tips", "Leftover `viam:obstacle-pack:obstacle`; "
                                                  'new: {"model": "viam:obstacle-pack:obstacle-from-mesh"}.'),
    ALPHA: skill("alpha", "Read `gamma`.", 'license: Apache-2.0\nmetadata:\n  version: "1.0"\n  author: viam\n'
                                           '  requires-tools: retrieve_skill read_machine_config\n'),
    "app-skills/mcp/alpha/references/notes.md": "Notes.\n",
    "app-skills/mcp/notes/SKILL.md": skill("notes"),
    "app-skills/assistant/notes/SKILL.md": skill("notes", "Use `edit-obstacle`, or call `retrieve_skill` with name `delta` "
                                                 "and path `../shared-references/frame-config.md`."),
    SHARED: "Frames. For obstacles, load `edit-obstacle`.\n",
    "app-skills/common/gamma/SKILL.md": skill("gamma", description="'Facts: both products'"),
    DELTA: skill("delta", f"Load `run-assisted-setup`, then `notes`. ![The cell]({PICTURE}) Frames: `../shared-references/frame-config.md`."),
    CARD: card(),
    PAGE_2: card(id="delta-2", path="./skills/delta/", auto_triggers=None),
    "assisted-setups/skill-index/courses/folder.json": json.dumps({"name": "Courses"}),
    FOLDER: json.dumps({"name": "Delta 110: The Course", "description": "folder.md", "coverImage": PICTURE,
                        "link": {"url": "https://example.com/delta-110", "label": "Open the course"}, "unknownField": 1}),
    FOLDER_TEXT: f"Do the pages **in order**. ![The cell]({PICTURE})\n",
    FOLDER_CARD: card(id="delta-page-3"),
    "assisted-setups/images/delta.webp": b"RIFF\x10\x00\x00\x00WEBPVP8 ",
}

# (rule, changes to GOOD (None deletes a file, ("->", target) makes a symlink), expected error[, base])
CASES = [
    ("unknown field", {HELPER: skill("helper", extra="version: 1.0.0\n")}, "frontmatter field version is not one of"),
    ("value not a string", {HELPER: skill("helper", extra="license: 2026\n")}, "license: '2026' is not text that YAML reads"),
    ("signed hex value", {HELPER: skill("helper", extra="license: +0x1F\n")}, "license: '+0x1F' is not text that YAML reads"),
    ("metadata not a map", {HELPER: skill("helper", extra="metadata: viam\n")}, "metadata is not a map of strings"),
    ("metadata value not a string", {HELPER: skill("helper", extra="metadata:\n  tags: [a, b]\n")}, "metadata.tags: '[a, b]'"),
    ("metadata over 64 keys", {HELPER: skill("helper", extra="metadata:\n" + "".join(f"  k{i}: v\n" for i in range(65)))},
     "frontmatter metadata has more than 64 keys"),
    ("numeric metadata key", {HELPER: skill("helper", extra="metadata:\n  1.0: x\n")}, "cannot read frontmatter line '1.0: x'"),
    ("required tools not separated by spaces", {ALPHA: skill("alpha", extra='metadata:\n  requires-tools: "retrieve_skill,read_machine_config"\n')},
     "metadata.requires-tools 'retrieve_skill,read_machine_config' is not tool names of lowercase letters, digits and underscores, separated by single spaces"),
    ("required tools separated by commas", {ALPHA: skill("alpha", extra='metadata:\n  requires-tools: "read_machine_config, delete_api_key"\n')},
     "metadata.requires-tools 'read_machine_config, delete_api_key' is not tool names of lowercase letters, digits and underscores, "
     "separated by single spaces; write 'read_machine_config delete_api_key'"),
    ("field without a value", {HELPER: skill("helper", extra="license:\n")}, "license is not a string"),
    ("no frontmatter", {HELPER: "# Helper\n"}, "does not start with a --- frontmatter line"),
    ("frontmatter not closed", {HELPER: "---\nname: helper\ndescription: x\n---"}, "is not closed"),
    ("value on two lines", {HELPER: "---\nname: helper\ndescription: one\n  two\n---\n"}, "on one line"),
    ("block scalar", {HELPER: skill("helper", description=">-")}, "is a multi-line value"),
    ("colon in a plain value", {HELPER: skill("helper", description="Use when: always")}, "quote it"),
    ("value ending in a colon", {HELPER: skill("helper", description="Use for:")}, "quote it"),
    ("comment after a value", {HELPER: skill("helper", extra="license: MIT # SPDX\n")}, "has a YAML comment"),
    ("unclosed single quote", {HELPER: skill("helper", description="'Use it")}, "is not one single-quoted string"),
    ("escape the app refuses", {HELPER: skill("helper", description='"Read and\\/or write"')}, "only \\\" and \\\\ escapes"),
    ("tab", {HELPER: skill("helper", description="Use\tit.")}, "a tab, an unusual space or an invisible character"),
    ("non-breaking space", {HELPER: skill("helper").replace("name: helper", "name: helper\xa0")}, "an unusual space"),
    ("field twice", {HELPER: skill("helper", extra="name: helper\n")}, "frontmatter has name twice"),
    ("name differs from folder", {HELPER: skill("helpers")}, "name 'helpers' is not the folder name 'helper'"),
    ("name with a double hyphen", {"plugins/core/skills/a--b/SKILL.md": skill("a--b")}, "single hyphens"),
    ("name over 64 characters", {f"plugins/core/skills/{'a' * 65}/SKILL.md": skill("a" * 65)}, "at most 64"),
    ("empty description", {HELPER: skill("helper", description='""')}, "description is empty"),
    ("description over 1,024", {HELPER: skill("helper", description="x" * 1025)}, "longer than 1,024"),
    ("name twice for plugin users", {"plugins/core/skills/alpha/SKILL.md": skill("alpha")},
     "core plugin users would get two skills named alpha"),
    ("name twice for the MCP server", {"app-skills/mcp/gamma/SKILL.md": skill("gamma")},
     "the MCP server would get two skills named gamma"),
    ("name twice for the assistant", {"assisted-setups/skills/notes/SKILL.md": skill("notes")},
     "the config assistant would get two skills named notes"),
    ("retired name used again", {"plugins/core/skills/obstacle-setup/SKILL.md": skill("obstacle-setup")}, "is retired", "main"),
    ("symlink", {"plugins/core/skills/helper/again.md": ("->", "SKILL.md")}, "is a symlink"),
    ("hidden file", {"plugins/core/skills/helper/.notes.md": "x\n"}, "is hidden"),
    ("name unsafe in a URL", {"plugins/core/skills/helper/references/my notes.md": "x\n"}, "not safe in a URL"),
    ("citation the consumer can't follow", {ALPHA: skill("alpha", "Then load `delta`.")},
     "cites skill delta, which is not available to the MCP server"),
    ("citation in common the MCP server can't follow", {"app-skills/common/gamma/SKILL.md": skill("gamma", "Use `edit-obstacle`.")},
     "cites skill edit-obstacle, which is not available to the MCP server"),
    ("cited path missing", {HELPER: skill("helper", "`retrieve_skill` with `name` `alpha` and `path` `references/gone.md`.")},
     "cites alpha/references/gone.md, which does not exist"),
    ("cited path first", {HELPER: skill("helper", "Call `retrieve_skill` with `path` `references/gone.md` and `name` `alpha`.")},
     "cites alpha/references/gone.md"),
    ("misspelled name in a call", {HELPER: skill("helper", 'Call retrieve_skill({"name": "using-vaim"}).')}, "cites skill using-vaim"),
    ("skill:// address with a missing path", {HELPER: skill("helper", "Read skill://viam/alpha/references/gone.md.")},
     "cites alpha/references/gone.md"),
    ("shared references outside the assistant", {ALPHA: skill("alpha", "Call `retrieve_skill` with `name` `alpha` and "
                                                                       "`path` `../shared-references/frame-config.md`.")},
     "cites ../shared-references/frame-config.md, which is not available to the MCP server"),
    ("shared reference missing", {"app-skills/assistant/notes/SKILL.md": skill("notes", "Call `retrieve_skill` with name `delta` "
                                                                                       "and path `../shared-references/gone.md`.")},
     "cites ../shared-references/gone.md, which is not in app-skills/assistant/shared-references"),
    ("shared reference missing, cited as edit-obstacle does", {"app-skills/assistant/notes/SKILL.md": skill(
        "notes", "Load `../shared-references/gone.md` via `retrieve_skill` for table defaults, wall/box formulas, and workspace boundaries.")},
     "notes/SKILL.md: cites ../shared-references/gone.md, which is not in app-skills/assistant/shared-references"),
    ("shared reference missing, cited by a setup without retrieve_skill", {DELTA: skill("delta", "Placement math: `../shared-references/gone.md`.")},
     "delta/SKILL.md: cites ../shared-references/gone.md, which is not in"),
    ("agent cites another plugin's skill", {"plugins/core/agents/planner.md": agent("Use `sim-tips`.")},
     "cites skill sim-tips, which is not available to core plugin users"),
    ("retired skill cited", {HELPER: skill("helper", "Use `obstacle-setup`.")}, "(retired: "),
    ("use_skill", {HELPER: skill("helper", "Call use_skill first.")}, "'use_skill' is retired"),
    ("mcp__ prefix", {"plugins/core/agents/planner.md": agent("Call mcp__viam__list_machines.")}, "'mcp__viam__list_machines' is retired"),
    *[(f"retired tool {name}", {DELTA: skill("delta", f"Call `{name}`, then continue.")}, f"'{name}' is retired")
      for name in ("suggest_save", "add_config_item", "update_config_item", "delete_config_item", "edit_fragment_mods",
                   "read_current_config", "read_current_config_errors_and_warnings", "create_inline_module", "get_fragment_contents")],
    ("obstacle-pack config", {ALPHA: skill("alpha", '{"name": "table", "model": "viam:obstacle-pack:obstacle"}')}, "is retired"),
    ("obstacle-pack in a table", {ALPHA: skill("alpha", "| model | `viam:obstacle-pack:obstacle` |")}, "is retired"),
    ("retired text in a reference file", {"plugins/core/skills/helper/references/table.json": '{"model": "viam:obstacle-pack:obstacle"}'},
     "helper/references/table.json: 'model\": \"viam:obstacle-pack:obstacle' is retired"),
    ("non-markdown under app-skills", {"app-skills/mcp/alpha/scripts/run.py": "x\n"}, "is not markdown"),
    ("nested SKILL.md", {"app-skills/mcp/alpha/references/SKILL.md": skill("references")}, "is not in a skill folder"),
    ("CRLF", {"app-skills/common/gamma/SKILL.md": skill("gamma").replace("\n", "\r\n")}, "CRLF"),
    ("SKILL.md without frontmatter", {"app-skills/common/gamma/SKILL.md": "# Gamma\n"}, "does not start with"),
    ("file directly in a group", {"app-skills/mcp/README.md": "x\n"}, "is a file directly in app-skills/mcp"),
    ("file outside the groups", {"app-skills/README.md": "x\n"}, "is not in app-skills/mcp, app-skills/assistant, app-skills/common"),
    ("folder without SKILL.md", {"app-skills/assistant/empty/references/x.md": "x\n"}, "app-skills/assistant/empty: has no SKILL.md"),
    ("shared-references folder outside the assistant", {"app-skills/common/shared-references/frame-config.md": "x\n"},
     "app-skills/common/shared-references: has no SKILL.md"),
    ("retired text in a shared reference", {SHARED: "Call use_skill first.\n"}, "frame-config.md: 'use_skill' is retired"),
    ("shared reference cites what the assistant can't follow", {SHARED: "Then load `alpha`.\n"},
     "frame-config.md: cites skill alpha, which is not available to the config assistant"),
    ("lowercase skill.md", {"plugins/core/skills/new/skill.md": skill("new")}, "plugins/core/skills/new: has no SKILL.md"),
    ("MCP skill names over 880 bytes", {f"app-skills/common/{'n' * 60}-{i}/SKILL.md": skill(f"{'n' * 60}-{i}") for i in range(14)},
     "retrieve_skill's description has room for 880"),
    ("app skill file over 256 KiB", {"app-skills/mcp/alpha/references/notes.md": "x" * ((256 << 10) + 1)},
     "alpha/references/notes.md: is larger than 256 KiB"),
    ("setup file over 256 KiB", {"assisted-setups/skills/delta/references/notes.md": "x" * ((256 << 10) + 1)},
     "delta/references/notes.md: is larger than 256 KiB"),
    ("card over 256 KiB", {CARD: card(description="x" * (256 << 10))}, "delta.json: is larger than 256 KiB"),
    ("over 200 files for the MCP server", {f"app-skills/common/gamma/references/r{i}.md": "x\n" for i in range(197)},
     "the MCP server refuses the whole copy past 200"),
    ("over 16 MiB for the MCP server", {f"app-skills/mcp/alpha/references/r{i}.md": "x" * (256 << 10) for i in range(64)},
     "the MCP server refuses the whole copy past 16 MiB"),
    ("catalog name differs", {"plugins/sim/.claude-plugin/plugin.json": manifest("simulation")}, "names it simulation"),
    ("catalog source without ./", {".claude-plugin/marketplace.json": catalog(("core", "plugins/core"))}, "is not ./plugins/<folder>"),
    ("catalog source outside plugins/", {".claude-plugin/marketplace.json": catalog(("core", "./core"))}, "is not ./plugins/<folder>"),
    ("remote plugin from github", {".claude-plugin/marketplace.json": catalog(("remote", {"source": "github", "repo": "viam-labs/remote"}))},
     "plugin remote: a plugin from another repo needs a git-subdir source"),
    ("Viam server at another URL", {"plugins/sim/.mcp.json": MCP.replace("app.viam.com", "app.viam.dev")},
     "plugins/sim/.mcp.json: must declare the Viam server exactly as"),
    ("Viam server renamed", {"plugins/sim/.mcp.json": MCP.replace('"viam"', '"viam2"')}, "must declare the Viam server exactly as"),
    ("plugin without the Viam server", {"plugins/sim/.mcp.json": None}, "plugins/sim/.mcp.json: must declare the Viam server"),
    ("MCP servers in plugin.json", {"plugins/sim/.claude-plugin/plugin.json": manifest("sim", mcpServers=json.loads(MCP)["mcpServers"])},
     "declares MCP servers"),
    (".mcp.json without mcpServers", {"plugins/sim/.mcp.json": json.dumps(json.loads(MCP)["mcpServers"])}, "has no mcpServers object"),
    ("descriptions over 4,000", {f"plugins/sim/skills/s{i}/SKILL.md": skill(f"s{i}", description="x" * 1000) for i in range(5)},
     "characters, over 4,000"),
    ("index file not JSON", {CARD: "{"}, "delta.json: cannot be read as JSON"),
    ("index file with NaN", {CARD: card(unknownField=float("nan"))}, "delta.json: cannot be read as JSON: NaN is not JSON"),
    ("index file not an object", {CARD: "[]"}, "delta.json: is not a JSON object"),
    ("index without an id", {CARD: card(id=None)}, "id is not a non-empty string, so the app drops this setup"),
    ("index with a blank name", {CARD: card(name=" ")}, "name is not a non-empty string"),
    ("index without a description", {CARD: card(description=None)}, "has neither a description nor a skillDescription"),
    ("index field of another type", {CARD: card(version=2)}, "version is not a string"),
    ("index features not a list", {CARD: card(features="Frames")}, "features is not a list of distinct strings"),
    ("repeated feature", {CARD: card(features=["Frames", "Frames"])}, "features is not a list of distinct strings"),
    ("index requiresTools not a list", {CARD: card(requiresTools="call_machine_api")}, "requiresTools is not a list of strings"),
    ("index requiresTools entry not a string", {CARD: card(requiresTools=["call_machine_api", 5])}, "requiresTools is not a list of strings"),
    ("index difficulty unknown", {CARD: card(difficulty="expert")}, "difficulty is not beginner, intermediate or advanced"),
    ("index requirements not lists", {CARD: card(requirements={"hardware": "An arm"})}, "requirements is not an object"),
    ("trigger model without an api", {CARD: card(auto_triggers=[{"question": "Set up?", "models": [{"model": "x:delta:arm"}]}])},
     "auto_triggers is not a list of triggers"),
    ("trigger without models or fragments", {CARD: card(auto_triggers=[{"question": "Set up?", "models": []}])}, "auto_triggers is not"),
    ("trigger list of another type", {CARD: card(auto_triggers=[{"question": "Set up?", "models": "", "fragment_ids": ["f1"]}])},
     "auto_triggers is not"),
    ("two cards with one id", {PAGE_2: card(id=" delta", path="skills/delta")},
     "id 'delta' is also the id of assisted-setups/skill-index/delta-page-2.json"),
    ("index path without a SKILL.md", {CARD: card(path="skills/gone")}, "path 'skills/gone' is not a setup's folder"),
    ("index path inside a setup", {CARD: card(path="skills/delta/scripts")}, "path 'skills/delta/scripts' is not a setup's folder"),
    ("setup without a card", {CARD: None, PAGE_2: None, FOLDER_CARD: None},
     "assisted-setups/skills/delta: no card in assisted-setups/skill-index points at it"),
    ("skillReference of a built-in skill", {CARD: card(skillReference="run-assisted-setup")},
     "skillReference 'run-assisted-setup' is not delta, the setup at its path"),
    ("skillReference of another setup", {CARD: card(skillReference="assisted-setup-x")}, "skillReference 'assisted-setup-x' is not delta"),
    ("setup named like a built-in skill", {"assisted-setups/skills/run-assisted-setup/SKILL.md": skill("run-assisted-setup"),
                                           CARD: card(skillReference="run-assisted-setup", path="skills/run-assisted-setup")},
     "the config assistant would get two skills named run-assisted-setup"),
    ("image link to a missing file", {DELTA: skill("delta", "See https://storage.googleapis.com/ai-assistant-assets/gone.webp.")},
     "links https://storage.googleapis.com/ai-assistant-assets/gone.webp, which is not in assisted-setups/images"),
    ("cover image missing", {CARD: card(coverImage="https://storage.googleapis.com/ai-assistant-assets/gone.png")},
     "delta.json: links https://storage.googleapis.com/ai-assistant-assets/gone.png"),
    ("binary file in a setup", {"assisted-setups/skills/delta/assets/photo.png": b"\x89PNG\r\n\x1a\n"}, "photo.png: is binary"),
    ("NUL in a setup's file", {"assisted-setups/skills/delta/references/notes.md": "a\0b"}, "notes.md: is binary"),
    ("image in a folder", {"assisted-setups/images/old/delta.webp": b"RIFF"}, "is in a folder in assisted-setups/images"),
    ("image name unsafe in a URL", {"assisted-setups/images/delta[1].webp": b"RIFF"}, "delta[1].webp: has a name that is not safe in a URL"),
    ("hidden image", {"assisted-setups/images/.delta.webp": b"RIFF"}, ".delta.webp: has a name that is not safe in a URL"),
    ("card name unsafe in a URL", {"assisted-setups/skill-index/delta[1].json": card(id="delta-3")}, "delta[1].json: has a name that is not safe in a URL"),
    ("no card", {CARD: None, PAGE_2: None, FOLDER_CARD: None}, "assisted-setups/skill-index: has no card"),
    ("folder name unsafe in a URL", {"assisted-setups/skill-index/my course/page.json": card(id="delta-4")},
     "my course/page.json: has a name that is not safe in a URL"),
    ("folder file at the top", {"assisted-setups/skill-index/folder.json": json.dumps({"name": "Top"})},
     "skill-index/folder.json: is at the top of skill-index"),
    ("folder file not JSON", {FOLDER: "{"}, "delta/folder.json: cannot be read as JSON"),
    ("folder file not an object", {FOLDER: "[]"}, "delta/folder.json: is not a JSON object"),
    ("folder without a name", {FOLDER: json.dumps({"name": " ", "description": "folder.md"})}, "delta/folder.json: name is not a non-empty string"),
    ("folder description a path", {FOLDER: json.dumps({"name": "Delta", "description": "../folder.md"})},
     "description '../folder.md' is not the name of a .md file next to it"),
    ("folder description not markdown", {FOLDER: json.dumps({"name": "Delta", "description": "folder.txt"})},
     "description 'folder.txt' is not the name of a .md file next to it"),
    ("folder description not a string", {FOLDER: json.dumps({"name": "Delta", "description": ["folder.md"]})},
     "is not the name of a .md file next to it"),
    ("folder description missing", {FOLDER_TEXT: None}, "description names folder.md, which is not in assisted-setups/skill-index/courses/delta"),
    ("folder description links a missing image", {FOLDER_TEXT: "![Gone](https://storage.googleapis.com/ai-assistant-assets/gone.webp)\n"},
     "delta/folder.md: links https://storage.googleapis.com/ai-assistant-assets/gone.webp"),
    ("folder cover image missing", {FOLDER: json.dumps({"name": "Delta", "coverImage": "https://storage.googleapis.com/ai-assistant-assets/gone.png"})},
     "delta/folder.json: links https://storage.googleapis.com/ai-assistant-assets/gone.png"),
    ("folder cover image not https", {FOLDER: json.dumps({"name": "Delta", "coverImage": "images/delta.webp"})},
     "coverImage 'images/delta.webp' is not an https URL"),
    ("folder cover image not a string", {FOLDER: json.dumps({"name": "Delta", "coverImage": 1})}, "coverImage 1 is not an https URL"),
    ("folder link a string", {FOLDER: json.dumps({"name": "Delta", "link": "https://example.com"})}, "link is not an object whose url is an https URL"),
    ("folder link not https", {FOLDER: json.dumps({"name": "Delta", "link": {"url": "http://example.com"}})},
     "link is not an object whose url is an https URL"),
    ("folder link without a label text", {FOLDER: json.dumps({"name": "Delta", "link": {"url": "https://example.com", "label": " "}})},
     "link label is not a non-empty string"),
    ("folder without a card", {"assisted-setups/skill-index/empty/folder.json": json.dumps({"name": "Empty"})},
     "empty/folder.json: has no card in or below its folder"),
    ("no app skill", {p: None for p in GOOD if p.startswith("app-skills/")}, "app-skills: has no skill"),
    ("change without a version raise", {HELPER: skill("helper", "Changed.")}, "raise its version above 1.0.0", "main"),
    ("new file without a version raise", {"plugins/core/skills/helper/references/new.md": "x\n"}, "raise its version above 1.0.0", "main"),
    ("plugin folder not in the catalog", {".claude-plugin/marketplace.json": catalog(("core", "./plugins/core"))},
     "plugins/sim: is not in .claude-plugin/marketplace.json"),
    ("catalog plugin list null", {".claude-plugin/marketplace.json": json.dumps({"name": "viam", "plugins": None})},
     "plugins/core: is not in .claude-plugin/marketplace.json"),
    ("published name gone", {"app-skills/common/gamma/SKILL.md": None}, "skill gamma no longer reaches", "main"),
    ("name gone for one consumer only", {"app-skills/assistant/notes/SKILL.md": None},
     "skill notes no longer reaches the config assistant", "main"),
    ("skill moved to another plugin", {HELPER: None, "plugins/sim/skills/helper/SKILL.md": GOOD[HELPER]},
     "skill helper no longer reaches core plugin users", "main"),
]


class CheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name, value in (("APP_ASSISTANT_SKILLS", {"edit-obstacle", "run-assisted-setup"}),
                            ("RETIRED_SKILLS", {"obstacle-setup": "replaced"})):
            patcher = mock.patch.object(check, name, value)  # the kit's own lists change as skills move in
            patcher.start()
            cls.addClassCleanup(patcher.stop)
        cls.tmp = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, cls.tmp)
        cls.good = Path(cls.tmp, "good")
        write(cls.good, GOOD)
        for args in (["init", "--quiet", "--initial-branch=main"], ["add", "--force", "."],  # whatever the developer's git config
                     ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "--quiet", "--message=good"]):
            subprocess.run(["git", "-C", str(cls.good), *args], check=True)

    def kit(self, changes):
        kit = Path(tempfile.mkdtemp(dir=self.tmp))
        shutil.copytree(self.good, kit, symlinks=True, dirs_exist_ok=True)
        write(kit, changes)
        return kit

    def test_good_kit_passes(self):
        self.assertEqual(check.check(self.kit({}), "main"), [])

    def test_each_rule_rejects_its_bad_example(self):
        for rule, changes, expected, *base in CASES:
            with self.subTest(rule):
                errors = check.check(self.kit(changes), *base)
                self.assertTrue(any(expected in e for e in errors), f"{expected!r} not in {errors}")

    def test_content_at_the_app_limits_passes(self):
        """64 keys in a map, 256 KiB files, and for the MCP server 200 files of 16 MiB in all."""
        kit = self.kit({HELPER: skill("helper", extra="metadata:\n" + "".join(f"  k{i}: v\n" for i in range(64)))})
        served = [p for g in ("mcp", "common") for p in (kit / "app-skills" / g).rglob("*") if p.is_file()]
        full, rest = divmod((16 << 20) - sum(p.stat().st_size for p in served), 256 << 10)
        sizes = [256 << 10] * full + [rest] + [0] * (199 - full - len(served))
        write(kit, {f"app-skills/common/gamma/references/r{i}.md": "x" * n for i, n in enumerate(sizes)})
        self.assertEqual(check.check(kit), [])

    def test_version_raise_and_recorded_retirement_pass(self):
        rename = {"plugins/sim/skills/sim-tips/SKILL.md": None, "plugins/sim/skills/tips/SKILL.md": skill("tips"),
                  "plugins/sim/.claude-plugin/plugin.json": manifest("sim", "1.0.1")}
        self.assertIn("skill sim-tips no longer reaches sim plugin users", "\n".join(check.check(self.kit(rename), "main")))
        mcp_keeps_notes = {"app-skills/assistant/notes/SKILL.md": None, "assisted-setups/skills/delta/SKILL.md": skill("delta")}
        with mock.patch.dict(check.RETIRED_SKILLS, {"sim-tips": "renamed tips", "notes": "the MCP server's only"}):
            self.assertEqual(check.check(self.kit(rename), "main"), [])
            self.assertEqual(check.check(self.kit(mcp_keeps_notes), "main"), [])

    def test_using_viam_lists_the_other_mcp_skills(self):
        others = ["alpha", "gamma", "notes"]
        listing = ("## Other Viam skills\n\n" + "".join(f"- `{n}`: what it does.\n" for n in others[:1]) + "\n### More\n\n"
                   + "".join(f"* `{n}`: what it does.\n" for n in others[1:]) + "\n## Next\n\n- `retrieve_skill`: a tool.\n")
        using = "app-skills/mcp/using-viam/SKILL.md"
        self.assertEqual(check.check(self.kit({using: skill("using-viam", listing)})), [])
        errors = check.check(self.kit({using: skill("using-viam", listing.replace("* `gamma`", "* `gama`"))}))
        self.assertIn("misses ['gamma'] and lists ['gama']", "\n".join(errors))

    @unittest.skipUnless(shutil.which("claude"), "needs Claude Code")
    def test_claude_plugin_validate(self):
        self.assertEqual(check.claude_validate(self.kit({})), [])
        errors = check.claude_validate(self.kit({"plugins/core/agents/planner.md": "# Planner\n\nPlans.\n"}))
        self.assertIn("plugins/core: claude plugin validate refuses it", "\n".join(errors))
        errors = check.claude_validate(self.kit({"plugins/sim/.claude-plugin/plugin.json": '{"name": 5}'}))
        self.assertIn("plugins/sim: claude plugin validate refuses it", "\n".join(errors))
        bare = self.kit({".claude-plugin/marketplace.json": json.dumps({"name": "viam", "owner": {"name": "Viam"}, "plugins": ["remote"]})})
        self.assertIn(".: claude plugin validate refuses it", "\n".join(check.check(bare) + check.claude_validate(bare)))


def write(kit, files):
    for path, content in files.items():
        target = kit / path
        if content is None:
            target.unlink()
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, tuple):
            os.symlink(content[1], target)
        else:
            target.write_bytes(content if isinstance(content, bytes) else content.encode())


if __name__ == "__main__":
    unittest.main()

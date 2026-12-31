#!/usr/bin/env python3
"""The kit's check, run on every pull request and before every publish: python3 tools/check.py

Rejects what the app's skill loaders or the plugin clients would refuse, and what breaks the kit's own
rules. Versions and published skill names are compared with --base (default origin/main, else main).
Needs Python 3.9 or later, git, and Claude Code for `claude plugin validate`.
"""

from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

# Config assistant skills that are only in the app, until they move into app-skills/assistant. None now.
APP_ASSISTANT_SKILLS: set[str] = set()
# Until APP-18846, skills read the config assistant's shared files as ../shared-references/<file>. Those files are gone.
SHARED_REFERENCES = "../shared-references/"
VIAM_MCP = {"viam": {"type": "http", "url": "https://app.viam.com/mcp"}}  # every plugin's .mcp.json declares it

# Published skill names that are gone on purpose, with why. A retired name is not used again.
RETIRED_SKILLS = {
    "obstacle-setup": "viam-agentic-kit 0.2.0: the MCP server's set-up-obstacles replaces it",
    "sim-workcell-design": "viam-agentic-kit 0.1.0 (#5): renamed workcell-design",
    "try-task-palletize": "viam-agentic-kit 0.3.1: Line up the blocks replaces Palletize as the simpler Try task",
}

# Text no skill or agent may contain, with why. Skill scripts are code and are not searched.
RETIRED_PATTERNS = {
    r"\buse_skill\b": "skills load with retrieve_skill",
    r"\bmcp__\w+": "name tools by their bare names: the mcp__ prefix depends on the client",
    r"""\bmodel["'`]?\s*[:=|]\s*["'`]?viam:obstacle-pack:obstacle(?![\w:-])""": "new obstacles are rdk:builtin:obstacle",
    r"\bsuggest_save\b": "every write saves at once, so there is no save step",
    r"\badd_config_item\b": "use add_machine_config_item, or add_fragment_config_item on a fragment",
    r"\bupdate_config_item\b": "use update_machine_config_item, or update_fragment_config_item on a fragment",
    r"\bdelete_config_item\b": "use delete_machine_config_item, or delete_fragment_config_item on a fragment",
    r"\bedit_fragment_mods\b": "set a fragment override on a machine with set_machine_config_properties",
    r"\bread_current_config\b": "renamed read_draft_config",
    r"\bread_current_config_errors_and_warnings\b": "renamed read_draft_config_errors_and_warnings",
    r"\bcreate_inline_module\b": "renamed create_machine_inline_module; on a fragment, create_fragment_inline_module",
    r"\bget_fragment_contents\b": "renamed read_fragment_config",
}

FIELDS = ("name", "description", "license", "compatibility", "metadata", "allowed-tools")
SKILL_NAME = r"[a-z0-9]+(?:-[a-z0-9]+)*"
TOOL_NAMES = r"[a-z][a-z0-9_]*(?: [a-z][a-z0-9_]*)*"  # metadata.requires-tools: the tools a skill needs, for the app to check
HOME = re.compile(r"(app-skills/(?:mcp|assistant|common)|assisted-setups/skills|plugins/([^/]+)/skills)/([^/]+)/SKILL\.md")
GROUPS = ("app-skills/mcp", "app-skills/assistant", "app-skills/common")
URL_SAFE = re.compile(r"[A-Za-z0-9._~-]+")
INDEX = "assisted-setups/skill-index"
FOLDER_FILE = "folder.json"  # in a folder of cards: the folder's name, description file, cover image and link in the app's list
MCP, ASSISTANT = "the MCP server", "the config assistant"

# A citation: a known skill name in backticks, a retrieve_skill call's quoted name and path, or a skill://viam/ address.
BACKTICKED = re.compile(rf"`({SKILL_NAME})`")
NAME_ARG = re.compile(r"""\bname["'`]?\s*[:=]?\s*["'`]([\w-]+)["'`]""")
PATH_ARG = re.compile(r"""\bpath["'`]?\s*[:=]?\s*["'`]([^"'`\s]+)["'`]""")
ADDRESS = re.compile(r"skill://viam/([\w-]+)(?:/([\w./-]*\w))?")
# A shared reference's path, checked wherever the text has it: a skill can cite one in any wording.
SHARED_PATH = re.compile(rf"{re.escape(SHARED_REFERENCES)}([\w./-]*\w)")

# A link to a file at the root of the bucket the app reads, where the publish copies assisted-setups/images.
IMAGE = re.compile(r"""https?://storage\.googleapis\.com/ai-assistant-assets/([^\s"'()<>`]+)""")


def https(value) -> bool:
    return isinstance(value, str) and re.fullmatch(r"https://[^\s/]+(/\S*)?", value) is not None


def nonempty(value) -> bool:
    return isinstance(value, str) and value.strip() != ""


def not_json(constant: str):
    """Python's json reads NaN and Infinity; the app's Go and browser readers refuse a card that holds one."""
    raise ValueError(f"{constant} is not JSON")


def texts(value) -> bool:
    """None, or a list of distinct strings: the app's list of setups breaks on a repeated one."""
    return value is None or (isinstance(value, list) and all(isinstance(v, str) for v in value) and len(set(value)) == len(value))


def trigger(value) -> bool:
    """An auto trigger the browser keeps: a question, and models or fragment ids it can read."""
    if not isinstance(value, dict):
        return False
    models = [] if value.get("models") is None else value["models"]
    fragments = [] if value.get("fragment_ids") is None else value["fragment_ids"]
    return (nonempty(value.get("question")) and isinstance(models, list) and isinstance(fragments, list) and bool(models or fragments)
            and all(isinstance(m, dict) and nonempty(m.get("api")) and nonempty(m.get("model")) for m in models)
            and all(nonempty(f) for f in fragments))


# The optional fields of a setup's index file and the types the app's readers need: Go's skillCatalogEntry
# (inference/assistant_assets.go) drops a file with any field of another type; the browser's parseTutorial
# (ui/src/lib/api/assisted-setup.ts) drops what it can't read without a word. Other fields are free.
INDEX_FIELDS = {
    **{key: ("a string", lambda v: isinstance(v, str)) for key in ("description", "skillDescription", "shortDescription",
                                                                   "estimatedTime", "coverImage", "author", "version", "lastUpdated")},
    "difficulty": ("beginner, intermediate or advanced", lambda v: v in ("beginner", "intermediate", "advanced")),
    "features": ("a list of distinct strings", texts),
    "requiresTools": ("a list of strings", lambda v: isinstance(v, list) and all(isinstance(t, str) for t in v)),
    "requirements": ("an object whose hardware and optional are lists of distinct strings",
                     lambda v: isinstance(v, dict) and texts(v.get("hardware")) and texts(v.get("optional"))),
    "auto_triggers": ("a list of triggers, each a question with models (api and model) or fragment_ids",
                      lambda v: isinstance(v, list) and all(map(trigger, v))),
}

# Plain YAML values that some parser reads as a bool, null, number or date instead of a string.
NOT_A_STRING = re.compile(r"""(?ix) ~ | null | true | false | yes | no | on | off | y | n | <<
    | [-+]? (?: \d[\d_]* (?: \.[\d_]* )? | \.\d[\d_]* ) (?: e[-+]?\d+ )?
    | [-+]? \. (?: inf | nan ) | [-+]? (?: 0x[\da-f_]+ | 0o[-+]?[0-7_]+ | 0b[-+]?[01_]+ )
    | \d+ (?: :[0-5]?\d )+ (?: \.\d* )? | \d{4}-\d\d?-\d\d? (?: [t\s] \s* \d .* )?""")


def not_a_string(token: str) -> bool:
    return bool(NOT_A_STRING.fullmatch(token) or NOT_A_STRING.fullmatch(token.replace("_", "")))  # yaml.v3 drops _ in numbers


def scalar(value: str) -> str:
    """Reads a one-line YAML value that every parser reads as the same string, or raises ValueError(why)."""
    if value.startswith('"'):
        if re.fullmatch(r'"(?:[^"\\]|\\["\\])*"', value):
            return json.loads(value)
        raise ValueError('is not one double-quoted string with only \\" and \\\\ escapes')
    if value.startswith("'"):
        quoted = re.fullmatch(r"'((?:[^']|'')*)'", value)
        if quoted:
            return quoted[1].replace("''", "'")
        raise ValueError("is not one single-quoted string")
    if value[:1] in ("|", ">"):
        raise ValueError("is a multi-line value: write it on one line")
    if value.startswith("#") or " #" in value:
        raise ValueError("has a YAML comment: remove it, or quote the value")
    if not value or value[0] in "-?:,[]{}&*!%@`" or ": " in value or value.endswith(":") or not_a_string(value):
        raise ValueError("is not text that YAML reads as a string: quote it")
    return value


def frontmatter(text: str) -> tuple[dict, str | None]:
    """Reads a SKILL.md's frontmatter as the app's loader frames it, accepting only the YAML that the app's
    parser (yaml.v3) and every client read alike: `key: value` lines, and `metadata:` over indented ones."""
    if not text.startswith("---\n"):
        return {}, "does not start with a --- frontmatter line"
    block, closed, _ = text[4:].partition("\n---\n")
    if not closed:
        return {}, "frontmatter is not closed with a --- line"
    if any(c not in " \n" and unicodedata.category(c)[0] in "CZ" for c in block):
        return {}, "frontmatter has a tab, an unusual space or an invisible character"
    fields, parent, indent = {}, None, None  # parent: the field whose indented lines follow
    for line in block.split("\n"):
        if not line.strip(" ") or line.lstrip(" ").startswith("#"):
            continue
        m = re.fullmatch(r"( *)([\w.-]{1,1024}):(?: +(.*))?", line)
        pad = m[1] if m else ""
        if not m or not_a_string(m[2]) or (pad and (parent is None or indent not in (None, pad))):
            return {}, f"cannot read frontmatter line {line.strip(' ')!r}: write key: value on one line"
        key, value = m[2], (m[3] or "").strip(" ")
        if pad:
            target, label, indent = fields[parent], f"{parent}.{key}", pad
        else:
            target, label, parent, indent = fields, key, None, None
        if key in target:
            return {}, f"frontmatter has {label} twice"
        if len(target) == 64:
            return {}, f"frontmatter{f' {parent}' if pad else ''} has more than 64 keys: the app refuses a bigger map"
        if not value and not pad:
            fields[key], parent = {}, key  # a map follows; with nothing under it, the field has no value
            continue
        try:
            target[key] = scalar(value)
        except ValueError as why:
            return {}, f"frontmatter {label}: {value!r} {why}"
    return fields, None


def citations(text: str, known: set) -> list[tuple[str, str | None]]:
    """Every (skill, path or None) the text cites."""
    cited = [(n, None) for n in BACKTICKED.findall(text) if n in known] + ADDRESS.findall(text)
    for call in re.finditer(r"retrieve_skill", text):  # its arguments follow, up to a full stop, a blank line or the next call
        args = re.split(r"retrieve_skill|\n\s*\n|\.\s", text[call.end():call.end() + 200], maxsplit=1)[0]
        name, path = NAME_ARG.search(args), PATH_ARG.search(args)
        if name:
            cited.append((name[1], path[1] if path else None))
    return [(name, path or None) for name, path in cited]


def audiences(home: str, plugin: str | None) -> tuple:
    """Who gets a skill kept in this home folder (plugin users also get the MCP server's)."""
    return {"app-skills/mcp": (MCP,), "app-skills/common": (MCP, ASSISTANT), "app-skills/assistant": (ASSISTANT,),
            "assisted-setups/skills": (ASSISTANT,)}.get(home, (f"{plugin} plugin users",))


def git(kit: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(kit), *args], capture_output=True, text=True, check=True).stdout


def listed(kit: Path) -> list[str]:
    """Every file git would commit: tracked or new, and not ignored."""
    paths = git(kit, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    return sorted({p for p in paths if p and os.path.lexists(kit / p)})


def plugin_folders(paths: list[str]) -> list[str]:
    return sorted({p.split("/")[1] for p in paths if p.startswith("plugins/") and p.count("/") >= 2})


def semver(version) -> tuple:
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version) if isinstance(version, str) else None
    return tuple(map(int, m.groups())) if m else (-1,)


def check(kit: Path, base: str | None = None) -> tuple[list[str], list[str]]:
    """Returns (errors, warnings) for the kit at `kit`, a git work tree. A warning is a limit the app works around.
    With `base`, compares with it too."""
    errors, warnings = [], []

    def err(where: str, message: str):
        errors.append(f"{where}: {message}")

    def read(path: str) -> str:
        try:
            return (kit / path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            err(path, "is not UTF-8")
            return ""

    def read_json(path: str) -> dict:
        try:
            data = json.loads((kit / path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            err(path, f"cannot be read as JSON: {e}")
            return {}
        return data if isinstance(data, dict) else {}

    published = [p for p in listed(kit) if p.split("/")[0] in ("app-skills", "assisted-setups", "plugins")]
    for p in published:
        if (kit / p).is_symlink():
            err(p, "is a symlink: Codex drops symlinks, so every file is a real file")
    published = [p for p in published if not (kit / p).is_symlink()]
    for p in published:
        if (p.startswith(("app-skills/", "assisted-setups/skills/", "assisted-setups/skill-index/"))
                and (kit / p).stat().st_size > 256 << 10):
            err(p, "is larger than 256 KiB: the app refuses a bigger file")

    # Skills, anywhere in the kit
    skills = {}
    for p in published:
        if p.rsplit("/", 1)[-1] != "SKILL.md":
            continue
        m = HOME.fullmatch(p)
        if not m:
            err(p, "is not in a skill folder: app-skills/<mcp|assistant|common>/<skill>/, "
                   "assisted-setups/skills/<skill>/ or plugins/<plugin>/skills/<skill>/")
            continue
        folder = p[: -len("/SKILL.md")]
        skill = skills[folder] = {"folder": folder, "home": m[1], "plugin": m[2], "name": m[3],
                                  "files": {q[len(folder) + 1:] for q in published if q.startswith(folder + "/")}}
        for f in sorted(skill["files"]):
            parts = f.split("/")
            if any(part.startswith(".") for part in parts):
                err(f"{folder}/{f}", "is hidden: clients and the publish skip hidden files")
            elif not all(URL_SAFE.fullmatch(part) for part in parts):
                err(f"{folder}/{f}", "has a name that is not safe in a URL: use letters, digits, '.', '_', '-', '~'")
        fields, problem = frontmatter(read(p))
        if problem:
            err(p, problem)
        for key, value in fields.items():
            if key not in FIELDS:
                err(p, f"frontmatter field {key} is not one of {', '.join(FIELDS)}")
            elif key == "metadata" and not (isinstance(value, dict) and value):
                err(p, "metadata is not a map of strings")
            elif key != "metadata" and not isinstance(value, str):
                err(p, f"{key} is not a string")
        name, description = fields.get("name"), fields.get("description")
        if not problem:
            if name != m[3]:
                err(p, f"name {name!r} is not the folder name {m[3]!r}")
            if not (isinstance(name, str) and len(name) <= 64 and re.fullmatch(SKILL_NAME, name)):
                err(p, f"name {name!r} is not lowercase letters, digits and single hyphens, at most 64 characters")
            if not (isinstance(description, str) and 0 < len(description) <= 1024):
                err(p, "description is empty or longer than 1,024 characters")
            requires = fields["metadata"].get("requires-tools") if isinstance(fields.get("metadata"), dict) else None
            if requires is not None and not re.fullmatch(TOOL_NAMES, requires):
                spaced = " ".join(re.split(r"[\s,]+", requires.strip(" ,")))
                hint = f"; write {spaced!r}" if re.fullmatch(TOOL_NAMES, spaced) else ""
                err(p, f"metadata.requires-tools {requires!r} is not tool names of lowercase letters, digits and underscores, separated by single spaces{hint}")
        skill["description"] = description if isinstance(description, str) else ""
    for folder in sorted({"/".join(p.split("/")[:i]) for p in published for i in range(3, p.count("/") + 1)}):
        if HOME.fullmatch(folder + "/SKILL.md") and folder not in skills:
            err(folder, "has no SKILL.md")  # clients skip such a folder without a word

    # Who gets which skill: no consumer gets one name twice.
    plugins = plugin_folders(published)
    homes = {MCP: (("app-skills/mcp", "app-skills/common"), ()),
             ASSISTANT: (("app-skills/assistant", "app-skills/common", "assisted-setups/skills"), APP_ASSISTANT_SKILLS)}
    for plugin in plugins:
        homes[f"{plugin} plugin users"] = ((f"plugins/{plugin}/skills", "app-skills/mcp", "app-skills/common"), ())
    where = lambda s: s["folder"] if s else "the app's own skills"  # noqa: E731
    gets = {}
    for consumer, (folders, app_skills) in homes.items():
        got = gets[consumer] = {}
        for name, s in [(s["name"], s) for s in skills.values() if s["home"] in folders] + [(n, None) for n in sorted(app_skills)]:
            if name in got:
                err(where(s or got[name]), f"{consumer} would get two skills named {name}: {where(got[name])} and {where(s)}")
            got.setdefault(name, s)

    def follow(consumer: str, name: str, path: str | None) -> str | None:
        if name not in gets[consumer]:
            retired = f" (retired: {RETIRED_SKILLS[name]})" if name in RETIRED_SKILLS else ""
            return f"cites skill {name}, which is not available to {consumer}{retired}"
        target = gets[consumer][name]
        if path is None or target is None or SHARED_PATH.fullmatch(path):
            return None  # ponytail: the files of skills only in the app are unknown
        return None if path in target["files"] else f"cites {name}/{path}, which does not exist"

    # Citations and retired text, in skill files (scripts aside) and plugin agents
    readers = []
    for s in skills.values():
        consumers = [c for c, (folders, _) in homes.items() if s["home"] in folders]
        for f in sorted(s["files"]):
            if f.startswith("scripts/"):
                continue
            try:
                readers.append((f"{s['folder']}/{f}", (kit / s["folder"] / f).read_bytes().decode("utf-8"), consumers))
            except UnicodeDecodeError:
                if f.endswith(".md"):
                    err(f"{s['folder']}/{f}", "is not UTF-8")
    readers += [(p, read(p), [f"{p.split('/')[1]} plugin users"]) for p in published
                if re.fullmatch(r"plugins/[^/]+/agents/[^/]+\.md", p)]
    index_json = [p for p in published if p.startswith(INDEX + "/") and p.lower().endswith(".json")]
    folder_files = [p for p in index_json if p.rsplit("/", 1)[1] == FOLDER_FILE]
    index_files = [p for p in index_json if p not in folder_files]
    readers += [(p, read(p), []) for p in index_files]  # a setup's card and the description the assistant reads
    for p in folder_files:
        folder = p.rsplit("/", 1)[0]
        if folder == INDEX:
            err(p, "is at the top of skill-index, which is not a folder: the app ignores it")
            continue
        if not any(q.startswith(folder + "/") for q in index_files):
            err(p, "has no card in or below its folder, so the app never shows the folder")
        try:
            entry = json.loads(read(p), parse_constant=not_json)
        except ValueError as e:
            err(p, f"cannot be read as JSON: {e}")
            continue
        if not isinstance(entry, dict):
            err(p, "is not a JSON object")
            continue
        if not nonempty(entry.get("name")):
            err(p, "name is not a non-empty string, so the app shows the folder under its directory's name, without a description")
        readers.append((p, read(p), []))  # the app shows its cover image
        cover, link = entry.get("coverImage"), entry.get("link")
        if cover is not None and not https(cover):
            err(p, f"coverImage {cover!r} is not an https URL, so the app shows the folder icon instead")
        if link is not None and not (isinstance(link, dict) and https(link.get("url"))):
            err(p, "link is not an object whose url is an https URL, so the app shows no link")
        elif link is not None and "label" in link and not nonempty(link["label"]):
            err(p, "link label is not a non-empty string")
        description = entry.get("description")
        if description is None:
            continue
        if not (isinstance(description, str) and URL_SAFE.fullmatch(description) and description.endswith(".md")):
            err(p, f"description {description!r} is not the name of a .md file next to it, such as folder.md")
        elif f"{folder}/{description}" not in published:
            err(p, f"description names {description}, which is not in {folder}")
        else:
            readers.append((f"{folder}/{description}", read(f"{folder}/{description}"), []))  # the app renders its links and images
    images = {p[len("assisted-setups/images/"):] for p in published if p.startswith("assisted-setups/images/")}
    known = {s["name"] for s in skills.values()} | APP_ASSISTANT_SKILLS | set(RETIRED_SKILLS)
    for p, text, consumers in readers:
        for pattern, why in RETIRED_PATTERNS.items():
            found = re.search(pattern, text.replace("\\_", "_"))
            if found:
                err(p, f"{found[0]!r} is retired: {why}")
        for link in IMAGE.finditer(text):
            if link[1].rstrip(".,") not in images:
                err(p, f"links {link[0].rstrip('.,')}, which is not in assisted-setups/images")
        for name, path in citations(text, known):
            problem = next(filter(None, (follow(c, name, path) for c in consumers)), None)
            if problem:
                err(p, problem)
        for ref in SHARED_PATH.findall(text):
            err(p, f"cites {SHARED_REFERENCES}{ref}: skills no longer read that folder; "
                   "cite the skill that holds the text by its name and path")

    # Under app-skills/
    for p in published:
        if p.startswith("app-skills/"):
            if not p.endswith(".md"):
                err(p, "is not markdown: the app serves only .md files")
            if b"\r" in (kit / p).read_bytes():
                err(p, "has CRLF line endings: the app reads LF only")
            if p.rsplit("/", 1)[0] in GROUPS:
                err(p, f"is a file directly in {p.rsplit('/', 1)[0]}: each skill is a folder")
            elif not p.startswith(tuple(f"{g}/" for g in GROUPS)):
                err(p, f"is not in {', '.join(GROUPS)}, the folders the publish copies")
    if not any(s["home"] in GROUPS for s in skills.values()):
        err("app-skills", "has no skill, so a publish would point app-skills/current at an empty copy; "
                          "merge main into a branch from before the app skills moved in")
    served = [p for p in published if p.startswith(tuple(f"{g}/" for g in GROUPS))]  # the app reads all three in one load
    if len(served) > 200:
        err("app-skills", f"app-skills/mcp, app-skills/assistant and app-skills/common hold {len(served)} files: "
                          "the app refuses the whole copy past 200")
    size = sum((kit / p).stat().st_size for p in served)
    if size > 16 << 20:
        err("app-skills", f"app-skills/mcp, app-skills/assistant and app-skills/common hold {size:,} bytes: "
                          "the app refuses the whole copy past 16 MiB")
    names = ", ".join(sorted(gets[MCP])).encode()
    if len(names) > 880:  # the app reports mcp_skill_names_cut and leaves the other names out
        warnings.append(f"app-skills: the MCP server's skill names take {len(names)} bytes joined with ', '; "
                        "retrieve_skill's description has room for 880, so it lists only the names that fit, "
                        "and agents that follow using-viam skip the others")
    if "app-skills/mcp/using-viam" in skills:
        p = "app-skills/mcp/using-viam/SKILL.md"
        section = re.search(r"^## Other Viam skills\n(.*?)(?=^#{1,2} |\Z)", read(p), re.M | re.S)
        listed_names = set(re.findall(rf"^\s*[-*+] `({SKILL_NAME})`", section[1], re.M)) if section else set()
        others = set(gets[MCP]) - {"using-viam"}
        if listed_names != others:
            err(p, f"'## Other Viam skills' misses {sorted(others - listed_names)} and lists {sorted(listed_names - others)}, "
                   "unlike app-skills/mcp and app-skills/common")

    # Under assisted-setups/
    for p in published:
        if p.startswith("assisted-setups/skills/"):
            try:
                binary = "\0" in (kit / p).read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                binary = True
            if binary:
                err(p, "is binary: the app reads every file in a setup's folder as text; "
                       "put images in assisted-setups/images and link them")
        elif p.startswith("assisted-setups/images/") and p.count("/") > 2:
            err(p, "is in a folder in assisted-setups/images: the publish copies only the files directly in it")
        elif p.startswith(("assisted-setups/images/", "assisted-setups/skill-index/")) and not all(  # gcloud reads [ ] * ? as wildcards
                URL_SAFE.fullmatch(part) and not part.startswith(".") for part in p.split("/")[2:]):
            err(p, "has a name that is not safe in a URL: use letters, digits, '.', '_', '-', '~', not starting with '.'")
    setups, ids = {folder for folder, s in skills.items() if s["home"] == "assisted-setups/skills"}, {}
    carded = set()
    for p in index_files:
        try:
            entry = json.loads(read(p), parse_constant=not_json)
        except ValueError as e:
            err(p, f"cannot be read as JSON: {e}")
            continue
        if not isinstance(entry, dict):
            err(p, "is not a JSON object")
            continue
        for key in ("id", "name", "skillReference", "assistedSetupMessage", "path"):
            if not nonempty(entry.get(key)):
                err(p, f"{key} is not a non-empty string, so the app drops this setup")
        if nonempty(entry.get("id")) and ids.setdefault(entry["id"].strip(), p) != p:  # the app trims ids
            err(p, f"id {entry['id']!r} is also the id of {ids[entry['id'].strip()]}: the app's list of setups breaks on a repeated id")
        if not (nonempty(entry.get("description")) or nonempty(entry.get("skillDescription"))):
            err(p, "has neither a description nor a skillDescription, so the app drops this setup")
        for key, (kind, ok) in INDEX_FIELDS.items():
            if entry.get(key) is not None and not ok(entry[key]):
                err(p, f"{key} is not {kind}")
        path, reference = entry.get("path"), entry.get("skillReference")
        folder = "assisted-setups/" + posixpath.normpath("/" + path.strip()).lstrip("/") if nonempty(path) else ""
        carded.add(folder)
        if folder and folder not in setups:
            err(p, f"path {path!r} is not a setup's folder with a SKILL.md in assisted-setups/skills")
        elif folder and nonempty(reference) and reference != folder.rsplit("/", 1)[1]:  # so no setup takes another skill's name
            err(p, f"skillReference {reference!r} is not {folder.rsplit('/', 1)[1]}, the setup at its path")
    for folder in sorted(setups - carded):
        err(folder, "no card in assisted-setups/skill-index points at it, so the app neither lists nor loads it: "
                    "add or fix one, or delete the folder")
    if not index_files:  # no opt-in: while prod/ has no card, app.viam.com shows staging's setups
        err("assisted-setups/skill-index", "has no card, so a publish would remove every setup; "
                                           "keep one, or merge main into a branch from before the setups moved in")

    # Plugins
    catalog, cataloged = ".claude-plugin/marketplace.json", set()
    for entry in read_json(catalog).get("plugins") or []:
        source = entry.get("source") if isinstance(entry, dict) else None
        if not isinstance(source, str):  # a plugin in another repo: tools/check_install.py installs it
            if isinstance(source, dict) and source.get("source") != "git-subdir":
                err(catalog, f"plugin {entry.get('name')}: a plugin from another repo needs a git-subdir source: with a "
                             "github or url source, Codex skips or fails it and Claude Code installs it without its skills")
            continue
        if not re.fullmatch(r"\./plugins/[^/]+/?", source):
            err(catalog, f"plugin {entry.get('name')}: source {source} is not ./plugins/<folder>")
            continue
        cataloged.add(source.split("/")[2])  # ./plugins/<folder>
        named = read_json(f"{source}/.claude-plugin/plugin.json").get("name")
        if named != entry.get("name"):
            err(catalog, f"plugin {entry.get('name')}: its manifest in {source} names it {named}")
    for plugin in plugins:
        manifest, mcp_json = f"plugins/{plugin}/.claude-plugin/plugin.json", f"plugins/{plugin}/.mcp.json"
        if "mcpServers" in read_json(manifest):
            err(manifest, "declares MCP servers: declare them in the plugin's .mcp.json")
        servers = read_json(mcp_json).get("mcpServers") if mcp_json in published else {}
        if not isinstance(servers, dict):
            err(mcp_json, "has no mcpServers object")
            continue
        viam = {k: v for k, v in servers.items() if k == "viam" or re.search(r"viam\.(com|dev)", json.dumps(v))}
        if viam != VIAM_MCP:
            err(mcp_json, f"must declare the Viam server exactly as {json.dumps(VIAM_MCP)}, not {json.dumps(viam)}")
    for plugin in plugins:
        total = sum(len(s["description"]) for s in skills.values() if s["plugin"] == plugin)
        if total > 4000:
            err(f"plugins/{plugin}/skills", f"skill descriptions add up to {total} characters, over 4,000")
    for plugin in sorted(set(plugins) - cataloged):
        err(f"plugins/{plugin}", f"is not in {catalog}: list it there, or delete the folder")

    # Compared with base
    if base:
        try:
            fork = git(kit, "merge-base", base, "HEAD").strip()
        except subprocess.CalledProcessError:
            err(base, f"cannot compare with {base}: fetch it, for example git fetch origin main")
            return list(dict.fromkeys(errors)), warnings
        old = {}
        for p in git(kit, "ls-tree", "-r", "--name-only", fork, "--", "app-skills", "assisted-setups", "plugins").splitlines():
            m = HOME.fullmatch(p)
            for audience in audiences(m[1], m[2]) if m else ():
                old.setdefault((audience, m[3]), m[0][: -len("/SKILL.md")])
        lost = {}
        for (audience, name), folder in sorted(old.items()):
            if name not in gets.get(audience, {}) and name not in RETIRED_SKILLS:
                lost.setdefault((name, folder), []).append(audience)
        for (name, folder), who in lost.items():
            err(folder, f"skill {name} no longer reaches {' or '.join(who)} as it does on {base}; "
                        "if that is intended, add it to RETIRED_SKILLS in tools/check.py")
        for s in skills.values():
            if s["name"] in RETIRED_SKILLS and s["name"] not in {name for _, name in old}:
                err(s["folder"], f"skill {s['name']} is retired ({RETIRED_SKILLS[s['name']]}): pick a new name")
        for plugin in plugins:
            manifest = f"plugins/{plugin}/.claude-plugin/plugin.json"
            try:
                was = json.loads(git(kit, "show", f"{fork}:{manifest}"))["version"]
            except (subprocess.CalledProcessError, ValueError, KeyError, TypeError):
                continue  # a new plugin
            changed = git(kit, "diff", "--name-only", fork, "--", f"plugins/{plugin}")
            changed += git(kit, "ls-files", "--others", "--exclude-standard", "--", f"plugins/{plugin}")
            if changed.strip() and semver(read_json(manifest).get("version")) <= semver(was):
                err(manifest, f"plugins/{plugin} changed since {base}: raise its version above {was}")
    return list(dict.fromkeys(errors)), warnings


def claude_validate(kit: Path) -> list[str]:
    """Runs `claude plugin validate` at the kit's root, and with --strict in each plugin folder git knows: Claude Code
    only warns about an agent without a description, then offers it as just 'Agent from <plugin> plugin'."""
    claude = shutil.which("claude")
    if not claude:
        return ["claude: not found; install Claude Code (npm install --global @anthropic-ai/claude-code)"]
    errors = []
    for folder in ["."] + [f"plugins/{p}" for p in plugin_folders(listed(kit))]:
        strict = ["--strict"] if folder != "." else []  # the catalog has no description, which --strict refuses
        run = subprocess.run([claude, "plugin", "validate", *strict, str(kit / folder)], capture_output=True, text=True)
        if run.returncode:
            errors.append(f"{folder}: claude plugin validate refuses it:\n{run.stdout}{run.stderr}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--base", help="the ref to compare versions and skill names with (default: origin/main, else main)")
    parser.add_argument("--kit", type=Path, default=Path(__file__).resolve().parent.parent,
                        help="the kit's work tree to check (default: the one holding this script)")
    args = parser.parse_args()
    kit = args.kit.resolve()
    base = args.base or ("origin/main" if subprocess.run(["git", "-C", str(kit), "rev-parse", "--verify", "--quiet", "origin/main"],
                                                         capture_output=True).returncode == 0 else "main")
    errors, warnings = check(kit, base)
    errors += claude_validate(kit)
    for warning in warnings:  # in CI, an annotation on the pull request
        print(f"::warning::{warning}" if os.environ.get("GITHUB_ACTIONS") else f"warning: {warning}")
    print("\n".join(errors) if errors else f"The kit passes its check against {base}.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

# Contributing

Anyone at Viam can add or change a skill in this repository. This guide says where a skill goes, how to add each kind, how to try a change, and what happens once it merges. The [README](README.md) has the details.

## Where a skill goes

The folder a skill is in decides who reads it:

| Folder | Who reads it |
| --- | --- |
| `assisted-setups/skills/<setup>/` | The config assistant, from the setup's card in the app or when a request matches the card |
| `plugins/<plugin>/skills/<skill>/` | People who install that plugin in their AI client, such as Claude Code, Codex or Cursor |
| `app-skills/mcp/<skill>/` | The MCP server, so every MCP client, plugin users included |
| `app-skills/assistant/<skill>/` | The config assistant |
| `app-skills/common/<skill>/` | Both the MCP server and the config assistant |

To pick one, answer these questions in order and stop at the first yes:

1. **Is it a guided flow with a card in the app?** It is an assisted setup: see [Add an assisted setup](#add-an-assisted-setup).
2. **Does it need the user's own computer,** the one their AI client runs on, for a shell, local files, or a script or program that runs there? It goes in a plugin: see [Add a plugin skill with scripts](#add-a-plugin-skill-with-scripts).
3. **Otherwise the app serves it. Which product needs it?** The MCP server only: `app-skills/mcp`. The config assistant only: `app-skills/assistant`. Both: `app-skills/common`, which holds facts that don't depend on a product's tools, and steps that use only tools both products offer. See [Add a skill that uses Viam MCP tools](#add-a-skill-that-uses-viam-mcp-tools).

Every skill follows these rules:

- A skill has one home, and no reader gets two skills with the same name. The MCP server and the config assistant may each have their own skill with one name, as with `resource-notes`.
- A skill that only needs Viam MCP tools is served by the MCP server and never copied into a plugin. A plugin skill that needs such a skill names it, and the agent loads it with `retrieve_skill`.
- Knowledge that several skills share is its own skill in `app-skills/common`, which they cite by name and path. No file is shared by relative path or symlink.
- Skill names are public. To rename or remove a published skill, add its old name to `RETIRED_SKILLS` in `tools/check.py` with the reason. A retired name is never used again.

The MCP server and the config assistant serve `app-skills/` from what this repository [publishes](README.md#publishing), so those skills change here and nowhere else. The app still compiles in an old copy of the assistant's skills, in `inference/templates/assistant/skills`, but serves it only when it runs with `--assistant-app-skills=false`: don't change it.

## Write the skill

A skill is an [Agent Skills](https://agentskills.io/specification) folder: a `SKILL.md`, plus `references/` for longer text the agent reads when it needs it and, in a plugin, `scripts/`. The `SKILL.md` starts with frontmatter:

```markdown
---
name: set-up-camera
description: Add a camera to a machine and check that it returns images. Use when the user wants to add, configure or test a camera.
metadata:
  requires-tools: "add_machine_config_item read_machine_config"
---
```

- `name` is the folder's name: lowercase letters, digits and single hyphens, at most 64 characters.
- `description` says what the skill does and when to load it, in at most 1,024 characters. An agent picks a skill by its description.
- The other fields allowed are `license`, `compatibility`, `allowed-tools` and `metadata`, a map of strings.
- Write every value on one line, and quote a value that YAML could read as something other than a string, such as `"true"`.
- `metadata.requires-tools` names the tools the skill can't work without, separated by single spaces. A product that lacks one of them doesn't offer the skill. The app ignores an assisted setup's frontmatter: a setup names its tools in its card's `requiresTools`.
- `metadata.machine-only: "true"` offers a config assistant skill only in chats on a machine, for a skill that needs a live machine.

In the text:

- Name tools by their bare names, such as `read_machine_config`: the prefix a client puts in front of a tool depends on the client. Use only current names; see [Tools](#tools).
- Under `app-skills/`, name only tools that every product serving the skill offers, even in passing or in an example. Each product leaves out a whole skill whose files name a tool it doesn't offer, and the check can't see this. In the chats where the config assistant serves skills, on a machine or a fragment, it has no tool that acts across an organization, such as `list_machines`, and it never has `set_machine_config`. The MCP server has no `web_search`.
- Cite another skill by its name in backticks, and one of its files by name and path: `retrieve_skill` with `name` `obstacle-model` and `path` `references/placement-math.md`. Cite only skills that all of your skill's readers get: a common skill cites no product's own skill.
- Link the skill's own files by relative path, such as `[references/setup.md](references/setup.md)`. The check doesn't follow these links, so make sure each file exists.
- Under `app-skills/`, a skill holds only markdown files with LF line endings, each at most 256 KiB.

## Add a skill that uses Viam MCP tools

1. Create `app-skills/<mcp, assistant or common>/<name>/SKILL.md`, with longer material in `references/<topic>.md`.
2. For `mcp` and `common`, list the skill under `## Other Viam skills` in `app-skills/mcp/using-viam/SKILL.md`. Agents find the server's skills there, and the check fails until the list matches the folders.
3. Add its name to the README's list for its folder: [MCP server skills](README.md#mcp-server-skills), [Config assistant skills](README.md#config-assistant-skills) or [Common skills](README.md#common-skills).
4. For `mcp` and `common`, also add it to the skills listed on the [MCP server docs page](https://docs.viam.com/reference/mcp/#skills): `docs/reference/mcp/_index.md` in viamrobotics/docs.
5. [Try it](#try-a-change), then open a pull request.
6. If it needs a tool that isn't in production yet, merge it only once that tool is: see [Tools](#tools).

## Add an assisted setup

1. Create `assisted-setups/skills/assisted-setup-<what it sets up>/SKILL.md`, with the files it reads by path, such as `references/`. The app reads every file in the folder as text, so put no image or other binary file there. The assistant loads `run-assisted-setup` first, so write each step the way that skill expects: Do, User, Ask, Teach, Check and Fix.
2. Add its card, `assisted-setups/skill-index/assisted-setup-<what it sets up>.json`. It needs:
   - `id`, which no other card has, and `name`
   - `skillReference`, the folder's name, and `path`, `skills/` and the folder's name
   - `assistedSetupMessage`, the message the card sends to the assistant to start the setup, such as `Launch skill ` and the folder's name
   - a `skillDescription` or a `description` that says when to use the setup: the assistant offers it in machine and fragment chats by that text

   `auto_triggers` offers the setup when someone adds a matching model or fragment, and `requiresTools` names tools without which the assistant doesn't offer it. If you start from an existing card, rewrite or delete every field you copied: the check doesn't notice one that still describes the other setup.
3. Put images in `assisted-setups/images/` and link each as `https://storage.googleapis.com/ai-assistant-assets/<file>`. Give a changed image a new name: the old one can stay cached for up to an hour, and only a merge to `main` replaces an image.
4. For facts the setup shares with other skills, cite a common skill, such as `frame-system` or `obstacle-model`, by name and path.
5. [Try it in the app](#try-a-change), then open a pull request.

## Add a plugin skill with scripts

1. Pick the plugin: `viam-agentic-kit` for general Viam work, or `isaac-sim` for Isaac Sim. `mujoco-sim` lives in [viam-labs/viam-mujoco-sim](https://github.com/viam-labs/viam-mujoco-sim); change it there.
2. Create `plugins/<plugin>/skills/<name>/SKILL.md`, with its scripts in `scripts/` and longer text in `references/`. Every file must be a real file: Codex drops symlinks when it installs a plugin.
3. In `SKILL.md`, say when to run each script, how to run it by its path in the skill's folder, such as `python3 scripts/check_setup.py`, and what it needs installed.
4. For Viam knowledge the MCP server serves, name the server's skill, such as `using-viam`, and have the agent load it with `retrieve_skill` instead of copying its text.
5. Raise `version` in `plugins/<plugin>/.claude-plugin/plugin.json`. Claude Code delivers a change to existing installs only when the version changes, and the check fails without it. If another merge raises the version before yours lands, merge `main` and raise it again.
6. Add the skill to the plugin's row in the README's [Plugins](README.md#plugins) table, and to the plugin's `description` in `plugin.json` if that lists what the plugin adds.
7. [Try it](#try-a-change), then open a pull request.

A new plugin also needs its `.claude-plugin/plugin.json`, a `.mcp.json` that declares the `viam` server exactly as the other plugins do, an entry in `.claude-plugin/marketplace.json`, and a row in the README's Plugins table.

## Tools

Tools reach production with the app's deploy, scheduled for 10:00 ET on weekdays, but a skill goes live minutes after its merge. So:

- **Merge a skill that needs a new or renamed tool only after that tool is in production.** Until then, a product doesn't offer a skill whose `metadata.requires-tools` names the tool. A skill that names it only in its text is offered, and an agent that follows it calls a tool that doesn't exist.
- **Use only the newest tool names.** When an app change renames or removes a tool, update every skill, assisted setup and agent in the kit that names it, right after that change is in production. Until then, neither the MCP server nor the config assistant serves an `app-skills/` skill that still names a renamed tool's old name. Add the old name to `RETIRED_PATTERNS` in `tools/check.py`, with the reason, so that the check refuses it from then on. Update the kit the same way when a tool's inputs change.

## Try a change

**Skills the app serves, and assisted setups:**

1. Merge `main` into your branch, and push it to this repository, not a fork: the run reads the branch from here. A run publishes your branch's whole `app-skills/` and `assisted-setups/`, so without main's newest commits the app would show older text for everything you didn't change, and a run to `staging` refuses such a branch.
2. Open **Actions**, then **Publish**, then **Run workflow**. Leave **Use workflow from** on `main`, and enter your branch and either `staging` or the number of an app pull request whose preview should read it (not this repository's pull request).
3. About a minute after the run, the MCP server and the config assistant there serve your skills, and within six minutes the assistant has your assisted setups.

Prefer your own app pull request's preview. An app pull request gets a preview from the `Deploy` label; if you have none, open a draft one with that label. Once you publish to it, its preview reads your copy instead of `staging`. `staging` is what app.viam.dev, every preview without its own copy, and local development read, until the next run or merge publishes to it.

An app you run on your computer can read `app-skills/` from your checkout instead. Set its `--mcp-skills` flag to the checkout's absolute path; in the app's Docker stack, mount the checkout into the `webserver` container and set `MCP_SKILLS` to its path there. The app reads the folder once, at start.

**Plugins:** `claude --plugin-dir plugins/<plugin>` loads a plugin from your checkout for one Claude Code session.

## Checks

Run `python3 tools/check.py` before you open a pull request. It needs Python 3.9 or later, git and Claude Code, and compares your branch with `origin/main`. CI runs it on every pull request and before every publish, and a pull request that changes a plugin also installs every plugin on Claude Code and Codex. The check fails on much of what the app or a client would refuse and on some of the rules above, for example:

- frontmatter the app can't read, or a skill name that isn't its folder's or that one reader would get twice
- a citation of a skill or file that the skill's readers don't get
- a retired tool name or other retired text, or a tool name with a client's prefix
- an MCP server or common skill that `using-viam` doesn't list
- a published skill name that is gone without being retired
- a file in `app-skills/` that isn't markdown, or a file or copy too large for the app
- an assisted setup card the app would drop, or a setup without a card
- a plugin change without a raised `version`, or a plugin that `claude plugin validate` refuses

It doesn't know which tools each product offers, so it passes an app skill that names a tool its product lacks (see [Write the skill](#write-the-skill)). The README's [Checks](README.md#checks) section lists more of the rules, and `tools/check.py` has them all.

## Review and merge

1. Open a pull request against `main`, and ask the Fleet team, `@viamrobotics/fleet-management`, to review it.
2. It needs one approval from anyone with write access, and the approval stays when you push more commits. There is no CODEOWNERS file and no required check, so review is the only gate: don't merge while a check fails. Repository admins can merge without an approval; don't.
3. A merge that changes `app-skills/` or `assisted-setups/` publishes `main` to `staging/`, then to `prod/`. The MCP server and the config assistant switch to the new skills within a minute, and the assistant reads assisted setups again every five minutes, so the change is live in production within minutes, with no app deploy. If the publish fails, the Fleet team gets a Slack message.
4. Plugin users get a change when their client updates the plugin; see the README's [Marketplace](README.md#marketplace) section.

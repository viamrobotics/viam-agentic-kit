# Contributing

Anyone at Viam can add or change a skill in this repository. The [README](README.md) has the details.

## Where a skill goes

A skill's folder decides who gets it and how soon a change reaches them. Answer these questions in order, and stop at the first yes:

1. **Is it a guided flow with a card in the app?** Make it an assisted setup, in `assisted-setups/`: see [Add an assisted setup](#add-an-assisted-setup). The config assistant, the AI chat in the Viam app, runs it step by step when the user picks its card.
2. **Does it need the user's own computer,** the one their AI client runs on? It does if a step must run a program or touch files there: a script the skill ships, the `viam` CLI, `viam-server` for a local test, `git`, `uv`, Docker, Blender, or a module's source code on disk. Put it in a plugin, because only a plugin is installed on that computer. Use the main plugin, `plugins/viam-agentic-kit`, for general Viam work, or `plugins/isaac-sim` for anything about simulation in Isaac Sim or MuJoCo, including the policy-training scripts in [viam-labs/cosmos-tutorial](https://github.com/viam-labs/cosmos-tutorial). See [Add a plugin skill with scripts](#add-a-plugin-skill-with-scripts).

   Viam MCP tools reach a machine through the app, even when the machine runs on the user's computer. `run_shell_command` runs a command on the machine, and `read_machine_logs` reads its logs from the cloud. So a skill that only calls Viam MCP tools answers no, even if you wrote and tested it in Claude Code. In a plugin, it would reach only the people who installed that plugin, and a change would reach them only when their client updates the plugin. In `app-skills/mcp` or `app-skills/common`, it is live within minutes of the merge, with nothing for users to do. The MCP server serves it to every AI client connected to it, such as Claude Code, Codex, Cursor, claude.ai and ChatGPT. Main plugin users get it too: the plugin's `viam-skills` skill has their agent load the server's skills with `retrieve_skill`.
3. **Otherwise, which product serves it?** It goes in `app-skills/`: see [Add a skill that uses Viam MCP tools](#add-a-skill-that-uses-viam-mcp-tools). Use `app-skills/common`, which both the MCP server and the config assistant serve. Tools both have include `read_machine_config`, `update_machine_config_item`, `call_machine_api`, `run_shell_command` and `update_inline_module_code`. Use another folder only in these cases:
   - Use `app-skills/mcp` if a step needs a tool only the MCP server has: `set_machine_config`, or a tool that acts across an organization, such as `list_machines`, `create_fragment` and the dataset and training tools. The config assistant serves skills only in chats on one machine or one fragment, and has none of these tools there.
   - Use `app-skills/assistant` if a step needs something only the config assistant has: `web_search` or `run_tool_chain_as_subagent`; a tool the chat page provides, such as `ask_user_question`, `confirm_and_continue`, `read_draft_config` or `check_inline_module_syntax`; the `__VIAM_SHELL_DANGER_FRAGMENT_ID__` placeholder, which only the config assistant fills in; a screen of the app, such as the builder; the chat filling in the machine or fragment; or a Try Viam session. An MCP client runs outside the app, starts with no machine, and has none of these.
   - If the two products need different steps for one job, split it. Give each product a short skill in its own folder that keeps only what differs. Put what both can use in a common skill that both cite, as `set-up-obstacles` and `edit-obstacle` cite `obstacle-model`.

For example, take a machine troubleshooting skill. It finds the machine with `list_machines`, then uses other Viam MCP tools to read the machine's status, logs and config and to fix the config. It needs no plugin, even if it opens a shell on the machine. It goes in `app-skills/mcp` because of `list_machines`, which the config assistant lacks. Without that step, it would go in `app-skills/common`, and the config assistant would serve it too.

Every skill follows these rules:

- A skill has one home, and no reader gets two skills with the same name. The MCP server and the config assistant may each have their own skill with one name, as with `resource-notes`.
- A skill that only needs Viam MCP tools is never copied into a plugin. A plugin skill that needs one names it, and the agent loads it with `retrieve_skill`.
- Knowledge that several skills share is its own skill, which they cite by name and path. The questions above pick its folder, as for any other skill. No file is shared by relative path or symlink.
- Skill names are public. To rename or remove a published skill, first add its old name to `RETIRED_SKILLS` in `tools/check.py`, with the reason, in a pull request of its own, and merge it while the skill still exists. A [Publish run](#try-a-change) checks your branch with `main`'s `tools/check.py`, so it refuses the rename or removal until `main` has the entry. A retired name is never used again.

The MCP server and the config assistant serve `app-skills/` from what this repository [publishes](README.md#publishing), so those skills change here and nowhere else.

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
- `metadata.try-only: "true"` offers a config assistant skill only in Try Viam sessions, for a Try Viam skill such as `try-task-pick-and-place`. Without it, other machine and fragment chats offer the skill too.

In the text:

- Name tools by their bare names, such as `read_machine_config`: the prefix a client puts in front of a tool depends on the client. Use only current names; see [Tools](#tools).
- Under `app-skills/`, name only tools that every product serving the skill offers, even in passing or in an example: [Where a skill goes](#where-a-skill-goes) describes the tools only one product has. Otherwise a product leaves out the whole skill, or its agent calls a tool it doesn't have, and the check catches neither.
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

   `auto_triggers` offers the setup when someone adds a matching model or fragment, and `requiresTools` names tools without which the assistant doesn't offer it. If you start from an existing card, rewrite or delete every field you copied: the check doesn't notice one that still describes the other setup. To show the card in a folder of the app's list, put it in a directory under `skill-index/`: see [Assisted setups](README.md#assisted-setups).
3. Put images in `assisted-setups/images/` and link each as `https://storage.googleapis.com/ai-assistant-assets/<file>`. Give a changed image a new name: the old one can stay cached for up to an hour, and only a merge to `main` replaces an image.
4. For facts the setup shares with other skills, cite the skill that holds them, such as `frame-system` or `obstacle-model`, by name and path.
5. [Try it in the app](#try-a-change), then open a pull request.

## Add a plugin skill with scripts

1. Pick the plugin: `viam-agentic-kit` for general Viam work, or `isaac-sim` for simulation in Isaac Sim or MuJoCo.
2. Create `plugins/<plugin>/skills/<name>/SKILL.md`, with its scripts in `scripts/` and longer text in `references/`. Every file must be a real file: Codex drops symlinks when it installs a plugin.
3. In `SKILL.md`, say when to run each script, how to run it by its path in the skill's folder, such as `python3 scripts/check_setup.py`, and what it needs installed.
4. Test the scripts in `tests/<name>/`, outside the plugin so the tests aren't installed with it. Load each script by its path, as `tests/isaac-sim-module` does. CI runs them with `pytest`; see [Checks](#checks).
5. For Viam knowledge the MCP server serves, name the server's skill, such as `using-viam`, and have the agent load it with `retrieve_skill` instead of copying its text.
6. Raise `version` in `plugins/<plugin>/.claude-plugin/plugin.json`. Claude Code delivers a change to existing installs only when the version changes, and the check fails without it. If another merge raises the version before yours lands, merge `main` and raise it again.
7. Add the skill to the plugin's row in the README's [Plugins](README.md#plugins) table, and to the plugin's `description` in `plugin.json` if that lists what the plugin adds.
8. [Try it](#try-a-change), then open a pull request.

## Tools

Tools reach production with the app's deploy, scheduled for 10:00 ET on weekdays, but a skill goes live minutes after its merge. So:

- **Merge a skill that needs a new or renamed tool only after that tool is in production.** Until then, a product doesn't offer a skill whose `metadata.requires-tools` names the tool. A skill that names it only in its text is offered, and an agent that follows it calls a tool that doesn't exist.
- **Use only the newest tool names, and rename a tool in three steps.** Neither the MCP server nor the config assistant serves an `app-skills/` skill that names a renamed tool's old name, so an app change that renames a tool in one step drops every such skill until the kit catches up. Instead:
  1. In the app, add the new name as a tool of its own that runs the same code, and keep the old tool as it is. List the new name wherever the app lists the old one, such as the tools a Try Viam session allows.
  2. Once both are in production, update every skill, assisted setup and agent in the kit that names the old name. Add the old name to `RETIRED_PATTERNS` in `tools/check.py`, with the reason, so that the check refuses it from then on. Once the kit's change is live, check that each changed skill still loads where it is served: with `retrieve_skill` from an AI client connected to the MCP server, and by asking the config assistant to load it in a chat that offers it, such as a Try Viam session for a `try-only` skill.
  3. Only then remove the old tool from the app, and list its name in the new tool's `formerly`.

  To remove a tool, update the kit first and add its name to `RETIRED_PATTERNS`, then remove the tool. When a tool's inputs change, update the kit while the app accepts both the old and the new inputs.

## Try a change

**Skills the app serves, and assisted setups:**

1. Merge `main` into your branch, and push it to this repository, not a fork: the run reads the branch from here. A run publishes your branch's whole `app-skills/` and `assisted-setups/`, so without main's newest commits the app would show older text for everything you didn't change, and a run to `staging` refuses such a branch.
2. Open **Actions**, then **Publish**, then **Run workflow**. Leave **Use workflow from** on `main`, and enter your branch and either `staging` or the number of an app pull request whose preview should read it (not this repository's pull request).
3. About a minute after the run, the MCP server and the config assistant there serve your skills, and within six minutes the assistant has your assisted setups.

Prefer your own app pull request's preview. An app pull request gets a preview from the `Deploy` label; if you have none, open a draft one with that label. Once you publish to it, its preview reads your copy instead of `staging`. `staging` is what app.viam.dev, every preview without its own copy, and local development read, until the next run or merge publishes to it.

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

A pull request also runs the plugin script tests: `uv run --with pytest --with 'viam-sdk>=0.85' --with numpy --with pillow python -m pytest tests`.

It doesn't know which tools each product offers, so it passes an app skill that names a tool its product lacks (see [Write the skill](#write-the-skill)). The README's [Checks](README.md#checks) section lists more of the rules, and `tools/check.py` has them all.

## Review and merge

1. Open a pull request against `main`, and ask the Fleet team, `@viamrobotics/fleet-management`, to review it.
2. It needs one approval from anyone with write access, and the approval stays when you push more commits. There is no CODEOWNERS file and no required check, so review is the only gate: don't merge while a check fails. Repository admins can merge without an approval; don't.
3. A merge that changes `app-skills/` or `assisted-setups/` publishes `main` to `staging/`, then to `prod/`. The MCP server and the config assistant switch to the new skills within a minute, and the assistant reads assisted setups again every five minutes, so the change is live in production within minutes, with no app deploy. If the publish fails, the Fleet team gets a Slack message.
4. Plugin users get a change when their client updates the plugin; see the README's [Marketplace](README.md#marketplace) section.

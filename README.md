# viam-agentic-kit

Plugins that help an existing AI assistant use the [Viam MCP server](https://docs.viam.com/reference/mcp/) well.

The MCP server is part of the Viam app and is served at `https://app.viam.com/mcp`. It exposes the Viam fleet API as MCP tools, and every tool runs with the signed-in user's own Viam permissions. Its `retrieve_skill` tool serves Viam's own skills, such as `using-viam` and `set-up-obstacles`. This repository contains no server code and no credentials. It packages the connection settings, skills and subagents as two installable plugins, and its one marketplace catalog lists them with a third, `mujoco-sim`, which stays in its module's repository. It also holds the [assisted setups](#assisted-setups) that the Viam app's config assistant runs, the [skills the MCP server serves](#mcp-server-skills), the [config assistant's own skills](#config-assistant-skills) and the [skills both serve](#common-skills).

To add or change a skill, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Plugins

| Plugin | What it adds |
| --- | --- |
| `viam-agentic-kit` | The `viam` MCP server. The `viam-skills` skill, which has the assistant load the server's skills with `retrieve_skill`, starting with `using-viam`. The `obstacle-planner` subagent, which sets up motion-planning obstacles by following the server's `set-up-obstacles` skill. |
| `isaac-sim` | The same `viam` MCP server. The skills `workcell-design`, `episode-capture` and `sim-modules`, and the `visual-spatial` subagent. `sim-modules` covers both simulators: tips for the `viam-labs:isaac-sim` module in Viam's hosted Isaac Sim simulation, and a flow with scripts that builds and tests a simulated robot cell from a prompt with the `viam-labs:mujoco-sim` MuJoCo module and runs `viam-server` on your computer; the MuJoCo flow needs `viam-server`, the `viam` CLI, `uv` and `git`. The other two skills are for Isaac Sim and the policy-training scripts in [viam-labs/cosmos-tutorial](https://github.com/viam-labs/cosmos-tutorial). |
| `mujoco-sim` | The earlier home of the MuJoCo flow, in [viam-labs/viam-mujoco-sim](https://github.com/viam-labs/viam-mujoco-sim) under `plugin/`. Its skill, scripts and tests are now in `isaac-sim`'s `sim-modules`, and changes are made there: install `isaac-sim` instead. The entry stays in the catalog for existing installs. |

All three plugins declare the server under the same key and URL, and a client with several installed connects it once.

## Layout

| Path | Contents |
| --- | --- |
| `.claude-plugin/marketplace.json` | The only catalog: the marketplace `viam`, with one entry per plugin |
| `plugins/<plugin>/.claude-plugin/plugin.json` | The plugin's manifest: name, version, description |
| `plugins/<plugin>/.mcp.json` | The `viam` server: `https://app.viam.com/mcp` over Streamable HTTP, no headers, no secrets |
| `plugins/<plugin>/skills/<skill>/SKILL.md` | [Agent Skills](https://agentskills.io/specification) |
| `tests/<skill>/` | Tests of a plugin skill's scripts, which CI runs with `pytest`; they are not installed with the plugin |
| `plugins/<plugin>/agents/<agent>.md` | [Claude Code subagents](https://code.claude.com/docs/en/sub-agents) |
| `app-skills/mcp/<skill>/` | A skill the MCP server serves with `retrieve_skill` |
| `app-skills/assistant/<skill>/` | One of the config assistant's own skills |
| `app-skills/common/<skill>/` | A skill both the MCP server and the config assistant serve |
| `assisted-setups/skills/<setup>/` | An assisted setup's skill, which the config assistant serves |
| `assisted-setups/skill-index/<setup>.json` | The setup's card in the app |
| `assisted-setups/skill-index/<folder>/folder.json` | A folder of cards in the app: its name and description |
| `assisted-setups/images/` | Images that setups and cards link |

Each plugin folder is self-contained, and every file in it is a real file: Codex drops symlinks when it installs a plugin. Skills and agents name the server's tools by their bare names, such as `list_machines`, because the prefix a client puts in front of a tool depends on which plugin registered the server first.

A change to a plugin raises the `version` in its manifest. Claude Code delivers a change to people who already installed the plugin only when that version changes.

## Authentication

The server accepts only OAuth access tokens issued for the Viam MCP application, sent as a bearer token. Viam API keys and app.viam.com browser sessions are rejected.

Clients discover the flow on their own. An unauthenticated request gets a `401` whose `WWW-Authenticate` header points at `https://app.viam.com/.well-known/oauth-protected-resource/mcp`, and the authorization server metadata at `https://app.viam.com/.well-known/oauth-authorization-server/mcp` advertises dynamic client registration, PKCE with S256, and the `openid` and `offline_access` scopes. In practice, the first use opens a browser window to sign in to Viam and approve access, and the client refreshes the token afterwards.

Two things must be true for tool calls to succeed:

- The signed-in Viam account has access to the organizations, locations, and machines in question. The server grants nothing beyond that.
- The account has accepted Viam's current terms of service. Until it has, every tool returns an error that says to log in at https://app.viam.com and accept them.

## Marketplace

`.claude-plugin/marketplace.json` names the marketplace `viam` and lists each plugin of this repository with its folder as the source. Claude Code reads it, and Codex reads it as a Claude-compatible catalog. The plugins install as `viam-agentic-kit@viam`, `isaac-sim@viam` and `mujoco-sim@viam`.

The `mujoco-sim` entry is a `git-subdir` source, the `plugin` folder of `https://github.com/viam-labs/viam-mujoco-sim.git`, because that is the form both clients install from another repository: with a `github` or `url` source, Claude Code reports success but installs the repository root without the skill, and Codex skips the entry or fails to install it. The entry names no commit, so a client installs the module repository's default branch as it is, and no pin needs raising here. Claude Code delivers a change to an existing install, with `claude plugin update mujoco-sim@viam`, only when the plugin's `version` changes, which the module repository does on each release. Codex installs the default branch again when you add the plugin again, or when `codex plugin marketplace upgrade viam`, which Codex may also run by itself at startup, finds a new commit in this repository. The module repository's own catalog, `viam-mujoco-sim`, still works; install `mujoco-sim` from one catalog, not both, or the client lists its skill twice.

A catalog you registered before a plugin was added lists it only after `claude plugin marketplace update viam` or `codex plugin marketplace upgrade viam`. Register the catalog from GitHub (`viamrobotics/viam-agentic-kit`) or from a local checkout:

```sh
git clone https://github.com/viamrobotics/viam-agentic-kit.git
```

## Install

### Codex CLI

Register the catalog, add the plugins, and sign in to the `viam` server they declare:

```sh
codex plugin marketplace add viamrobotics/viam-agentic-kit    # or: codex plugin marketplace add ./viam-agentic-kit
codex plugin add viam-agentic-kit@viam
codex plugin add isaac-sim@viam                                # for simulation: Isaac Sim or MuJoCo
codex mcp login viam
```

`codex mcp list` then lists `viam` once. Codex prefixes a plugin's skills with the plugin name, so in a session `/skills` lists `viam-agentic-kit:viam-skills` and `isaac-sim:workcell-design`, and `/mcp` lists `viam`. Codex ignores the subagents. Invoke a skill by mentioning it:

```sh
codex '$isaac-sim:workcell-design Help me design a simulated workcell for picking a block with one arm.'
```

To remove the kit, run `codex plugin remove` for each plugin you added, such as `codex plugin remove isaac-sim@viam`, and then `codex plugin marketplace remove viam`.

### ChatGPT

ChatGPT gets the plugins from a marketplace and the tools from the plugins' MCP server.

Desktop app: OpenAI documents the desktop app as the place to install and test a local plugin, from a marketplace registered with `codex plugin marketplace add` as in the Codex section. A plugin that declares an MCP server is marked **Desktop only**, so it does not load in ChatGPT on the web or on mobile.

Workspace: an admin opens **Admin > Plugins**, selects **Add**, then **Import marketplace**, and enters the repository URL `https://github.com/viamrobotics/viam-agentic-kit` in **Source**, with **Path** left empty. The import accepts `.claude-plugin/marketplace.json`, which lists the plugins. The imported plugins are again Desktop only.

Web, tools only: open **Plugins**, select the plus button, then **Add custom MCP server**. Enter a name, the server URL `https://app.viam.com/mcp`, and choose **OAuth** for authentication. Create it as a plugin, install it, and mention it with `@` in a prompt. Adding a custom MCP server needs developer mode. OpenAI's Help Center documents it for Business and Enterprise/Edu workspaces on ChatGPT web, where an admin turns it on under **Workspace Settings > Permissions & Roles** and each eligible user then enables it in their own settings; Pro users can enable it themselves but can connect only MCP servers with read/fetch permissions, which this server, with its write tools, may not satisfy. See [Developer mode and MCP apps in ChatGPT](https://help.openai.com/en/articles/12584461-developer-mode-and-mcp-apps-in-chatgpt).

None of the ChatGPT flows was run here.

### Claude

Installing these plugins in Claude on the web or in the desktop app was not tried. Claude gets the same tools and skills in two steps instead:

Tools: on a Free, Pro, or Max plan, go to **Customize > Connectors**, click **Add custom connector**, and enter `https://app.viam.com/mcp` as the server URL. If the dialog asks, choose **Sign in now** for authentication and **Register automatically** for the OAuth client, then click **Add**. Sign in to Viam when prompted. On a Team or Enterprise plan, an Owner adds the connector under **Organization settings > Connectors** (**Add**, then **Custom**), after which each member opens **Customize > Connectors** and clicks **Connect**. Free accounts can add one custom connector. The connector brings the server's own skills through `retrieve_skill`.

Skills: zip a skill folder, such as `plugins/isaac-sim/skills/workcell-design`, so that the folder is at the top level of the archive, go to **Customize > Skills**, click **+**, then **+ Create skill**, choose **Upload a skill**, and select the ZIP. Custom skills require code execution to be enabled under **Settings > Capabilities** (or by an Owner under **Organization settings > Plugins & skills** on Team and Enterprise). Neither Claude flow was run here.

### Claude Code

Register the catalog, install the plugins, and sign in to the server they register:

```sh
claude plugin marketplace add viamrobotics/viam-agentic-kit    # or: claude plugin marketplace add ./viam-agentic-kit
claude plugin install viam-agentic-kit@viam
claude plugin install isaac-sim@viam                           # for simulation: Isaac Sim or MuJoCo
claude mcp login plugin:viam-agentic-kit:viam                  # or /mcp inside a session
```

Inside a session the skills are `/viam-agentic-kit:viam-skills` and `/isaac-sim:workcell-design`, and the subagents are `@agent-viam-agentic-kit:obstacle-planner` and `@agent-isaac-sim:visual-spatial`. `/mcp` lists the server once, named after the plugin installed first: `plugin:viam-agentic-kit:viam` after the commands above, or `plugin:mujoco-sim:viam` when you install only `mujoco-sim`; sign in with that name. The browser sign-in was not run here. If your claude.ai account already has the Viam connector from the Claude section and you are signed in to Claude Code with that account rather than an API key, the connector is available in Claude Code as well, under its claude.ai name.

`viam-agentic-kit` 0.2.0 also installed `isaac-sim`; from 0.3.0 it installs only itself. An `isaac-sim` that came with 0.2.0 stays installed after `claude plugin update viam-agentic-kit@viam`, but `claude plugin prune` removes it unless you run `claude plugin install isaac-sim@viam`.

### Cursor

Cursor loads each folder in `~/.cursor/plugins/local/` as one plugin, reading its `.claude-plugin/plugin.json`, `skills/`, `agents/` and `.mcp.json`; it does not read the catalog there. Clone the repository into that folder under a name that starts with a dot, which Cursor skips, and link each plugin folder next to it:

```sh
mkdir -p ~/.cursor/plugins/local && cd ~/.cursor/plugins/local
git clone https://github.com/viamrobotics/viam-agentic-kit.git .viam-agentic-kit
ln -s .viam-agentic-kit/plugins/viam-agentic-kit viam-agentic-kit
ln -s .viam-agentic-kit/plugins/isaac-sim isaac-sim                # for simulation: Isaac Sim or MuJoCo
```

Then restart Cursor or run **Developer: Reload Window**. Cursor follows a link only when it resolves inside `~/.cursor/plugins/local`, so a link to a clone elsewhere is skipped. `git -C ~/.cursor/plugins/local/.viam-agentic-kit pull` updates both plugins. Open **Customize** in the sidebar to confirm the skills and one Viam MCP server, and sign in to Viam from the server's entry. On Teams and Enterprise plans, admins control local plugins with **Allow Local Plugin Imports** under **Dashboard > Settings > Security & Identity > Marketplace and Plugins**; it is off by default on Enterprise. Cursor also reads the catalog when the repository is added under **Customize > Plugins > Add > From GitHub Repository**, and then offers this repository's plugins. Cursor was not run here.

## Updating from 0.1.x

Up to 0.1.4, `viam-agentic-kit` was one plugin at the repository root with the skills `obstacle-setup`, `workcell-design`, `episode-capture` and `isaac-sim-module`. From 0.2.0, the Isaac Sim skills and the `visual-spatial` subagent are in `isaac-sim`, and `obstacle-setup` is replaced by the server's own `set-up-obstacles` skill. Existing installs update this way:

- Claude Code: `claude plugin update viam-agentic-kit@viam`, then `claude plugin install isaac-sim@viam`, then restart Claude Code. The update does not add `isaac-sim` on its own.
- Codex: `codex plugin marketplace upgrade viam`, then `codex plugin add isaac-sim@viam`. Codex does not add `isaac-sim` on its own. It may already have upgraded the marketplace by itself at startup, which updates the core and leaves the Isaac Sim skills out until you add `isaac-sim`.
- Cursor: after a `git pull`, the old clone in `~/.cursor/plugins/local/viam-agentic-kit` loads as an empty plugin. Rename it to the dot name from the Cursor section and link the plugin folders, then reload; Cursor may ask you to sign in to Viam again:

  ```sh
  cd ~/.cursor/plugins/local && mv viam-agentic-kit .viam-agentic-kit && git -C .viam-agentic-kit pull
  ln -s .viam-agentic-kit/plugins/viam-agentic-kit viam-agentic-kit && ln -s .viam-agentic-kit/plugins/isaac-sim isaac-sim
  ```

From `isaac-sim` 0.3.0, its skill `isaac-sim-module` is named `sim-modules`, because it covers both Isaac Sim and MuJoCo. Updating the plugin is enough; in a session it is `/isaac-sim:sim-modules`.

## Try it

Ask something the server's `set-up-obstacles` skill covers, on a machine with an arm you can reconfigure:

> Add a table obstacle to my machine "rover": the table is 1000 by 700 by 25 mm and the arm base is centered on it.

The assistant should load `set-up-obstacles` with `retrieve_skill`, and the `obstacle-model` skill it points to, or in Claude Code hand the job to `obstacle-planner`. It then calls `list_machines` with the name, `read_machine_metadata` to check that the part runs viam-server 1.12.0 or later, and `read_machine_config` to check for an existing table, then `add_machine_config_item` to create the `table` component as an `rdk:builtin:obstacle` and `update_machine_config_item` to give it a frame, and finally `read_machine_config` again to confirm the frame. Both write calls change the machine's saved configuration at once; the client asks you to approve each one.

A connectivity check that changes nothing and needs no skill:

> Which Viam organizations can I access?

That is a single call to `list_organizations`.

## Compatibility

Verified on Linux with the files in this repository, each client with an empty configuration directory, against a git remote whose default branch moved from an earlier release's commit to this layout. No client signed in to Viam.

| Client | Verified |
| --- | --- |
| Claude Code 2.1.322 | install of both plugins, of `viam-agentic-kit` alone, and of `isaac-sim` alone; update of a 0.1.4 install with `claude plugin update viam-agentic-kit@viam` and `claude plugin install isaac-sim@viam`; update of a 0.2.0 install, after which `isaac-sim` could be disabled and uninstalled with the core still loading, and an `isaac-sim` that came with 0.2.0 stayed until `claude plugin prune`; skills and subagents listed by `claude plugin details`; install of `mujoco-sim` from its repository's default branch, alone and with both kit plugins; with local repositories, `claude plugin update` delivered a `mujoco-sim` change only once its `version` was raised; one Viam server in `claude mcp list` every time |
| Codex CLI 0.169.0 | install of both plugins and of the core alone; update of a 0.1.4 install with `codex plugin marketplace upgrade viam` and `codex plugin add isaac-sim@viam`, which ends in the same state as a fresh install; skills listed as `<plugin>:<skill>` in the rendered session prompt; install of `mujoco-sim` alone and with both kit plugins; with local repositories, a `mujoco-sim` change arrived with `codex plugin add`, or with `codex plugin marketplace upgrade` after a new commit in the catalog's repository; one `viam` server in `codex mcp list` every time |
| Cursor 3.32.23 | not run; the steps above follow its plugin loader's code |
| ChatGPT | not run; follows OpenAI's plugin management and custom MCP server documentation |
| Claude (claude.ai) | not run; follows Claude's connector and skills documentation |

`claude plugin validate` passes at the repository root and in each plugin folder. At the root it warns that the catalog has no description, which is omitted to keep it thin.

## MCP server skills

`app-skills/mcp/<skill>/` holds the skills the MCP server serves with `retrieve_skill`: `using-viam`, `set-up-obstacles`, `resource-notes` and `deploy-ml-model`. `set-up-obstacles/references/fragments.md` only points to the copy in `obstacle-model`: the `using-viam` skill that the `viam` CLI installs, from version 1.19.0, still asks for the old path, so keep the file.

The server loads these and the [common skills](#common-skills) from the copy the [publish](#publishing) puts in the bucket, so they change here.

## Config assistant skills

`app-skills/assistant/<skill>/` holds the config assistant's own skills: `configure-frame`, `edit-obstacle`, `machine-shell-diagnostics`, `resource-notes` and `run-assisted-setup`, and Try Viam's: `try-module-edits` and the four `try-task-*` skills. A skill with `metadata.try-only: "true"` is listed and loaded only in a Try Viam session.

The assistant loads these and the [common skills](#common-skills) from the same copy in the bucket, so they change here. It reads each skill's name, description, `metadata.machine-only`, `metadata.try-only` and `metadata.requires-tools` from its `SKILL.md` frontmatter.

## Common skills

`app-skills/common/<skill>/` holds the skills that both the MCP server and the config assistant serve: `frame-system`, `machine-troubleshooting` and `obstacle-model`. They hold facts that do not depend on a product's tools, and steps that use only tools both products offer. A product's own skill, such as `edit-obstacle` for the config assistant or `set-up-obstacles` for the MCP server, keeps only what differs in that product and cites the common skill by name, or one of its files by name and path: `retrieve_skill` with `name` `obstacle-model` and `path` `references/placement-math.md`. A common skill cites no product's own skill, since the other product does not have it, and `using-viam` lists every common skill under "Other Viam skills", as it lists the MCP server's.

## Assisted setups

The Viam app's config assistant runs the guided setups in `assisted-setups/`, each from a card in the app. The app reads them at runtime from the public `ai-assistant-assets` bucket, where this repository [publishes](#publishing) them. A setup has three parts:

- `assisted-setups/skills/<setup>/`: the `SKILL.md` the assistant loads after `run-assisted-setup`, and the files it reads by path, such as `references/`. Name the folder `assisted-setup-<what it sets up>`. The app strips the frontmatter and reads every file in the folder as text, so the folder holds no images. A setup cites facts it shares with other skills from the skill that holds them, usually a [common skill](#common-skills), by the skill's name and the file's path.
- `assisted-setups/skill-index/<setup>.json`: the card. `id`, `name`, `skillReference` (the setup's folder name, by which the assistant loads it), `assistedSetupMessage`, `path` (`skills/<setup>`) and a `description` or `skillDescription` are required. Every other field the app reads, such as `auto_triggers`, must have the type it expects, and other fields are allowed. Each card has its own `id`, and two cards may point at one skill.
- Images in `assisted-setups/images/`, which the publish copies to the bucket root. Link each as `https://storage.googleapis.com/ai-assistant-assets/<file>`.

To group cards in the app's Assisted Setup list, put them in a directory under `assisted-setups/skill-index/`, such as `skill-index/courses/viam-110/`. Each directory is a folder in the list, and directories nest. A card directly in `skill-index/` stays at the top level. Directory names are URL-safe, so a folder gets its name and description from two files in it:

- `folder.json`: `{"name": "Viam 110: Introduction to SLAM", "description": "folder.md"}`. `name` is required. `description` is optional and names a markdown file in the same directory. Other fields are allowed.
- `folder.md`: the markdown the app shows on the folder's card (the first two lines) and at the top of the opened folder (all of it).

A directory without a `folder.json` is shown under its directory name. A `folder.json` is not a card: the directory still needs at least one card in or below it.

## Publishing

`.github/workflows/publish.yml` publishes `assisted-setups/` and `app-skills/` to the bucket's folders: `prod/` for app.viam.com, `staging/` for app.viam.dev and local development, and `pr-<N>/` for the preview of app pull request N, which reads `staging/` until its own folder is published. A folder gets:

- The assisted setups: `skills/` and `skill-index/`, then `.synced`, which holds the commit published. Images go to the bucket root, which every folder shares.
- The app skills: `app-skills/<commit>/`, a copy of `app-skills/` named by the full id of the commit published, then `app-skills/current`, which holds that id on one line. A reader loads the copy `current` names, so it never sees one half-written. A copy's files never change, and publishing a commit again writes all of them again before `current`. Once `current` is written, the publish deletes every copy but the one it names and the one it named before, which a reader that read `current` a moment earlier may still be loading.

Skills, cards, `.synced` and `current` are served with `Cache-Control: no-store`, so the app reads a publish at once. Copies of the app skills, which never change, and images keep the bucket's default caching of up to an hour, so a changed image can show late unless it gets a new name.

- A merge to main that changes `assisted-setups/`, `app-skills/` or the publish publishes main to `staging/`, then `prod/`, and replaces changed images. Other merges leave the bucket alone.
- To preview a branch, open Actions, then Publish, then Run workflow. Leave **Use workflow from** on `main`, and give the branch and either `staging` or the number of the app pull request whose preview should read it (not this repository's pull request). A preview never writes `prod/`, and at the bucket root it only adds images, so give a changed image a new name. To `staging/`, which app.viam.dev and most previews read, a run publishes only a branch that holds main's newest commit, so it never rolls back what main published: merge main into the branch first. A run that main has passed since its check, such as a re-run of its failed jobs, publishes nothing. A run started on another branch gets no credential.

Every run first runs the check on what it publishes, with main's rules. Publishes run one at a time, in order, and none waiting is dropped. A late or re-run merge publishes nothing once main has changed the setups, the app skills or the publish since, because that newer merge's own run publishes. When a merge's publish fails, or any publish fails after the check, the Fleet team gets a Slack message; `current` still names the last complete copy, and running the failed jobs again repairs the folder. A preview the check refuses only fails its own run.

On a pull request, the check also shows in the run's summary what merging would change in `staging/` and `prod/`, comparing checksums with the public bucket; for the app skills it compares with the copy `current` names. `python3 tools/publish.py . --merge staging prod` prints the same on your computer, with no credential, and `python3 tools/test_publish.py` tests the publish against a made-up bucket.

An admin sets the publish up once: the GitHub environment `ai-assistant-assets`, which only `main` may use, holds `GCP_SA_KEY`, a JSON key of a service account with `roles/storage.objectAdmin` on the bucket; the repository variable `FLEET_SLACK_CHANNEL_ID` names the Fleet team's Slack channel; and the organization secret `SLACK_BOT_TOKEN`, shared with this repository, is the token of a bot in that channel.

## Checks

Run `python3 tools/check.py` before opening a pull request; CI runs the same check on every pull request and before every publish. It rejects what the app, a client or the kit's rules would refuse: frontmatter the app's loader can't read or that has a map of more than 64 keys, a `metadata.requires-tools` that is not tool names separated by single spaces, a file the app reads that is larger than 256 KiB, more than 200 files or 16 MiB in `app-skills/mcp`, `app-skills/assistant` and `app-skills/common` together, a skill name that differs from its folder or that one consumer would get twice, a citation of a skill or file that its reader doesn't get, retired text, a plugin whose `.mcp.json` does not declare the `viam` server exactly as in the layout above, a plugin from another repository without a `git-subdir` source, a plugin change without a raised `version`, an assisted setup's card that the app would drop, that repeats another card's `id`, or whose `path` or `skillReference` is wrong, a setup that no card points at, a link to an image missing from `assisted-setups/images`, a binary file in a setup's folder, and anything `claude plugin validate` refuses. It needs Python 3.9 or later, git, and Claude Code. `python3 tools/test_check.py` tests it with one bad example per rule.

A pull request that changes `plugins/`, the catalog, the install check or a pinned client version also installs every plugin in the catalog on Claude Code and on Codex, each from an empty configuration directory, and fails when a plugin does not install, when a client does not list a skill that the plugin's folder holds, or when the `viam` server is not registered exactly once with every plugin installed. `claude plugin details` lists every skill folder whether or not the skill loads, so on Claude Code the check proves the install and the folders, not that each skill loads; Codex lists only the skills it loads. A plugin that lives in another repo, such as `mujoco-sim`, only warns. Nothing signs in to Viam and no model is called. CI pins both clients' versions at the top of `.github/workflows/check.yml`; raising one is an ordinary pull request. `python3 tools/check_install.py` runs the same check with the `claude` and `codex` on your PATH and leaves your own configuration alone; `python3 tools/test_check_install.py` tests it with recorded client output.

A published skill name is never reused. To retire or rename a skill, first merge a pull request that only adds its old name to `RETIRED_SKILLS` in `tools/check.py`, while the skill still exists: a publish checks a branch with main's rules. `tools/check.py` also lists retired text and any config assistant skills that are only in the app (none now).

## Keeping the kit in step with the server

Tool names, inputs, and outputs are defined by the server and are not copied into this repository. The skills it serves are in [`app-skills/mcp`](#mcp-server-skills) and [`app-skills/common`](#common-skills). When an app change renames or removes a tool, or changes its inputs, update every skill, assisted setup and agent here that uses it once any new name or inputs are in production, and before the app removes the old tool or inputs. Raise each changed plugin's `version`, and add a renamed or removed tool's old name to `RETIRED_PATTERNS` in `tools/check.py`. [CONTRIBUTING.md](CONTRIBUTING.md#tools) has the rules. The full tool catalog is in the [MCP server reference](https://docs.viam.com/reference/mcp/). The catalog changes only when a plugin is added, renamed, or moved.

## Keeping the kit in step with the MuJoCo module

`plugins/isaac-sim/skills/sim-modules/references/mujoco-cell.md` pins one release of the `viam-labs:mujoco-sim` module on its `MODULE_VERSION` line, and reads its example configs and model docs from that tag of [viam-labs/viam-mujoco-sim](https://github.com/viam-labs/viam-mujoco-sim). After a module release, open a pull request here that raises `MODULE_VERSION` to the new tag and the `isaac-sim` plugin's `version`, updates anything the release changed in the flow or its geometry table, and runs the flow once against the new release. Until then the skill keeps building cells with the release it pins, which stays in the registry.

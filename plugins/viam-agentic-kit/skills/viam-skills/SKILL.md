---
name: viam-skills
description: Viam's skills (how to use Viam, obstacle setup, ML model deployment and more) are served by the Viam MCP server instead of being installed as files. Use whenever a task involves Viam, viam-server, or a Viam machine, robot, module or fragment, to load the matching skill with the server's retrieve_skill tool, starting with using-viam.
---

# Viam skills

The Viam MCP server (`https://app.viam.com/mcp`) serves Viam's skills itself, next to its tools. This plugin installs no copies of them. Load them with the server's `retrieve_skill` tool:

1. Before your first Viam task in a session, call `retrieve_skill` with `name` `using-viam`. It explains how a Viam fleet is organized, which interface to use for a job, and the common workflows, and it lists the server's other skills.
2. When a task matches one of those skills, load it by name before acting: for example, `retrieve_skill` with `name` `set-up-obstacles` before adding or changing a collision obstacle. The tool's own description lists every skill the server serves.
3. A skill links its own files by relative path. Load one with `retrieve_skill`, the same `name`, and that path as `path`. A file of another skill is named with that skill: pass that skill's `name`.

Follow a loaded skill as you would an installed one. Skills name the server's tools by their bare names, such as `list_machines`.

Some clients, such as Claude Code, load MCP tools on demand: search your tools for `retrieve_skill` before concluding it is missing. If it is still missing, the Viam MCP server is not connected or not signed in. Ask the user to sign in to it: `/mcp` in Claude Code, `codex mcp login viam` in Codex.

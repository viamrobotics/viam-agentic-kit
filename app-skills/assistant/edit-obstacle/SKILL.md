---
name: edit-obstacle
description: Add, move, or resize a standalone obstacle — static 3D collision geometry (wall, bin, table, fixture) using rdk:builtin:obstacle (generic API, built into viam-server 1.12.0+), not a real arm/gripper/motor/camera. Use when the user mentions obstacles, walls, collision geometry, or the arm planning through something. Do NOT use for frames on real components (use configure-frame). Do NOT use configure-frame alone to create a new standalone obstacle.
metadata:
  author: sabrina
  version: 1.4.0
---

# Edit Standalone Obstacle

Add, move, or resize a **standalone obstacle** — static 3D collision geometry for the motion planner (wall, bin, table surface, fixture, workspace boundary). This is a **generic** component built into viam-server. It is not an arm, not a gripper you `Grab`/`Open`, not a motor, not a camera or sensor.

Load **`obstacle-model`** first: call `retrieve_skill` with `name` `obstacle-model`. It holds the model, the viam-server 1.12.0 check, the two calls a new obstacle takes, changing and removing one, obstacles that come from a fragment, and checking the result. Its reference files hold the placement math (table defaults, wall formulas, markers) and the troubleshooting. This skill adds what differs in the config assistant.

## Scope (hard rule)

- **Create** standalone obstacles only as **`rdk:builtin:obstacle`** (`api: "rdk:component:generic"`, no `module_id`), after the version check in `obstacle-model`. Never create a new `viam:obstacle-pack:obstacle`, `erh:vmodutils:obstacle`, or any other gripper-API geometry container.
- **Edit** machine-owned obstacles of that model, **or** leftovers already on the machine: **`viam:obstacle-pack:obstacle`** and **`erh:vmodutils:obstacle`**. Patch leftovers in place — do not convert them unless the user asks.
- For frames on arms, real grippers, cameras, motors, or any other component → load **`configure-frame`** instead.
- Never use `configure-frame` alone to create a new standalone obstacle — it still takes the two calls in `obstacle-model`.

## When to load

- The user asks to add, move, or resize a standalone obstacle, wall, bin, table, fixture, or collision geometry.
- The config shows a **machine-owned** `rdk:builtin:obstacle`, leftover `viam:obstacle-pack:obstacle`, or leftover `erh:vmodutils:obstacle` missing `frame`, or with `parent` inside a geometry entry.
- During pick-and-place assisted setup when the user reports nearby obstacles.

## In this chat

- The chat's machine or fragment is filled in: never pass `machine_id`, or a `fragment_id` to the fragment write tools. `read_fragment_config` still takes the fragment's id. Pass `part_name` for a part other than the main one.
- `read_draft_config` shows the config as the builder has it, unsaved edits included. The config tools save each change at once, and their patches apply to the saved config, which `read_machine_config` (`read_fragment_config` on a fragment) shows.
- A **machine chat** has the machine tools and no fragment write tools. An obstacle that comes from a fragment changes there through the import's variables or a builder override (`set_machine_config_properties`), as `retrieve_skill` with `name` `obstacle-model` and `path` `references/fragments.md` describes. To change the fragment itself, the user opens that fragment's page and asks there.
- A **fragment chat** has the fragment tools and no machine tools, so there is no part version to read: tell the user every machine that imports the fragment needs viam-server 1.12.0 or later before adding `rdk:builtin:obstacle`. `update_fragment_config_item` edits that fragment's own items, not a nested import: the fragment that provides the obstacle must define its frame.
- Write frame keys in alphabetical order (`orientation`, `parent`, `translation`).
- The pick-and-place fragment's table and markers may still be leftover `erh:vmodutils:obstacle` components; leave those until the fragment is updated.

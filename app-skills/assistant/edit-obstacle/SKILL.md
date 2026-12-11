---
name: edit-obstacle
description: Add, move, or resize a standalone obstacle — static 3D collision geometry (wall, bin, table, fixture) using rdk:builtin:obstacle (generic API, built into viam-server 1.12.0+), not a real arm/gripper/motor/camera. Use when the user mentions obstacles, walls, collision geometry, or the arm planning through something. Do NOT use for frames on real components (use configure-frame). Do NOT use configure-frame alone to create a new standalone obstacle.
metadata:
  author: sabrina
  version: 1.3.0
---

# Edit Standalone Obstacle

Add, move, or resize a **standalone obstacle** — static 3D collision geometry for the motion planner (wall, bin, table surface, fixture, workspace boundary). This is a **generic** component built into viam-server. It publishes geometry through its kinematic model. It is not an arm, not a gripper you `Grab`/`Open`, not a motor, not a camera or sensor.

## Scope (hard rule)

**Create** standalone obstacles with model **`rdk:builtin:obstacle`** (`api: "rdk:component:generic"`). It is built into viam-server **1.12.0 and later**. Omit `module_id`.

Before creating one, call `read_machine_metadata` and read `part.user_supplied_info.version` — the viam-server (RDK) version that part last reported. Compare the leading `major.minor.patch`. Ignore a leading `v` and any suffix (`1.12.0-rc1` counts as 1.12.0).

- **1.12.0 or higher** — add `rdk:builtin:obstacle`.
- **Older than 1.12.0, missing, or not a numeric version** (for example a git SHA) — do not add this model. Tell the user they need to upgrade that part's RDK to viam-server **1.12.0 or later**. The model does not exist on an older server, and the part fails when it applies the config. If a builtin obstacle is already on that part, say the same thing: it will not run until they upgrade.
- **A fragment** has no part version. Tell the user that every machine importing the fragment must run viam-server 1.12.0 or later, and to upgrade any that do not, before this model is added there.

**Edit** machine-owned obstacles of that model, **or** leftovers already on the machine: **`viam:obstacle-pack:obstacle`** (the registry module this replaces) and **`erh:vmodutils:obstacle`** (the old gripper-API geometry container). Patch leftovers in place — do not convert them unless the user asks.

- For frames on arms, real grippers, cameras, motors, or any other component → load **`configure-frame`** instead.
- Never use `configure-frame` alone to create a new standalone obstacle — you still need the two-call workflow below.
- Never create a new `viam:obstacle-pack:obstacle`, `erh:vmodutils:obstacle`, or any other gripper-API geometry container.

## When to load

- The user asks to add, move, or resize a standalone obstacle, wall, bin, table, fixture, or collision geometry.
- `read_machine_config` (`read_fragment_config` on a fragment) shows a **machine-owned** `rdk:builtin:obstacle`, leftover `viam:obstacle-pack:obstacle`, or leftover `erh:vmodutils:obstacle` missing `frame`, or with `parent` inside a geometry entry.
- During pick-and-place assisted setup when the user reports nearby obstacles — use this skill for the two-call create/fix workflow. Placement math (table defaults, wall formulas) still lives in `../shared-references/obstacle-setup.md` until that content is folded in here.

## Standalone obstacle model

| Field | Value |
|-------|-------|
| model | `rdk:builtin:obstacle` |
| module | none — omit `module_id` |
| api | `rdk:component:generic` |
| viam-server | 1.12.0 or later |

`attributes.geometries` is required. One component may hold several geometries; each one is planned around. They share the component's frame. A geometry's own `translation` and `orientation` offset that shape from the frame origin. The frame system names each shape `<component>:<label>`. The component frame itself carries no geometry.

Do not put a `geometry` on the component `frame` for this model. viam-server ignores it and warns; it does not replace `attributes.geometries`. (A leftover `viam:obstacle-pack:obstacle` is the opposite: a `frame.geometry` there replaces `attributes.geometries`.)

Labels are optional. An empty label becomes `geometry_<index>`. A label cannot be `world`, cannot contain `:`, and cannot repeat on the same component. Prefer a label equal to the component name when there is one shape.

If the user already has a `.ply` mesh of the object on the machine, this builtin cannot load a file path. Use **`viam:obstacle-pack:obstacle-from-mesh`** for that case only (same `api`, `module_id` `viam:obstacle-pack`, attributes `{ "mesh_path": "<absolute path to .ply>" }`), then the same second call to set `frame`. Do not invent a mesh path.

## Canonical shape — two halves

Split pose and shape:

- **`attributes.geometries`** — shape: `type`, dimensions in mm, optional `label`; optional geometry-level `translation` / `orientation` offset the shape from the component frame origin.
- **Component `frame`** — pose of that origin: `parent`, `translation`, `orientation`.

**Never put `parent` inside a geometry entry** — geometry entries have no parent field; the key is silently dropped. Do not copy existing configs that use this pattern, even if they look valid in JSON.

The add tool cannot set a frame (`add_machine_config_item` on a machine, `add_fragment_config_item` on a fragment). Creating an obstacle is always **two calls**.

## Add a new standalone obstacle

Check the part version above first. On a part older than viam-server 1.12.0, stop and tell the user to upgrade the RDK. Then create the obstacle in two calls.

### 1. Add the component

`add_machine_config_item` on a machine, or `add_fragment_config_item` on a fragment.

Create the component with geometries only — no frame keys in attributes, and no `module_id`:

```json
{
  "item_type": "component",
  "name": "wall-right",
  "api": "rdk:component:generic",
  "model": "rdk:builtin:obstacle",
  "attributes": {
    "geometries": [
      {
        "label": "wall-right",
        "type": "box",
        "x": 2000,
        "y": 50,
        "z": 2000
      }
    ]
  }
}
```

### 2. Set the frame

`update_machine_config_item` on a machine, or `update_fragment_config_item` on a fragment.

Patch the `frame` in the same turn (after `read_machine_config` (`read_fragment_config` on a fragment) confirms the component exists). Write frame keys in alphabetical order (`orientation`, `parent`, `translation`). Frame field rules match **`configure-frame`**:

```json
{
  "name": "wall-right",
  "patch": {
    "frame": {
      "orientation": { "type": "ov_degrees", "value": { "x": 0, "y": 0, "z": 1, "th": 0 } },
      "parent": "world",
      "translation": { "x": 0, "y": -625, "z": 1000 }
    }
  }
}
```

For fixed obstacles, `parent` is `"world"`. Set `translation` to the box/sphere **center** in world mm when the geometry itself has no `translation`.

## Edit an existing machine-owned obstacle

- Change size or shape → patch `attributes` (usually `attributes.geometries`, the whole list).
- Change position or orientation of the whole obstacle → patch `frame`.
- Shift one shape relative to the others on the same component → set that geometry's `translation`.

Fragment-provided obstacles cannot be patched with `update_machine_config_item`. On a fragment page, `update_fragment_config_item` edits that fragment's own items, not a nested import — the fragment that provides the obstacle must define their frames. The pick-and-place fragment's table and markers may still be leftover `erh:vmodutils:obstacle` components; leave those until the fragment is updated.

## Placement math

Load `../shared-references/obstacle-setup.md` via `retrieve_skill` for table defaults, wall/box formulas, and workspace boundaries.

## Verify before claiming success

1. `read_machine_config` (`read_fragment_config` on a fragment) — confirm `model` is `rdk:builtin:obstacle`, `attributes.geometries` is non-empty, and `frame.parent` is set (not empty, not missing). There is no module entry for this model.
2. Once the part is running the saved config, `read_machine_api` `GetGeometries` (`api` `rdk:component:generic`, the obstacle's name) lists those shapes.
3. Without a frame, the planner never sees the geometry — the arm plans straight through it with no error. Do not add `frame.geometry` to force a shape into the scene: this model ignores it. The component frame itself has no geometry; the shapes are in the kinematic model.

## Anti-patterns

- Do not copy configs that lack a proper component `frame` as templates.
- Do not put `parent: "world"` inside geometry entries.
- Do not pass `module_id` for `rdk:builtin:obstacle`.
- Do not use this skill to frame an arm, camera, or real gripper.
- Do not skip the second call — the add tool alone leaves the obstacle invisible to planning.
- Do not create new `viam:obstacle-pack:obstacle` or gripper-API obstacles (`erh:vmodutils:obstacle`).
- Do not put a `geometry` on the frame of an `rdk:builtin:obstacle`.
- Do not add `rdk:builtin:obstacle` when `part.user_supplied_info.version` is below 1.12.0 or unknown. Tell the user to upgrade the RDK to viam-server 1.12.0 or later.

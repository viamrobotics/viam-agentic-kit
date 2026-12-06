# SO-101 Workspace, Frames, and Table

Run this after motor IDs are verified (Step 3) and before calibration homing (Step 5). Requires the SO-101 **arm** and **gripper** in config — add them from discovery suggestions or `references/discovery-and-config.md` if still missing (arm first with `port`; copy `calibration_file` onto the arm only if discovery returned it; gripper with `"arm"` only).

## Frame system

Load **`configure-frame`** when patching frames. Use `read_current_config` first, then `update_config_item` with frame keys in alphabetical order (`orientation`, `parent`, `translation`).

| Resource | `parent` | `translation` | `orientation` |
|----------|----------|---------------|---------------|
| Arm | `world` | `{ "x": 0, "y": 0, "z": 0 }` | `ov_degrees` `{ "x": 0, "y": 0, "z": 1, "th": 0 }` |
| Gripper | **`so101-arm`** | `{ "x": 0, "y": 0, "z": 0 }` | same as arm |

The arm base is the world origin (+x forward, +y left, +z up; mm). The SO-101 gripper model sits at the arm TCP — no flange offset unless the user has a custom mount.

Skip patching when `read_current_config` already shows these frames on the arm and gripper.

## Table obstacle (default workspace plane)

Load **`edit-obstacle`** and follow its two-call workflow, including the viam-server version check. `rdk:builtin:obstacle` is built into viam-server **1.12.0 or later** and has no `module_id`. Before adding one, call `read_machine_metadata` and compare the leading `major.minor.patch` of `part.user_supplied_info.version` (ignore a leading `v` and any suffix). Below 1.12.0, or when the version is missing or not numeric, do not add the component — tell the user to upgrade that part's RDK (viam-server) to 1.12.0 or later. Say the same thing when a builtin obstacle is already on an older part. Skip if a machine-owned `table` (`rdk:builtin:obstacle`, leftover `viam:obstacle-pack:obstacle`, or leftover `erh:vmodutils:obstacle`) already exists with a valid `frame.parent`.

Default table — **2000 × 2000 × 30 mm** (same scale as the UFactory pick-and-place fragment), arm base centered on the table, top face at world **z = 0**:

**Call 1 — `add_config_item`:**

```json
{
  "item_type": "component",
  "name": "table",
  "api": "rdk:component:generic",
  "model": "rdk:builtin:obstacle",
  "attributes": {
    "geometries": [
      {
        "label": "table",
        "type": "box",
        "x": 2000,
        "y": 2000,
        "z": 30
      }
    ]
  }
}
```

**Call 2 — `update_config_item`** (after `read_current_config` confirms `table` exists):

```json
{
  "name": "table",
  "patch": {
    "frame": {
      "orientation": { "type": "ov_degrees", "value": { "x": 0, "y": 0, "z": 1, "th": 0 } },
      "parent": "world",
      "translation": { "x": 0, "y": 0, "z": -15 }
    }
  }
}
```

`translation.z = -(thickness / 2)` so the box top sits at z = 0.

Offer `suggest_save` after staging the table (and any frame patches). Continue after reconfigure.

## Additional obstacles

Ask with `ask_user_question` (yes/no): **Are there additional obstacles around the arm** (wall, bin, fixture, etc.)?

- If **no**: continue to calibration.
- If **yes**: let them describe each item in their own words (size in mm: x front-to-back, y left-to-right, z height; center position relative to the arm base at world origin). For each item, load **`edit-obstacle`** and create one box per obstacle (two calls each). Placement math: `../shared-references/obstacle-setup.md`.

Do not block calibration on perfect obstacle measurements — defaults are fine for a first pass; they can refine later.

# SO-101 Workspace, Frames, and Table

Run this after motor IDs are verified (Step 3) and before calibration homing (Step 5). Requires the SO-101 **arm** and **gripper** in config — add them from discovery suggestions or `references/discovery-and-config.md` if still missing (arm first with `port`; copy `calibration_file` onto the arm only if discovery returned it; gripper with `"arm"` only).

## Frame system

Load **`configure-frame`** when patching frames. Use `read_draft_config` first, then `update_machine_config_item` with frame keys in alphabetical order (`orientation`, `parent`, `translation`).

| Resource | `parent` | `translation` | `orientation` |
|----------|----------|---------------|---------------|
| Arm | `world` | `{ "x": 0, "y": 0, "z": 0 }` | `ov_degrees` `{ "x": 0, "y": 0, "z": 1, "th": 0 }` |
| Gripper | **`so101-arm`** | `{ "x": 0, "y": 0, "z": 0 }` | same as arm |

The arm base is the world origin. The axes are in "Coordinates" in `frame-system`, and the SO-101 gripper's zero offset in `retrieve_skill` with `name` `frame-system` and `path` `references/arm-frames.md`.

Skip patching when `read_draft_config` already shows these frames on the arm and gripper.

## Table obstacle (default workspace plane)

Load **`edit-obstacle`** and follow it; it checks the part's viam-server version first. Skip if a machine-owned `table` obstacle, of any obstacle model, already exists with a valid `frame.parent`.

This setup's default table is **2000 × 2000 × 30 mm** (same scale as the UFactory pick-and-place fragment), arm base centered on the table, top face at world **z = 0**. Build it as "Table" in `retrieve_skill` with `name` `obstacle-model` and `path` `references/placement-math.md` describes, with the box `x: 2000, y: 2000, z: 30`, the label and name `table`, and the frame `translation` `{ "x": 0, "y": 0, "z": -15 }`.

## Additional obstacles

Ask with `ask_user_question` (yes/no): **Are there additional obstacles around the arm** (wall, bin, fixture, etc.)?

- If **no**: continue to calibration.
- If **yes**: let them describe each item in their own words (size in mm: x front-to-back, y left-to-right, z height; center position relative to the arm base at world origin). For each item, load **`edit-obstacle`** and create one box per obstacle. Placement math: `retrieve_skill` with `name` `obstacle-model` and `path` `references/placement-math.md`.

Do not block calibration on perfect obstacle measurements — defaults are fine for a first pass; they can refine later.

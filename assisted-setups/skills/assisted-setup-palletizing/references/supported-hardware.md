# Supported Arms for Palletizing

This skill is **task-generic**: the pallet, box size, obstacles, and inline module are the same on every family. Hardware-specific work is only how you detect/add the **arm**, **gripper**, and **connection**, and which default grasp offsets to patch onto the module.

Load this file whenever you need models, attributes, or frames. Shared pick-and-place hardware notes: `../shared-references/pick-and-place-setup.md` and `../shared-references/frame-config.md`. SO-101 first-time bring-up (discovery, motor IDs, calibration) is **`assisted-setup-so101`** — do not repeat it here.

## Qualifying arm models

Detect with `read_draft_config` before asking which arm the user has.

| Family | Arm models | Typical gripper model | Module id (search, do not guess) |
| --- | --- | --- | --- |
| UFactory | `viam:ufactory:xArm6`, `viam:ufactory:xArm7`, `viam:ufactory:xArm850` | `viam:ufactory:gripper` | search the arm model |
| Universal Robots | `viam:universal-robots:ur3e`, `viam:universal-robots:ur5e`, `viam:universal-robots:ur7e`, `viam:universal-robots:ur20` | Robotiq 2F (`viam:robotiq:…` — search `robotiq`) | `viam:universal-robots` for the arm; `viam:robotiq` for the gripper |
| SO-101 | `devrel:so101:arm`, `devrel:so101:simulated` | `devrel:so101:gripper` | `devrel:so101-arm` |

A **real gripper** is any gripper whose model is **not** `erh:vmodutils:obstacle`. That leftover gripper-API container is not a gripper; `Open`/`Grab` fail with `obstacle can't open`. New obstacles are `rdk:builtin:obstacle` (generic API, no module, built into viam-server 1.12.0 or later — on an older or unknown RDK, do not add one; tell the user to upgrade) and will not appear in the gripper list.

If the config already has one qualifying arm, use it — do not add another, and do not ask which family. If it has qualifying arms from **more than one** family, ask which arm to palletize with (choice of the names already in config).

## Connection and arm attributes

Pin every family's arm frame to the world origin (arm base = world): `parent: "world"`, translation `(0, 0, 0)`, `ov_degrees` `(0, 0, 1)` `th: 0`.

### UFactory

- Ask for the controller **IP** (fill-in, no candidate addresses). Attribute `host`. Placeholder `192.168.1.200` if skipped.
- Also set `use_urdfs: true` on every xArm model.
- Details: `../shared-references/pick-and-place-setup.md`.

### Universal Robots

- Ask for the controller **IP** (fill-in, no candidates). Required attributes (from the `viam:universal-robots` module):
  - `host`
  - `speed_degs_per_sec`: `120` unless the user gives another number
  - `acceleration_degs_per_sec2`: `8` unless the user gives another number
- Do **not** set `use_urdfs` (that is a UFactory attribute).

### SO-101

- **Do not ask for an IP.** Connection is a USB serial `port` already on `so101-arm` / `so101-calibration`.
- If no SO-101 arm is in the config, **do not** run discovery/calibration in this skill. Tell the user palletizing needs a working SO-101, and that they should finish **`assisted-setup-so101`** first, then return. If they already have `so101-arm` (and usually `so101-gripper`), reuse those names — never port-suffixed duplicates.

## Gripper: add or reuse

Always `read_draft_config` first. **Still ask vacuum vs finger in Step 2** even if a real gripper is already parented to the chosen arm. Reuse that gripper; only add one when missing.

| Family | How to add | Frame |
| --- | --- | --- |
| UFactory | Finger (xArm Gripper): prefer the `assisted-setup-ufactory-pick-and-place` fragment when the gripper **and** table are both missing (it wires `arm_name`, table, and pick/place markers). If the fragment is already imported, keep it. If a `viam:ufactory:gripper` already exists, do **not** add a second gripper — add missing table/markers with **`edit-obstacle`** instead. Gripper frame default: parent = arm, translation `(0, 0, 105)`. Vacuum: do **not** add that fragment just to get a gripper — search for a UFactory vacuum model. | `../shared-references/frame-config.md` |
| Universal Robots | Match the gripper the user named in Step 2. Finger: `search_configuration_blocks` for `robotiq`, add a 2F-85 or 2F-140 from the search (`item_type: "component"`, `api: "rdk:component:gripper"`, **model and `module_id` from the search** — do not invent a `viam:robotiq:…` triplet). Vacuum: search `epick` / `vacuum` / `robotiq` and add that cup — do not prefer a 2F over a vacuum they named. If the model requires a serial port or host, ask with a fill-in — never invent device paths. Frame: parent = arm, translation `(0, 0, 120)` for a 2F (flange to TCP; docs default for a ~120 mm 2F body); use the vacuum module's documented frame when they chose a cup. | `../shared-references/frame-config.md`; docs gripper frame example |
| SO-101 | Canonical name `so101-gripper`, model `devrel:so101:gripper`, attributes `{"arm": "so101-arm"}` only — no `port` on the gripper. Frame: parent = `so101-arm`, translation `(0, 0, 0)`. | Same values are in `../shared-references/frame-config.md` (SO-101 skill: `assisted-setup-so101`) |

After `create_machine_inline_module`, patch `attributes.gripper` to that **real** gripper's name (`gripper-1`, `so101-gripper`, or whatever `read_machine_config` shows). Never an obstacle name.

## Gripper kind and pack gap

**Always ask** what gripper will pick the boxes (`ask_user_question`) before computing the grid. Config can hint (a `viam:ufactory:gripper` / `devrel:so101:gripper` / Robotiq 2F is a finger; an EPick / vacuum model is a cup) but do not assume — the user may have swapped the tool. Their answer chooses the pack **gap** and, when a gripper still needs adding, which module to search for.

| Kind | Pack gap | Why |
| --- | --- | --- |
| **Vacuum / suction** | `place_gap_mm = 0` | The cup only occupies the **top** of the box. Neighbors can touch. Same as Viam 102. |
| **Finger / parallel-jaw** | named stock row below; custom `finger_thickness_mm + 10` | The gripper is **centered** on the box it is placing. Neighbors only need one jaw (stock tip thickness) plus a little room to `Open()` — not two jaws. Do **not** use `2 × thickness + 10` (that double-counts the neighbor and leaves a ~gripper-width gap between rows). Apply the same pitch on X and Y (`theta` stays 0 on aligned layers). Named stock tools use the table, not a fresh `thickness + 10`. |

Do **not** invent a custom thickness. Use the stock `place_gap_mm` in the table for the gripper they named, then confirm it. **Custom** is a fill-in for `finger_thickness_mm` only when they say the tips are not stock. Recompute that custom gap as `finger_thickness_mm + 10`; if they give an explicit gap instead, use that number. Stock xArm Gripper and Robotiq 2F are **35 mm**, not `20 + 10`: a 30 mm face gap let the descending jaw shove the neighboring column about 5 mm. SO-101 stock stays 20 mm. Vacuum stays 0.

### Stock defaults (named grippers)

These are tutorial defaults for **stock** fingertips, not a CAD guarantee. Stroke is the max jaw opening — the box size along the jaw axis must fit inside it.

| Option to offer | Family | Kind | `finger_thickness_mm` | `place_gap_mm` | Stroke (max opening) |
| --- | --- | --- | --- | --- | --- |
| UFactory xArm Gripper (G2) | UFactory | finger | `20` | `35` | 84 mm |
| UFactory vacuum gripper | UFactory | vacuum | — | `0` | — |
| Robotiq 2F-85 | UR | finger | `20` | `35` | 85 mm |
| Robotiq 2F-140 | UR | finger | `20` | `35` | 140 mm |
| Robotiq EPick / vacuum | UR | vacuum | — | `0` | — |
| SO-101 gripper | SO-101 | finger | `10` | `20` | ~100 mm (servo) |

Family default if they only say "finger" without a model: UFactory → xArm Gripper G2; UR → Robotiq 2F-85; SO-101 → SO-101 gripper.

When adding a missing gripper, match that answer: finger → existing family finger path (UFactory fragment / `robotiq` 2F search / `so101-gripper`). Vacuum → search `vacuum` / `epick` and add that model; do **not** add a 2F or the UFactory pick-and-place fragment just to get a gripper. If they chose vacuum but only a finger gripper is in config, reuse it for `Open`/`Grab` but **keep `place_gap_mm = 0` only if they confirmed a cup** — if the configured tool is clearly a 2F / xArm Gripper / SO-101 jaw, tell them you will use the finger gap so the jaws fit, and patch `place_gap_mm` from the table.

Patch `place_gap_mm` on the module service (JSON number, **0 is valid**). Do not rewrite the listing to hard-code a gap.

## Grasp offsets (module attributes)

The listing drives the **gripper frame origin**. `fingertip_offset_mm` is how far that origin sits above the box center at grasp; `min_tcp_z_mm` is the table-clearance floor. Patch these on the module service (JSON numbers):

| Family | `fingertip_offset_mm` | `min_tcp_z_mm` | Why |
| --- | --- | --- | --- |
| UFactory | `60` | `60` | TCP is ~60 mm short of the fingertips; `case-gripper` hits the table below ~60 mm TCP |
| Universal Robots (Robotiq 2F, frame at TCP) | `40` | `50` | Jaws hang below a body-centered TCP; raise if grasps sit high, lower if they crash the box |
| SO-101 | `30` | `40` | Gripper frame is at the arm TCP; shorter fingers, smaller reach |

If the user later says grasps are consistently high or low **relative to the box**, patch these two attributes — do not rewrite the module listing. Do **not** raise them to dodge `case-gripper` vs `held` on `release-pick` (that is held-cuboid overlap in the listing, not a too-low TCP).

## Workspace geometry (all families)

Table top = world **z = 0**. Add with **`edit-obstacle`** unless the UFactory fragment already brought them in:

- `table` — default 2000 × 2000 × 30 mm, frame `z = -15` (see `../shared-references/obstacle-setup.md`)
- `pick-marker` / `place-marker` — 15 mm spheres at pick XY (z = 15) and pallet center (z = `pallet_top_z + 15`)

Do not add a second `table` if one already has `frame.parent`.

## Reach (warn, do not invent coordinates)

| Family | Comfortable stacking zone | Full Euro/GMA pallet |
| --- | --- | --- |
| UFactory xArm6 / xArm7 | ~700 mm from the base | Usually too large in front of the base |
| UFactory xArm850 | Behind and to the **right** of the base (often negative y) | Same |
| UR3e | ~500 mm | Too large |
| UR5e / UR7e | ~850 mm | Borderline — warn |
| UR20 | ~1750 mm | Often OK |
| SO-101 | ~300–400 mm | Far too large — prefer the 2×2 demo zone |

Never overwrite the user's measured pick/pallet numbers with these envelopes. Only warn when they pick Euro/GMA (or a custom area larger than the envelope).

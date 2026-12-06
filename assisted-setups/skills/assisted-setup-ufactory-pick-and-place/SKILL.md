---
name: assisted-setup-ufactory-pick-and-place
description: Guides users through building a pick and place application with a UFactory arm and gripper on the Viam platform, then optionally adds color-based 3D object detection with a depth camera. Use when the user adds a UFactory xArm (xArm6, xArm7, or xArm850) or mentions "pick and place", "xArm", "UFactory", "armfarm", "robotic arm setup", "gripper configuration", "motion planning", "object detection", "RealSense", "Orbbec", "assisted-setup-ufactory-pick-and-place", or asks to "set up a robot arm", "configure pick and place", or "build a robotics application with Viam".
metadata:
  author: sabrina
  version: 3.6.2
  category: robotics
  tags: "pick-and-place, viam, motion-planning, ufactory, xarm, object-detection, vision, assisted-setup"
---

# UFactory Pick and Place Assisted Setup

Guides a user through building a pick and place application on the Viam platform for a UFactory arm (an xArm6, xArm7, or xArm850): ensure that arm is in the config (reuse one already present; add one only when missing). The robot may already have been provisioned with [armfarm-setup](https://github.com/viamrobotics/armfarm-setup) — if so, reuse its arm, gripper, camera, and workcell and **continue automatically**; do **not** add, suggest, or ask about the setup fragment. Otherwise ask for the arm's IP, add the `assisted-setup-ufactory-pick-and-place` fragment (gripper, table obstacle, pick/place markers), point the fragment at the arm and set its workspace variables, set the arm's host and world-origin frame, create the inline module, then run a fixed-pose pick and place cycle.

Hardware-specific details live in shared reference files (see "Supported Hardware" below); this skill covers the task flow.

## Rules

1. **Show your work.** After each step, tell the user what you just did. E.g. after step 2, list what the fragment brought in; after step 3, list the variable values you set, the arm host/frame and obstacle updates, and the module.
2. **Drive it yourself; don't gate.** Do the config, code, and service work in order without pausing to ask permission to advance. Stop only for the user's genuine parts — choosing an arm model when none is in the config, confirming the IP when the arm has no `host` yet, reporting obstacles when the workcell has none, giving object dimensions (and pick style only when both side and top-down are viable), saving, running DoCommand, and physical layout or tests. Show your work as you go (rule 1).
3. **You touch config; user touches world.** You write config, code, and services. The user measures, places objects, and Approves every command that moves the arm — never send motion commands yourself without approval. **Every** module DoCommand — including full cycles (`static-cycle`, `detected-cycle`) and one-offs (`go-to-pick`, `go-to-place`, `go-to-watch`, `find-object`, `go-to-detected`) — is proposed with `call_machine_api` so the user Approves inline in chat. Still pin the same DoCommand into Quick test with `add_to_quick_test` for convenience only; never tell the user to Execute from the tray or to come back with results — read the `call_machine_api` result instead.
4. **Config before questions about the arm.** Before asking which arm the user has (or adding one), call `read_current_config`. If a qualifying UFactory xArm is already present, use that arm's name and model — do **not** ask which arm, and do **not** add another. Only ask (and then add) when that read shows none. On the same read, check for an arm-farm machine (rule 9) and continue automatically when it is one.
5. **Standalone obstacles.** User-added collision geometry (walls, bins, fixtures) always goes through the **`edit-obstacle`** skill — never inline the two-call workflow here. No component `frame` → the planner never sees the obstacle. Create new obstacles as `rdk:builtin:obstacle` (`api: "rdk:component:generic"`, no `module_id`). It is built into viam-server **1.12.0 or later**. Before adding one, follow **`edit-obstacle`**: call `read_machine_metadata` and compare the leading `major.minor.patch` of `part.user_supplied_info.version` (ignore a leading `v` and any suffix). Below 1.12.0, or when the version is missing or not numeric, do not add the component — tell the user to upgrade that part's RDK (viam-server) to 1.12.0 or later. Say the same thing when a builtin obstacle is already on an older part. They are not grippers. The setup fragment's table and markers may still be leftover `erh:vmodutils:obstacle` gripper-API containers — leave those fragment resources alone.
6. **Module gripper = real gripper only.** The inline module's `gripper` attribute must be the real UFactory gripper (`model: "viam:ufactory:gripper"`) — usually `gripper-1` from the setup fragment, or `gripper` on an arm-farm machine. **Never** set it to `table`, `pick-marker`, `place-marker`, `back-wall`, `wall-front`, `wall-side`, `ceiling`, or any other obstacle (builtin `rdk:builtin:obstacle`, leftover `viam:obstacle-pack:obstacle`, or leftover `erh:vmodutils:obstacle`). After `create_inline_module`, always `read_current_config` the module service and patch `attributes.gripper` to that real gripper name if it is missing or wrong (platform auto-wiring can still pick a leftover fragment obstacle because those share the gripper API).
7. **No arm MoveToPosition.** Never pin or recommend the arm's `move-to-position` Control quick test card, and never suggest `call_machine_api` with `MoveToPosition` on the arm. It targets the arm frame (flange), not the gripper. Gripper-frame motion uses module DoCommands (`go-to-pick` / `go-to-place`) via the motion service.
8. **JSON numbers.** Every geometry and pose value in fragment variables and patches is a JSON number, never a quoted string.
9. **Arm-farm machines skip the setup fragment.** A machine may already have been provisioned with [armfarm-setup](https://github.com/viamrobotics/armfarm-setup) (xArm + UFactory gripper + wrist RealSense + workcell obstacles). Detect that from `read_current_config` and **continue automatically**: reuse those resources, skip adding `assisted-setup-ufactory-pick-and-place`, and do **not** suggest or ask about using that fragment. Do **not** ask the user whether the robot was set up with armfarm-setup. Do **not** add a second arm, gripper, camera, or table, and do **not** overwrite the arm-farm camera or gripper frames (those mounts are calibrated).

## Supported Hardware

Detect the user's hardware from their machine config first (rule 4), then consult the matching sections of the shared references. Ask only when the config does not already answer:

| Hardware | Detect by | Reference sections |
|----------|-----------|--------------------|
| UFactory xArm (xArm6 / xArm7 / xArm850) + gripper | `viam:ufactory:xArm6`, `viam:ufactory:xArm7`, or `viam:ufactory:xArm850` model in config, or user mentions xArm/UFactory | "UFactory xArm + Gripper" in `../shared-references/pick-and-place-setup.md` and `../shared-references/frame-config.md` |
| Depth camera for object detection (optional, step 6) — Intel RealSense or Orbbec | `viam:camera:realsense` or `viam:orbbec:astra2` in config, or user mentions RealSense / Orbbec / depth camera | "Intel RealSense D435" and "Orbbec Astra2" in `../shared-references/pick-and-place-setup.md`, the camera frame in `../shared-references/frame-config.md`, and `references/object-detection.md` |

The gripper usually comes from the setup fragment. On an arm-farm machine it is already in the config (often named `gripper`) — reuse it; never add the setup fragment to obtain another. The arm is either already in the config (common when adding an xArm triggered this flow, and always on arm-farm) or you add it in Step 1 when it is missing — never add a second qualifying xArm if one is already present. If the user's hardware has no section in the shared references, tell them it is not yet supported by this skill.

## Instructions

Pin a `track_progress` checklist for this setup. The base setup is Steps 1–5; **do not** put the optional object-detection phase (Step 6) on that checklist — the user should not see it, even as an optional item, until the base cycle works. Offer Step 6 only after Step 5, and if the user takes it, start a **separate** checklist for it (titled e.g. "Object detection setup").

### Step 1: Overview, Ensure Arm, Then Ask for the Arm IP

Tell the user exactly this (do not rephrase) — they must see the fixed-vs-detection flow before any work starts:

> I'll set up pick and place for your UFactory arm: a gripper, a table workspace, and pick/place markers. You'll confirm the arm's IP and nearby obstacles, I'll build a pick-and-place module, and you'll Approve DoCommands in chat to run it.
>
> This setup starts with **fixed** pick and place: two set start and end positions on the table. You'll walk those next. Later — if you have a RealSense or Orbbec depth camera — you can optionally add color-based detection so the arm finds the object wherever it sits, not only at those marks.

Then ensure a qualifying UFactory arm is in the config — **in this order, with no arm-model question until step 3 applies**:

1. **Call `read_current_config` now.** Look for a component with model `viam:ufactory:xArm6`, `viam:ufactory:xArm7`, or `viam:ufactory:xArm850`. Do not ask which arm before this read returns. On the **same** result, check whether this is an arm-farm machine (next paragraph) before asking for an IP or adding anything.
2. **If one is already present:** note its **name** and model. Tell the user you found it (rule 1). Do **not** ask which arm. Do **not** add another arm — leave the existing one in place (this is the usual path when adding an xArm opened this setup). Then run arm-farm detection below before any IP question.
3. **If none is present:** only then determine which model to use — from an earlier answer in this conversation, from the user naming a model, or by asking with `ask_user_question` (one choice question, options **UFactory xArm6**, **UFactory xArm7**, **UFactory xArm850** — no other options). Then add that arm yourself with `add_config_item` (`item_type: "component"`, `api: "rdk:component:arm"`, the chosen model). Find `module_id` with `search_configuration_blocks` for that model — do not guess it. Do not ask permission to add it (rule 2); add it, then tell the user what you added and the component name (rule 1). Keep that name for later steps.

**Arm-farm detection — continue automatically (rule 9).** The robot may already have been set up with [armfarm-setup](https://github.com/viamrobotics/armfarm-setup). Decide from this config read; do **not** ask the user whether it was, and do **not** suggest or ask about using `assisted-setup-ufactory-pick-and-place`. Treat it as arm-farm if **any** of these are true:

- A fragment import whose **name** or **id** is one of: `ufactory-xarm6-realsense` / `f6e98d80-20a0-4fb6-9cb3-7b527a91ec10`, `xarm-realsense-gripper2` / `859f2598-60f1-43a2-8df2-13ffbee949cc`, `xarm850-realsense-original` / `fd2be28c-71e5-4b8a-90a8-a514dbe75ca7`, `xarm850-realsense-gripper2` / `086f4921-8427-47b6-92e0-dbdc87f2267c`, `armfarm-workcell-obstacles` / `01ca42e4-78b9-425c-ae75-1101b9a7f3e8`.
- The machine or part name matches `armfarm` followed by a number (e.g. `armfarm7`).
- All of: a real `viam:ufactory:gripper` (often named `gripper`), a RealSense named `cam`, and workcell obstacles `wall-front` / `wall-side` / `ceiling` (usually with `table`).

If it **is** an arm-farm machine:

1. Tell the user you found the existing arm, gripper, camera, and workcell and will reuse them (rule 1). Typical names: arm `arm`, gripper `gripper`, camera `cam`.
2. Do **not** add `assisted-setup-ufactory-pick-and-place`. Do **not** suggest it. Do **not** ask whether to use it. Do not name that fragment in the user-facing message.
3. Do **not** add another arm, gripper, camera, or table. Do **not** overwrite the existing camera or gripper frames.
4. Skip the IP question if the arm already has a `host`.
5. Skip Step 2. In Step 3 skip fragment variables and skip the nearby-obstacles question. If `use_urdfs` is missing on the arm, set it to `true` without rewriting a `host` or frame that is already set. Then continue at object dimensions / pick style (step 3.4).

If it is **not** arm-farm, ask for the xArm controller's IP address with `ask_user_question` — one fill-in field labeled `xArm controller IP address`. An IP is a fact only the user has, so use a fill-in field and never offer candidate addresses. Keep the answer for Step 3, where it becomes the arm's `host` attribute.

Once the IP is answered (or skipped), proceed straight into Step 2 — or Step 3 when Step 2 was skipped for arm-farm. Do not wait for a "let's start" go-ahead (rule 2).

### Step 2: Add the Setup Fragment

If Step 1 classified this as an arm-farm machine, **skip this step** (rule 9) and go to Step 3. Do not add, suggest, or ask about `assisted-setup-ufactory-pick-and-place`.

1. If a fragment import for `assisted-setup-ufactory-pick-and-place` is already present, keep it — do **not** add a second copy. Note its **id**. If none is present, find the fragment named `assisted-setup-ufactory-pick-and-place`. That is the fragment's **name**, not its id: find it with `search_configuration_blocks` (search for `assisted-setup-ufactory-pick-and-place`), take the fragment **id** from the result, and add it with `add_config_item` (`type: "fragment"`, `fragment_id` = that id). Keep the id — Step 3 addresses the fragment import by id, never by name. The fragment supplies the gripper, table obstacle, and pick/place markers — **not** the arm (that stays the arm from Step 1). Its arm reference, table size, and pick/place marker positions are **variables** with no values yet — you set them in Step 3.
2. Do **not** delete or re-add the arm from Step 1 — the fragment does not include an arm, and its gripper attaches to that arm via the `arm_name` variable you set in Step 3. Leave the arm in place.
3. List the blocks the fragment brought in (rule 1). Do not create the inline module yet. Do not stop to ask about the variables — Step 3 sets the workspace defaults itself, points the gripper at the arm, and sets the arm's host from the IP collected in Step 1.

Then continue to Step 3 without pausing (rule 2).

### Step 3: Configure the Arm and Fragment Variables, Then Create the Module

The fragment's gripper reads its arm (both its `arm` attribute and its frame `parent`) from an `arm_name` **variable** and its speed from `gripper_speed`, and the table size and pick/place marker positions come from more variables — all with no values yet, so the config carries unresolved variables until you set them. Every geometry value is a JSON number, never a quoted string (rule 8).

On an **arm-farm** machine there is no setup fragment: skip step 3.2, skip step 3.3 when `wall-front` / `wall-side` / `ceiling` (or `table`) already exist, and do **not** overwrite the existing arm `host`, arm frame, gripper frame, or camera frame. If `use_urdfs` is missing on the arm, set only that. Then continue at object dimensions / pick style (step 3.4).

1. **Configure the arm.** Read the current config to find the UFactory arm from Step 1 (`viam:ufactory:xArm6`, `xArm7`, or `xArm850`) and note its **name** (often `arm-1`, or `arm` on arm-farm — never assume, read it). On an **arm-farm** machine: do not rewrite `host` or the arm frame when they are already set. If `host` is missing, set only `host` (and `use_urdfs: true` if missing) — leave the existing frame alone. Otherwise, in one `update_config_item` call on that arm component, set its `host` to the IP collected in Step 1 and pin its frame to the world origin (the pick/place poses are all in the world frame relative to the arm base, so the arm base must **be** the world origin — see `../shared-references/frame-config.md`):

   ```json
   {
     "attributes": { "host": "<IP from Step 1>", "use_urdfs": true },
     "frame": {
       "parent": "world",
       "translation": { "x": 0, "y": 0, "z": 0 },
       "orientation": { "type": "ov_degrees", "value": { "x": 0, "y": 0, "z": 1, "th": 0 } }
     }
   }
   ```

   `use_urdfs` is required on every xArm model — it makes the driver plan against the arm's URDF kinematics, and the pose constants below assume it. If the user skipped the IP question, set `host` to the `192.168.1.200` placeholder instead so the config still resolves — the arm will show a connection error until the real IP is patched in (`{"attributes": {"host": "<real IP>"}}`), which is expected, not a failure; tell the user the arm will not connect until then.

2. **Set the fragment variables.** Skip this substep if there is no `assisted-setup-ufactory-pick-and-place` import (arm-farm). Otherwise set them on the **fragment import itself**, not the individual components: call `update_config_item` with `type: "fragment"` and `name` = the fragment's **id** (the id found in Step 2 — never the name `assisted-setup-ufactory-pick-and-place`), patching the `variables` map. In one call, set `arm_name` to the arm's name from step 3.1 and every workspace variable to its default. This points the gripper at the arm and reproduces the standard workspace, leaving nothing unresolved. Do not ask about any of these — set them silently, then report what you set (rule 1):

   On an **xArm6 or xArm7**:

   ```json
   {
     "variables": {
       "arm_name": "<the arm's name from step 3.1>", "gripper_speed": 2000,
       "table_length": 2000, "table_width": 2000, "table_thickness": 30,
       "pick_x": 300, "pick_y": -150, "pick_z": 15,
       "place_x": 300, "place_y": 150, "place_z": 15
     }
   }
   ```

   On an **xArm850**, the marker positions follow that model's pose set (`references/workspace-poses.md`) — the arm cannot reach the standard ones — so the markers sit behind and to the right of the base instead:

   ```json
   {
     "variables": {
       "arm_name": "<the arm's name from step 3.1>", "gripper_speed": 2000,
       "table_length": 2000, "table_width": 2000, "table_thickness": 30,
       "pick_x": -215, "pick_y": -380, "pick_z": 139,
       "place_x": 75, "place_y": -380, "place_z": 139
     }
   }
   ```

   The table dimensions and `gripper_speed` are the same on either model; `arm_name` wires the gripper's `arm` attribute and frame parent to the arm from Step 1. Keep the markers and the module's pose constants on the same set — markers from one model with poses from the other point the user at the wrong spot.

3. **Nearby obstacles.** Skip this question on an arm-farm machine when workcell obstacles (`wall-front` / `wall-side` / `ceiling` / `table`) are already present — do not re-ask. Otherwise ask whether anything around the arm could be hit — a wall, bin, fixture, or piece of equipment (yes/no).
   - If **yes**: explain how to describe one and let them answer in their own words, no form: its **size** in mm (x front-to-back, y left-to-right, z height) and where its **center** sits relative to the arm base, which is the world origin (x forward, y to the arm's left). A wall only needs its distance from the base — default it to 2000 mm tall and 50 mm thick. Load **`edit-obstacle`** and follow it to create one box obstacle per item as `rdk:builtin:obstacle` (no module). Do not add one when `part.user_supplied_info.version` is below viam-server 1.12.0 or unknown — tell the user to upgrade the RDK. Wall placement math: `../shared-references/obstacle-setup.md`. These are new obstacle components, not fragment variables.
   - If **no**: skip.
4. **Object dimensions, then pick style.** Before writing pose constants into the module, ask for the object's size — **do not** ask side vs top-down yet. Dimensions are a fact only the user has: use `ask_user_question` with fill-in fields and never offer candidate measurements. One question — verbatim `What are the dimensions of the object you'll pick up?` — with three fields labeled `Object height (mm)`, `Object width (mm)`, and `Object length (mm)` (standing height above the table top; width across the jaws; length front-to-back). If they answer in cm or inches, convert to mm; do not re-ask solely for units when the value is unambiguous. **Height is required** to choose a grasp; if width or length is blank, continue with height. Do **not** invent a height.

   From standing height `H`, the object center is `H / 2`. Side grasp needs that center at least ~**80 mm** above the table (`references/workspace-poses.md` Minimum gripper Z — otherwise `case-gripper` hits the table, or the jaws close in air above a short object). That means side is viable only when `H / 2 ≥ 80` (standing height ≳ **160 mm**). Top-down works for any height (TCP stays ≥ **60 mm** via the fingertip offset): TCP z = `max(H / 2 + 60, 60)`. Keep `H` (and width/length) for later steps — the vision listing's `OBJECT_HEIGHT_MM` must use the same height so detected top-down grasps do not trust a guessed center z from the point cloud.

   Then post a chat message with **both** images and short explanatory text — emit each image markdown line directly (not in a code block) so they render inline:

   ![Side grasp — horizontal approach, good for tall or narrow objects](https://storage.googleapis.com/ai-assistant-assets/pick-from-side.webp)

   ![Top-down grasp — vertical approach, good for flat objects on the table](https://storage.googleapis.com/ai-assistant-assets/pick-from-above.webp)

   **If `H / 2` < 80 mm (too short for side):** do **not** ask which pick style. Tell them the object is too short for a side grasp (a 60 mm block is the typical miss: side `PICK_POSE` at z = 80 closes above it) and **recommend top-down** — then use top-down. Compute TCP z as `max(H / 2 + 60, 60)` and use that z in both `PICK_POSE` and `PLACE_POSE`. If they insist on side anyway, tell them they need a taller object (standing height ≳ 160 mm so the center is ≥ 80 mm); do not write side poses for a short object.

   **If `H / 2` ≥ 80 mm (both styles work):** tell them both are viable — side needs the object center at least ~**80 mm**; top-down also works (TCP ≥ **60 mm**). Then ask with `ask_user_question` which pick style they want — options **Side grasp** and **Top-down grasp**. Do **not** assume either; wait for the answer.
   - **Top-down grasp:** use TCP z = `max(H / 2 + 60, 60)` in both poses (height was already collected — do not ask again). Guessing height (or leaving the listing's default `z=100`) risks driving the gripper into a tall object on the approach.
   - **Side grasp:** use the corresponding `PICK_POSE` / `PLACE_POSE` block from `references/workspace-poses.md` when creating the inline module (step 3.5).

   **Remember this choice** (and the height) — the same style must be kept when Step 6 installs the vision listing; never switch styles between the static cycle and the detected cycle. On an xArm850, still collect dimensions, then use that model's pose set regardless of pick style unless the user asks otherwise — do not offer side vs top-down on an 850.
5. **Inline module.** Once the arm, variables, object dimensions, pick style (from step 3.4), and any obstacles are set, create a Python inline module with create_inline_module. Note the two identities in the tool result: the generic service (typically `code-1`, used for DoCommand / `add_to_quick_test`) and the backing module id (often a UUID — use that module id, the config module name, or the service name in a `run_tool_chain_as_subagent` brief). Then call `run_tool_chain_as_subagent` with tools `["read_inline_module_code","edit_inline_module_code","check_inline_module_syntax"]`, put the module id or service name in the brief, and ask it to replace the entire skeleton with the complete static listing from `assets/module-template.md`, copied **verbatim — character for character, including the docstring and all comments**. The only changes to the listing: substitute `REPLACE_WITH_GENERATED_PREFIX` and `REPLACE_WITH_GENERATED_NAME` in the `ModelFamily(...)` line with the two values from the generated skeleton's `MODEL` line; use the **side grasp** or **top-down grasp** `PICK_POSE` / `PLACE_POSE` lines from `references/workspace-poses.md` per the pick style from step 3.4 — for **top-down**, substitute the computed TCP z (`max(height/2 + 60, 60)`) into both pose lines instead of the listing's default `z=100`; and — **only if the arm is an xArm850** — replace those lines with that model's values from the listing's "xArm850 only" block, since the standard poses hit joint constraints on an 850. (If the generated class name differs from the listing's `MyGenericService`, keep the generated class name too — the platform identifies the module by it.) Do not rewrite, reformat, reorder imports, or change any other line.

   **Wire the real gripper (rule 6).** Immediately after creating the module (before save), call `read_current_config`, find the real gripper (`model: "viam:ufactory:gripper"` — usually `gripper-1` from the setup fragment, or `gripper` on arm-farm; **not** `table`, markers, walls, or any obstacle), and `update_config_item` on the module service so `attributes.gripper` is that name. Do this even when the name is already `gripper-1` or `gripper`: create/auto-wiring can still point `gripper` at a leftover fragment obstacle (`table`, markers, `wall-front`) because those reuse the gripper API, and DoCommand then fails with `obstacle can't open`. Use the real gripper's actual name — still never an obstacle. On arm-farm also set the module's `arm` attribute to the existing arm name (often `arm`, not `arm-1`) if it differs.

(The listing's pose constants are documented in `references/workspace-poses.md` and its API usage in `../shared-references/api-patterns.md` — use these to explain or troubleshoot, never to regenerate the module code.)

6. **Offer the save.** List every block created or modified (rule 1) and name what the save covers, then call `suggest_save` in a response by itself — never tell the user in prose to press Save. Saving triggers a cloud build that can take a few minutes. `suggest_save` holds until the machine finishes reconfiguring; when its result says that happened, call `read_machine_status` once on the inline module/service to confirm it is **ready** before any DoCommand — do not poll, and do not tell the user to "check again" unless the result said they skipped waiting for reconfigure or the module is still building. Read the tool's result rather than assuming it saved: nothing builds until a save succeeds, so report a failed save or a skip instead of moving on to Step 4.

### Step 4: Show the User where the pick and place locations are

Only after the user confirms the module finished building — verify with `read_machine_status` that the inline module/service is **ready**, and if it is still building, tell them to wait and check again rather than proposing any DoCommand.

Let the arm show the two locations instead of describing them in millimeters: the user Approves each move and sees exactly where the gripper lands. Do this **one move at a time** — `call_machine_api` must be alone in its response, and you wait for the Approve (or Deny) result before proposing the next.

**Before the first move**, tell the user exactly this (do not rephrase):

> Do **not** place the object on the table yet. Watch where the gripper stops at each spot, then mark the start and end positions on the table surface so you know where the object will begin and finish. You'll put the object down only when we run the full cycle next.

1. Propose the pick move with `call_machine_api` alone (`resource_name` typically `code-1` — confirm with `read_current_config` if it differs; `api: "rdk:service:generic"`, `method: "DoCommand"`, `request: {"command": {"action": "go-to-pick"}}`). Tell the user to Approve and watch the arm (rule 3): it drives the gripper to the pick point and closes on empty air — that stop is the **start** mark (still no object). Read the tool result before continuing.
2. Then propose the place move the same way (`request: {"command": {"action": "go-to-place"}}`) and have them Approve: the gripper drives to the set-down point and opens — that stop is the **end** mark. Read the tool result before continuing.

Ask them to confirm both looked reachable and clear of obstacles, and that they marked both spots on the table, before continuing. If either move fails to plan or the arm stops somewhere unexpected, that is a workspace or frame problem — fix it here, before the full cycle.

When the setup fragment is present, both points are also visible as the `pick-marker` and `place-marker` spheres in the **3D scene** (table-surface XY reference). On an arm-farm machine those markers are often absent — the Approved `go-to-pick` / `go-to-place` moves are the source of truth. Exact gripper pose values for their arm model are in `references/workspace-poses.md`.

### Step 5: Run the Fixed Cycle

Do not walk through the module code unless the user asks about it. Readiness was already confirmed in Step 4. **Now** ask them to place the object they measured in step 3.4 at the start mark they made (the pick point), then run the cycle from chat — this is the first time the object should be on the table. Do **not** tell them to stand a short object so its center is 80 mm high — that was the point of choosing top-down from the dimensions.

1. Pin the inline module's DoCommand into Quick test for convenience only — `add_to_quick_test` with `resource_name` typically `code-1`, `widget: "do-command"`, `payload: {"action": "static-cycle"}`. Do **not** tell the user to click Execute on that card.
2. Propose the full cycle with `call_machine_api` alone (same `resource_name` / `api` / `method` as Step 4, `request: {"command": {"action": "static-cycle"}}`). It repeats the two moves they already ran, with the object in hand between them. Read the tool result; if they want to re-run later, the Quick test pin is already there.

### Step 6: Offer Object Detection (optional)

Only after the base cycle runs (Step 5 complete). Do not raise this earlier and do not list it on the base checklist.

As soon as the user reports the base cycle succeeded, ask with `ask_user_question` whether they want to continue with the second part — vision-based object detection with a depth camera mounted on the arm.

- If a depth camera is **already** in the config (arm-farm: RealSense named `cam`): one choice question with options **Yes, use the camera already on this arm** and **No, skip object detection**. Do **not** ask Intel vs Orbbec. If they say yes, continue automatically with that camera — skip adding another, skip the mount/frame questions, and **do not** patch its frame (arm-farm wrist mounts are calibrated and are not the tutorial's standard RealSense offsets). Note its name (`cam` unless the config says otherwise) and jump to adding the detection services (step 6.3). Skip the camera-position reference image (it shows the tutorial mount, not the arm-farm mount).
- If none is present: one choice question with options **Intel RealSense** and **Orbbec**.

If they skip the question or decline, the setup is done; do not push.

If they pick a camera (or said yes to the existing one), start a **new** `track_progress` checklist titled "Object detection setup" (the base checklist is finished — this call replaces it) with the substeps below, then drive them. Full details and tuning: `references/object-detection.md`. On arm-farm with an existing camera, omit the "add camera" and "configure frame" checklist items.

1. **Add the depth camera.** If a depth camera is already in the config, skip this substep — reuse it (rule 9). Otherwise add the chosen camera with `add_config_item` (models/attributes in `../shared-references/pick-and-place-setup.md`). Note the camera's name for the later substeps.
   - **RealSense**: model `viam:camera:realsense`, attributes `{"sensors": ["color", "depth"]}`.
   - **Orbbec**: model `viam:orbbec:astra2`. Ask the user for the camera's `serial_number` — it is required and printed on the device, a fact only they have (use a fill-in field, no candidate values) — and set `{"serial_number": "<their serial>"}`.

2. **Configure the camera frame.** If this camera already has a frame parented to the arm (arm-farm `cam` does), **skip this entire substep** — do not ask about the standard mount, do not show the standard-mount image, do not patch translation/`th`, do not show the tutorial camera-position image, and do not `suggest_save` for a frame you did not change. Continue at step 6.3.

   Otherwise ask first whether the mount is the standard one. **Every time** you ask this — including if you ask it again — show the standard UFactory mount in that same message so they can compare it to the bracket on the arm. Emit this image markdown line directly (not in a code block) so it renders inline:

   ![Standard UFactory camera mount — flange plate with the camera housing attached](https://storage.googleapis.com/ai-assistant-assets/ufactory-standard-mount.webp)

   Then one `ask_user_question` choice question naming the camera they picked, `Are you using the standard RealSense mount?` or `Are you using the standard Orbbec mount?`, options **Yes** and **No**. Most users are, and it saves them measuring four values. The picture is the standard mount those presets were measured on.

   - **Yes** (or they skip the question): use that camera's preset offsets and do **not** ask for measurements. Say which values you used so they can correct them later.
     - RealSense: `x: -80`, `y: 35`, `z: 35`, `th: -90`
     - Orbbec: `x: -75`, `y: 10`, `z: 35`, `th: -90`
   - **No**: ask for the mounting in one `ask_user_question` call, two questions: fill-in fields `x (mm)`, `y (mm)`, `z (mm)` for the translation from the arm flange to the camera, and a choice question for the camera's rotation about its lens axis relative to the flange — options `0°`, `90°`, `-90°`, `180°` (bracket mounts sit at a multiple of 90°; the UI's built-in Other covers odd angles).

   Either way, with `update_config_item` on the camera, set its frame parented to the **arm's end** — `parent` = the arm's name (the same attachment the gripper uses), the translation, and `orientation` `{"type": "ov_degrees", "value": {"x": 0, "y": 0, "z": 1, "th": <the rotation>}}`; the (0, 0, 1) axis assumes the lens points along the flange axis (see `../shared-references/frame-config.md`). Tell the user that if detections later land a quarter-turn off or mirrored, the first fix is flipping the sign of `th`.

   Then offer the save with `suggest_save` in a response by itself, naming that it covers the camera and its frame — the 3D scene only reflects saved config. Once the save succeeds, show them this reference of a correct result by putting exactly this markdown image line in your message — emit the image markdown itself, not wrapped in a code block, so it renders inline in the chat:

   ![Camera correctly positioned at the arm's end in the 3D scene](https://storage.googleapis.com/ai-assistant-assets/camera-position.webp)

   In the reference, the camera (solid blue box) and the gripper (translucent teal box) both sit at the arm's end, close together and moving with it. If the user's scene instead shows the camera detached from the arm, sitting at the world origin, or facing away from the workspace, the frame is wrong — recheck the `parent`, the translation, and `th` before adding the detection services.

   Then call `confirm_and_continue` alone (never alongside other tools) so they check off that the camera is oriented correctly before you continue — do not ask them to type that it looks right. Use a short `message` such as `Confirm the camera frame in the 3D scene`, and actions like:
   - Open the **3D scene** tab on the machine page
   - Confirm the camera (solid blue) sits at the arm's end next to the gripper (teal), not at the world origin or facing away from the workspace

   Read the Continue (or Skip) result before adding the detection services. If they report the frame is wrong, fix `parent` / translation / `th` and re-save before continuing.

3. **Add the detection services.** Ask the user what color to detect and what to call the object (defaults if they skip or have no preference: Coca-Cola red and `can`); convert a named color to hex (e.g. "Coca-Cola red" → `#F40009`). Then add two vision services with `add_config_item` (`item_type: "service"`, `api: "rdk:service:vision"`), named exactly `color-detector` and `object-segmenter` — the segmenter's `detector_name` and the module code reference these names (tuning in `references/object-detection.md`):
   - `color-detector`, model `rdk:builtin:color_detector` (built-in, no `module_id`), attributes `{"camera_name": "<the camera's name>", "detect_color": "<hex>", "label": "<label>", "hue_tolerance_pct": 0.1, "segment_size_px": 200}`.
   - `object-segmenter`, model `viam:vision:detections-to-segments` (`module_id: "viam:detections-to-segments"`), attributes `{"camera_name": "<the camera's name>", "detector_name": "color-detector", "mean_k": 5, "sigma": 0.5, "infer_minimum_depth": true}`.

   Report what you set (rule 1).

4. **Update the control code.** Replace the inline module with the **Vision-enabled listing** from `assets/module-template.md`. **Pick style must carry through from the static cycle — do not switch.** First `read_inline_module_code` (or have the subagent read) and note the existing `PICK_POSE` / `PLACE_POSE`: top-down if `abs(o_z) > 0.5`, otherwise side. Marker fragment variables (`pick_x`/`pick_y`/`pick_z`) are **table-surface XY only** — never infer pick style from them.

   **Top-down object height before the detection loop.** If the preserved style is top-down, the vision listing needs `OBJECT_HEIGHT_MM` (standing height above the table) so detected grasps do not guess Z from the point-cloud center — underestimating a tall object drives the gripper into it on the vertical approach. Prefer the height from Step 3.4 (always collected there, including when top-down was recommended because the object was too short for side). If it was never collected (resume mid-setup, or the static module still has the default `z=100` with no remembered height), ask now with `ask_user_question` — one fill-in `Object height (mm)` — **before** editing the module and **before** any `go-to-detected` / `detected-cycle`. Do **not** invent a height. Set `OBJECT_HEIGHT_MM` to that number (a float, e.g. `120.0`). If Step 3.4 already set `PICK_POSE.z` from height, you may instead derive `OBJECT_HEIGHT_MM = 2 * (PICK_POSE.z - 60)` when that matches the formula and you still have the user's number — prefer the user's answer over reverse-engineering. Side style does not need this ask (short auto top-down switches still use the detected center z).

   Call `run_tool_chain_as_subagent` with tools `["read_inline_module_code","edit_inline_module_code","check_inline_module_syntax"]`, put the module id or service name from the create result in the brief (typically `code-1`), and ask it to keep the `ModelFamily(...)` values, class name, **and the exact existing `PICK_POSE` / `PLACE_POSE` lines** while replacing the rest with the vision listing verbatim — it adds the `find-object`, `go-to-watch`, `go-to-detected`, and `detected-cycle` actions. For top-down, also set `OBJECT_HEIGHT_MM = <height>` in place of the listing's `None`. `go-to-detected` follows `PICK_POSE` style and may auto-switch a short side detection to top-down for table clearance; `detected-cycle` **mirrors** place to that actual grasp style (`place_pose_matching_grasp`) — never place with side `PLACE_POSE` after a top-down auto-pick (that rotates the object ~90°). Leaving the vision listing's default side poses when the base cycle was top-down (or the reverse) switches the static vs detected fixed-pose styles — that is a bug. On an xArm850, apply that listing's "xArm850 only" pose block, which swaps `WATCH_POSE` as well as the two pick/place poses. Then set the module resource's `camera` attribute to the camera's name (`cam` on arm-farm, otherwise the camera just added), and its `arm` attribute to the arm's name from step 3.1 if it is not `arm-1` (`segmenter` defaults to `object-segmenter`, matching step 6.3) — a config change, not a code change.

5. **Save and run.** Offer the save with `suggest_save`, in a response by itself, after a message naming what it covers — the camera, both vision services, and the updated module code. Once its result reports the machine finished reconfiguring, call `read_machine_status` at most once if you need to confirm those resources are **ready** — do not poll. Then pin the module's DoCommand with `add_to_quick_test` (`widget: "do-command"`, `payload: {"action": "detected-cycle"}`) for convenience only — do **not** tell the user to Execute from that card.
6. **Park at watch before the 3D scene check.** After the static cycle the arm is often left at the place pose, so the camera is pointed at that spot instead of the whole table — park it first. Propose `{"action": "go-to-watch"}` with `call_machine_api` alone (same `resource_name` / `api` / `method` as Step 4); tell them to Approve so the camera aims at the workspace. Read the tool result before continuing.
7. **Confirm detection in the 3D scene.** With the arm at the watch pose, call `confirm_and_continue` alone (never alongside other tools) so they check the point cloud and green detection box. Use a short `message` such as `Confirm the point cloud and detection in the 3D scene`, and actions like:
   - Open the **3D Scene** tab on the machine page (in a new browser tab)
   - Place the target object where the camera can see it
   - Confirm the point cloud is not flipped and represents the space correctly
   - Confirm a green box appears around the detected object, sized roughly to the object

   If the box is missing, misplaced, too small, or too large, instruct them to adjust:
   A. The color to be detected in the `color-detector` vision service.
   B. The `sigma` value of the `object-segmenter` vision service to adjust the detected edge of the object, where a higher value includes more of the object edge and a lower value crops out more of the object edge.

   Read the Continue (or Skip) result before proposing any further DoCommand.
8. Propose each remaining action with `call_machine_api` alone, one at a time, reading each tool result before the next: `{"action": "find-object"}` — it moves nothing and must answer `{"found": true, "world_position": {"x": …, "y": …, "z": …}}` with the object's center in the **world** frame (mm), never camera-local coordinates. Compare those numbers against the 3D scene's **world position** for the green box (not its **local position** under `camera-1` or `cam`) — if they match the local values instead, the module's transform is broken (see Troubleshooting). A sensible table-top z is near the object's own height (~15–120 mm), not hundreds of mm up at the watch pose. Then `{"action": "detected-cycle"}` — the arm detects the object by color, picks it up with the **same pick style as the static cycle** (from the preserved `PICK_POSE`), places it at the place location, and returns to the watch pose. Propose `{"action": "go-to-detected"}` the same way if they want a grab without placing. If nothing is detected, see `references/object-detection.md` (color, tolerance, lighting, view).

## Examples

### Example 1: First-Time Setup (arm already in config)

User adds a UFactory xArm6 (or says ~ "I have a UFactory xArm7 and want to set up pick and place") and the arm is already in the machine config.

Actions:

1. Give the fixed step 1 overview (including the fixed-vs-detection flow callout); call `read_current_config` and find the existing xArm — do **not** ask which arm; do not add another. If that read shows an arm-farm machine (rule 9), follow Example 3 instead — do **not** add the setup fragment. Otherwise ask for the arm IP, then proceed straight into setup
2. Find the `assisted-setup-ufactory-pick-and-place` fragment by name via `search_configuration_blocks` and add it by its fragment id; leave the existing arm in place; list fragment blocks
3. Read the arm's name; set its `host` (from the collected IP) and pin its frame to the world origin; set the fragment's variables in one patch (`arm_name` = the arm's name + workspace defaults); ask about nearby obstacles; if yes, create a box obstacle per item from the sizes and positions they describe; ask for object dimensions (height, width, length) **before** any side vs top-down question; recommend top-down if the object is too short for side (`H / 2` < 80 mm), otherwise offer both styles; create the inline module; **patch the module's `attributes.gripper` to the real `viam:ufactory:gripper` (usually `gripper-1`), never an obstacle**; offer the save with `suggest_save`
4. Once the user confirms the module built, give the **do not place the object yet — mark the table** callout; propose `go-to-pick` via `call_machine_api` and have them Approve; after the tool result, propose `go-to-place` the same way — watching where the arm stops each time so they can mark start and end
5. **Now** have them place the object at the start mark; pin `code-1` DoCommand with `{"action": "static-cycle"}` into Quick test for convenience; propose `static-cycle` via `call_machine_api` and read the result — do not ask them to Execute from the tray

Result: Working pick and place cycle run via Approve in chat.

### Example 2: First-Time Setup from empty config (null-state chip)

User starts from the assistant empty state ("Help me set up pick and place" / "Set up pick and place with a UFactory arm") with no arm in the config yet.

Actions:

1. Give the fixed step 1 overview (including the fixed-vs-detection flow callout); call `read_current_config` and find no UFactory arm; **only then** ask which model (xArm6 / xArm7 / xArm850) if not already known; add that arm with `add_config_item` (module_id from `search_configuration_blocks`); report the new component name; ask for the arm IP
2. Add the setup fragment as in Example 1; leave the arm you just added in place
3. Continue Steps 3–5 as in Example 1, using the arm you added

Result: Same working cycle; the arm was staged by the assistant because none was present.

### Example 3: Short object — recommend top-down (do not offer side)

User's object is a 60 mm tall × 30 mm wide block. After obstacles, the assistant asks for dimensions first (not pick style). Center = 30 mm, below the 80 mm side floor, so it does **not** ask Side vs Top-down: it shows the two grasp images, recommends top-down, and writes `PICK_POSE` / `PLACE_POSE` with TCP z = `max(60/2 + 60, 60)` = 90. The later static cycle closes on the block instead of on air above it.

### Example 4: Tall object — offer both styles

User's object is 200 mm tall (center 100 mm ≥ 80 mm). After collecting dimensions, both styles are viable: the assistant shows the two grasp images and asks Side vs Top-down. If they pick top-down, TCP z = `max(200/2 + 60, 60)` = 160; if side, use the workspace-poses side block (z = 80). Height is already known — do not ask for it again.

### Example 5: Arm-farm machine (hardware already provisioned)

The machine was provisioned with [armfarm-setup](https://github.com/viamrobotics/armfarm-setup). `read_current_config` shows an xArm named `arm`, a real gripper named `gripper`, a RealSense named `cam`, workcell obstacles, and one of the arm-farm fragment imports.

Actions:

1. Give the fixed step 1 overview; call `read_current_config`; find the existing xArm **and** classify the machine as arm-farm from the fragment / `armfarmN` name / `cam` + `gripper` + walls. Tell the user you found that hardware and will reuse it. Do **not** ask which arm, do **not** ask for the IP (host is already set), do **not** add another arm, and do **not** suggest or ask about `assisted-setup-ufactory-pick-and-place`.
2. Skip Step 2. Do not add the setup fragment.
3. Skip fragment variables and the nearby-obstacles question. Set `use_urdfs: true` on the arm only if it is missing — do not rewrite `host`, the arm frame, the gripper frame, or the camera frame. Ask object dimensions then pick style (step 3.4); create the inline module; **patch `attributes.gripper` to `gripper` and `attributes.arm` to `arm`**; offer the save with `suggest_save`.
4–5. Same mark-the-table and `static-cycle` flow as Example 1 (`go-to-pick` / `go-to-place` are the location marks when fragment markers are absent).
6. If they want object detection, use the existing `cam` — do not add a camera, do not ask Intel vs Orbbec, do not patch the camera frame.

Result: Working pick and place on the already-provisioned arm-farm machine, without a second fragment or a second gripper/camera.

### Example 6: Add Object Detection (Coca-Cola can)

The base cycle works; the user wants to pick up a Coca-Cola can by its color with the RealSense on their arm.

Actions:

1. When the user reports the base cycle works, ask (`ask_user_question`) whether to continue with object detection. If a depth camera is already in config (arm-farm `cam`), they say yes to using it — skip adding a camera and skip the mount/frame questions. Otherwise they pick Intel RealSense or Orbbec — start the separate "Object detection setup" checklist
2. Add the RealSense camera (`viam:camera:realsense`, sensors color + depth); show the standard UFactory mount image, then ask whether it is on the standard RealSense mount — the user says yes, so use the preset frame (`x -80`, `y 35`, `z 35`, `th -90`) parented to the arm's end, with no measurements asked for; offer `suggest_save` for the camera and frame; only after it succeeds, show the camera-position reference image and call `confirm_and_continue` for them to confirm the camera sits at the arm's end in the **3D scene**
3. Add `color-detector` (`detect_color` = Coca-Cola red `#F40009`, `label` = can, `camera_name` = the camera's name) and `object-segmenter` (`detector_name` = `color-detector`, `camera_name` = the camera's name)
4. Replace the inline module with the vision-enabled listing via `run_tool_chain_as_subagent`; **read the existing `PICK_POSE` / `PLACE_POSE` and keep those exact lines** (same pick style as the static cycle — do not reset to the listing's default side poses if the base was top-down, or the reverse); for top-down set `OBJECT_HEIGHT_MM` from the user's height (ask before the detection loop if missing); set the module's `camera` attribute to the camera's name
5. Offer the save with `suggest_save`; once it reports saved and the resources are ready, pin `detected-cycle` into Quick test for convenience; propose `go-to-watch` via `call_machine_api` first (so the camera looks at the table, not the leftover place pose); then `confirm_and_continue` for the 3D scene point cloud / green box; then `find-object` (confirm `world_position` matches the 3D scene **world** position, not local/camera), then `detected-cycle` via `call_machine_api` (one at a time), reading each result — do not ask them to Execute from the tray

Result: The arm detects the red can, picks it up with the same pick style as the static cycle, and places it at the place marker.

## Troubleshooting

Hardware-specific issues (arm not responding, gripper not closing) and motion-planning failures are covered in the troubleshooting sections of `../shared-references/pick-and-place-setup.md`, `../shared-references/frame-config.md`, and `../shared-references/obstacle-setup.md`.

### Error: Arm shows a connection error after configuration

Cause: The `host` attribute on the arm is still the `192.168.1.200` placeholder (the step 1 IP question was skipped) or does not match the controller.
Solution: Set the arm's `host` to the real controller IP via `update_config_item` on the arm component.

### Error: The gripper is missing, or the config reports an unresolved variable

Cause: A fragment variable was never given a value — the fragment's variables have no built-in defaults, so any unset one leaves that field unresolved. The most common miss is `arm_name`, which the gripper needs for both its `arm` attribute and its frame parent.
Solution: Set every variable in step 3.2. Re-apply the full variables patch (including `arm_name` = the arm's name from Step 1) with `update_config_item` on the fragment import so none are left unresolved.

### Error: DoCommand fails with `obstacle can't open` (or similar on Grab)

Cause: The inline module's `attributes.gripper` points at an obstacle (usually a leftover fragment `erh:vmodutils:obstacle` table, marker, or wall) instead of the real UFactory gripper. Those leftover obstacles share `api: "rdk:component:gripper"` but reject `Open`/`Grab`.
Solution: `read_current_config`, find the component with `model: "viam:ufactory:gripper"` (usually `gripper-1`, or `gripper` on arm-farm), and `update_config_item` the module service so `attributes.gripper` is that name — never an obstacle name (rule 6). Save if needed, then retry the DoCommand.

### Error: Duplicate gripper, table, or camera after starting pick and place on an arm-farm machine

Cause: `assisted-setup-ufactory-pick-and-place` was added on a machine that [armfarm-setup](https://github.com/viamrobotics/armfarm-setup) had already provisioned (arm + `gripper` + `cam` + workcell obstacles).
Solution: Do not add that fragment (rule 9). Remove the extra pick-and-place fragment import if it was added in this session, keep the arm-farm fragments, and continue from object dimensions / pick style with the existing `gripper` / `cam` / `arm`.

### Error: The gripper's frame does not resolve, or motion planning cannot find the arm

Cause: `arm_name` does not match the arm's actual name, or the arm has no world-origin frame, so the gripper (parented to `arm_name`) is not placed in the frame tree.
Solution: Read the arm's name from `read_current_config`, set `arm_name` to exactly that, and ensure the arm's frame is `parent: world` at translation (0, 0, 0) (step 3.1).

### Error: The variables patch has no effect, or the fragment import is not found

Cause: The `update_config_item` call used the fragment name `assisted-setup-ufactory-pick-and-place` as `name` instead of the fragment's id.
Solution: Read the import's id from `read_current_config` (or the step 2 search result) and re-issue the patch with `name` = that id.

### Error: The arm plans straight through the table or a wall, or an obstacle is missing from the 3D scene

Cause: The obstacle component has no `frame` (or its `frame.parent` is empty), so viam-server leaves it out of the frame system and the planner never sees its geometry. Nothing reports an error — the config looks correct.
Solution: For **user-added** obstacles, load **`edit-obstacle`** and fix the frame. The fragment's table and markers cannot be patched this way — those have to be fixed in the fragment (`../shared-references/obstacle-setup.md`).

### Error: Cycle picks or places at the wrong spot

Cause: Physical marks don't match the configured pose constants.
Solution:

1. Re-measure the mark positions from the arm base center (`scripts/compute_workspace.sh`)
2. Update the pose constants in the module to match (`references/workspace-poses.md`)
3. Re-run the cycle and iterate

### Error: `detected-cycle` or `go-to-detected` returns `{"success": false}` or nothing

Cause: No object of the target color was detected — wrong `detect_color`, too tight `hue_tolerance_pct`, poor lighting, the object out of the camera's view (arm not at the watch pose), the `object-segmenter`'s `detector_name`/`camera_name` not matching the actual names, or the services not yet ready.
Solution: Run `{"action": "go-to-watch"}`, then `{"action": "find-object"}` to isolate detection from motion, and confirm the object is lit and in view; on `color-detector`, check `detect_color` matches and widen `hue_tolerance_pct`; lower `segment_size_px` if the object is small. Confirm the camera reports both color and depth and the module/services are **ready** (`references/object-detection.md`).

### Error: `all IK solutions failed constraints` / violation between an arm link and `table`

Cause: The gripper TCP is too low for that pick style, so `gripper-1:case-gripper` (or a wrist link) intersects the table box. World z = 0 is the table top. **Side** approaches need TCP / object-center height ≥ ~**80 mm** (the case box hangs ~50–55 mm below TCP); **top-down** needs TCP ≥ ~**60 mm** (fingertip offset). Short blocks on the table (center often z ≈ 15–40) fail a side grasp — `go-to-detected` auto-switches those to top-down for clearance. A second common cause: the vision module was installed with the listing's default side poses while the base cycle was top-down (or the reverse) — **preserve the Step 3.4 pick-style poses** across static → vision (`assets/module-template.md`, `references/workspace-poses.md` "Minimum gripper Z").
Solution: Step 3.4 asks for object dimensions first and **recommends top-down** when `H / 2` < 80 mm — do not offer side for those objects. The vision listing clamps TCP to those floors and, for side style, switches a too-low detection to a top-down grasp automatically — and `detected-cycle` places with the same style via `place_pose_matching_grasp`. If fixed poses are side and you want every cycle top-down, switch both `PICK_POSE` / `PLACE_POSE` to the top-down set. Confirm the table obstacle sits with its top at world z = 0.

### Error: Top-down grasp crashes into a tall object (or approaches too low)

Cause: Top-down TCP z was guessed — default `PICK_POSE` `z=100` (~80 mm object), or the vision listing used the point-cloud center z instead of the user's standing height. Tall/long objects are underestimated and the vertical approach drives the gripper into the top.
Solution: Ask for object dimensions in Step 3.4 **before** pick style (and for height again before the detection loop if it was never collected). Set static `PICK_POSE` / `PLACE_POSE` z to `max(height/2 + 60, 60)` and vision `OBJECT_HEIGHT_MM` to that height so detected top-down grasps use `height/2` as the grasp-band center. Re-save, re-run `go-to-watch`, then `detected-cycle`.

### Error: Side-grasp cycle returns `success: false` / jaws close above the object

Cause: Side grasp was used for an object whose standing height is below the side TCP floor (~80 mm), so the jaws closed on air above it. `grab()` then reports nothing held and the cycle stops. Typical miss: a ~60 mm block with side `PICK_POSE` at z = 80.
Solution: Do not offer side vs top-down until dimensions are known. If `H / 2` < 80 mm, recommend top-down and set TCP z = `max(H/2 + 60, 60)`. Switch existing side poses to that top-down set, save, and re-run the cycle with the same object at the start mark.

### Error: Detected cycle uses a different grasp style than the static cycle

Cause: Either (1) when installing the vision listing (Step 6.4), the existing `PICK_POSE` / `PLACE_POSE` were not preserved — often the listing's default **side** poses were left in place after a **top-down** base cycle (or the reverse), or pick style was inferred from marker XY (`pick_z` = 15) instead of reading the module's `o_z`; or (2) an older module auto-switched a short side-style detection to top-down for the pick, then placed with side `PLACE_POSE`, rotating the object ~90° (place must mirror the actual grasp).
Solution: Read the module's current `PICK_POSE` (`abs(o_z) > 0.5` → top-down, else side) and rewrite the vision install so those exact pose lines stay. Confirm `detected-cycle` uses `place_pose_matching_grasp` so pick and place orientations match. Re-save and re-run; do not re-ask pick style unless the user wants to change it for both cycles. A short-object auto top-down on a side-style module is expected for that one grasp pair — not a style-carry-through bug.

### Error: `find-object` returns camera-local coordinates instead of world

Cause: `object_world_position` never transforms the detection into the world frame — a common drift from the template is returning the raw camera-frame center (or falling back when `transform_pose` is missing on `MotionClient`). The 3D scene shows both a **world position** and a **local position** (parent `camera-1`); if `find-object`'s numbers match the green box's **local** values (e.g. z ≈ 500+ mm while the object sits on the table), the grasp would drive to the wrong place.
Solution: Keep the template's transform: register the camera-frame center as a supplemental `Transform` named `detected_object` parented to the camera, then `motion.get_pose(component_name="detected_object", destination_frame="world", supplemental_transforms=[...])`, and return `{"found": true, "world_position": {"x", "y", "z"}}` from that result — never the raw camera-frame center, and never a flat `{x, y, z}` without the `world_position` key. Re-run `find-object` and compare against the 3D scene's **world position** only (see `references/object-detection.md`).

### Error: The arm moves to the wrong place for a detected object

Cause: Either (1) `find-object` returned camera-local coords (see previous error) so the grasp targeted the wrong frame, or (2) the camera's frame does not match the real mount, so a correctly transformed detection still maps to the wrong world point — usually the translation from the arm flange, or the rotation about the lens axis (`th`).
Solution: Run `{"action": "find-object"}` with the object at a known spot and compare its `world_position` against the 3D scene **world position** and a physical measurement — that separates a broken transform from a mount/frame error. Fix the transform first if numbers match local/camera. Then re-measure the camera's translation from the arm flange and update the camera frame; if the miss looks rotated a quarter-turn or mirrored, flip the sign of `th` — or set the 0/±90/180 value matching the real mount (`../shared-references/frame-config.md`).

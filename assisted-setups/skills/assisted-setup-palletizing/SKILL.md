---
name: assisted-setup-palletizing
description: Guides users through building a palletizing application on the Viam platform with a UFactory xArm, Universal Robots arm, or SO-101 — obstacles around the workcell, measured HxWxD of the box, and a user-defined pallet location — then an inline module that picks boxes and stacks them in a grid. Use when the user mentions "pallet", "palletizing", "palletiser", "stack boxes", "stacking", "pack a pallet", "assisted-setup-palletizing", or asks to pick up boxes / square / rectangular objects and place them onto a pallet.
metadata:
  author: viam
  version: 1.9.0
  category: robotics
  tags: "palletizing, pick-and-place, viam, motion-planning, ufactory, xarm, universal-robots, so101, assisted-setup"
---

# Palletizing Assisted Setup

Guides a user through palletizing on the Viam platform for a **UFactory** xArm (xArm6 / xArm7 / xArm850), a **Universal Robots** arm (UR3e / UR5e / UR7e / UR20), or an **SO-101**: detect the arm family already in the config (reuse it — do not force UFactory), add the matching family only when none is present, collect **workcell obstacles**, the item's **H×W×D**, and the **pallet location**, create a pallet obstacle, then an inline module structured like Viam 102 (`status` / `clear` / `pick` / `place` / `pack`) that uses Viam's **workcell-scene** world state store for placed boxes, and run it.

Hardware-specific details live in `references/supported-hardware.md` (models, connection attrs, gripper frames, grasp offsets, vacuum vs finger pack gap). Shared pick-and-place notes: `../shared-references/pick-and-place-setup.md` and `../shared-references/frame-config.md`. Pack-pattern math lives in `references/pallet-geometry.md`. This skill covers the task flow.

This is **not** the UFactory pick-and-place skill (`assisted-setup-ufactory-pick-and-place`). That skill moves one object between two marks. This skill stacks many identical boxes onto a pallet grid. If the user wants a single pick-and-place, load that skill instead. This is also **not** first-time SO-101 bring-up (`assisted-setup-so101`) — if they want SO-101 palletizing but have no SO-101 in config, send them there first.

## Rules

1. **Show your work.** After each step, tell the user what you just did. After collecting measurements, report the computed grid (`columns × rows × layers`, plus `rot_columns × rot_rows` when they chose rotate), **`place_gap_mm`** (vacuum `0` vs finger stock gap), and **`layer_pattern`** before creating the module.
2. **Drive it yourself; don't gate.** Do the config, code, and service work in order without pausing to ask permission to advance. Stop only for the user's genuine parts — choosing a family and model when no qualifying arm is in the config, confirming a controller IP (UFactory / UR only), **which gripper they are using** (vacuum vs finger, and which stock tool), reporting obstacles, measuring box size **as it sits at the pick mark** and pallet/pick locations, **aligned vs rotate layers**, running DoCommand, and physical layout or tests. Show your work as you go (rule 1). Do **not** ask whether a 3D-scene cuboid overlays the real box or a camera cloud — this setup does not require a camera.
3. **You touch config; user touches world.** You write config, code, and services. The user measures, places boxes, and says when the arm may move. `call_machine_api` runs the moment you call it — there is no Approve step — so before **every** command that moves the arm or gripper (`go-to-pick`, `hold-pick`, `release-pick`, `go-to-pallet`, `pick`, `place`, `pack`, or `Open` on the gripper), call `confirm_and_continue` alone with the checks for that move (for example **Workspace is clear** and **Ready for the arm to move**), and send the command, alone, only after they Continue. If they Skip, do not send it; ask what they want to do instead. `status` moves nothing and needs no check. **Every** module DoCommand (`status`, `go-to-pick`, `hold-pick`, `release-pick`, `go-to-pallet`, `pick`, `place`, `pack`, `clear`) runs through `call_machine_api` in chat. Still pin the same DoCommand into Quick test with `add_to_quick_test` for convenience only; never tell the user to Execute from the tray or to come back with results — read the `call_machine_api` result instead. Physical checkboxes (marking the table, placing a box at the pick mark) go through `confirm_and_continue` **alone**, never alongside other tools.
4. **Config before questions about the arm.** Before asking which arm the user has (or adding one), call `read_draft_config`. If a qualifying **real** arm from a supported family is already present, use that arm's name, model, and family — do **not** ask which arm, and do **not** add another. `rdk:builtin:fake` does **not** qualify. If qualifying arms from **more than one** family are present, ask which of those existing names to palletize with. Only ask family + model (and then add) when that read shows none. Do **not** add a UFactory arm when a UR or SO-101 is already configured.
5. **Standalone obstacles.** User-added collision geometry (walls, bins, fixtures) **and the pallet** always go through the **`edit-obstacle`** skill — never inline the two-call workflow here. No component `frame` → the planner never sees the obstacle. Create new obstacles as `rdk:builtin:obstacle` (`api: "rdk:component:generic"`, no `module_id`). It is built into viam-server **1.12.0 or later**. Before adding one, follow **`edit-obstacle`**: call `read_machine_metadata` and compare the leading `major.minor.patch` of `part.user_supplied_info.version` (ignore a leading `v` and any suffix). Below 1.12.0, or when the version is missing or not numeric, do not add the component — tell the user to upgrade that part's RDK (viam-server) to 1.12.0 or later. Say the same thing when a builtin obstacle is already on an older part. They are not grippers. Leftover `erh:vmodutils:obstacle` gripper-API containers (fragment table/markers) still reject `Open`/`Grab` with `obstacle can't open`.
6. **Module gripper = real gripper only.** The inline module's `gripper` attribute must be the **real** gripper for the chosen arm (`viam:ufactory:gripper`, a Robotiq model from `search_configuration_blocks` for `robotiq`, or `devrel:so101:gripper` — usually `gripper-1` or `so101-gripper`). **Never** set it to `table`, `pick-marker`, `place-marker`, `pallet`, `back-wall`, or any other obstacle (builtin `rdk:builtin:obstacle`, leftover `viam:obstacle-pack:obstacle`, or leftover `erh:vmodutils:obstacle`). After `create_machine_inline_module`, always `read_machine_config` the module service. The generated skeleton often pre-fills `gripper` with the first gripper-API component (a leftover fragment obstacle such as `table`) plus leftover `arm` / `camera` / `vision` / `genericservice` keys — **replace the entire attributes object** with the palletizer set from step 3.9 (null out leftover skeleton keys). Do this even when the intended name is already `gripper-1`.
7. **No arm MoveToPosition.** Never pin or recommend the arm's `move-to-position` Control quick test card, and never suggest `call_machine_api` with `MoveToPosition` on the arm. Gripper-frame motion uses module DoCommands via the motion service.
8. **JSON numbers.** Every geometry, pose, and attribute value is a JSON number, never a quoted string.
9. **Do not invent measurements.** Box H×W×D, pallet size/location, and pick location are facts only the user has. Use fill-in fields; never offer candidate millimeter values. Pallet **size presets** (2×2 demo zone / Euro / GMA / Custom) are allowed because those are named standards, not guessed positions.
10. **DoCommand uses `command`, not `action`.** This module follows Viam 102: `{"command": "place"}`. `call_machine_api` request is `{"command": {"command": "<verb>"}}`.
11. **Always ask which gripper.** Step 2's vacuum vs finger question is required even when `read_draft_config` already shows a real gripper. Finding `gripper-1` (or `so101-gripper`) is **not** an answer — the user may have swapped the tool, and that answer sets `place_gap_mm`. Do not jump from a found arm to obstacles or box H×W×D.
12. **World state store is required — use the registry, never an inline model.** Inline modules only register a **generic** service. Do **not** add a second class or `{prefix}:{name}:world-state-store` to the listing, and do **not** ask the user to implement a world state store. After `create_machine_inline_module`, add or reuse `viam:workcell-components:workcell-scene` (`api: "rdk:service:world_state_store"`). Default name `workcell-scene`. Patch the generic service `attributes.world_state_store` to that service's name. Do **not** use `rdk:builtin:fake`. Keep the `viam_workcell-components` **module** on `latest`: 0.7.0 and later register `workcell-scene`, and `update_machine_config_item` refuses `latest-with-prerelease`. Each `place` publishes a `placed-N` cuboid there (`apply_events`) for the 3D scene. Motion WorldState comes from `self.placed` with `reference_frame="world"` — do **not** pass store-reported frames (they may be the label `placed-0`, which motion rejects). Do **not** `call_machine_api` on `rdk:service:world_state_store` (unsupported). Do **not** add a shell fragment to debug the store. Do **not** add `viam:workcell-components:pallet` or `pick-station` — the `rdk:builtin:obstacle` pallet from step 3.8 is the collision geometry.
13. **Never change family grasp offsets to dodge IK.** `fingertip_offset_mm` and `min_tcp_z_mm` set how far the TCP sits above the **box center** (family defaults in `references/supported-hardware.md`: UFactory `60`/`60`, UR `40`/`50`, SO-101 `30`/`40`). They are not a lever for `case-gripper` vs `held` collisions. That error means the held cuboid overlaps the gripper body — the listing hangs the cuboid **distal** to the fingertip plane (`z = fingertip_offset_mm + box_h/2`) and `release-pick` / the final `place` descent omit `held`. If that IK appears, reinstall `assets/module-template.md` if the listing is old, and recover by sending `Open` on the **real** gripper only (no arm motion) so the box drops onto the mark. Do **not** patch those two attributes to `150` or any other invented height — that lifts the grasp so the jaws close in the air (`grab failed`) while the flange sits high (`GetEndPosition`). Only patch them when grasps are consistently high or low **relative to the box**, after the user confirms.

## Supported Hardware

Detect the user's hardware from their machine config first (rule 4). Load `references/supported-hardware.md` for models, connection attributes, gripper frames, family grasp offsets, and **vacuum vs finger pack-gap defaults**. **Always** ask which gripper they are using (rule 11) — even when a gripper is already in config — that answer sets `place_gap_mm`. Ask family + model only when the config does not already answer:

| Family | Detect by | Gripper | Connection |
|--------|-----------|---------|------------|
| UFactory | `viam:ufactory:xArm6`, `xArm7`, or `xArm850` | `viam:ufactory:gripper` | `host` + `use_urdfs: true` |
| Universal Robots | `viam:universal-robots:ur3e`, `ur5e`, `ur7e`, or `ur20` | Robotiq 2F — `search_configuration_blocks` for `robotiq` (do not guess the model triplet) | `host` + required `speed_degs_per_sec: 120`, `acceleration_degs_per_sec2: 8` |
| SO-101 | `devrel:so101:arm` or `devrel:so101:simulated` | `devrel:so101:gripper` | USB `port` already on the arm — **do not** rediscover or recalibrate here |

A **real gripper** is any gripper whose model is **not** `erh:vmodutils:obstacle` (that leftover gripper-API container is not a gripper). New `rdk:builtin:obstacle` components use the generic API and will not appear as grippers. If the user's hardware has no row above, tell them it is not yet supported by this skill.

Palletizing uses a **top-down** grasp only (gripper axis down, `o_z=-1`). Side grasp is out of scope here — that lives in the pick-and-place skill. **Vacuum** packs with no gap between boxes; **finger** grippers use the stock gap from `references/supported-hardware.md` so the jaws fit.

## Instructions

Pin a `track_progress` checklist for this setup with Steps 1–5 (`Overview, detect arm, connection` / `Gripper kind and workspace` / `Obstacles, box, pallet, build module` / `Mark pick, show pallet` / `Place one box, then pack`).

### Step 1: Overview, Detect Family, Ensure Arm

Tell the user exactly this (do not rephrase):

> I'll set up palletizing for your arm: a gripper, a table workspace, and a stacking area you define. You'll confirm the connection, nearby obstacles, the box size **as it sits on the pick mark** (along +x, +y, and height), and where the pallet sits. I'll build a palletizer module, and I'll run it from the chat to pick a box and stack it, checking with you before each arm move.
>
> Each cycle picks from a **fixed pick mark** (you restock the next box there) and places into the next slot on the pallet, layer by layer — the same `pick` / `place` / `pack` verbs as Viam 102.

Then ensure a qualifying real arm is in the config — **in this order, with no family/model question until step 3 applies**. Load `references/supported-hardware.md` for the model list.

1. **Call `read_draft_config` now.** Look for a component whose model is one of the qualifying arms in the Supported Hardware table. Ignore `rdk:builtin:fake`. Do not ask which arm before this read returns.
2. **If one qualifying arm is already present:** note its **name**, model, and **family**. Tell the user you found it (rule 1). If `read_machine_config` doesn't have it, the user added it in the builder without saving it, and your edits can't change it: ask them with `confirm_and_continue` to save their changes in the builder, then read again. Do **not** ask which arm. Do **not** add another arm. Skip straight to the connection question below for that family.
3. **If qualifying arms from more than one family are present:** ask which of those **existing** component names to palletize with. Do not add another arm.
4. **If none is present:** only then determine family and model — from an earlier answer in this conversation, from the user naming a model, or by asking with `ask_user_question` (one choice question, options **UFactory xArm6**, **UFactory xArm7**, **UFactory xArm850**, **Universal Robots UR3e**, **Universal Robots UR5e**, **Universal Robots UR7e**, **Universal Robots UR20**, **SO-101**, **Other**). Then:
   - **Other:** tell them this skill does not support that hardware yet. Stop adding an arm.
   - **SO-101:** do **not** run USB discovery, motor IDs, or calibration here. Tell them palletizing needs a working SO-101 first — they should finish **`assisted-setup-so101`**, then return. Stop this setup until an SO-101 arm is in the config.
   - **UFactory or Universal Robots:** add that arm yourself with `add_machine_config_item` (`item_type: "component"`, `api: "rdk:component:arm"`, the chosen model). Find `module_id` with `search_configuration_blocks` for that model — do not guess it. Do not ask permission to add it (rule 2); add it, then tell the user what you added and the component name (rule 1). Keep that name for later steps.

Then ask for connection details **only for that family** (facts only the user has; fill-in; never offer candidate addresses or device paths):

- **UFactory:** one fill-in `xArm controller IP address`. Keep it for Step 3 (`host`).
- **Universal Robots:** one fill-in `UR controller IP address`. Keep it for Step 3 (`host`).
- **SO-101:** do **not** ask for an IP or a serial port. The `port` is already on `so101-arm`.

Once the connection question is answered (or skipped for SO-101), proceed straight into Step 2 — do not wait for a "let's start" go-ahead (rule 2). **Do not skip Step 2.** A gripper already in the config is not a substitute for the vacuum vs finger question.

### Step 2: Gripper Kind, Then Gripper and Workspace

Call `read_draft_config`. Note any real gripper already parented to the chosen arm. **Do not** add a gripper yet.

**Ask which gripper they are using** with `ask_user_question` (rule 2, rule 11) — this is a fact that chooses vacuum (no gap) vs finger (stock gap). Load `references/supported-hardware.md` for the option list and numbers. **Do not skip this question** even if a gripper is already in config. Finding `gripper-1` / `so101-gripper` / a Robotiq 2F is not an answer.

1. One choice question **What gripper will pick the boxes?** with options **Finger / parallel-jaw**, **Vacuum / suction cup**, **Other**.
2. If **Finger / parallel-jaw**: immediately a second choice **Which finger gripper?** using that family's stock rows (show the default thickness and gap in the option label so they can accept it without typing millimeters):
   - **UFactory:** **UFactory xArm Gripper (20 mm fingers, 35 mm gap)**, **Custom finger thickness**
   - **Universal Robots:** **Robotiq 2F-85 (20 mm fingers, 35 mm gap)**, **Robotiq 2F-140 (20 mm fingers, 35 mm gap)**, **Custom finger thickness**
   - **SO-101:** **SO-101 gripper (10 mm fingers, 20 mm gap)**, **Custom finger thickness**

   Stock xArm and Robotiq 2F gaps are **35 mm**. Do not replace them with `20 + 10` — 30 mm let the descending jaw shove the neighboring column about 5 mm. SO-101 stays 20 mm. Vacuum stays 0.
3. If **Custom finger thickness**: one fill-in `Finger thickness (mm)` (stock tip thickness, one jaw). Compute `place_gap_mm = finger_thickness_mm + 10`. The gripper is **centered** on the box it is placing — neighbors only need one jaw plus a little room to `Open()`, not two jaws (do not use `2 * thickness + 10`). That formula is only for a custom finger, not the stock xArm / 2F rows.
4. If **Vacuum / suction cup**: set `place_gap_mm = 0`. Then a family-appropriate vacuum choice when you still need to add a tool: UFactory **UFactory vacuum gripper**; UR **Robotiq EPick / vacuum** (search `epick` / `vacuum` / `robotiq` — do not guess the model triplet).
5. If **Other**: ask whether it is vacuum or finger; finger goes through Custom thickness.

Keep `place_gap_mm` (JSON number, **0 is valid**) for Step 3. Tell the user the gap you will use (rule 1), e.g. "xArm finger gripper — 35 mm between boxes so one jaw plus Open() fit. A vacuum cup would pack with no gap."

Then add or reuse the matching gripper. Only add one when missing. **Do not** add the UFactory pick-and-place fragment on a UR or SO-101 machine unless that fragment import is already present (if it is, keep it — do not add a second copy).

#### UFactory

1. If they chose **finger** (xArm Gripper): same fragment path as before. If a fragment import for `assisted-setup-ufactory-pick-and-place` is already present, keep it — do **not** add a second copy. Note its **id**. If the fragment is missing **and** both the gripper **and** the table are missing: find the fragment with `search_configuration_blocks` (search for `assisted-setup-ufactory-pick-and-place`), take the fragment **id**, and add it in step 3.7, once the pick and pallet coordinates are known, with `add_machine_config_item` (`item_type: "fragment"`, `fragment_id` = that id, and `variables` = the step 3.7 values: the app refuses an import with any variable unset). Keep the id — Step 3 addresses the fragment import by id, never by name. The fragment supplies the gripper, table obstacle, and pick/place markers — **not** the arm, **not** the pallet. Its arm reference, table size, and marker positions are **variables** with no values yet — you set them in Step 3. If a `viam:ufactory:gripper` already exists, do **not** add a second gripper. Add any missing table / pick-marker / place-marker with **`edit-obstacle`** in Step 3 after you have pick and pallet coordinates (not dummy values).
2. If they chose **vacuum**: do **not** add the pick-and-place fragment just to get a gripper. Search `search_configuration_blocks` for a UFactory vacuum gripper and add that model if none exists. Table / markers: **`edit-obstacle`** in Step 3.
3. Do **not** delete or re-add the arm from Step 1.

#### Universal Robots

1. Do **not** add the UFactory fragment.
2. If they chose **finger** (2F-85 / 2F-140): search `search_configuration_blocks` for `robotiq`. Add the matching 2F model from the search (`item_type: "component"`, `api: "rdk:component:gripper"`, `module_id` and **model from the search** — do not invent a `viam:robotiq:…` triplet). Frame: parent = the UR arm, translation `(0, 0, 120)`, `ov_degrees` `(0, 0, 1)` `th: 0`.
3. If they chose **vacuum**: search `epick` / `vacuum` / `robotiq` and add that vacuum model — do **not** prefer a 2F over the cup they named. Frame from the module docs / search result; if a 2F-style 120 mm frame is all you have, use it and tell them (rule 1).
4. If the model requires a serial port or host, ask with a fill-in — never invent device paths.
5. Table and markers: add with **`edit-obstacle`** in Step 3 once pick/pallet XY are known. If a `table` already has `frame.parent`, keep it.

#### SO-101

1. Finger (the usual case): reuse `so101-arm` and `so101-gripper` — never port-suffixed duplicates. If the gripper is missing, add `so101-gripper` with model `devrel:so101:gripper`, attributes `{"arm": "so101-arm"}` only (no `port` on the gripper), frame parent = `so101-arm`, translation `(0, 0, 0)`.
2. Vacuum: do not add a second SO-101 jaw gripper. Search for a vacuum gripper module if they need one added; otherwise reuse whatever real gripper they already have and keep `place_gap_mm = 0`.
3. Do **not** add the UFactory fragment. Table and markers: **`edit-obstacle`** in Step 3 if missing.

List the blocks you added or reused and the **place gap** (rule 1). Do not create the inline module yet. Continue to Step 3 without pausing (rule 2).

### Step 3: Collect Obstacles, Box Size, and Pallet Location, Then Create the Module

Every geometry value is a JSON number, never a quoted string (rule 8). Do not invent millimeter values (rule 9). Family connection and offset values: `references/supported-hardware.md`.

1. **Configure the arm.** Read the current config to find the chosen arm from Step 1 and note its **name**. Pin its frame to the world origin (arm base = world) in the same `update_machine_config_item` as the family attributes:

   ```json
   {
     "frame": {
       "parent": "world",
       "translation": { "x": 0, "y": 0, "z": 0 },
       "orientation": { "type": "ov_degrees", "value": { "x": 0, "y": 0, "z": 1, "th": 0 } }
     }
   }
   ```

   Family attributes (merge into that same call):

   - **UFactory:** `{"host": "<IP from Step 1>", "use_urdfs": true}`. `use_urdfs` is required on every xArm model. If they skipped the IP, use `192.168.1.200` and tell them the arm will not connect until the real IP is patched in.
   - **Universal Robots:** `{"host": "<IP from Step 1>", "speed_degs_per_sec": 120, "acceleration_degs_per_sec2": 8}` unless the user gave other numbers. Do **not** set `use_urdfs`. If they skipped the IP, use `192.168.1.200` and tell them the same placeholder warning.
   - **SO-101:** do **not** set `host` or `use_urdfs`. Leave `port` as already configured. Only patch the frame if it is not already world-origin.

2. **Nearby obstacles.** Ask whether anything around the arm could be hit — a wall, bin, fixture, or piece of equipment (yes/no). This is the first of the three inputs this setup needs.
   - If **yes**: explain how to describe one and let them answer in their own words, no form: its **size** in mm (x front-to-back, y left-to-right, z height) and where its **center** sits relative to the arm base, which is the world origin (x away from the cable exit, y to the arm's left). A wall only needs its distance from the base — default it to 2000 mm tall and 50 mm thick. Load **`edit-obstacle`** and follow it to create one box obstacle per item as `rdk:builtin:obstacle` (no module). Do not add one when `part.user_supplied_info.version` is below viam-server 1.12.0 or unknown — tell the user to upgrade the RDK. Wall placement math: `../shared-references/obstacle-setup.md`.
   - If **no**: skip.

3. **Box H×W×D as it will sit on the pick mark.** The arm base is the world origin. The **cable exit on the base plate** is the back of that frame, on whichever side of the table the arm sits: **+x** points the other way (the direction the arm reaches, away from the cable), **+y** is to the arm's left when the user stands on the cable side looking along +x, and **+z** is up. **Aligned** place does not yaw the box (`theta=0`) — the virtual `placed-*` cuboids use those same world extents. Do not use the room, a camera, or a 3D view as the reference.

   Show the diagram for **this** family only. Put exactly one of the markdown image lines below in your message, on its own line, not inside a code block, so it renders inline:

   UFactory:

   ![UFactory xArm: stand where the cable leaves the base plate. Away from the cable is +x (W). To your left is +y (L). Up is +z (H).](https://storage.googleapis.com/ai-assistant-assets/ufactory-pick-frame.png)

   Universal Robots:

   ![Universal Robots: stand where the cable leaves the base. Away from the cable is +x (W). To your left is +y (L). Up is +z (H).](https://storage.googleapis.com/ai-assistant-assets/ur-pick-frame.png)

   SO-101:

   ![SO-101: stand where the cable leaves the rear of the base plate. Away from the cable is +x (W). To your left is +y (L). Up is +z (H).](https://storage.googleapis.com/ai-assistant-assets/so101-pick-frame.png)

   Tell them to stand where the cable leaves the base plate. The edge of the box that points **away from the cable** is Along +x (W). The edge that points **to their left** is Along +y (L). Height off the table is H. The picture is a brick whose long edge points away from the cable; if their box is seated the other way, they still measure the edges that point those directions. They do not rotate the box just to make the long side match the picture.

   Then ask with `ask_user_question` — three fill-in fields, all millimeters, facts only they have (never invent or offer candidates). Lead with **the cable and the world axes**, not everyday "width" / "depth" (those often swap +x and +y):
   - `Height along z (mm)` — how tall the box stands on the table (**H**, up, blue in the side view)
   - `Along +x / away from the cable (mm)` — how long the box is in the direction the arm reaches, **as it will sit on the pick mark** (**W**, red)
   - `Along +y / to the left (mm)` — how long it is toward the arm's left, same seating (**L**, green)

   Example: a 15×25×75 mm brick that stands 15 mm tall with its **long** side pointing away from the cable is `15` / `75` / `25`, not `15` / `25` / `75`. A finger gripper at `theta=0` typically opens left-right (along ±y), so the size **between the jaws** is usually the +y number.

   Keep these as `box_height_mm`, `box_width_mm`, `box_length_mm` (+x → `box_width_mm`, +y → `box_length_mm`, matching Viam 102's `BOX_W` / `BOX_L`).

4. **Pallet location and size.** Tell the user the arm base is the world origin (+x away from the cable exit, +y to the arm's left, table top at z = 0). Then ask two questions in one `ask_user_question` call:
   - A choice question **Pallet size** with options **2×2 demo zone**, **Euro pallet (1200 × 800 mm)**, **GMA pallet (1219 × 1016 mm)**, **Custom**. If they pick **2×2 demo zone**, compute the size from their box and the Step 2 gap so two-by-two still fits (do not hard-code 400 × 300 when `place_gap_mm` > 0):

     ```
     pallet_length = 2 * box_width  + place_gap_mm
     pallet_width  = 2 * box_depth  + place_gap_mm
     ```

     Vacuum + a 200 × 150 mm box is still 400 × 300 mm. Tell them the computed size (rule 1). If they later choose **Rotate 90°** in step 6, you will resize this zone to one square log-cabin (two boxes a layer, turned ends sitting on the layer below) — do not do that yet. If they pick Euro or GMA, warn using the reach envelope for **this family** (`references/supported-hardware.md`) and confirm they still want it.
   - If **Custom**: immediately ask fill-ins `Pallet length along +x (mm)` and `Pallet width along +y (mm)`.
   Then ask fill-ins (facts only they have, no candidate coordinates):
   - `Pallet center X (mm)` — from the arm base, away from the cable
   - `Pallet center Y (mm)` — from the arm base, left positive / right negative
   - `Pallet thickness (mm)` — height of the surface the first layer sits on; `0` if stacking directly on the table

   `pallet_top_z` = that thickness. On an **xArm850**, remind them typical reachable poses sit behind and to the right of the base (negative y, often negative x) — do not overwrite their numbers with defaults. Never overwrite the user's measured pick/pallet numbers with reach envelopes; only warn.

5. **Pick location.** Ask where each box will wait to be picked — two fill-ins: `Pick X (mm)`, `Pick Y (mm)` (box center on the table). Do not skip this: palletizing still needs a pick station even when the pallet is the place target.

6. **Layers and the grid.** Ask with `ask_user_question` — one fill-in and one choice in the **same** call:
   - Fill-in `Layers` (positive whole number)
   - Choice **How should layers stack?** with options **Aligned (same orientation every layer)** and **Rotate 90° each layer (interlock)**

   Then compute using `place_gap_mm` from Step 2 (`references/pallet-geometry.md`):

   ```
   pitch_x  = box_width  + place_gap_mm
   pitch_y  = box_depth  + place_gap_mm
   columns  = floor((pallet_length + place_gap_mm) / pitch_x)
   rows     = floor((pallet_width  + place_gap_mm) / pitch_y)
   ```

   Keep `layer_pattern` as `"aligned"` or `"rotate"`. For **aligned**, set `rot_columns = columns` and `rot_rows = rows`.

   For **rotate**, odd layers yaw the gripper to `theta=90` and swap W/L, but both layers share **one** footprint. The turned boxes run **across** the layer below so their ends land on that layer's outer faces (the open square in a log-cabin / Jenga frame). Do **not** build a second rectangle by swapping a 2×2 into 2×2 — that hangs past the layer below (a plus sign).

   If they chose **2×2 demo zone** and **rotate**, replace that zone with the frame. Tell them the square side (rule 1) and patch the `pallet` obstacle if it already exists:

   ```
   long = max(box_width, box_depth)
   short = min(box_width, box_depth)
   opening = max(place_gap_mm, long - 2 * short)
   side = 2 * short + opening
   pallet_length = pallet_width = side
   ```

   If `box_width >= box_depth` (long edge along +x at the pick mark): `columns = 1`, `rows = 2`, `rot_columns = 2`, `rot_rows = 1`. Otherwise swap those pairs (`columns = 2`, `rows = 1`, `rot_columns = 1`, `rot_rows = 2`). Each layer is **two** boxes on opposite sides of the square. The next layer turns 90° and its ends sit on those boxes. The center stays open. A 75 × 25 mm brick with no gap is a 75 mm square. A 30 mm gap makes an 80 mm square; the xArm / Robotiq 2F stock 35 mm gap makes an 85 mm square (`2 * 25 + 35`). The turned box sits a few millimeters inside the outer faces (2.5 mm at 30 mm, 5 mm at 35 mm), still on the rails. Do not shrink that opening below `place_gap_mm` to chase a flush edge — the jaw needs the gap between the rails.

   For **rotate** on a custom / Euro / GMA area, keep the pallet size. Fit the turned layer **inside the even-layer footprint** (not inside the empty margin of a larger square):

   ```
   span_x = columns * box_width  + (columns - 1) * place_gap_mm
   span_y = rows    * box_depth  + (rows    - 1) * place_gap_mm
   rot_columns = floor((span_x + place_gap_mm) / (box_depth + place_gap_mm))
   rot_rows    = floor((span_y + place_gap_mm) / (box_width + place_gap_mm))
   ```

   If that yields `rot_columns` or `rot_rows` of 0, stay on this step: the turned box does not fit on the layer below; ask them to enlarge the area or fall back to **aligned**. Do not start the module with a zero rotated grid.

   If aligned `columns` or `rows` is 0, stay on this step: the box plus gap does not fit; ask them to enlarge the pallet area, shrink the box, or (finger only) confirm a smaller custom thickness. Otherwise **report the grid, the gap, and the pattern** (rule 1), e.g. "xArm finger gripper, 35 mm gap, aligned — that pallet fits a 2 × 2 grid, 5 layers — 20 boxes." For the demo frame, e.g. "xArm finger gripper, 35 mm gap, rotate — 85 mm square, two boxes a layer, 3 layers — 6 boxes. The turned layer's ends sit on the layer below." For a pallet grid, also name `rot_columns × rot_rows` on odd layers. You may run `scripts/compute_pattern.sh` (10th argument = `place_gap_mm`, 11th = `rotate` or `aligned`) to double-check.

7. **Workspace table and markers.** Table top = world **z = 0**. Default table 2000 × 2000 × 30 mm, frame `z = -15`.

   - **UFactory fragment present or chosen in Step 2:** set the variables on the **fragment import itself** with `update_machine_config_item` (`item_type: "fragment"`, `name` = the fragment **id** from Step 2), or, when Step 2 left the import for this step, add it now with `add_machine_config_item` (`item_type: "fragment"`, `fragment_id` = that id) and these values as its `variables`. In one call, set `arm_name` to the arm's name, workspace table defaults, pick marker to the user's pick XY, and place marker to the pallet center. Marker **z** is table-surface XY only (15 mm above the table, or `pallet_top_z + 15` for the place marker so it sits on the pallet top):

     ```json
     {
       "variables": {
         "arm_name": "<the arm's name from step 3.1>", "gripper_speed": 2000,
         "table_length": 2000, "table_width": 2000, "table_thickness": 30,
         "pick_x": 300, "pick_y": -150, "pick_z": 15,
         "place_x": 300, "place_y": 150, "place_z": 159
       }
     }
     ```

     In that example `place_z` is `pallet_top_z + 15` (a 144 mm pallet). Use the user's numbers, as JSON numbers. On an **xArm850**, still use the **user's** pick and pallet numbers (rule 9) — do not substitute the pick-and-place skill's 850 defaults unless the user asked for those coordinates.

   - **No fragment (typical UR / SO-101, or UFactory when the gripper already existed):** load **`edit-obstacle`**. Add `table` if none already has `frame.parent`. Add or patch `pick-marker` / `place-marker` — 15 mm spheres at pick XY (`z = 15`) and pallet center (`z = pallet_top_z + 15`). Do not add a second `table`.

8. **Pallet obstacle.** If a component named `pallet` with model `rdk:builtin:obstacle`, leftover `viam:obstacle-pack:obstacle`, or leftover `erh:vmodutils:obstacle` already exists, patch its size and frame rather than adding a second one. If `pallet_thickness` > 0 and none exists, load **`edit-obstacle`** and create a box named `pallet` with size `(pallet_length, pallet_width, pallet_thickness)` and frame translation `(pallet_x, pallet_y, pallet_thickness / 2)`. If thickness is 0, skip — stacking is on the table. Details: `references/pallet-geometry.md`.

9. **Inline module.** Create a Python inline module with `create_machine_inline_module`. Note the two identities in the tool result: the generic service (typically `code-1`, used for DoCommand / `add_to_quick_test`) and the backing module id. Then call `read_inline_module_code` with the module id and replace the entire skeleton yourself with `update_inline_module_code` (a subagent cannot change module code), using the complete listing from `assets/module-template.md`, copied **verbatim — character for character, including the docstring and all comments**. The only changes to the listing: substitute `REPLACE_WITH_GENERATED_PREFIX` and `REPLACE_WITH_GENERATED_NAME` in the **one** `ModelFamily(...)` line with the two values from the generated skeleton's `MODEL` line. (If the generated class name differs from the listing's `MyGenericService`, keep the generated class name too.) Do not rewrite, reformat, reorder imports, or change any other line. Do **not** add a second class or world-state-store model — inline modules only support a generic service.

   **Add the workcell-scene world state store (rule 12).** After the listing is installed, `search_configuration_blocks` for `workcell-scene` (or `viam:workcell-components`) and take `module_id` from the search (`viam:workcell-components`). `read_draft_config`: if a service already has `api: "rdk:service:world_state_store"` and `model: "viam:workcell-components:workcell-scene"`, reuse its **name** — do not add a second one, and do not change its `component_names` (it may already be publishing a pallet or pick-station). Otherwise `add_machine_config_item` (`item_type: "service"`, `api: "rdk:service:world_state_store"`, name `workcell-scene`, `model: "viam:workcell-components:workcell-scene"`, `module_id` from the search, attributes `{"component_names": []}`). Then, unless it already is, `update_machine_config_item` on the **module** named `viam_workcell-components` (`item_type: "registry_module"`) so `version` is `"latest"`. Do **not** add `rdk:builtin:fake`. Do **not** add `{prefix}:{name}:world-state-store` from the inline module. If an older `pallet-boxes` (or any world state store whose model is the inline module's prefix) is still in config from a previous listing, do **not** reuse it — point `world_state_store` at `workcell-scene` instead. Do **not** add `viam:workcell-components:pallet` or `pick-station` — those are visualization generics; this skill's pallet collision is the `rdk:builtin:obstacle` from step 3.8.

   **Patch module attributes** (config, not code) with `update_machine_config_item` on the module service so `validate_config` accepts. **Replace the entire attributes object** — `create_machine_inline_module` often pre-fills `gripper` as an obstacle (`back-wall`) plus leftover `arm` / `camera` / `vision`. Include the family grasp offsets from `references/supported-hardware.md` (`fingertip_offset_mm` / `min_tcp_z_mm`: UFactory `60` / `60`, UR `40` / `50`, SO-101 `30` / `40`), **`place_gap_mm` from Step 2** (`0` for vacuum; xArm/2F `35`; SO-101 `20`; or the custom formula `thickness + 10`), **`layer_pattern`** and **`rot_columns` / `rot_rows`** from Step 3.6, and **`world_state_store`** set to the workcell-scene service name (`"workcell-scene"` unless you reused a different name):

   ```json
   {
     "attributes": {
       "gripper": "gripper-1",
       "columns": 2,
       "rows": 2,
       "layers": 2,
       "box_width_mm": 200,
       "box_length_mm": 150,
       "box_height_mm": 100,
       "pick_x": 300,
       "pick_y": -150,
       "pallet_x": 300,
       "pallet_y": 150,
       "pallet_top_z": 144,
       "fingertip_offset_mm": 60,
       "min_tcp_z_mm": 60,
       "place_gap_mm": 35,
       "layer_pattern": "aligned",
       "rot_columns": 2,
       "rot_rows": 2,
       "world_state_store": "workcell-scene"
     }
   }
   ```

   Substitute the real gripper name, the user's measurements / computed grid, family offsets, the **actual** `place_gap_mm` (use `0` for vacuum — do not leave `35`), `layer_pattern` / `rot_*`, and `world_state_store` to the workcell-scene service name. Every value is a JSON number except `gripper`, `world_state_store`, and `layer_pattern` (strings). The numbers above are a 2×2×2 demo with UFactory finger offsets — never leave them if the user gave different values, chose vacuum, chose rotate, or the family is UR / SO-101.

   **Wire the real gripper (rule 6) and the world state store (rule 12).** Immediately after creating the module, call `read_machine_config`, find the real gripper on the chosen arm (**not** `table`, markers, `pallet`, walls, or any obstacle), and `update_machine_config_item` on the module service so the attributes object is the palletizer set above. Do this even when the gripper name is already `gripper-1`.

### Step 4: Mark the Exact Pick Spot, Then Show the Pallet

Only after `read_machine_status` shows the inline module/service is **ready**, with a last update after the step 3.9 attributes patch. Also confirm `workcell-scene` (or the reused world state store name) is ready.

Palletizing needs a more exact pick mark than a loose pick-and-place tutorial. The arm grabs a box from the pick area, holds it up, and the user marks the table **exactly under the held box**. Do this **one move at a time** — `call_machine_api` must be alone in its response. Physical checkboxes use `confirm_and_continue` alone (never alongside other tools).

**Before the first move**, tell the user exactly this (do not rephrase):

> Put **one box** in the pick area — an approximate XY is fine, but the **orientation must match the sizes you entered**. Stand on the side of the base where the cable exits. The along-+x size points away from that cable, and the along-+y size points to your left. The gripper does not yaw the box on aligned layers. We will grab it and hold it above the table so you can mark the exact pick spot with tape or a sticker, directly under the box. Restock later boxes on that mark in the **same orientation**. Do not stack anything on the pallet yet.

1. Call `status` with `call_machine_api` alone (`request: {"command": {"command": "status"}}`). This is Viam 102's first verb: it proves the module resolved the gripper, motion service, **and world state store** and reports `boxes_packed` / `slots` / `next`. It does not move the arm. Read the tool result; if `resources` is not `"ok"` (including the world state store name), fix config before any motion. If `boxes_packed` is 0 but the pallet already has boxes, stop and tell the user `place` would jam slot 0 — physically clear the pallet or skip until they confirm it is empty.
2. Call `confirm_and_continue` alone with `message` such as `Place one box in the pick area`, and an action like `One box is in the pick area, along-+x away from the cable and along-+y to the left, ready to grasp`.
3. Once they Continue on that check, send `hold-pick` with `call_machine_api` alone (`resource_name` typically `code-1`; `api: "rdk:service:generic"`, `method: "DoCommand"`, `request: {"command": {"command": "hold-pick"}}`). Tell the user to watch the arm grab the box and hold it up (rule 3). Read the tool result before continuing. If grab failed, restock and retry — do not advance.
4. Call `confirm_and_continue` alone with `message` such as `Mark the exact pick position`, and actions like:
   - I put tape or a sticker on the table **exactly under** the held box
   - That mark is where I will restock every later box
   - My hands are clear, and the arm may lower the box onto the mark
5. Once they Continue on that check, send `release-pick` the same way (`request: {"command": {"command": "release-pick"}}`). This lowers the box onto the mark, opens, and lifts away. Read the tool result before continuing. If it fails with `case-gripper` vs `held` (or `held geometries`), that is **not** a reason to change `fingertip_offset_mm` / `min_tcp_z_mm` (rule 13). Reinstall the listing from `assets/module-template.md` if `release_pick` still descends with `held=True`. Recover by sending `Open` on the **real** gripper only (no arm motion) so the box drops onto the mark, then continue — still run `go-to-pallet` once the gripper is empty.
6. Then, with its own check first (rule 3), send `go-to-pallet` (`request: {"command": {"command": "go-to-pallet"}}`). Read the tool result before continuing. Skip this only if the arm is still holding a box after a failed `release-pick` that you have not yet opened.
7. Call `confirm_and_continue` alone with a short `message` such as `Confirm pick mark and pallet`, and actions like:
   - The box is sitting on the tape/sticker mark in the same +x / +y orientation you measured
   - The pallet hover was above the first stack slot
   - Both moves looked reachable and clear of obstacles

   If `hold-pick` or `go-to-pallet` failed to plan because the pick or pallet is too far or blocked, that is a workspace or frame problem — fix measurements or obstacles here, before `place`. Do not advance on a failed workspace step. If the failure was `case-gripper` vs `held` on `release-pick`, follow rule 13 instead of changing offsets.

The pick and pallet points are also visible as `pick-marker` and `place-marker` in the **3D scene**, plus the `pallet` box if thickness > 0. After the first `place`, each stacked box also appears from the `workcell-scene` world state store (`placed-0`, `placed-1`, …).

### Step 5: Place One Test Box, Then Pack

Do not walk through the module code unless the user asks about it.

1. Call `confirm_and_continue` alone with `message` such as `Box is on the pick mark for the test place`, and an action like `The marked box is at the pick mark in the measured +x / +y orientation, ready to grasp`. Do **not** ask them to type that they are ready.
2. Pin the inline module's DoCommand into Quick test for convenience only — `add_to_quick_test` with `resource_name` typically `code-1`, `widget: "do-command"`, `payload: {"command": "place"}`. Do **not** tell the user to click Execute on that card.
3. Once they Continue on the check in item 1 (rule 3), send `place` with `call_machine_api` alone (`request: {"command": {"command": "place"}}`). It picks that box and stacks it in the next empty slot (slot 0 on a clear pallet). Read the tool result: record `slot` / `x` / `y` / `z`. If `grab failed` and the user says the arm did not descend to the table, call `GetEndPosition` on the **arm** with `read_machine_api` (not `MoveToPosition`) and compare: expected gripper TCP is `max(box_h/2 + fingertip_offset_mm, min_tcp_z_mm)`. On UFactory the flange sits ~105 mm above the gripper origin, so flange z is roughly TCP + 105. If `fingertip_offset_mm` / `min_tcp_z_mm` were raised above the family defaults, restore those defaults (rule 13) — do not invent a larger offset.
4. **Always run a full palletization cycle next.** Do **not** offer "one at a time" vs `pack` as a choice. Do **not** ask them to compare `placed-0` to the real box, a camera, or the 3D scene. Tell the user exactly this (do not rephrase):

   > First box placed. Your palletizer is working end-to-end.
   >
   > Next we run a **full palletization cycle** with `pack`. Leave this test box on the pallet — `pack` does not clear and will fill every remaining slot. Restock a box on the tape mark for every grab, in the **same orientation** as that test box (a feeder or someone restocking continuously). `pack` has no pause; an empty pick mark fails the next grab.

   Then call `confirm_and_continue` alone with `message` such as `Full pack of remaining slots`, and actions like:
   - I can supply a box at the pick mark for every remaining grab (feeder or continuous restock), in the same orientation as the test box
   - The test box is still on the pallet (do not remove it)
5. Once they Continue on that check (rule 3), send `pack` with `call_machine_api` alone (`request: {"command": {"command": "pack"}}`). **`pack` does not clear** and does not start over at slot 0. Read the result. If `slot` on a later failure path looks like 0 again, stop — the pack list was reset.

When the last slot is filled, the setup is done. `{"command": "clear"}` empties the pack list (memory, `placed-*` cuboids on `workcell-scene`, and the module data file) so `place` / `pack` can start over. It does **not** move the physical boxes — remove those by hand before placing into slot 0 again. It does **not** wipe the rest of the 3D scene.

## Examples

### Example 1: First-time palletizing (qualifying arm already in config)

User adds a UFactory xArm6, a UR5e, or an SO-101 (or says they want to palletize / stack boxes) and that real arm is already in the machine config.

Actions:

1. Give the fixed step 1 overview; call `read_draft_config` and find the existing qualifying arm — do **not** ask which arm; ask for the controller IP only on UFactory / UR (skip on SO-101); **always ask vacuum vs finger** (even if a gripper is already in config) and set `place_gap_mm`
2. UFactory: ask vacuum vs finger; add (in step 3.7, with its variables) or keep the `assisted-setup-ufactory-pick-and-place` fragment only for the **finger** xArm Gripper when gripper and table are both missing. UR / SO-101: add or reuse the gripper that matches their answer (2F vs vacuum / SO-101 jaw); do not add the UFactory fragment
3. Set family arm attributes and the world-origin frame; ask about nearby obstacles and create them via `edit-obstacle` if yes; ask box size **as it sits at the pick mark** (along +x / +y / z); ask pallet size/center/thickness (2×2 demo zone uses box + `place_gap_mm`; rotate later turns that zone into one square log-cabin); ask pick XY; ask layers **and** aligned vs rotate; compute and report the grid **including the gap and pattern**; set fragment variables **or** add table/markers via `edit-obstacle`; add the `pallet` obstacle if thickness > 0; create the inline module from `assets/module-template.md`; add or reuse `viam:workcell-components:workcell-scene` and keep `viam_workcell-components` on `latest`; **replace** module attributes including family `fingertip_offset_mm` / `min_tcp_z_mm`, **`place_gap_mm`**, `layer_pattern`, `rot_columns` / `rot_rows`, `world_state_store`, and `attributes.gripper` to the real gripper
4. Once the module is ready, give the **put one box in the pick area** callout; send `status`, `hold-pick`, tape-under-the-box confirm, `release-pick`, then `go-to-pallet` via `call_machine_api`, checking with `confirm_and_continue` before each move. If `release-pick` fails with `case-gripper` vs `held`, `Open` the real gripper only — do **not** raise `fingertip_offset_mm` / `min_tcp_z_mm`
5. Confirm the marked box is at the pick mark in the measured +x/+y orientation (away from the cable / to the left); pin and send `place`; then **always** instruct a full `pack` of remaining slots (do not offer one-at-a-time vs pack, and do not ask for a camera or 3D overlay check)

Result: Working palletizer run from the chat, each move confirmed first.

### Example 2: Empty config (null-state)

User starts from "Help me set up palletizing" with no qualifying arm in the config yet (a `rdk:builtin:fake` arm does not count).

Actions:

1. Overview; `read_draft_config` finds no qualifying arm; **only then** ask family + model (including Other)
2. UFactory or UR: add that arm; ask for the controller IP; continue Steps 2–5 as in Example 1 for that family
3. SO-101: do **not** add the arm here — send them to **`assisted-setup-so101`**, then return
4. Other: tell them the hardware is not yet supported

Result: Same working pack once a supported real arm is in place.

### Example 3: SO-101 already brought up

User finished `assisted-setup-so101` (or already has `so101-arm` / `so101-gripper`) and asks to palletize.

Actions:

1. Overview; reuse `so101-arm` and `so101-gripper` — no discovery, no calibration, no IP
2. Build table + markers with `edit-obstacle`; collect gripper kind (SO-101 jaw default: 20 mm gap), obstacles, box size as seated at the pick mark, pallet, pick, layers and aligned vs rotate
3. Generate the module with SO-101 offsets (`fingertip_offset_mm: 30`, `min_tcp_z_mm: 40`), `place_gap_mm` from Step 2, `layer_pattern` from Step 3.6, `attributes.gripper: "so101-gripper"`, and `world_state_store: "workcell-scene"`

Result: Same pack verbs on the existing SO-101 cell.

## Troubleshooting

Hardware-specific issues and motion-planning failures: `references/supported-hardware.md`, `../shared-references/pick-and-place-setup.md`, `../shared-references/frame-config.md`, `../shared-references/obstacle-setup.md`. Pack-pattern and pallet obstacle: `references/pallet-geometry.md`.

### Error: Arm shows a connection error after configuration

Cause: On UFactory / UR, the `host` attribute is still the `192.168.1.200` placeholder or does not match the controller. On SO-101, the serial `port` on `so101-arm` is wrong — fix that in **`assisted-setup-so101`**, not by inventing a port here.
Solution: Set the arm's `host` to the real controller IP via `update_machine_config_item` (UFactory / UR only).

### Error: Module service is FAILED / `columns must be a positive whole number` (or another attribute)

Cause: `validate_config` rejected the module attributes — missing, zero, or non-whole grid values, a missing pose field, or a missing `world_state_store`.
Solution: Re-apply the full attributes patch from step 3.9, including family `fingertip_offset_mm` / `min_tcp_z_mm`, `place_gap_mm` (`0` is valid for vacuum), and `world_state_store` set to the `workcell-scene` service name. JSON numbers must be numbers, not strings (rule 8).

### Error: DoCommand fails with `obstacle can't open` (or similar on Grab)

Cause: The inline module's `attributes.gripper` points at an obstacle (table, marker, pallet, wall — leftover `erh:vmodutils:obstacle` or a mis-named resource) instead of the real family gripper.
Solution: `read_machine_config`, find the real gripper on the chosen arm, patch the module service `attributes.gripper` to that name (rule 6).

### Error: `unknown command: place` (or pick / pack)

Cause: The payload used `action` (pick-and-place skill) instead of `command` (this module / Viam 102), or the listing was not installed verbatim.
Solution: Send `{"command": "place"}`. Confirm the inline module's `do_command` reads `command.get("command")`.

### Error: `grab failed — is a box at the pick mark?`

Cause: `place` / `pick` / `hold-pick` ran with nothing in the jaws, the pick XY does not match where the box sits, **or** `fingertip_offset_mm` / `min_tcp_z_mm` were raised (the jaws close in the air).
Solution: Restock the tape mark. If the user says the arm did not go down to the table, call `GetEndPosition` on the arm with `read_machine_api` and compare to `max(box_h/2 + fingertip_offset_mm, min_tcp_z_mm)` (rule 13) — restore family defaults if they were changed. Then update `pick_x` / `pick_y` only if the mark is actually wrong.

### Error: `pallet is full`

Cause: `self.placed` already holds every slot (`_slot_total()`, which is `columns * rows * layers` when aligned).
Solution: Send `{"command": "clear"}` after physically emptying the pallet, then `place` / `pack` again.

### Error: Every `place` / `pack` drives into the same slot (jams the gripper into a box already there)

Cause: The listing used to `clear` the pack list at the start of `pack`, kept progress only in RAM, and omitted WorldState on the final descent — a save, reconfigure, or module rebuild forgot the boxes already on the pallet, so the next `place` was slot 0 again and the planner would not dodge that physical box.
Solution: Confirm the inline module matches `assets/module-template.md` (`pack` must **not** assign `self.placed = []`; `place` must `_save_placed` and `_publish_placed`; descent must pass `obstacles()`). Confirm a `viam:workcell-components:workcell-scene` service is in config and `attributes.world_state_store` points at it. Call `status` and read `boxes_packed` / `next`. If the pallet still has boxes but `boxes_packed` is 0, either physically clear the pallet or do **not** place until the list is restored. After a successful `place`, the next result's `slot` / `x` / `y` must differ. A repeat into an occupied slot should fail motion planning (`all IK solutions failed constraints` / collision with `placed-N`), not slam the box. `{"command": "clear"}` only after the physical pallet is empty.

### Error: Module FAILED / `world_state_store is required`

Cause: The generic service was saved without `attributes.world_state_store`, or `workcell-scene` was never added.
Solution: `search_configuration_blocks` for `workcell-scene`. Add `workcell-scene` (`api: "rdk:service:world_state_store"`, model `viam:workcell-components:workcell-scene`, `module_id` from the search — not `rdk:builtin:fake`, not `{prefix}:{name}:world-state-store` from the inline module). Patch `attributes.world_state_store` to that service's name. The listing must be a **single** generic class.

### Error: `all IK solutions failed constraints` / violation between `case-gripper` and `held`

Cause: `release-pick` (or another descent) planned with the held-box cuboid attached at the grasp pose, so the cuboid overlaps the gripper body. Raising `fingertip_offset_mm` / `min_tcp_z_mm` (e.g. 60 → 150) does **not** fix this — it lifts the grasp off the box.
Solution: Confirm the inline module matches `assets/module-template.md` (`release_pick` descends with `obstacles()` **not** `held=True`; held cuboid center is `fingertip_offset_mm + box_h/2`). Restore family offsets if they were changed (rule 13). Send `Open` on the real gripper to drop the box, then continue to `go-to-pallet` / `place`.

### Error: `all IK solutions failed constraints` / violation with `table` or `pallet`

Cause: TCP too low (top-down floor is `min_tcp_z_mm` for this family), pallet obstacle overlapping the grasp, a slot outside reach, **or** the destination collides with a `placed-N` cuboid already in the world state store (same slot, or a finger grid with too little `place_gap_mm`).
Solution: If this is a later slot colliding with `placed-0` / `placed-N`, the pack list or store is wrong — see the same-slot error above. Otherwise confirm box height and `pallet_top_z`; confirm family offsets; confirm the pallet obstacle's frame center is the pallet center, not a corner; shrink the grid or move the pallet closer to the base. See `references/pallet-geometry.md`.

### Error: The arm plans through a wall or the pallet is missing from the 3D scene

Cause: The obstacle has no `frame` (or empty `parent`).
Solution: Load **`edit-obstacle`** and fix the frame. Fragment table/markers cannot be patched this way.

### Error: The variables patch has no effect

Cause: `update_machine_config_item` used the fragment **name** instead of its **id**.
Solution: Patch with `name` = the fragment import id from Step 2. Only applies when the UFactory fragment is in use.

### Error: `frame with name "placed-0" not in frame system` (or `placed-N`)

Cause: WorldState obstacles were built from `workcell-scene` transforms whose `reference_frame` is the box label, not `world`.
Solution: Confirm the listing's `obstacles()` builds placed cuboids from `self.placed` with `reference_frame="world"` only — do not pass store `tf.reference_frame`. Reinstall `assets/module-template.md`. Keep `viam_workcell-components` on `latest` (0.7.0 or later) if the store itself is unhealthy. Do not `call_machine_api` on the world state store API.

### Error: `workcell-scene` / `code-1` unhealthy — model not registered / `Module config validation error; skipping`

Cause: `viam:workcell-components` at version `latest` failed module-level validation on this machine, so `workcell-scene` never registers.
Solution: `update_machine_config_item` on the module `viam_workcell-components` (`item_type: "registry_module"`) with `version: "latest"` (0.7.0 and later register `workcell-scene`). Do **not** add a shell fragment to read on-disk logs. Do **not** `call_machine_api` on `rdk:service:world_state_store`.

### Error: Grasps sit consistently high or low

Cause: Family default `fingertip_offset_mm` / `min_tcp_z_mm` do not match this mount.
Solution: Patch those two attributes **only** when the grasp is high or low relative to the box, after the user confirms. Do not rewrite the module listing. Do **not** raise them to dodge `case-gripper` vs `held` (rule 13).

### Error: The 90° layer hangs past the layer below (a plus sign)

Cause: The turned layer was placed as its own rectangle, swapped W/L and recentered, so a wide course and a tall course cross and the upper boxes stick out.
Solution: Reinstall `assets/module-template.md` and set the rotate counts from Step 3.6. On the 2×2 demo that is the log-cabin (`columns`/`rows` 1×2 and `rot_columns`/`rot_rows` 2×1 when the long edge is along +x, or the swap), pallet side `2 * short + max(gap, long - 2 * short)`. On a larger pallet, `rot_columns` / `rot_rows` fit inside the even-layer footprint. `clear`, remove the physical boxes, confirm with `read_machine_status` that the module service is **ready** with a last update after the change, and pack again. The turned boxes run across the layer below; their ends land on its outer faces.

### Error: The user says the stack is rotated, or the gaps do not match the box they placed

Cause: The listing draws each cuboid axis-aligned with `dims_mm.x` = along +x (`box_width_mm`) and `dims_mm.y` along +y (`box_length_mm`), `theta=0`. Aligned pick/place also uses `theta=0`, so the physical box keeps whatever yaw it had on the pick mark. Everyday "width" and "depth" often do not match world +x/+y — a 15×25×75 mm brick entered as 25 along +x and 75 along +y but seated with the long side away from the cable will be 90° off, and the grid pitches (built from those numbers) will not match the physical face gaps. This is not a workcell-scene x/y swap. Do **not** ask them to compare a cuboid to a camera or the 3D scene; a camera is not part of this setup.
Solution: Use the cable on the base plate, the same rule as the Step 3 diagram. Prefer restocking so the along-+x edge points away from the cable and the along-+y edge points to the arm's left. Only swap `box_width_mm` / `box_length_mm` (and recompute the grid / 2×2 pallet) if the numbers were assigned to the wrong edges and they want the grid to follow how the boxes actually sit; then physically remove the test box, `clear`, confirm with `read_machine_status` that the module service is **ready** with a last update after the change, and re-`place`. Do not rewrite `_box_item`.

### Error: Jaws hit the neighboring box on place or Open

Cause: `place_gap_mm` is `0` (vacuum) while a finger gripper is in use, or the face gap is thinner than the real jaw. A stock xArm / Robotiq 2F gap of 30 mm lets the descending jaw shove the neighboring column about 5 mm.
Solution: Confirm gripper kind with the user. Stock xArm Gripper and Robotiq 2F use **35 mm**. SO-101 stock stays **20**. A custom finger is `finger_thickness_mm + 10`. Vacuum stays **0**. Patch `place_gap_mm` from `references/supported-hardware.md` and recompute `columns` / `rows` — a 2×2 demo zone must grow with the gap (`2 * 200 + 35` by `2 * 150 + 35` for a 200 × 150 mm box on xArm). On a log-cabin, keep the opening at least that gap so the jaw still fits between the rails. Do not rewrite the listing.

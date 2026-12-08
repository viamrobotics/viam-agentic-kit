---
name: assisted-setup-so101
description: Guides users through first-time SO-101 arm setup on Viam — discovery for the serial port, config fill-in, motor ID provisioning, calibration, then one simple MoveToJointPositions call to confirm motion works. Prefer call_machine_api for DoCommand and MoveToJointPositions, and read_machine_api for DiscoverResources and GetJointPositions (run from chat — no Quick test paste-back), and confirm_and_continue for physical wiring/pose steps. Use when the user adds or mentions an SO-101 / SO101 arm, "devrel:so101", LeRobot arm, SO-101 setup/calibration, motor setup, discovery for SO-101, "Launch skill assisted-setup-so101", or asks to replace the SO-101 Viam setup app. Do not continue into pick-and-place, pose teaching, or leader teleop.
metadata:
  author: cursor
  version: 2.2.0
  category: robotics
  tags: "so101, so-101, lerobot, arm, calibration, discovery, assisted-setup, call-machine-api"
---

# SO-101 Arm Assisted Setup

Replaces the hosted SO-101 Viam setup app (`so101-setup` / https://github.com/viam-devrel/so-101) with an in-builder guided flow: find the serial port via discovery (or ask when discovery finds nothing), stage config, provision unique motor IDs, set arm/gripper frames and a table workspace, run calibration, then run **one** motion API call so the arm actually moves. **Stop there.** Pick-and-place, taught poses, and leader–follower teleop are out of scope — the user can continue on their own or via learn.viam.com.

Hardware command details live in `references/`.

## Rules

1. **Show your work.** After each step, tell the user what you staged or which API call you made.
2. **Drive it yourself; don't gate.** Do config work in order without asking permission to advance. Pause only for physical actions (via `confirm_and_continue`), facts only they have (serial port when discovery is empty), and the check before a call that moves the arm or changes its torque (rule 3).
3. **Prefer `call_machine_api` for live hardware.** Use it for every DoCommand (motor setup, calibration, `set_torque`) and the smoke-test `MoveToJointPositions`. DiscoverResources and `GetJointPositions` only read, so `call_machine_api` refuses them: call `read_machine_api` with the same arguments. Call it **in a response by itself** (never with other tools). It runs as soon as you call it — there is no Approve step — and you get the JSON response: **never** ask them to paste DoCommand / Discover output into chat, and do **not** use `add_to_quick_test` for these flows. Before a call that moves the arm or turns torque on or off, call `confirm_and_continue` alone with the checks it needs (support the arm, clear the workspace) and make the call only after they Continue. If they Skip, do not make it; ask what they want to do instead. Discovery, `GetJointPositions`, and motor-ID and homing DoCommands move nothing and need no check.
4. **Prefer `confirm_and_continue` for physical / manual steps.** Use it (alone) whenever the user must wire, reconnect a single motor, daisy-chain, support the limp arm, clear the workspace, or hand-pose the arm before the next API call. Pass each action as a checkbox label. Prefer it over asking them to type "ready" / "continue" / "it's connected", and over `ask_user_question` for those confirmations.
5. **Every config change saves at once.** The machine applies it once it fetches the new config, so before a call that needs a resource you just added or changed, confirm with `read_machine_status` that it is ready.
6. **Config before questions about hardware.** Call `read_draft_config` before asking which resources to add. Reuse existing `so101-arm` / `so101-gripper` / `so101-calibration` / `so101-discovery` — never duplicate them or use port-suffixed names.
7. **Numeric JSON types.** Baud rates and geometry dimensions are JSON numbers, never quoted strings.
8. **Do not send users to the hosted Viam setup app.** This skill is the replacement; stay in the machine builder.
9. **End after the motion smoke test.** Do not add pose-saver switches or teleop. Do not start a pick-and-place flow. If they ask what's next, point them to continuing on their own or learn.viam.com — then leave assisted-setup mode.
10. **Frames and obstacles use the right skills.** Patch arm/gripper frames with `configure-frame` (via `update_machine_config_item`). Add or resize standalone collision geometry with **`edit-obstacle`** — always the two-call add workflow; never put `parent` inside a geometry entry. New obstacles are `rdk:builtin:obstacle` (no module) and require viam-server 1.12.0 or later. If `part.user_supplied_info.version` is older, missing, or not numeric, do not add one — tell the user to upgrade that part's RDK. Details are in `references/workspace-and-frames.md`.

### `call_machine_api` patterns (this skill)

**Discover** (discovery service), with `read_machine_api`:

```json
{
  "resource_name": "<discovery name>",
  "api": "rdk:service:discovery",
  "method": "DiscoverResources",
  "request": {}
}
```

**DoCommand** (sensor / arm): put the module payload inside `request.command` (protobuf Struct). Omit `name` — it is injected from `resource_name`.

```json
{
  "resource_name": "<resource name>",
  "api": "rdk:component:sensor",
  "method": "DoCommand",
  "request": { "command": { "command": "start" } }
}
```

Arm DoCommand uses `api: "rdk:component:arm"`.

Interpret the returned `response` yourself and continue. If the call returns an error, ask how to proceed; do not claim the call ran.

**GetJointPositions** (arm), with `read_machine_api`, used after calibration reload and before the smoke-test move:

```json
{
  "resource_name": "<arm name>",
  "api": "rdk:component:arm",
  "method": "GetJointPositions",
  "request": {}
}
```

**MoveToJointPositions** (arm) — one small move after calibration. Degrees. Typical order: `[shoulder_pan, shoulder_lift, elbow_flex, wrist_flex, wrist_roll]`. Stay well inside kinematic limits (pan ±110°, lift ±100°, elbow ±97°, wrist_flex ±95°, wrist_roll ~±160°).

```json
{
  "resource_name": "<arm name>",
  "api": "rdk:component:arm",
  "method": "MoveToJointPositions",
  "request": { "positions": { "values": [20, 0, 0, 0, 0] } }
}
```

## Supported Hardware

| Hardware | Detect by |
|----------|-----------|
| SO-101 arm | `devrel:so101:arm` (or simulated `devrel:so101:simulated`) |
| SO-101 gripper | `devrel:so101:gripper` |
| Calibration sensor | `devrel:so101:calibration` |
| Discovery | `devrel:so101:discovery` |

Module id is `devrel:so101-arm` — resolve via `search_configuration_blocks`. Simulated arm skips motor setup and calibration; still run the Step 5 motion call if the user wants a smoke test, then end.

## Instructions

Pin a `track_progress` checklist covering Steps 1–6 below (hardware through motion smoke test). Drive in order; enter mid-flow if config already shows later steps done (see `run-assisted-setup`). After Step 6 succeeds, the setup is finished — leave assisted-setup mode.

### Step 1: Overview

Tell the user exactly this (do not rephrase):

> I'll set up your SO-101 arm in the machine builder: find the serial port, configure the calibration sensor / arm / gripper, check whether motor IDs are already provisioned (and flash them only if needed), set up the arm and gripper frames plus a table workspace, run calibration, then command one small joint move so we know the arm API works. That's the end of this setup — pick-and-place and other applications are separate. I'll check with you before anything moves the arm, run each hardware API call from the chat, read the results, and stage the config.

Then continue to Step 2 without waiting for a separate go-ahead (rule 2). Do **not** ask up front whether motors are already provisioned — Step 3 checks that with `motor_setup_verify`.

### Step 2: Discovery Service and Serial Port

Load `references/discovery-and-config.md` when you need exact models/attributes.

1. Call `read_draft_config`.
2. If no `devrel:so101:discovery` service exists, add one with `add_machine_config_item` (`item_type: "service"`, `api: "rdk:service:discovery"`, model `devrel:so101:discovery`, empty attributes; `module_id` from search). Report the name (often `so101-discovery`).
3. If discovery was newly added, confirm with `read_machine_status` that it is ready (rule 5).
4. Call `read_machine_api` with method `DiscoverResources` on the discovery service (`api: "rdk:service:discovery"`, empty `request`). Alone in that response. Read the returned component configs (ports, suggested arm / gripper / calibration names and attributes). Do **not** ask for daisy-chain confirmation before this call — discovery runs first.
5. **If discovery suggested components** (servos 1 and 6 responded):
   - Read `port` and other attributes from discovery, but stage with canonical names: `so101-calibration`, `so101-arm`, `so101-gripper` (gripper `"arm": "so101-arm"`). **Copy `calibration_file` onto the arm only if discovery returned it** — omission means no file on disk yet; do **not** invent one. On the calibration sensor you may set `calibration_file: "so101_calibration.json"` as the **save destination** (module default) even when discovery omitted it. Do not re-add ones already present. See `references/discovery-and-config.md`.
   - Remember whether discovery returned `calibration_file` (needed for Step 5).
   - Continue to Step 3.
6. **If discovery found nothing** (typical first-time kit — motor IDs not yet unique):
   - Ask for the serial port with `ask_user_question` — one fill-in field labeled `Serial port` (examples only in prose: Linux `/dev/ttyACM0` / `/dev/ttyUSB0`, macOS `cu.usbmodem…`). Never invent options.
   - Add `so101-calibration` with that `port` and optional `calibration_file: "so101_calibration.json"` as the **save destination** if none exists. Do **not** treat that attribute as proof a file exists on disk.
   - Continue to Step 3 (arm/gripper are added in Step 4 with `port` only — set arm `calibration_file` after `save_calibration`).

### Step 3: Provision Motor IDs

Load `references/motor-setup.md`. Always run the **pre-check verify** before offering one-motor-at-a-time provisioning.

1. Confirm the calibration sensor name from config.
2. `confirm_and_continue` alone: **All six motors are daisy-chained** (`Controller → Shoulder Pan → Shoulder Lift → Elbow → Wrist Flex → Wrist Roll → Gripper`). Ask **after** discovery, once any arm/gripper/calibration you added is ready (rule 5) — not before `DiscoverResources`. Do **not** ask them to confirm power or USB; a successful discovery or later motor-bus traffic already proves the link is up. Do not re-ask before `motor_setup_verify`.
3. **Pre-check:** `call_machine_api` DoCommand `{"command": "motor_setup_verify"}` on the calibration sensor. Alone.
4. Read the tool result (`success`, `all_ok`, `motors.<name>.status`):
   - **Already provisioned** — `success: true`, `all_ok: true`, and every motor status is `ok` (or only `model_detection_failed` warnings): tell the user the motors already have unique IDs (1–6). **Skip** the per-motor discover/assign loop. Go to Step 4. Optionally note which models were reported.
   - **Not provisioned / incomplete** — `all_ok: false`, or any motor is `not_found` / `not_responding` / missing: tell the user which motors failed and that you will provision unique IDs next. Continue with the loop below.
5. **Per-motor provisioning** (only when pre-check failed). For each motor in order (gripper → … → shoulder_pan):
   - `confirm_and_continue` alone with actions like **Disconnect all other servos** and **Connect only the `<motor_name>` motor** (message explaining one-at-a-time ID assignment).
   - `call_machine_api` DoCommand `motor_setup_discover` with that `motor_name` on the calibration sensor. Alone. Read `current_id`, `target_id`, `found_baudrate` from the response.
   - `call_machine_api` DoCommand `motor_setup_assign_id` with those values (`found_baudrate` → `current_baudrate`). Alone. Confirm success from the response.
6. After the loop: `confirm_and_continue` alone: **Daisy-chain all motors again**.
7. `call_machine_api` DoCommand `motor_setup_verify` again. Confirm `all_ok: true` and every motor status `ok`. Fix before continuing (scan bus / rediscover). Do not proceed until verify succeeds.

### Step 4: Frames and workspace

Load `references/workspace-and-frames.md`. Run after Step 3 and **before** calibration.

1. Call `read_draft_config`. Ensure `so101-arm` and `so101-gripper` exist (add from discovery or `references/discovery-and-config.md` if missing).
2. Patch the **arm** frame: `parent: "world"`, translation `(0, 0, 0)`, identity orientation — load **`configure-frame`** if needed. Skip when already correct.
3. Patch the **gripper** frame: `parent` = the arm's config **name**, translation `(0, 0, 0)`, identity orientation. Skip when already correct.
4. If no machine-owned `table` obstacle exists, load **`edit-obstacle`** and add the default **2000 × 2000 × 30 mm** table as `rdk:builtin:obstacle` (two calls: `add_machine_config_item`, then `update_machine_config_item` for the frame). Do not add it when `part.user_supplied_info.version` is below viam-server 1.12.0 or unknown — tell the user to upgrade the RDK. Skip when a valid `table` already has `frame.parent`.
5. `ask_user_question` (yes/no): **Are there additional obstacles around the arm** (wall, bin, fixture)? If **yes**, let them describe each in their own words and add one box obstacle per item with **`edit-obstacle`**. If **no**, continue.

### Step 5: Calibration

Load `references/calibration.md`. Same calibration sensor; run DoCommands via `call_machine_api` (alone each time). **Always** reload the arm after save — do not skip `reload_calibration`. After a successful reload, go to Step 6; do **not** disable torque or ask them to recenter (calibration leaves torque off; reload does not turn it back on).

If **discovery returned** `calibration_file` on the arm (file already on disk) and Step 3 just verified successfully, ask with `ask_user_question` whether to **Recalibrate now** or **Keep existing calibration — skip to motion test**. Do **not** offer keep/skip merely because config has `calibration_file` on the calibration sensor (that is often only a save destination you staged) or because you invented the attribute when discovery omitted it. On skip: ensure `so101-arm` and `so101-gripper` exist (gripper `"arm": "so101-arm"`; arm carries the discovery `calibration_file`), then still `reload_calibration` on `so101-arm` and go to Step 6. If center is far off during a later motion test, run the full calibration below instead of guessing.

Otherwise run the full calibration:

1. `confirm_and_continue` alone before start: **Support the arm** (torque will drop), **Clear the workspace**.
2. `call_machine_api` DoCommand `{"command": "start"}` → read the response; continue when success.
3. Show the expected homing pose, then guide the user to match it:

   ![Expected SO-101 homing pose in the 3D scene — vertical upper arm, horizontal forearm, gripper forward](https://storage.googleapis.com/ai-assistant-assets/so101-homing-pose.webp)

   Tell them to match this **mid-travel** pose in the builder 3D view (or physically on the real arm): pan straight forward, lift/elbow mid (**~90° elbow** as in the image), **wrist_flex not folded**, roll neutral, gripper closed. Then `confirm_and_continue` alone with those checks. Call DoCommand `set_homing`; confirm success. This pose becomes software 0°.
4. DoCommand `start_range_recording`; they move every joint to its **mechanical** end stops (`wrist_roll` may be a full turn; others should not wrap). `confirm_and_continue` alone: **Finished moving every joint through its mechanical range**. Then DoCommand `stop_range_recording`.
5. From the **tool result**, check `success: true` and `state: completed`. Inspect `ranges` for wrap-like spans (see reference) **without** echoing the JSON. If spans look wrong, redo recording. On a sane result, DoCommand `save_calibration`.
6. Confirm save succeeded. Note `calibration_file`. **Now** set `so101-arm`'s `calibration_file` to that path (and matching `port`); ensure `so101-gripper` exists with `"arm": "so101-arm"`.
7. **Always** arm DoCommand `{"command": "reload_calibration"}` alone. Do not advance on failure. On success, continue to Step 6 — do **not** say the arm is holding torque, do **not** run `set_torque` / `enable: false`, and do **not** ask them to recenter or run a post-reload center `GetJointPositions` check (torque stayed off since calibration `start`; reload only loads the map).

### Step 6: Motion smoke test, then end

One joint-space move to prove the arm API works. Do **not** teach poses, add switches, or plan pick-and-place.

1. After calibration (or skip-existing + reload), torque is still **off**. `confirm_and_continue` alone: **Workspace is clear** and **Ready for the arm to hold torque and move** — this one check covers the torque-on call and the move in item 3. Then arm DoCommand **exactly** `{"command": "set_torque", "enable": true}` alone so the arm holds before motion. Do **not** ask about an E-stop — SO-101 kits do not include one. Warn that the next call **moves the hardware**.
2. `GetJointPositions` if you do not already have a fresh reading. Build a target from those values: add about **+20°** to `shoulder_pan` (index 0), keep the other four joints as they are. Clamp pan to stay inside ±90° (well inside the ±110° kinematic limit).
3. `call_machine_api` arm `MoveToJointPositions` with `request.positions.values` set to that five-number list. **Alone.**
4. When the call returns with no error, the API succeeded. Ask whether the arm visibly moved. If it did not move, diagnose (torque off, wrong resource, part offline) and retry the same call — do not expand into more poses.
5. On `joint N needs to be within range`: stay in setup — disable torque, recenter, `GetJointPositions`; if center is not ~0°, return to Step 5. Do not invent extra waypoints.

When the motion call succeeds, **the tutorial is done.** Tell them the arm is calibrated and responding to motion commands. Mention they can continue pick-and-place or other applications on their own or on learn.viam.com. Ask whether to keep exploring or wrap up (ends assisted-setup mode). Do **not** offer leader teleop, pose savers, or a pick-and-place cycle as the next step of this skill.

## Examples

### Example 1: New kit, discovery empty

User: "Set up my SO-101 arm" / suggestion chip / auto-open accept.

Actions: overview → add discovery → `DiscoverResources` returns nothing → ask serial port → add calibration → daisy-chain confirm → `motor_setup_verify` fails → motor discover/assign for all six → verify succeeds → frames + table (`edit-obstacle`) → no extra obstacles → calibration (show homing image, `set_homing`, range record, save, **`reload_calibration`**) → add arm+gripper if still missing → workspace confirm → **`set_torque` on** → `MoveToJointPositions` ~+20° pan succeeds → tell them setup is complete.

### Example 2: Motors already provisioned

Add discovery → `DiscoverResources` returns hits **with** `calibration_file` → stage as `so101-calibration` / `so101-arm` / `so101-gripper` (copy arm `calibration_file` from discovery only) → daisy-chain confirm → `motor_setup_verify` returns `success: true` / `all_ok: true` → frames + table → tell the user IDs are already set → skip per-motor flashing → offer to keep existing calibration or recalibrate → on keep, still `reload_calibration` on `so101-arm` → Step 6 (**`set_torque` on**, motion smoke test) → end.

### Example 3: Resume mid-setup

Config already has arm, gripper, calibration file, and motors verified. Enter at Step 4 (frames/table), Step 5 (reload only), or Step 6 (motion test); do not re-ask for the port or redo motor setup. Do not start pose teaching.

## Troubleshooting

### Discovery finds nothing on a configured arm

Cause: Wrong USB port, permissions, power off, or motor IDs not 1 and 6 yet.
Solution: Confirm cable/power; on Linux `sudo chmod 666 <port>`; run motor setup if IDs were never assigned; retry `DiscoverResources` via `read_machine_api`.

### `motor_setup_discover` fails

Cause: More than one motor on the bus, or wrong port on the calibration sensor.
Solution: Connect only the target motor; confirm `port`; DoCommand `motor_setup_scan_bus` for diagnostics.

### Calibration stuck in `error`

Cause: Abort mid-flow or servo communication loss.
Solution: DoCommand `{"command": "abort"}` or `{"command": "reset"}`, fix the connection, restart from `start`.

### After `stop_range_recording`, chat repeats "state completed" or echoes the ranges JSON

Cause: The model echoed the tool result's `ranges` / `state: completed` into chat instead of advancing.
Solution: Read `success` + `state` from the **tool result** only; inspect `ranges` for wrap-like spans (do not dump JSON); then DoCommand `save_calibration`. Never paste or restate the ranges JSON to the user.

### Motion call rejects a joint past ±N° but the arm still moves further by hand

Cause: Software zero is wrong (bad `set_homing`) and/or the running arm never loaded the saved file. Kinematic degree limits (SVA) are separate from servo tick ranges. Users can back-drive past declared degrees when homing is shifted.
Solution: Disable torque (`set_torque` / `enable: false`) so they can back-drive, confirm the arm is physically centered, then `GetJointPositions`. If values are not ~0° (±15°), redo calibration homing at **true mid-travel** (wrist_flex not folded), save, arm DoCommand `reload_calibration`, then retry the motion test (enable torque first). Do not tell the user the module's limits are "wrong" or try to widen them — the arm has no joint-limit attributes.

### Center pose reads large joint angles (e.g. ~90°+ while facing forward)

Cause: `set_homing` was taken with that joint off-center, or `reload_calibration` was skipped so the arm still uses the old map / defaults.
Solution: Return to Step 5 and recalibrate with true mid-travel homing; after save + reload, retry Step 6.

### `reload_calibration` skipped after save

Cause: Older runs saved the file but the arm/gripper started before it existed (logs: failed to load calibration file) and never reloaded.
Solution: Always run arm `reload_calibration` after `save_calibration` (and after skip-existing if the file is already on disk), then continue to Step 6.

### Arm goes limp unexpectedly, or torque stays off after calibration

Cause: Expected after calibration — `start` disables torque and `reload_calibration` does **not** re-enable it. Also: explicit `set_torque` / `enable: false`, or the wrong UFactory payload (`enter_manual_mode`).
Solution: Before the motion smoke test, DoCommand `{"command": "set_torque", "enable": true}` on the SO-101 arm. Never use `enter_manual_mode` / `exit_manual_mode` in this setup.

### `call_machine_api` failed or part offline

Cause: The machine part is not connected, or the call returned an error.
Solution: Do not claim the call ran. Fix connectivity (`read_machine_status` / part online) and retry the same call alone.

---
name: assisted-setup-mujoco-sim
description: Guides users through building a simulated robot cell in MuJoCo on their own computer with the viam-labs:mujoco-sim module — a world, a simulated arm and gripper, and a camera they control like real hardware, at no cost — then verifies it and optionally adds a table, bin, and block to pick. Use when the user adds any viam-labs:mujoco-sim model, or mentions MuJoCo, mujoco-sim, "simulate a robot", "simulated arm", "sim cell", "try an arm without hardware", or "Launch skill assisted-setup-mujoco-sim". Not for Isaac Sim or cloud simulations (start_simulation), and not for a twin of a real machine.
metadata:
  author: viam-docs
  version: 0.1.0
  category: simulation
  tags: "simulation, mujoco, mujoco-sim, arm, gripper, camera, assisted-setup"
---

# MuJoCo Simulation Assisted Setup

Builds a simulated cell on the computer this machine's `viam-server` runs on: a MuJoCo world, a simulated arm and gripper, and an overview camera, then verifies them from the app and with one approved joint move. Optionally adds a pick workspace (table, bin, and a block). The simulated components use the same APIs as real hardware, so the user's code and the motion service work against them unchanged.

Model names, attributes, frame values, and DoCommands are in `references/` (checked against `viam-labs:mujoco-sim` 0.22.0). Load the reference each step names before you act.

## Rules

1. **Show your work.** After each step, tell the user what you saved: resource names, models, and frames.
2. **Drive it yourself; don't gate.** Do the config work in order without asking permission to advance. Pause only for the arm choice, the check before each motion (rule 8), and checks only the user can see.
3. **Config before questions.** Call `read_draft_config` first. Reuse an existing `viam-labs:mujoco-sim:world` and any simulated arm, gripper, or camera already there; never add a second world. Every simulated component names the world in its `world` attribute, so use the existing world's name.
4. **Never invent config.** Use only the models, attributes, and values in `references/`. For anything they don't cover, call `read_viam_docs` or `get_registry_item_information` for `viam-labs:mujoco-sim`; if neither answers, say so.
5. **Frames are a second call.** `add_machine_config_item` can't set a frame. After adding a component, set its frame with `update_machine_config_item` (`patch: {"frame": ...}`), following `configure-frame`.
6. **Units differ.** Frame translations and geometry are millimeters. Prop `position`/`size` and the camera's `target` are meters. Every value is a JSON number, never a quoted string.
7. **Sim obstacles use the module's model.** Tables, walls, and bins in this cell are `viam-labs:mujoco-sim:obstacle`, so MuJoCo simulates the same shape the planner avoids. Do **not** use `edit-obstacle` or `rdk:builtin:obstacle` here: a builtin obstacle is invisible to the simulation, so the arm passes through it.
8. **The user okays every motion.** Send arm, gripper, and world DoCommands with `call_machine_api`, alone in its response. It runs as soon as you call it, so before each call that moves the arm, the gripper, or a prop, call `confirm_and_continue` alone and send the call only after they Continue. If they Skip, do not send it; ask what they want to do instead. Never `MoveToPosition` on the arm; the module doesn't support it.
9. **You can't see camera images.** `call_machine_api` doesn't return images. The user checks what the camera shows; ask with `confirm_and_continue`.

## Instructions

Pin a `track_progress` checklist with Steps 1–6. Offer Step 7 only after Step 6 passes; if the user takes it, start a separate checklist for it.

### Step 1: Overview and platform

- **Teach**, in two sentences: what the cell is, and that MuJoCo runs on this machine's own CPU, so it costs nothing and needs no GPU.
- **Check** the platform: call `read_machine_metadata` and read `user_supplied_info` (os and platform). The module runs only on **macOS on Apple Silicon (darwin/arm64)** and **Linux on x86_64 (linux/amd64)**. If it's anything else, stop and say why. If the platform is missing, say you couldn't confirm it and continue.
- Call `read_draft_config` and note any `viam-labs:mujoco-sim` components already present. If `read_machine_config` doesn't have one of them, the user added it in the builder without saving it, and only the saved config runs: ask them with `confirm_and_continue` to save their changes in the builder, then read again. Skip the steps they already cover, and say which.

### Step 2: Add the world

Load `references/models-and-config.md`, section "World".

- **Do:** find the model with `search_configuration_blocks` (`mujoco-sim`), then `add_machine_config_item` the world (`item_type: "component"`, `api: "rdk:component:generic"`, model `viam-labs:mujoco-sim:world`, `module_id: "viam-labs:mujoco-sim"`), named `sim-world` unless the user named it. No attributes.

### Step 3: Add the arm and gripper

Same reference, sections "Arm" and "Gripper".

- **Ask** with `ask_user_question`, only if the config has no simulated arm: which arm and gripper. Options exactly: **UFactory Lite6 with its own gripper** (recommended), **UR5e with a Robotiq 2F-85**, **UR5e with a Robotiq ePick (suction)**.
- **Do:** add the arm with `asset` and `max_joint_deg_s: 30` from the reference, then set its frame (`parent: "world"`). Add the gripper with `mount` set to the arm's name (and `asset` for the UR5e pairings), then set its frame: parent is the arm, `translation.z` is that gripper's TCP from the reference table. Don't add a frame `geometry` to the gripper; it serves its own shape.
- **Teach** in one line each: `max_joint_deg_s` slows the arm so you can watch it; the gripper's `z` puts the motion planner's tool point at the fingertips.

### Step 4: Add the overview camera

Same reference, section "Overview camera".

- **Do:** add the camera named `scene-cam` with the reference's attributes and frame for the chosen arm.
- **Teach:** the frame's translation is in millimeters; `target`, the point it aims at, is in meters.

### Step 5: Wait for the first start

- **Teach:** on the first save, `viam-server` downloads the module and runs a first-run script that installs its Python environment, so it takes longer than later starts.
- Confirm with `read_machine_status` that the world, arm, gripper, and camera are ready, then call `read_machine_logs` (`filter: "mujoco"`, levels `error` and `warn`). Warnings that say `got stderr` during the first run are normal (see `references/troubleshooting.md`). For a real error, go to troubleshooting before continuing.

### Step 6: Verify the cell

- **User:** call `confirm_and_continue` with two actions: "On the CONTROL tab, turn on the `scene-cam` stream and see the arm standing on the floor", and "Open the 3D SCENE tab and see the arm at the origin with the gripper on its end". Use the user's resource names.
- **Do:** call `read_machine_api` `GetJointPositions` on the arm (`api: "rdk:component:arm"`). After the result, send `MoveToJointPositions` through `call_machine_api` with the same values except the first joint changed by 30 degrees (`request: {"positions": {"values": [...]}}`, degrees). Before you send it, call `confirm_and_continue` (rule 8) and tell them to watch the `scene-cam` stream: the arm turns about its base.
- **Check:** if the move succeeded and the user saw it, the simulation responds to the same arm API as real hardware. Say so.
- **Fix:** any failure → `references/troubleshooting.md`. If no entry matches, read the logs and report what you see; don't guess a cause.

Then offer Step 7 in one sentence. If the user declines, end.

### Step 7 (optional): Add a pick workspace

Load `references/models-and-config.md`, section "Pick workspace", and `references/docommands.md`.

- **Do:** add the obstacles for the chosen arm and set their frames (Lite6: a bin; UR5e: a table and a bin), add the block as a prop in the world's `props`, and add the `world-state` service so the block shows in the 3D scene. Use the reference's layout for that arm. Then confirm with `read_machine_status` that the obstacles and `world-state` are ready, and that the world is ready with a last update after the change.
- **Teach:** the planner avoids the obstacles but doesn't see props, so code that moves near the block must pass it to the motion service as an obstacle.
- **Check:** `confirm_and_continue`: "See the bin and the red block in the `scene-cam` stream" (and the table, for the UR5e), then "See the block in the 3D SCENE tab".
- To move the block or put everything back, use the world's `set_prop_pose` and `reset` DoCommands from `references/docommands.md`, through `call_machine_api`.

End by naming what's in the cell. Mention the motion service as a next step only if the user asks what to do next.

## Troubleshooting

Load `references/troubleshooting.md` for any error, missing image, or move that fails.

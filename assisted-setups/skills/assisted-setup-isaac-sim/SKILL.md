---
name: assisted-setup-isaac-sim
description: Guides users through building a simulated robot cell in NVIDIA Isaac Sim with the viam-labs:isaac-sim module, either on a Viam cloud GPU (billed per minute) or on their own RTX Linux computer — a world, a simulated arm, and a camera they control like real hardware — then verifies it and optionally adds a block to pick. Use when the user adds any viam-labs:isaac-sim model, or mentions Isaac Sim, Isaac, "cloud simulation", "GPU simulation", "realistic rendering", "simulate in the cloud", or "Launch skill assisted-setup-isaac-sim". Not for a free simulation on the user's own Mac or Linux computer without an NVIDIA GPU (that's MuJoCo, assisted-setup-mujoco-sim), and not for a twin of a real machine.
metadata:
  author: viam-docs
  version: 0.1.0
  category: simulation
  tags: "simulation, isaac-sim, isaac, arm, camera, cloud, gpu, assisted-setup"
---

# Isaac Sim Assisted Setup

Builds a simulated cell in NVIDIA Isaac Sim: a world, a simulated arm, and an overview camera, then verifies them from the app and with one approved joint move. Optionally adds a block and a pad for picking. The simulated components use the same APIs as real hardware, so the user's code and the motion service work against them unchanged.

Isaac Sim runs in one of two places, and the steps differ:

- **Cloud:** Viam starts a GPU container that runs `viam-server` as this machine's part, from its **saved** config. It is billed per minute while it runs, until the user stops it or it sits an hour with no movement.
- **Own GPU:** the module runs on the user's Ubuntu computer with an RTX GPU and installs Isaac Sim on its first run. No extra cost.

Model names, attributes, frame values, and DoCommands are in `references/` (checked against `viam-labs:isaac-sim` v0.0.5). Load the reference each step names before you act.

## Rules

1. **Show your work.** After each step, tell the user what you saved: resource names, models, and frames.
2. **Drive it yourself; don't gate.** Do the config work in order without asking permission to advance. Pause only for the questions this skill asks, the check before each motion (Rule 9), and checks only the user can see.
3. **Never spend the user's money on your own.** Call `start_simulation` only after the user said yes to starting it in this conversation, in a response by itself. Never claim a simulation started, stopped, or is running without the tool result that says so. Before any step that restarts the module in the cloud, say that Isaac Sim takes minutes to start again and those minutes are billed.
4. **Config before questions.** Call `read_draft_config` first. Reuse an existing `viam-labs:isaac-sim:world` and any simulated arm or camera already there; never add a second world. Every simulated component names the world in its `world` attribute, so use the existing world's name.
5. **Never invent config.** Use only the models, attributes, and values in `references/`. For anything they don't cover, call `read_viam_docs` or `get_registry_item_information` for `viam-labs:isaac-sim`; if neither answers, say so.
6. **Frames are a second call.** `add_machine_config_item` can't set a frame. After adding a component, set its frame with `update_machine_config_item` (`patch: {"frame": ...}`), following `configure-frame`.
7. **Units differ.** Frame translations are millimeters. Prop `position`/`size` and the camera's `target` are meters. Every value is a JSON number, never a quoted string.
8. **Spawn changes need a module restart.** Isaac Sim can't rebuild its scene while it runs. A new component spawns when it's saved, but changes to the world (including props) and to how an existing component spawns (its frame, `asset`, camera `width`/`height`) apply only after the user restarts the module. You can't restart it; the user does, from the module's **...** menu on the CONFIGURE tab.
9. **The user okays every motion.** `call_machine_api` runs as soon as you call it, so before each call that moves something, call `confirm_and_continue` alone with the check for that move, and send it only after they Continue. If they Skip, don't send it. Run arm, gripper, and world DoCommands with `call_machine_api`, alone in its response; reads such as `GetJointPositions` go to `read_machine_api`. Never `MoveToPosition` on the arm; the module doesn't support it.
10. **You can't see camera images.** `call_machine_api` doesn't return images. The user checks what the camera shows; ask with `confirm_and_continue`.

## Instructions

Pin a `track_progress` checklist with Steps 1–6. Offer Step 7 only after Step 6 passes; if the user takes it, start a separate checklist for it.

### Step 1: Overview, where it runs, and prerequisites

- **Teach**, in two sentences: what the cell is, and that Isaac Sim gives realistic RTX rendering but needs an NVIDIA GPU, so it runs either on a Viam cloud GPU (billed per minute) or on the user's own RTX computer.
- Call `read_draft_config` and note any `viam-labs:isaac-sim` components already present. If `read_machine_config` doesn't have one of them, the user added it in the builder without saving it, and only the saved config runs: ask them with `confirm_and_continue` to save their changes in the builder, then read again. Skip the steps they cover, and say which.
- Call `read_simulation`. If a simulation is starting or running for this machine, the user is on the **cloud** path; say so and skip the question below. If the tool says simulation environments aren't available or enabled for this organization, the cloud path isn't open to them: say so once and don't retry.
- **Ask** with `ask_user_question`, unless the answer is already known: where to run it. Options exactly: **Viam cloud GPU (billed per minute)**, **My own NVIDIA RTX computer**. If the user has neither, tell them MuJoCo runs free on a Mac or Linux computer without a GPU, and offer `retrieve_skill` `assisted-setup-mujoco-sim` if it's available.
- **Own GPU only, Check:** call `read_machine_metadata` and read `user_supplied_info`. The module runs only on **Linux on x86_64 (linux/amd64)**. If it's anything else, stop and say why. Then list the requirements from `references/platform.md` and ask with `confirm_and_continue` that the computer meets them; you can't check the GPU, driver, or RAM yourself.

### Step 2: Add the module

Load `references/platform.md`.

- **Cloud:** nothing to do here; the module is added with the world in Step 3.
- **Own GPU:** `add_machine_config_item` with `item_type: "registry_module"`, `module_id: "viam-labs:isaac-sim"`. Then `update_machine_config_item` the module entry with `{"first_run_timeout": "2h0m0s"}`.
  - **Teach:** the first run installs system libraries, an NVIDIA driver if none is present, and Isaac Sim itself, a download of over 10 GB. It can take over an hour.
  - Call `read_machine_logs` (`filter: "isaac"`) when the user says it's done or asks. If the first run installed an NVIDIA driver, the user must reboot the computer before Step 3; tell them, and continue only when they say it's back online (check with `read_part_status`).

### Step 3: Add the world and the arm

Load `references/models-and-config.md`, sections "World" and "Arm".

- **Do:** find the models with `search_configuration_blocks` (`isaac-sim`), then `add_machine_config_item` the world (`item_type: "component"`, `api: "rdk:component:generic"`, model `viam-labs:isaac-sim:world`, `module_id: "viam-labs:isaac-sim"`), named `sim-world` unless the user named it, with `{"headless": true}`.
- **Ask** with `ask_user_question`, only if the config has no simulated arm: which arm. Options exactly: **Universal Robots UR20** (recommended), **UFactory Lite6 with its gripper**. Say in the question that the Lite6 needs Isaac Sim 5.0 or newer.
- **Do:** add the arm, then set its frame (`parent: "world"`). For the Lite6, also add its gripper and set its frame from the reference's "Lite6 gripper" section.

### Step 4: Add the overview camera

Same reference, section "Overview camera".

- **Do:** add the camera named `scene-cam` with the reference's attributes and frame for the chosen arm.
- **Teach:** the frame's translation is in millimeters; `target`, the point it aims at, is in meters.

### Step 5: Start and wait for Isaac Sim

- **Cloud, if no simulation is running:** the cloud container runs only the saved config. **Ask** with `ask_user_question`: "Start the cloud simulation now? It's billed per minute until you stop it or it sits idle for an hour." Options: **Start it**, **Not now**. Only on **Start it**, call `start_simulation` in a response by itself. **Teach:** a GPU is usually ready in a few minutes but can take up to an hour when many simulations start at once, and Viam emails the user when a slow one is up. Check progress with `read_simulation` and `read_part_status` when the user asks or returns; don't poll in a loop.
- **Cloud, if a simulation is already running:** saving applies new components, but this skill's world and arm change how the scene spawns. Tell the user to restart the module (Rule 8) and that the restart is billed time.
- **Both:** once the part is online, call `read_machine_logs` (`filter: "isaac"`). Isaac Sim's first boot takes minutes. Look for `booting isaac sim`, then `isaac sim world ready`; until the second line, the arm and camera aren't ready and their cards may show errors. For a real error, go to `references/troubleshooting.md`.

### Step 6: Verify the cell

- **User:** call `confirm_and_continue` with one action: "On the CONTROL tab, open the `scene-cam` card and see the arm on the ground plane". Use the user's resource names.
- **Do:** call `read_machine_api` `GetJointPositions` on the arm (`api: "rdk:component:arm"`). After the result, `call_machine_api` `MoveToJointPositions` with the same values except the first joint changed by 45 degrees (`request: {"positions": {"values": [...]}}`, degrees). Before you send it, with `confirm_and_continue` (Rule 9), tell them to watch the `scene-cam` stream: the arm turns about its base.
- **Check:** if the move succeeded and the user saw it, the simulation responds to the same arm API as real hardware. Say so.
- **Fix:** any failure → `references/troubleshooting.md`. If no entry matches, read the logs and report what you see; don't guess a cause.

Then offer Step 7 in one sentence if the arm is the Lite6. **Cloud:** remind the user the simulation bills until they stop it (the **Stop sim** button on the machine's page) or it sits idle for an hour, and offer to stop it with `ask_user_question` (**Stop it**, **Keep it running**). Only on **Stop it**, call `stop_simulation` in a response by itself. If the user declines Step 7, end.

### Step 7 (optional, Lite6 only): Add a block to pick

Load `references/models-and-config.md`, section "Pick workspace", and `references/docommands.md`.

- **Do:** patch the world's `props` with the block and the pad, and add the `world_state_store` service so props show in the 3D scene. Confirm with `read_machine_status` that `world_state_store` is ready and the world is ready with a last update after the change.
- **User:** props spawn only when the world starts, so the user restarts the module (Rule 8; billed time in the cloud). Wait for `isaac sim world ready` in the logs again.
- **Do:** the block spawns parked out of reach. After a `confirm_and_continue` check (Rule 9), send the world's `set_prop_pose` DoCommand from `references/docommands.md` to place it in front of the arm.
- **Teach:** props are simulator objects the motion planner doesn't see, so code that moves near the block must pass it to the motion service as an obstacle.
- **Check:** `confirm_and_continue`: "See the red block and the blue pad in the `scene-cam` stream", then "See them in the 3D SCENE tab".

End by naming what's in the cell. **Cloud:** remind the user again that it bills until stopped. Mention the motion service as a next step only if the user asks what to do next.

## Troubleshooting

Load `references/troubleshooting.md` for any error, a simulation that doesn't start, a missing image, or a move that fails.

---
name: isaac-sim-module
description: Simulate a Viam machine in Isaac Sim or MuJoCo. Helps choose the simulator, gives tips for the viam-labs:isaac-sim module (https://github.com/viam-modules/viam-isaac-sim) in Viam's hosted simulation, and builds a working simulated robot cell with the viam-labs:mujoco-sim MuJoCo module from a plain-language description ("a UR5e picks blocks into a bin behind a wall"), run on this computer or in Viam's hosted MuJoCo (CPU) simulation. Use when the user wants to simulate, prototype or try out a robot arm, gripper, conveyor, gantry or mobile base cell with Viam, or wants a sim twin of an existing Viam machine to test its code.
---

# Simulate a Viam machine: Isaac Sim or MuJoCo

Viam has two simulator modules. Both give a machine simulated arms, grippers, cameras and a world, behind the same Viam APIs as real hardware.

## Choose the simulator

| | Isaac Sim | MuJoCo |
|---|---|---|
| Module | `viam-labs:isaac-sim` | `viam-labs:mujoco-sim` |
| Where it runs | Viam's hosted simulation, on a GPU: `start_simulation` with `hardware: "gpu"`. It is billed while it runs | On a CPU: the user's computer, with `viam-server`, or Viam's hosted simulation, `start_simulation` with `hardware: "cpu"`, billed while it runs |
| Needs on this computer | nothing | the `viam` CLI, `uv` and `git`, and `viam-server` unless the cell runs in the hosted simulation |
| This skill gives you | tips for the module: the section below | a build flow with scripts: `references/mujoco-cell.md` |
| Goes with | `workcell-design` and `episode-capture`, for policy-training data | a scripted pick and place, custom assets, and a twin of a real machine |

- The user named a simulator, or the machine's config already has one of the two modules: use that one.
- The user wants policy-training episodes: use Isaac Sim, which this plugin's other skills are written for.
- The user wants a twin of a real machine, or wants the simulation on their own computer with nothing billed: use MuJoCo.
- Otherwise ask. Say what each costs the user: hosted GPU time for Isaac Sim, or for MuJoCo a local install or hosted CPU time.

Then follow that simulator's part only. Don't put both modules on one part.

## MuJoCo

Read `references/mujoco-cell.md` (in this skill's directory) and follow it from its step 1. It builds the cell, runs `viam-server` on this computer or starts the cell in Viam's hosted simulation, runs and checks a task, and iterates until it works. Its scripts are in `scripts/`.

## Isaac Sim

### Architecture

the module ships several component modules like arms and camera, and also a central :world model that has settings that apply to the sim generally.

### Populating a scene

you can define primitives and embedded USDs in the :sim:world model's attribute config.

when you add an object, use the get image API to read a few of the available cameras and inspect yourself to make sure the scene looks correct. it's okay to do a few turns of interactive improvement

if you're debugging reachability, offer to the user to run through target locations while they watch the camera.

### Framesystem

Most components (cameras, arms, etc) respect the viam framesystem; not all do. If you run into trouble positioning something with the framesystem, look for config attrs on the specific model.

### Viam UI 3d viewer

The 3d scene tab in the viam UI is useful for the user to understand x/y/z plus-minus relationships; if they're confused about axes, tell them to look there.

### When to reset

some state can be refreshed without a module restart, e.g. you can move camera framesystems.

### Caching and startup slowness

isaac can be slow on first start or after some scene modifications because it needs to rebuild shader state. this happens in sim world steps, not immediately on boot. look for isaac-sim:world model reconfiguring for multiple minutes. restarting the module should be quick because these things are cached. if restarts are slow as well, your cache location may be getting deleted. note it is sometimes in the venv.

### Starting the simulation

isaac needs a gpu, so pass `hardware: "gpu"`. without `hardware`, `start_simulation` restarts a part on what it last ran on, which is a gpu only on a first start or after a gpu run. `hardware: "cpu"` is for mujoco and other cpu simulators. nothing stops a cpu start for a part that uses this module, but the module and its resources won't start there. so read the part's config before you start a simulation: if it uses `viam-labs:isaac-sim`, start on gpu, or tell the user what won't run and let them choose.

### Keeping the simulation running

a simulation is billed per minute while it runs, but don't call `stop_simulation` to save money while the sim is being set up. stopping it mid-setup interrupts the user's work, and starting it again takes a few minutes before the part is back online. it already stops on its own when it sits idle. only stop it when the user explicitly asks.

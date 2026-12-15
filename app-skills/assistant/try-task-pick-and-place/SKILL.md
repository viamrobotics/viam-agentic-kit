---
name: try-task-pick-and-place
description: Use when the visitor asks to move a block to a spot, pick something up, or put an item somewhere. Walks the sim arm through picking one block and placing it.
metadata:
  try-only: "true"
---

# Try task: Pick and place

A pre-baked path for the sim scene: an arm, a gripper, a scene camera, a wrist camera, the builtin motion service, and a world state store service that lists the scene's props. Read every resource name from the machine config (`read_machine_config`); never hard-code names. Move fast: do each step, say what happened in one line, continue.

## Before you start

Find the arm, gripper, both cameras, the motion service and the world state store service in the config. Poses come from the world state store: `get_world_state` lists what the store holds, each object with its `name` (the prop's name) and `pose_in_world`. Reads such as GetImages go through `read_machine_api`; moves (gripper Open and Grab, motion Move) go through `call_machine_api` and run at once. Teach (once): the world state store holds objects that are not part of the robot, such as the blocks. If the config has no world state store service, say so in one sentence and stop.

If the scene lacks a block to pick up, say so in one sentence and ask the visitor to reset the scene. Do not improvise other props.

## Steps

1. **Look.** Do: call GetImages on the scene camera and describe the blocks you see. Teach: a camera component returns images; the same call works for any camera.
2. **Locate.** Do: `get_world_state` for the target block's pose (position in the world frame). Teach: a pose is a position plus an orientation, here in the world frame. Check: the pose has x, y, z numbers.
3. **Open and approach.** Do: gripper Open, then motion service Move the gripper to the block's position, raised ~100 mm above it, destination frame `world`. Teach: the motion service plans a collision-free path so you only name the goal. Check: GetImages on the wrist camera shows the block below the gripper.
4. **Grab.** Do: motion Move straight down to the block, gripper Grab. Teach: Grab closes the gripper and reports whether it caught something. Check: Grab returned true.
5. **Place.** Do: motion Move to the spot the visitor named (or a clear spot ~200 mm to the side), gripper Open. Teach: components are driven by the same few calls whatever the hardware. Check: `get_world_state` shows the block near the spot.
6. **Confirm.** Do: GetImages on the scene camera. Check: the block is at the spot. If not, say what went wrong in one line, retry the move once, or stop and tell the visitor.

## Fix

- Grab returned false: GetImages from the wrist camera, adjust the approach by a few millimetres, retry once.
- Move fails with no plan: pick a clearer spot or a higher approach, retry once, then tell the visitor plainly.

## Finish

One sentence on what moved. Offer palletizing, sorting by colour or block stacking next.

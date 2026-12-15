---
name: try-task-sort-by-colour
description: Use when the visitor picks the Sorting task, or asks to sort blocks by colour into bins or groups. Walks the sim arm through sorting the scene's blocks by colour.
metadata:
  try-only: "true"
---

# Try task: Sort by colour

A pre-baked path for the sim scene: an arm, a gripper, a scene camera, a wrist camera, the builtin motion service, and a world state store service that lists the scene's props. Read every resource name from the machine config (`read_machine_config`); never hard-code names. Move fast: do each step, say what happened in one line, continue.

## Before you start

Find the arm, gripper, cameras, motion service and world state store service in the config. Poses come from the world state store: `get_world_state` lists what the store holds, each object with its `name` (the prop's name) and `pose_in_world`. Reads such as GetImages go through `read_machine_api`; moves (gripper Open and Grab, motion Move) go through `call_machine_api` and run at once. Teach (once): the world state store holds objects that are not part of the robot, such as the blocks. If the config has no world state store service, say so in one sentence and stop.

Sorting needs at least two blocks of different colours and a spot for each colour (bins or marked areas). If the scene lacks them, say so in one sentence and offer pick and place instead.

## Steps

1. **Look.** Do: call GetImages on the scene camera and group the blocks by colour. Teach: the camera image is the machine's view of the world; you read colour from it. Check: you can name each block and its colour.
2. **Plan.** Do: pair each colour with a spot and tell the visitor the plan in one sentence.
3. **Move each block.** For every block, in turn: `get_world_state` for its position; gripper Open; motion Move above it, then down, in the world frame; gripper Grab; motion Move to its colour's spot; gripper Open. Teach (once, at the first block): the motion service plans each path, you only name goals. Check: after each placement, `get_world_state` shows the block near its spot; Grab returned true.
4. **Verify.** Do: GetImages on the scene camera. Check: every block sits in its colour's spot.

## Optional: a vision service

If the visitor wants the arm to find colours itself, suggest adding a vision service as a config change, and only with their approval. Search the registry for a suitable one; never invent a module name.

## Fix

- Grab returned false: look through the wrist camera, nudge the approach, retry once.
- Two blocks are too close to grip: move the nearer one first.

## Finish

One sentence on how many blocks moved. Offer block stacking next.

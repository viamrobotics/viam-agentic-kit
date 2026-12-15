---
name: try-task-stack-blocks
description: Use when the visitor picks the Block stacking task, or asks to stack, tower, or pile blocks. Walks the sim arm through stacking the scene's blocks.
metadata:
  try-only: "true"
---

# Try task: Stack blocks

A pre-baked path for the sim scene: an arm, a gripper, a scene camera, a wrist camera, the builtin motion service, and a world state store service that lists the scene's props. Read every resource name from the machine config (`read_machine_config`); never hard-code names. Move fast: do each step, say what happened in one line, continue.

## Before you start

Find the arm, gripper, cameras, motion service and world state store service in the config. Poses come from the world state store: `get_world_state` lists what the store holds, each object with its `name` (the prop's name) and `pose_in_world`. Reads such as GetImages go through `read_machine_api`; moves (gripper Open and Grab, motion Move) go through `call_machine_api` and run at once. Teach (once): the world state store holds objects that are not part of the robot, such as the blocks. If the config has no world state store service, say so in one sentence and stop.

Stacking needs at least two blocks. If the scene has only one, say so in one sentence and offer pick and place instead.

## Steps

1. **Look.** Do: GetImages on the scene camera. Teach: the scene camera gives the overview; the wrist camera gives the gripper's close-up view. Check: you can count the blocks.
2. **Choose the base.** Do: pick the block closest to the arm as the base; its pose is the tower position.
3. **Stack each block.** For every other block: gripper Open; motion Move above it, then down, in the world frame; gripper Grab; motion Move above the tower, then lower until it sits on top (z = tower top + half a block height); gripper Open. Teach (once): the world frame is one shared coordinate system, so stacking is just choosing goals in it. Check: Grab returned true; GetImages on the wrist camera shows the block resting on the tower.
4. **Verify.** Do: `get_world_state` for the top block's pose. Check: its x and y match the base within a couple of millimetres. If not, say what went wrong in one line, retry the move once, or stop and tell the visitor.

## Fix

- Tower leans or a block slips: Open the gripper, re-grab, and lower more slowly, once.
- Move fails with no plan: approach from higher above, retry once, then tell the visitor plainly.

## Finish

One sentence on the tower's height. Offer sorting by colour next.

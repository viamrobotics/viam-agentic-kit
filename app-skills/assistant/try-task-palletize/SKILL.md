---
name: try-task-palletize
description: Use when the visitor picks the Palletize task, or asks to palletize, pack, or lay blocks out in a grid or layers. Walks the sim arm through filling a 2x2 pallet, then a second layer.
metadata:
  try-only: "true"
---

# Try task: Palletize

A pre-baked path for the sim scene: an arm, a gripper, a scene camera, a wrist camera, the builtin motion service, and a world state store service that lists the scene's props. Read every resource name from the machine config (`read_machine_config`); never hard-code names. Move fast: do each step, say what happened in one line, continue.

## Before you start

Find the arm, gripper, cameras, motion service and world state store service in the config. Poses come from the world state store: `get_world_state` lists what the store holds, each object with its `name` (the prop's name) and `pose_in_world`. Reads such as GetImages go through `read_machine_api`; moves (gripper Open and Grab, motion Move) go through `call_machine_api` and run at once. Teach (once): the world state store holds objects that are not part of the robot, such as the blocks. If the config has no world state store service, say so in one sentence and stop.

A full layer needs four blocks, and two layers need eight. With fewer than four, say so in one sentence and offer block stacking instead. With four to seven, build one layer and say so.

## Steps

1. **Look.** Do: GetImages on the scene camera, and `get_world_state` for every block's pose. Teach: the scene camera gives the overview; the world state store gives exact poses. Check: you can count the blocks.
2. **Lay out the pallet.** Do: choose a clear spot on the table away from the blocks as slot 0. Slots sit in a 2x2 grid 45 mm apart in x and y; each layer sits one block height (about 31 mm) above the last. Teach (once): a palletizer is a loop over slot poses computed in the world frame, so the arm only needs goals, not paths.
3. **Fill each slot.** For each block, nearest the arm first, into the next empty slot: gripper Open; motion Move above the block, then down, in the world frame; gripper Grab; motion Move above the slot, then lower until the block sits on the pallet or the layer below (z = slot surface + half a block height); gripper Open. Check: Grab returned true; `get_world_state` shows the block within a few millimetres of its slot.
4. **Second layer.** Do: once the first four slots are full, repeat step 3 one layer up. Teach: the same slot loop with a z offset gives every layer.
5. **Confirm.** Do: GetImages on the scene camera. Check: the grid is square and no block leans. If not, say what went wrong in one line, retry the move once, or stop and tell the visitor.

## Fix

- Grab returned false: GetImages from the wrist camera, adjust the approach by a few millimetres, retry once.
- A placed block knocks its neighbour: widen the grid pitch a few millimetres and lower more slowly, once.
- Move fails with no plan: approach from higher above, or move the pallet to a clearer spot, retry once, then tell the visitor plainly.

## Finish

One sentence on how many slots and layers are filled. Offer the palletize starter module next, so the visitor can run the same loop as code and change the grid.

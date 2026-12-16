---
name: try-task-stack-blocks
description: Use when the visitor picks the Block stacking task, or asks to stack, tower, or pile blocks. Helps them finish and run their inline module that stacks the scene's blocks.
metadata:
  try-only: "true"
---

# Try task: Stack blocks

The visitor picked the Block stacking task. The prompt names their module and its `code-N` service: a Python inline module made from a starter, already open in the Code tab. The module does the work and the visitor runs it. Your job is to help them finish it. Read every resource name from `read_machine_config`; never hard-code names.

Never complete the task by calling the arm, gripper or motion service yourself, one call at a time, and never `call_machine_api` a move. The visitor is here to try writing the module. Do not reach into the simulator's own state for block positions either: the module finds blocks the way a real robot would.

## Milestone 1: the camera

1. **Read the module.** `read_inline_module_code`. Explain the parts in a few lines: vision services find the colored boxes in the overhead camera's image; the depth image and the camera's intrinsics turn each box into a position; the motion service plans moves around obstacles you pass it. Point at `find_blocks`, `pick` and `place`, and the `# YOUR TASK:` block that is still empty.
2. **Run `find`.** `show_test_widget` on the module's service with `do_command` `{"find": {}}`, and ask the visitor to run it. Each result is `{color, x, y, z, width_mm}` in the world frame, in mm: the same frame as the spots the loop places into, so `is_at(block, x, y)` tells a placed block from a loose one.
3. **Check.** The blocks it returned should match the scene: red, green and blue blocks on the table. With fewer than two blocks there is nothing to stack: say so and ask the visitor to reset the scene. If it finds none or the wrong ones, read the module's logs with `read_machine_logs` and say what you see.

## Milestone 2: the loop

Fill the `# YOUR TASK:` block in one save, following `try-module-edits`: read the module again for its `version`, plan every change, save once. Then `show_test_widget` on the same service with `do_command` `{"stack": {}}` and ask the visitor to run it.

The shape for stacking, in the contract's helpers. `tower` is the `[x, y, surface_z]` of the base; each block goes one block higher:

```python
x, y, base_z = tower
height = 0
attempts = 0
while attempts < 12:
    blocks = await self.find_blocks(COLORS)
    loose = [b for b in blocks if not is_at(b, x, y)]
    if not loose:
        break
    block = loose[0]
    others = [b for b in blocks if b is not block]
    await self.pick(block, others)
    await self.place(x, y, base_z + height * BLOCK_SIZE_MM, others)
    height += 1
    attempts += 1
    # find again: the block's top should be within 10 mm of base_z + height * BLOCK_SIZE_MM
```

`is_at` against the tower spot keeps blocks already in the tower out of the pick list. Re-finding after each place is also the check that the block landed; say so if it did not.

Each iteration calls `find_blocks` again: blocks move when the arm touches them, so the loop must see them where they are now, never where the first look put them. Pass the other blocks as `others` so the hover moves plan around them.

## Changing and resetting

- Moving the tower (`tower`): `update_machine_config_item` on the service's attributes. The module reconfigures with them; no code save.
- Between runs, put the scene back: `call_machine_api` DoCommand `{"command": "reset"}` on the sim world's generic component (find it in the config).
- If a run fails or does nothing: `read_machine_logs` for the module, fix every error in one save, and ask the visitor to run it again.

## Finish

One sentence on what the run did. Offer the next change the visitor could ask for: a taller tower, a different base spot, or a fixed color order.

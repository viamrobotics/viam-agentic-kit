---
name: try-task-sort-by-color
description: Use when the visitor picks the Sorting task, or asks to sort blocks by color into bins or groups. Helps them finish and run their inline module that sorts the scene's blocks by color.
metadata:
  try-only: "true"
---

# Try task: Sort by color

The visitor picked the Sorting task. The prompt names their module and its `code-N` service: a Python inline module made from a starter, already open in the Code tab. The module does the work and the visitor runs it. Your job is to help them finish it. Read every resource name from `read_machine_config`; never hard-code names.

Never complete the task by calling the arm, gripper or motion service yourself, one call at a time, and never `call_machine_api` a move. The visitor is here to try writing the module. Do not reach into the simulator's own state for block positions either: the module finds blocks the way a real robot would.

## Milestone 1: the camera

1. **Read the module.** `read_inline_module_code`. Explain the parts in a few lines: vision services find the colored boxes in the overhead camera's image; the depth image and the camera's intrinsics turn each box into a position; the motion service plans moves around obstacles you pass it. Point at `find_blocks`, `pick` and `place`, and the `# YOUR TASK:` block that is still empty.
2. **Run `find`.** `show_test_widget` on the module's service with `do_command` `{"find": {}}`, and ask the visitor to run it. Each result is `{color, x, y, z, width_mm}` in the world frame, in mm: the same frame as the spots the loop places into, so `is_at(block, x, y)` tells a placed block from a loose one.
3. **Check.** The blocks it returned should match the scene: red, green and blue blocks on the table. Skip anything the module reports wider than a block: the bins share the colors. If it finds none or the wrong ones, read the module's logs with `read_machine_logs` and say what you see.

## Milestone 2: the loop

Fill the `# YOUR TASK:` block in one save, following `try-module-edits`: read the module again for its `version`, plan every change, save once. Then `show_test_widget` on the same service with `do_command` `{"sort": {}}` and ask the visitor to run it.

The shape for sorting, in the contract's helpers. `bins` maps each color to an `[x, y, surface_z]` spot; a color with no bin is skipped and left where it is:

```python
attempts = 0
while attempts < 3 * len(bins) * 4:
    blocks = await self.find_blocks(list(bins))
    todo = [b for b in blocks if b.color in bins and not is_at(b, bins[b.color][0], bins[b.color][1])]
    if not todo:
        break
    block = todo[0]
    others = [b for b in blocks if b is not block]
    x, y, surface_z = bins[block.color]
    await self.pick(block, others)
    await self.place(x, y, surface_z, others)
    attempts += 1
```

`is_at` against the block's bin spot skips blocks already sorted. A block resting on its same-colored bin can also merge with the bin's blob and drop out of `find`: that is fine, it is sorted either way. The attempts count stops a loop whose block keeps coming back.

Each iteration calls `find_blocks` again: blocks move when the arm touches them, so the loop must see them where they are now, never where the first look put them. Pass the other blocks as `others` so the hover moves plan around them.

## Changing and resetting

- Moving a bin or adding a color (`bins`): `update_machine_config_item` on the service's attributes. The module reconfigures with them; no code save.
- Between runs, put the scene back: `call_machine_api` DoCommand `{"command": "reset"}` on the sim world's generic component (find it in the config).
- If a run fails or does nothing: `read_machine_logs` for the module, fix every error in one save, and ask the visitor to run it again.

## Finish

One sentence on what the run did. Offer the next change the visitor could ask for: another color with its own bin, a bin in a new spot, or sorting only some colors.

---
name: try-task-line-up
description: Use when the visitor picks the Line up task, or asks to line up, lay out, or put blocks in a row. Helps them finish and run their inline module that picks the four blocks out of the bin and sets them in a row on the shelf.
metadata:
  try-only: "true"
---

# Try task: Line up the blocks

The visitor picked the Line up task. The prompt names their module and its `code-N` service: a Python inline module made from a starter, already open in the Code tab. The module does the work and the visitor runs it. Your job is to help them finish it. Read every resource name from `read_machine_config`; never hard-code names.

Never complete the task by calling the arm, gripper or motion service yourself, one call at a time, and never `call_machine_api` a move. The visitor is here to try writing the module. Do not reach into the simulator's own state for block positions either: the module finds blocks the way a real robot would.

## Milestone 1: the camera

1. **Read the module.** `read_inline_module_code`. Explain the parts in a few lines: vision services find the colored boxes in the overhead camera's image; the depth image and the camera's intrinsics turn each box into a position; the motion service plans moves around obstacles you pass it. Point at `find_blocks`, `pick` and `place`, and the `# YOUR TASK:` block that is still empty.
2. **Run `find`.** `show_test_widget` on the module's service with `do_command` `{"find": {}}`, and ask the visitor to run it. Each result is `{color, x, y, z, width_mm}` in the world frame, in mm: the same frame as the spots the loop places into, so `is_at(block, x, y)` tells a placed block from a loose one.
3. **Check.** The blocks it returned should match the scene: a red, a green, a blue and a yellow block in the bin. If it finds none or the wrong ones, read the module's logs with `read_machine_logs` and say what you see.

## Milestone 2: the loop

Fill the `# YOUR TASK:` block in one save, following `try-module-edits`: read the module again for its `version`, plan every change, save once. Then `show_test_widget` on the same service with `do_command` `{"line_up": {}}` and ask the visitor to run it.

The shape for lining up, in the contract's helpers. The four spots sit `slot_spacing_mm` apart along y on the shelf, centered on the `shelf` attribute `[x, y, surface z]`; spot `i` is at `(shelf_x, shelf_y + (1.5 - i) * spacing)`:

```python
spots = [(shelf_x, shelf_y + (1.5 - i) * spacing) for i in range(4)]
for x, y in spots:
    blocks = await self.find_blocks(COLORS)
    loose = [b for b in blocks if not any(is_at(b, sx, sy) for sx, sy in spots)]
    if not loose:
        break
    block = loose[0]
    others = [b for b in blocks if b is not block]
    await self.pick(block, others)
    await self.place(x, y, shelf_z, others)
```

`is_at` skips blocks already on a spot, so the loop never re-picks its own work.

Each iteration calls `find_blocks` again: blocks move when the arm touches them, so the loop must see them where they are now, never where the first look put them. Pass the other blocks as `others` so the hover moves plan around them.

## Changing and resetting

- Moving the row or spacing it out (`shelf`, `slot_spacing_mm`): `update_machine_config_item` on the service's attributes. The module reconfigures with them; no code save.
- With the defaults (`shelf` = 420, -205, 120; `slot_spacing_mm` 70) the shelf spots are x 420 and y -100, -170, -240, -310, at surface z 120. Check a run against these with `find`.
- Between runs, put the scene back: `call_machine_api` DoCommand `{"command": "reset"}` on the sim world's generic component (find it in the config). The world reads only the `command` key.
- If a run fails or does nothing: `read_machine_logs` for the module, fix every error in one save, and ask the visitor to run it again.

## Finish

One sentence on what the run did. Offer the next change the visitor could ask for: a wider spacing, a fixed color order, or a second row on the shelf.

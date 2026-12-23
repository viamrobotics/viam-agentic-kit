---
name: try-task-palletize
description: Use when the visitor picks the Palletize task, or asks to palletize, pack, or lay blocks out in a grid or layers. Helps them finish and run their inline module that fills a 2x2 pallet, then a second layer.
metadata:
  try-only: "true"
---

# Try task: Palletize

The visitor picked the Palletize task. The prompt names their module and its `code-N` service: a Python inline module made from a starter, already open in the Code tab. The module does the work and the visitor runs it. Your job is to help them finish it. Read every resource name from `read_machine_config`; never hard-code names.

Never complete the task by calling the arm, gripper or motion service yourself, one call at a time, and never `call_machine_api` a move. The visitor is here to try writing the module. Do not reach into the simulator's own state for block positions either: the module finds blocks the way a real robot would.

## Milestone 1: the camera

1. **Read the module.** `read_inline_module_code`. Explain the parts in a few lines: vision services find the colored boxes in the overhead camera's image; the depth image and the camera's intrinsics turn each box into a position; the motion service plans moves around obstacles you pass it. Point at `find_blocks`, `pick` and `place`, and the `# YOUR TASK:` block that is still empty.
2. **Run `find`.** `show_test_widget` on the module's service with `do_command` `{"find": {}}`, and ask the visitor to run it. Each result is `{color, x, y, z, width_mm}` in the world frame, in mm: the same frame as the spots the loop places into, so `is_at(block, x, y)` tells a placed block from a loose one.
3. **Check.** The blocks it returned should match the scene: yellow blocks (eight once the page has added its extras). A full layer needs four; with fewer, say so and offer stacking instead. If it finds none or the wrong ones, read the module's logs with `read_machine_logs` and say what you see.

## Milestone 2: the loop

Fill the `# YOUR TASK:` block in one save, following `try-module-edits`: read the module again for its `version`, plan every change, save once. Then `show_test_widget` on the same service with `do_command` `{"palletize": {}}` and ask the visitor to run it.

The shape for palletize, in the contract's helpers. Slots are a 2x2 grid `slot_spacing_mm` apart, centered on the `pad` attribute; the second layer sits one block higher (`BLOCK_SIZE_MM`):

```python
slots = [(pad[0] + dx * spacing / 2, pad[1] + dy * spacing / 2, pad[2] + layer * BLOCK_SIZE_MM)
         for layer in range(2) for dx in (-1, 1) for dy in (-1, 1)]
for x, y, surface_z in slots:
    blocks = await self.find_blocks(["yellow"])
    loose = [b for b in blocks if not any(is_at(b, sx, sy) for sx, sy, _ in slots)]
    if not loose:
        break
    block = loose[0]  # your choice of order
    others = [b for b in blocks if b is not block]
    await self.pick(block, others)
    await self.place(x, y, surface_z, others)
```

`is_at` skips blocks already sitting on a slot, so the loop never re-picks its own work. Keep a count of attempts per slot and stop if a block keeps failing.

Stop when blocks or slots run out; with four to seven blocks, one layer is the honest result.

Each iteration calls `find_blocks` again: blocks move when the arm touches them, so the loop must see them where they are now, never where the first look put them. Pass the other blocks as `others` so the hover moves plan around them.

## Changing and resetting

- Moving the pallet or spacing the slots (`pad`, `slot_spacing_mm`): `update_machine_config_item` on the service's attributes. The module reconfigures with them; no code save.
- Between runs, put the scene back: `call_machine_api` DoCommand `{"command": "reset"}` on the sim world's generic component (find it in the config).
- If a run fails or does nothing: `read_machine_logs` for the module, fix every error in one save, and ask the visitor to run it again.

## Finish

One sentence on what the run did. Offer the next change the visitor could ask for: a different spacing, a 3x3 layer, or a third layer.

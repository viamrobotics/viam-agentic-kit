---
name: try-task-line-up
description: Use when the visitor picks the Line up task, or a guided step of it arrives, or they ask to line up, lay out, or put blocks in a row. Teaches the task's module skeleton and its six steps, which detect the blocks with the vision services and the overhead camera, move above one, grip it, pick it up and put it back, place it on the shelf, and line all four up.
metadata:
  try-only: "true"
---

# Try task: Line up the blocks

The visitor picked the Line up task. The prompt says only "my module": that is the session's module named for this task, which the system prompt lists by module_id, and its service on the machine has the same name. It is an inline Python module made from a skeleton and already open in the Code tab. The task is built one step at a time: the page sends each step as its own prompt, and you write only that step. Steps 2 to 6 come later; do not write them early. Read every resource name from `read_machine_config`; never hard-code names the skeleton does not already hold.

Never do the task's work yourself: no arm, gripper or motion calls through `call_machine_api`, no reaching into the simulator's own state for block positions. The visitor is here to see their module do it. Write the step in one save, following `try-module-edits`, tell them what you added, and stop. The page's Run step runs the command and checks the result; you do not call it.

A step's prompt is in the visitor's plain words and does not name the command. Each step's section below quotes its prompt: find the section whose quoted prompt matches the message, and follow it exactly, because the page's Run step calls the command by the name that section gives. Do not open a test widget for a step: the Run step runs it. Open one only when the visitor asks to run something themselves.

## The skeleton

Read it with `read_inline_module_code` before you edit.

- Constants, by name: `ARM_NAME`, `GRIPPER_NAME`, `CAMERA_NAME` (`overhead-cam`), `MOTION_NAME`, `WORLD_FRAME`, `TABLE_SURFACE_Z_MM`, `BLOCK_SIZE_MM`, `COLORS` (red, green, blue, yellow), `SOURCE_BIN_CENTER_MM`, `SOURCE_BIN_INNER_MM`, `DEFAULT_SHELF`, `DEFAULT_SLOT_SPACING_MM`, `FURNITURE`, and `detector_name(color)`, which gives each color's vision service.
- Dependencies, already wired: `self.arm`, `self.gripper`, `self.camera`, `self.motion`, and `self.detectors`, a dict from color to its `Vision` service.
- `do_command` dispatches on the command's name: a command is a map keyed by its name, as in `{"detect": {}}`. The one marker, `# YOUR TASK:`, is where each step's command goes: an `if name == "<name>":` branch that returns that step's result. Add branches at the marker; leave the rest.
- Anything not written yet falls through to the error "`<name>` is not written yet; ask the assistant to add it". Keep it.

## Step 1: `detect`

The page's prompt for this step: "Make my module find the blocks with the overhead camera and tell me where each one is."

Add a `detect` command that answers `{"blocks": [{"color", "x", "y", "z", "width_mm"}]}`: positions in mm in the world frame (x and y across the table, z up, z = 0 on the table top). The page's Run step runs `{"detect": {}}` and checks that it found four blocks, each inside the source bin. Nothing else is checked.

How a real robot finds a block, in order:

1. **Look once.** Get the overhead camera's depth image and its intrinsics; `read_depth` in `try-module-edits`, under "Python calls that work", does this whole item, so copy it and its imports. Call `images, _ = await self.camera.get_images(filter_source_names=["depth"])` (it returns a pair, the images and their metadata), then `np.array(images[0].bytes_to_depth_array())` for the depth in mm per pixel, indexed `[row, column]` (the call returns nested lists, which cannot be sliced in two dimensions); `(await self.camera.get_properties()).intrinsic_parameters` holds `focal_x_px`, `focal_y_px`, `center_x_px`, `center_y_px`. Also get where the camera is in the world: `await self.motion.get_pose(component_name=CAMERA_NAME, destination_frame=WORLD_FRAME)`. The camera looks straight down, so its pose is a translation plus a flip of x alone (item 3).
2. **Detect per color.** For each color, call that color's vision service: `await self.detectors[color].get_detections_from_camera(CAMERA_NAME)`. Each detection is a pixel box (`x_min`, `y_min`, `x_max`, `y_max`), a colored patch in the image.
3. **Project the box to the world.** Take the median depth over the box's central third (its top face) as the distance `d` from the lens. The pinhole model gives the box center `(u, v)` in the camera frame: `x = (u - center_x) * d / focal_x`, `y = (v - center_y) * d / focal_y`; the box's width in mm is `width_px * d / focal_x`, its length `height_px * d / focal_y`. The block's center is half a block (`BLOCK_SIZE_MM / 2`) below that top face. Convert from the camera frame to the world frame with the camera's pose from the motion service (`get_pose` of `CAMERA_NAME` in `WORLD_FRAME`). The overhead camera looks straight down, turned half a turn about its own y axis, so its x runs against the world's and its y runs with it: `world_x = camera_x - x`, `world_y = camera_y + y`, `world_z = camera_z - d`. Do not flip y: a flipped y puts every block at a negative y, outside the bin, and the filter below then drops all four.
4. **Filter.** Drop a detection when either edge is over about 60 mm or under about 25 mm (a wide patch, a strip or a sliver of the color is not a block), or when its world z is more than about 15 mm from where a block would rest: `TABLE_SURFACE_Z_MM + BLOCK_SIZE_MM / 2`, or the same over the shelf's surface (`shelf z + BLOCK_SIZE_MM / 2`). Then drop any detection whose x and y are outside both places a block can be: the source bin's floor (`SOURCE_BIN_CENTER_MM` plus or minus half of `SOURCE_BIN_INNER_MM`) and the shelf's top (the `shelf_box` obstacle's center plus or minus half its size in x and y). The height test alone is not enough: the blue detector also boxes the arm's own pale blue shoulder, a patch about 50 mm wide next to the arm's base (near x 10, y 60) at a height close to a block's, and it passes the size and height tests. Anything outside the bin and the shelf is not a block.
5. **Answer** `{"blocks": [...]}` with one map per block: `color`, `x`, `y`, `z` (the block's center), and `width_mm`, all numbers, in mm in the world frame.

Put the looking in a helper (such as `find_blocks`) the `detect` branch calls, since later steps look again. Keep the step small: no moving the arm, no picking.

After the edit, tell the visitor which lines you added and the Viam API each uses: the camera's depth image and intrinsics, the vision service's detections, the motion service's pose lookup for the frame system. Then stop: the page's Run step runs `detect`. If the visitor says it found the wrong blocks, `read_machine_logs` for the module, fix every error in one save, and let them run it again.

## Steps 2 to 6

Each command starts from scratch: the page runs one command per Run step, with the scene as the last run left it, so `grip` moves above the block itself, `pick_and_return` grips itself, and so on. Write only the step asked for, in one save: check the syntax first, because a second save restarts the module and cuts off a run in progress. The later steps arrive as their own prompts. The module restarts within about five seconds of a save and the page's Run step waits for it, so do not tell the visitor to wait. Reuse the helpers earlier steps left (`find_blocks`, and a move helper once one exists) instead of copying them. The last run can leave a block in the gripper: `grip` ends holding one, at the spot it was picked. So every command that moves begins by opening the gripper where it is, before the first move and before detecting; the block then stays at its pick point. Moving first carries that block to the next hover and drops it there, a block's width from where it started. Then rise before anything else; "How every moving command starts" below has the lines.

The exact imports and calls for every step are in `try-module-edits`, under "Python calls that work": copy them from there.

How a move works on a real robot: the motion service plans the path: `await self.motion.move(component_name=GRIPPER_NAME, destination=PoseInFrame(...))`. The moved component is the gripper, not the arm, so the destination is where the gripper's tip goes. The destination is a pose in the world frame; pointing straight down is orientation `o_z = -1`, and `theta` turns the gripper about the vertical. Pass the `FURNITURE` boxes (bin walls, shelf) and a box for every block you are not going to, as the world state's obstacles, so the planner routes around them; a block you are about to grip is not an obstacle for the last descent. That holds for the move to the hover only. For the straight moves below the hover (the descent onto a block, the lift, and lowering it again, each with the linear constraint) pass the furniture alone: the blocks in the bin sit one block apart, the open gripper's own collision box is wider than that gap, and a neighbor's box then overlaps the gripper at the grasp pose, which the planner refuses at 100% naming that neighbor. Size each obstacle box as the block itself (`BLOCK_SIZE_MM` on every edge, centered on the detected position), and never list the block you are moving to or holding: a planner error naming the gripper and one of your own boxes at 100% means the goal pose itself sits inside that box.

## How every moving command starts

Every command from step 3 on begins with these lines, before it detects and before its first planned move. Write them once as a helper (such as `start_clear`) and call it first in each command's branch:

```python
await self.gripper.open()
tip = (await self.motion.get_pose(component_name=GRIPPER_NAME, destination_frame=WORLD_FRAME)).pose
if tip.z < 250.0:
    # straight up, same x, y and orientation, linear constraint, the furniture alone as obstacles
    await self.move_straight(250.0)
```

`move_straight` is the straight-line move helper from `try-module-edits`, the motion service's `move` with the linear constraint, keeping the gripper's x, y and orientation; add it in the step that first needs it. 250 mm clears a block on any surface in this scene.

Why, in the order it goes wrong without them. The last run leaves the gripper where it finished: `grip` ends holding a block, down at block height among the others. Opening first leaves that block at its pick point. Rising next matters twice over. The arm over a block hides it from the overhead camera, so the block under the gripper is missing from the detections and from the obstacle boxes. And a planned move that starts at block height goes sideways: it drags the block still between the open fingers and pushes its neighbors, about 50 mm each. A block pushed off its spot fails the step's check, and the knocked-over blocks spoil every step after it.

## Step 2: `move_above`

The page's prompt for this step: "Make the arm move its gripper to just above one of the blocks, pointing straight down."

Add a `move_above` command: detect the blocks, then move the gripper to 100 mm above the top face of the first block found (the block's center z plus half a block plus 100), pointing straight down, and answer when the move finishes. The page's Run step runs `{"move_above": {}}` and checks the gripper hovers about 100 mm over a block, within about 15 mm, tilted no more than about 5 degrees from straight down.

Use `find_blocks` from step 1 for the block and the motion service's `move` for the move. Answer with something small, such as the target pose. Do not open or close the gripper here, and do not descend.

## Step 3: `grip`

The page's prompt for this step: "Make the arm reach down, close the gripper on a block, and tell me whether it really has hold of it."

Begin with the lines from "How every moving command starts": open the gripper, then rise straight up when the tip is low.

Add a `grip` command: move above the first block found as `move_above` does, open the gripper, go straight down until the fingers surround the block (the gripper's tip at the block's center height), close the gripper, and report whether it holds a block. The page's Run step runs `{"grip": {}}` and checks the gripper is holding something.

APIs: the gripper's `open`, `grab` and `is_holding_something`. A closed gripper can still be empty, so after `grab` ask whether it holds something and wait a moment for a firm hold: the answer's `meta` may carry `firm_grasp`, so poll a few times for a few seconds. If nothing is held, stop with a clear error naming the block's color and position, not a quiet success. Go down on a straight line so the fingers do not knock the block; a linear constraint on the motion service's `move` does that.

## Step 4: `pick_and_return`

The page's prompt for this step: "Make the arm pick a block up, lift it, and set it back down where it was."

Begin with the lines from "How every moving command starts": open the gripper, then rise straight up when the tip is low.

Add a `pick_and_return` command: do what `grip` does, lift the block straight up (back to the hover height), lower it to where it was picked, open the gripper to release it, and answer when done. The page's Run step runs `{"pick_and_return": {}}` and checks every block is back within about 10 mm of where it started and the gripper is no longer holding.

Remember the pick point (the block's position from detecting) and return to it, not to a new detection. Detections include a block that the last run left in the gripper or on the shelf, so filter by resting height as in step 1 and pick only a block resting on the table: a held or shelved block is not a pick. Lower to about 3 mm above the height you gripped at, never to that height itself: a block that slipped in the fingers then presses on the surface and the arm stops short with an error. Release there, then lift clear.

## Step 5: `place_one`

The page's prompt for this step: "Make the arm pick a block up and set it on the first spot of the shelf."

Begin with the lines from "How every moving command starts": open the gripper, then rise straight up when the tip is low.

Add a `place_one` command: do what `pick_and_return` does up to the grip, carry the block to the first spot on the shelf, set it down and release it there, and lift clear. The page's Run step runs `{"place_one": {}}` and checks a block rests within about 10 mm of the first spot.

The shelf's center and spacing come from the module's `shelf` (x, y and the surface z) and `slot_spacing_mm` attributes, or `DEFAULT_SHELF` (420, -205, 120) and `DEFAULT_SLOT_SPACING_MM` (70). The four spots lie along y, at `shelf_y + (1.5 - i) * spacing` for `i` from 0 to 3, on x = `shelf_x`: with the defaults (420, -100), (420, -170), (420, -240) and (420, -310), the first at the high-y end. A block's center rests half a block over the shelf's surface (z = 140 with the defaults), and the gripper lets go a couple of millimeters above that.

The pitfall: the gripper's open fingers are wider than a block along their axis, so on the shelf they must open across the row: `theta` 90 in the world frame, always. That is an absolute angle, never "the pick's `theta` plus 90". Choose it at the pick: grip the block in the bin at `theta` 90, and keep it through the lift, the carry and the descent, so the gripper never turns beside the blocks already placed. Only when the planner refuses that grip (a block against a bin wall can need `theta` 0) grip at the other angle, and then turn to `theta` 90 at the hover height over the bin, before the carry, not above the shelf. If the earlier steps' move helper fixes `theta`, give it a `theta` argument. Hover above the spot first, then descend straight down.

## Step 6: `line_up`

The page's prompt for this step: "Make the arm set every block in a row on the shelf, one spot each."

Begin with the lines from "How every moving command starts": open the gripper, then rise straight up when the tip is low.

Add a `line_up` command: place every block from the bin on its own shelf spot, one after another, using what `place_one` does for each, and answer when the spots are filled. The page's Run step runs `{"line_up": {}}` and checks all four blocks sit on the four spots, each within about 10 mm.

Loop over the four spots. The arm hides whatever is under it from the overhead camera, so before every detection in this command, and once at the end, move the gripper out of the camera's view of the bin and the shelf: a parked pose beside the arm's base, such as x 150, y 0, z 350 pointing down, clears both. Without it a block the last run left on the shelf under the gripper goes unseen, its spot looks empty, and the next block is set down on top of it. Before each pick, detect again: a block resting on the shelf's top counts as placed, even off its spot, and is never picked again; skip a spot that already holds a block (a block whose center is within half the spacing of it), and pick only blocks resting on the table, since a held or shelved block is not loose. Stop when the spots or the loose blocks run out. Because it skips what is placed, running it again after a stop picks up where it left off. Carry the other blocks as obstacles on every move that does not end in a grip. Report how many blocks were placed.

If one pick fails (nothing held), let step 3's error surface; do not retry silently.

## Resetting

Between runs, put the scene back: `call_machine_api` DoCommand `{"command": "reset"}` on the sim world's generic component (find it in the config). The world reads only the `command` key.

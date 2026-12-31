---
name: try-task-sort-by-color
description: Use when the visitor picks the Sort by color task, or a guided step of it arrives, or they ask to sort blocks by color into bins. Teaches the task's module skeleton and its five steps, which detect the blocks with the vision services and the overhead camera, move above one, grip it, drop one in its color's bin, and sort them all.
metadata:
  try-only: "true"
---

# Try task: Sort by color

The visitor picked the Sort by color task. The prompt says only "my module": that is the session's module named for this task, which the system prompt lists by module_id, and its service on the machine has the same name. It is an inline Python module made from a skeleton and already open in the Code tab. The task is built one step at a time: the page sends each step as its own prompt, and you write only that step. Steps 2 to 5 come later; do not write them early. Read every resource name from `read_machine_config`; never hard-code names the skeleton does not already hold.

The scene: eight cubes in a pile area on the table in front of the arm (the patch around `PILE_CENTER_MM`), two of each color, one 40 mm and one 50 mm, square to the table on a 90 mm grid. Four walled bins stand to the sides, one per color; each has a plate of its color on its outer face.

Never do the task's work yourself: no arm, gripper or motion calls through `call_machine_api`, no reaching into the simulator's own state for block positions. The visitor is here to see their module do it. Write the step in one save, following `try-module-edits`, tell them what you added, and stop. The page's Run step runs the command and checks the result; you do not call it.

A step's prompt is in the visitor's plain words and does not name the command. Each step's section below quotes its prompt: find the section whose quoted prompt matches the message, and follow it exactly, because the page's Run step calls the command by the name that section gives. Do not open a test widget for a step: the Run step runs it. Open one only when the visitor asks to run something themselves.

## The skeleton

Read it with `read_inline_module_code` before you edit.

- Constants, by name: `ARM_NAME`, `GRIPPER_NAME`, `CAMERA_NAME` (`overhead-cam`), `MOTION_NAME`, `WORLD_FRAME`, `TABLE_SURFACE_Z_MM`, `BLOCK_SIZES_MM` (40 and 50), `BLOCK_SIZE_MM` (the smaller), `COLORS` (red, green, blue, yellow), `PILE_CENTER_MM`, `PILE_SIZE_MM`, `PILE_SURFACE_Z_MM`, `BINS` (each color's bin floor: x, y and surface z), `BIN_INNER_MM`, `BIN_WALL_HEIGHT_MM`, `BIN_RELEASE_Z_MM`, `FURNITURE` (the bins' walls), and `detector_name(color)`, which gives each color's vision service.
- Dependencies, already wired: `self.arm`, `self.gripper`, `self.camera`, `self.motion`, and `self.detectors`, a dict from color to its `Vision` service.
- `do_command` dispatches on the command's name: a command is a map keyed by its name, as in `{"detect": {}}`. The one marker, `# YOUR TASK:`, is where each step's command goes: an `if name == "<name>":` branch that returns that step's result. Add branches at the marker; leave the rest.
- Anything not written yet falls through to the error "`<name>` is not written yet; ask the assistant to add it". Keep it.

## Step 1: `detect`

The page's prompt for this step: "Make my module find the blocks with the overhead camera and tell me where each one is."

Add a `detect` command that answers `{"blocks": [{"color", "x", "y", "z", "width_mm"}]}`: positions in mm in the world frame (x and y across the table, z up, z = 0 on the table top). The page's Run step runs `{"detect": {}}` and checks that it found eight blocks, each in the pile area. Nothing else is checked.

How a real robot finds a block, in order:

1. **Look once.** Get the overhead camera's depth image and its intrinsics; `read_depth` in `try-module-edits`, under "Python calls that work", does this whole item, so copy it and its imports. Call `images, _ = await self.camera.get_images(filter_source_names=["depth"])` (it returns a pair, the images and their metadata), then `np.array(images[0].bytes_to_depth_array())` for the depth in mm per pixel, indexed `[row, column]` (the call returns nested lists, which cannot be sliced in two dimensions); `(await self.camera.get_properties()).intrinsic_parameters` holds `focal_x_px`, `focal_y_px`, `center_x_px`, `center_y_px`. Also get where the camera is in the world: `await self.motion.get_pose(component_name=CAMERA_NAME, destination_frame=WORLD_FRAME)`. The camera looks straight down, so its pose is a translation plus a flip of x alone (item 3).
2. **Detect per color.** For each color, call that color's vision service: `await self.detectors[color].get_detections_from_camera(CAMERA_NAME)`. Each detection is a pixel box (`x_min`, `y_min`, `x_max`, `y_max`), a colored patch in the image.
3. **Project the box to the world.** Take the median depth over the box's central third (its top face) as the distance `d` from the lens. The pinhole model gives the box center `(u, v)` in the camera frame: `x = (u - center_x) * d / focal_x`, `y = (v - center_y) * d / focal_y`; the box's width in mm is `width_px * d / focal_x`, its length `height_px * d / focal_y`. The block's center is half its own edge (item 4) below that top face. Convert from the camera frame to the world frame with the camera's pose from the motion service (`get_pose` of `CAMERA_NAME` in `WORLD_FRAME`). The overhead camera looks straight down, turned half a turn about its own y axis, so its x runs against the world's and its y runs with it: `world_x = camera_x - x`, `world_y = camera_y + y`, `world_z = camera_z - d`. Do not flip y: a flipped y mirrors every block across the table, outside where blocks can be, and the filter below then drops them all.
4. **Size, then filter.** The blocks come in two sizes, so take each block's edge from its detection: the larger of the box's width and length in mm, snapped to the nearer of `BLOCK_SIZES_MM`. Its center is half that edge below the top face, and it rests with its center at `PILE_SURFACE_Z_MM` plus half its edge. Drop a detection when either edge is over about 65 mm or under about 25 mm (a bin's colored plate, a strip or a sliver is not a block), or when its center z is more than about 15 mm from where a block of its size rests in the pile area or on a bin's floor. Then keep only what is in the pile area (`PILE_CENTER_MM` plus or minus half of `PILE_SIZE_MM`) or inside a bin (`BINS` plus or minus half of `BIN_INNER_MM`), and mark which: later steps pick only blocks in the pile area. The place test matters: the blue detector also boxes the arm's own pale blue shoulder near its base (about x 10, y 60), and each bin's plate is its color. `detect` answers the blocks in the pile area only, with `width_mm` the snapped edge.
5. **Answer** `{"blocks": [...]}` with one map per block: `color`, `x`, `y`, `z` (the block's center), and `width_mm`, all numbers, in mm in the world frame.

Put the looking in a helper (such as `find_blocks`) the `detect` branch calls, since later steps look again. Keep the step small: no moving the arm, no picking.

After the edit, tell the visitor which lines you added and the Viam API each uses: the camera's depth image and intrinsics, the vision service's detections, the motion service's pose lookup for the frame system. Then stop: the page's Run step runs `detect`. If the visitor says it found the wrong blocks, `read_machine_logs` for the module, fix every error in one save, and let them run it again.

## The later steps

The blocks are two sizes, so wherever a step below says a block's size or half a block, use that block's own edge from its detection (`width_mm`), not `BLOCK_SIZE_MM`: the hover is 100 mm above that block's top, and the grip is at that block's center height.

Each command starts from scratch: the page runs one command per Run step, with the scene as the last run left it, so `grip` moves above the block itself, `pick_and_return` grips itself, and so on. Write only the step asked for, in one save: check the syntax first, because a second save restarts the module and cuts off a run in progress. The later steps arrive as their own prompts. The module restarts within about five seconds of a save and the page's Run step waits for it, so do not tell the visitor to wait. Reuse the helpers earlier steps left (`find_blocks`, and a move helper once one exists) instead of copying them. The last run can leave a block in the gripper: `grip` ends holding one, at the spot it was picked. So every command that moves begins by opening the gripper where it is, before the first move and before detecting; the block then stays at its pick point. Moving first carries that block to the next hover and drops it there, a block's width from where it started. Then rise before anything else; "How every moving command starts" below has the lines.

The exact imports and calls for every step are in `try-module-edits`, under "Python calls that work": copy them from there.

How a move works on a real robot: the motion service plans the path: `await self.motion.move(component_name=GRIPPER_NAME, destination=PoseInFrame(...))`. The moved component is the gripper, not the arm, so the destination is where the gripper's tip goes. The destination is a pose in the world frame; pointing straight down is orientation `o_z = -1`, and `theta` turns the gripper about the vertical. Pass the `FURNITURE` boxes (the bins' walls) and a box for every block you are not going to, as the world state's obstacles, so the planner routes around them; a block you are about to grip is not an obstacle for the last descent. That holds for the move to the hover only. For the straight moves below the hover (the descent onto a block, the lift, and lowering it again, each with the linear constraint) pass the furniture alone: the blocks in the pile area sit about one block apart, the open gripper's own collision box is wider than that gap, and a neighbor's box then overlaps the gripper at the grasp pose, which the planner refuses at 100% naming that neighbor. Size each obstacle box as the block itself (its own `width_mm` on every edge, centered on the detected position), and never list the block you are moving to or holding: a planner error naming the gripper and one of your own boxes at 100% means the goal pose itself sits inside that box.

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

## Step 4: `sort_one`

The page's prompt for this step: "Make the arm pick a block up and drop it in the bin of its color."

Begin with the lines from "How every moving command starts": open the gripper, then rise straight up when the tip is low.

Add a `sort_one` command: grip the first block in the pile area as `grip` does, lift it straight up to the hover height, carry it over the bin of its color, let it go, and answer with the block's color and the bin. The page's Run step runs `{"sort_one": {}}` and checks one block rests in the bin of its color.

The detection's `color` picks the bin: `BINS[color]`. Carry the block to the bin's center x, y with the gripper's tip at `BIN_RELEASE_Z_MM` (125): its bottom then clears the 60 mm walls, and it drops onto the floor when the gripper opens. Do not lower it into the bin: the walls are close and the drop is short. The carry plans around the furniture (the bins' walls) and a box for every other block in the pile area, since it travels across the table; the grip's straight descent and the lift pass the furniture alone, as above. After the release, stay at that height or lift; do not sweep across the pile area.

## Step 5: `sort`

The page's prompt for this step: "Make the arm sort every block into the bin of its color."

Begin with the lines from "How every moving command starts": open the gripper, then rise straight up when the tip is low.

Add a `sort` command: drop every block in the pile area in the bin of its color, one after another, using what `sort_one` does for each, and answer with how many it moved. The page's Run step runs `{"sort": {}}` and checks all eight blocks rest in the bins of their colors.

Loop until no block is left in the pile area. The arm hides whatever is under it from the overhead camera, so before every detection in this command, and once at the end, move the gripper out of the camera's view of the pile area: a parked pose beside the arm's base, such as x 150, y 0, z 350 pointing down, clears it. Detect again before each pick: a block moves when the gripper brushes it, and the last look is out of date. Pick only blocks in the pile area; a block in a bin is sorted and stays, so running `sort` again after a stop picks up where it left off. A block in its bin can merge with the bin's plate in the detector and drop out of the detections: that is fine. Cap the loop (about three tries per block) so a block that keeps slipping stops the command with an error naming it, not an endless run.

If one pick fails (nothing held), let step 3's error surface; do not retry silently.

## Resetting

Between runs, put the scene back: `call_machine_api` DoCommand `{"command": "reset"}` on the sim world's generic component (find it in the config). The world reads only the `command` key.

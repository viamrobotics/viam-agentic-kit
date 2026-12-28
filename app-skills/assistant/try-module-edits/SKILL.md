---
name: try-module-edits
description: Use before you create, edit, or update a Try Viam inline module's code. Puts each milestone's changes in one save, so a Go module builds once, gives the tested Python calls for the camera, motion and gripper, and says what to tell the visitor after it.
metadata:
  try-only: "true"
---

# Try module edits

Every module save is something the visitor waits on. `edit_inline_module_code` and `update_inline_module_code` each save the next source revision the moment they run: a Python module restarts on the machine with the new code, and a Go module starts a cloud build, from a small number of builds the session allows. `create_machine_inline_module` makes the module from a working template; a Go module's first build starts on its first save. A save of a module the visitor has not approved yet waits on their approval.

## Work in milestones

A milestone is one change the visitor can see working: the module reads the scene camera, the arm picks one block, the loop runs over every block.

Make every edit the milestone needs, then save or build once.

1. **Read.** `read_inline_module_code` returns the latest revision as `version` and numbers each line.
2. **Plan the whole milestone.** Decide every change it needs before you save anything: imports, helpers, the method that calls them, constants.
3. **Save once.** Put all of those changes in one call: one `edit_inline_module_code` whose `edits` hold every line range, each numbered as the read showed the file, or one `update_inline_module_code` with the whole new file. Pass the read's `version` as `base_version`. A range replaces every line in it, so `new_code` repeats each of those lines you want to keep; to insert, replace one line with itself and the new lines. Check both ends of every range against the read: one line off leaves an old line behind or deletes a good one.
4. **Tell the visitor.** Tell the visitor once per milestone what to try: one or two sentences on what changed and what to do or watch now.

Never save or build after each small change. Ten one-line saves are ten approvals, ten restarts, and for a Go module ten builds of the session's few.

## Python calls that work

In a guided `try-task-*` task, copy these instead of writing the calls from memory: nothing checks a name before the module restarts on the machine, and one wrong import stops the whole module from loading. They fit the task skeletons' own names (`self.camera`, `self.motion`, `self.gripper`, `FURNITURE`). Take only what the step needs.

Imports go on new lines under the skeleton's, whose own lines all stay as they are:

```python
import asyncio

import numpy as np
from viam.proto.common import GeometriesInFrame, Geometry, Pose, PoseInFrame, RectangularPrism, Vector3, WorldState
from viam.proto.service.motion import Constraints, LinearConstraint
```

Methods of the module's class:

```python
async def read_depth(self):
    # get_images returns a pair; bytes_to_depth_array returns nested lists, which cannot be sliced as depth[a:b, c:d].
    images, _ = await self.camera.get_images(filter_source_names=["depth"])
    depth = np.array(images[0].bytes_to_depth_array())
    intrinsics = (await self.camera.get_properties()).intrinsic_parameters
    camera_pose = (await self.motion.get_pose(component_name=CAMERA_NAME, destination_frame=WORLD_FRAME)).pose
    return depth, intrinsics, camera_pose

async def move_to_pose(self, pose, boxes, straight=False):
    # Each box is (name, (x, y, z) center, (x, y, z) size) in mm in the world frame, as FURNITURE holds them.
    geometries = [
        Geometry(
            center=Pose(x=center[0], y=center[1], z=center[2], o_x=0, o_y=0, o_z=1, theta=0),
            box=RectangularPrism(dims_mm=Vector3(x=size[0], y=size[1], z=size[2])),
            label=name,
        )
        for name, center, size in boxes
    ]
    world_state = WorldState(obstacles=[GeometriesInFrame(reference_frame=WORLD_FRAME, geometries=geometries)]) if geometries else None
    constraints = Constraints(linear_constraint=[LinearConstraint(line_tolerance_mm=5, orientation_tolerance_degs=2)]) if straight else None
    destination = PoseInFrame(reference_frame=WORLD_FRAME, pose=pose)
    await self.motion.move(component_name=GRIPPER_NAME, destination=destination, world_state=world_state, constraints=constraints)

async def move_gripper(self, x, y, z, boxes, theta=0.0):
    # o_z=-1 points the gripper straight down.
    await self.move_to_pose(Pose(x=x, y=y, z=z, o_x=0, o_y=0, o_z=-1, theta=theta), boxes)

async def move_straight(self, z):
    # Straight up or down from here. It keeps the gripper's own orientation: a straight move that also turns is refused.
    pose = (await self.motion.get_pose(component_name=GRIPPER_NAME, destination_frame=WORLD_FRAME)).pose
    pose.z = z
    await self.move_to_pose(pose, FURNITURE, straight=True)

async def has_firm_hold(self):
    for _ in range(10):
        status = await self.gripper.is_holding_something()
        if (status.meta or {}).get("firm_grasp"):
            return True
        await asyncio.sleep(0.5)
    return False
```

Set `theta` on the `move_gripper` to the hover; every `move_straight` below it then keeps that angle. Each box's `name` must be unique in the call, so number the blocks: `f"{color}-block-{index}"`.

## Fix

- A `base_version` refused as no longer the latest: read again and redo the whole milestone in one call.
- The saved code fails on the machine or in its build: read the logs, fix every error they show, then save once more.
- "not registered" or "not available" from a Python module: it did not load, most often for a bad import, and Python reports only the first one. Read the whole file and check every import, and that no line is doubled or missing, before the one save that fixes it.
- The same error again right after a save: compare the log's time with the save's. An older one is from the code before, so change nothing and ask for one more run.
- "did not converge on final waypoint": the arm is pressing on something, most often the held block or the fingers on the surface below. End that descent about 5 mm higher.
- A save refused as over the source limit: shorten the code; never split one milestone across several saves to fit.

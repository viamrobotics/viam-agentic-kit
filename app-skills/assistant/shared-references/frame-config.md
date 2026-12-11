# Frame Configuration

Shared reference for setting up the frame system on a Viam machine. Frames tell the motion planner where every component sits relative to the world, so correct frames are a prerequisite for any motion planning.

## Coordinate system conventions

- Origin: center of the arm base at table height
- +x: forward into the workspace
- +y: to the arm's left
- +z: upward
- All units: millimeters and degrees

## Parent hierarchy

Frames form a tree rooted at `world`:

```
world
└── arm (parent: world)
    ├── gripper (parent: arm)
    └── camera (parent: arm, if present)
```

- The arm's frame is parented to `world` at the origin (the arm base defines the world origin).
- End effectors (gripper) and wrist-mounted sensors (camera) are parented to the arm so they move with it.

## UFactory xArm + Gripper

- **ARM frame**: parent `world`, translation (0, 0, 0), orientation ov_degrees (0, 0, 1) th 0.
- **GRIPPER frame**: parent ARM, translation (0, 0, 105), orientation ov_degrees (0, 0, 1) th 0.

The 105 mm value is flange-to-gripper for a gripper mounted directly on the flange; the setup fragment sets it by default. If a spacer or coupler sits between the flange and the gripper, add its length to 105.

Every xArm in the pick-and-place setup uses `use_urdfs: true` on the **arm** (not the gripper) so motion planning uses the arm's URDF kinematics.

## Gripper control point (motion target)

When the motion service (or the inline module's `move_gripper_to`) targets the gripper, Viam drives the **gripper component's frame origin** — not the fingertips.

With the default fragment frame (`translation.z = 105` mm from the arm flange), that control point sits **105 mm out along the flange Z axis**, roughly at the center of the gripper body. The jaw opening extends further (~60 mm beyond that along the gripper axis), so the physical grasp lands in a band beyond the driven point, not at it.

The module's `PICK_POSE` and `PLACE_POSE` constants are **gripper-frame-origin** poses in the world frame — the same point the motion service drives to.

## SO-101 arm + gripper

- **ARM frame**: parent `world`, translation (0, 0, 0), orientation ov_degrees (0, 0, 1) th 0.
- **GRIPPER frame**: parent = the SO-101 arm's name, translation (0, 0, 0), orientation ov_degrees (0, 0, 1) th 0.

The SO-101 gripper model sits at the arm TCP, so no flange offset is applied unless the user has a custom mount.

## Depth camera for object detection (arm-mounted)

- **CAMERA frame**: parent = the arm's end (the arm's name, the same attachment the gripper uses); translation = the user's measured offset in mm from the arm flange to the camera; orientation ov_degrees (0, 0, 1) with th = the camera's rotation about its lens axis (0 only for an upright mount).

### Standard mounts

Ask first whether the camera is on its standard mount; if it is, use these presets instead of asking the user to measure anything:

| Camera | x | y | z | th |
|---|---|---|---|---|
| Intel RealSense | -80 | 35 | 35 | -90 |
| Orbbec | -75 | 10 | 35 | -90 |

### Non-standard mounts

Ask the user for the translation (x, y, z from the flange) **and** for the rotation about the lens axis — bracket mounts sit at a multiple of 90° (0, 90, -90, 180), so ask it as a choice. The (0, 0, 1) axis assumes the camera's optical axis aligns with the arm flange. Object detections come back in the camera frame and are transformed to world through this frame, so an orientation that does not match the real mount sends the grasp to the wrong place — a quarter-turn or mirrored miss means the wrong `th` sign; a tilted lens means the orientation vector itself needs adjusting.

## Troubleshooting: gripper does not close on object

Cause: Object not positioned correctly or gripper frame offset wrong.
Solution:

1. Verify the object is between the gripper fingers
2. Check the gripper frame translation z-value (should be 105 mm for direct mount)
3. Test Grab from the component Test section first

## Troubleshooting: pick/place consistently offset in XY

Cause: Gripper frame translation wrong (wrong flange-to-gripper distance or spacer not accounted for).
Solution: Re-measure flange-to-gripper distance and patch the gripper frame `translation.z`. A constant XY miss at every pose usually means the frame origin is wrong, not the pose constants.

## Troubleshooting: grasp lands short or long along approach axis

Cause: Motion drives the gripper **frame origin**, while the physical grasp is ~60 mm further out along the gripper axis (fingertip band).
Solution: Adjust `PICK_POSE` / `PLACE_POSE` z (or approach offset) by that distance along the approach direction. The assisted setup's `scripts/compute_workspace.sh` uses `FINGERTIP_OFFSET=60` for the same reason.

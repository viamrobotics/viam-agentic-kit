# Workspace Poses

Task-specific pose constants for the pick and place cycle. All poses are **gripper frame origin** poses in the `world` frame (mm and degrees) — what the motion service drives to, not the fingertips. See "Gripper control point" in `retrieve_skill` with `name` `frame-system` and `path` `references/arm-frames.md` for the control-point explanation.

Which set to use depends on the arm model: xArm6 and xArm7 use the standard poses, the xArm850 uses its own. Both sets assume `use_urdfs: true` on the arm.

## Pick style (xArm6, xArm7)

Ask for the object's dimensions in Step 3.4 **before** any side vs top-down question. Standing height `H` decides whether side is even viable: object center is `H / 2`, and side needs that center ≥ ~**80 mm** (standing height ≳ **160 mm**). If the object is too short, recommend **top-down** and do not offer side. If both styles work, show the two grasp images and ask. That choice (or the top-down recommendation) applies to **both** the static cycle and the optional vision phase — when Step 6 installs the vision listing, **preserve the existing `PICK_POSE` / `PLACE_POSE`** (read `o_z` from the module: `abs(o_z) > 0.5` → top-down). Do not re-ask, and do not infer style from marker fragment variables (`pick_x`/`pick_y`/`pick_z`, `place_x`/`place_y`/`place_z`) — those mark **table-surface XY** only (`pick_z`/`place_z` default to 15 mm, just above the table at z = 0), independent of grasp height.

## Minimum gripper Z (table clearance)

World z = 0 is the table top. Driving the **gripper frame origin** (TCP) too low makes the planner reject the plan — typically `all IK solutions failed constraints` with a violation between `gripper-1:case-gripper` (or an arm wrist link) and `table`. That happens for **both** pick styles; the floor differs because the gripper hangs differently.

On a **side** grasp the gripper Z axis is horizontal, so the UFactory `case-gripper` box (~100×100 mm, centered half below the TCP along the gripper axes) extends **down toward the table**. TCP at 40 mm puts that case through the table surface; ~**80 mm** clears it. On **top-down**, the case hangs back along the arm and the limit is the wrist/fingertip geometry instead.

| Pick style | Minimum TCP z (mm) | Why | Object implication |
|------------|---------------------|-----|---------------------|
| **Side** | **80** | Horizontal approach: `case-gripper` extends ~50–55 mm below TCP into the table if lower | Object **center** must be ≥ ~80 mm (standing height ≳ 160 mm). Short blocks on the table (~z 15–40) are too low for side — recommend top-down in Step 3.4, do not offer side |
| **Top-down** | **60** | TCP sits `FINGERTIP_OFFSET_MM` (60) above the grasp band so fingertips reach the object while the body stays clear | Ask for standing height `H` with the other dimensions first; TCP = max(H/2 + 60, 60). Do not guess from the point cloud for tall objects |

These floors match the designed `PICK_POSE` z values below (side z = 80, top-down z = 100 for a mid-height grasp). The vision listing clamps detected grasps to the same floors (`MIN_SIDE_GRASP_Z_MM` / `MIN_TOP_DOWN_TCP_Z_MM`) and, when pick style is side but the detected center is below 80 mm, switches **that grasp** to top-down automatically so short blocks do not fail IK. `detected-cycle` then **mirrors** place to that same style (top-down pick → top-down place; side → side) — never drop with side `PLACE_POSE` orientation after a top-down auto-pick.

### Side grasp (default listing)

Gripper axis parallel to the table, pointing away from the arm base; fingers open side-to-side.

| Pose  | x   | y    | z  | o_x   | o_y    | o_z | theta |
|-------|-----|------|----|-------|--------|-----|-------|
| pick  | 300 | -150 | 80 | 0.894 | -0.447 | 0   | 0     |
| place | 300 | 150  | 80 | 0.894 | 0.447  | 0   | 0     |

```python
PICK_POSE = Pose(x=300, y=-150, z=80, o_x=0.894, o_y=-0.447, o_z=0, theta=0)
PLACE_POSE = Pose(x=300, y=150, z=80, o_x=0.894, o_y=0.447, o_z=0, theta=0)
```

### Top-down grasp

Gripper axis points down (`o_z = -1`); z is raised by the fingertip offset (~60 mm) so the TCP sits above the object while fingertips reach the grasp band. TCP must stay at least **60 mm** above the table (see Minimum gripper Z above).

**Ask for object dimensions first** (Step 3.4 height/width/length, and height again before the detection loop if it was never collected). Do not ask side vs top-down until height is known. If `H / 2` < 80 mm, recommend top-down and do not offer side. Standing height `H` above the table → grasp-band center ≈ `H/2` → TCP z = `max(H/2 + 60, 60)`. Do **not** leave the default `z=100` (≈ 80 mm object) or trust a point-cloud center z for tall objects — underestimating height crashes the gripper into the object on the vertical approach. The vision listing stores the same `H` as `OBJECT_HEIGHT_MM` and uses `H/2` for detected top-down grasps (XY still comes from detection).

When the optional vision phase is installed, `go-to-detected` follows `PICK_POSE` style, clamps to these floors, and may auto-switch a short side detection to top-down for clearance — place must mirror that grasp. Leaving side poses in the vision module while the base cycle was top-down (or the reverse) mixes static-cycle styles; that is separate from the per-detection auto-switch.

Example for an ~80 mm tall object (`H=80` → TCP z = 100):

| Pose  | x   | y    | z   | o_x | o_y | o_z | theta |
|-------|-----|------|-----|-----|-----|-----|-------|
| pick  | 300 | -150 | 100 | 0   | 0   | -1  | 0     |
| place | 300 | 150  | 100 | 0   | 0   | -1  | 0     |

```python
# Substitute z = max(height/2 + 60, 60) from the user's Object height (mm).
PICK_POSE = Pose(x=300, y=-150, z=100, o_x=0, o_y=0, o_z=-1, theta=0)
PLACE_POSE = Pose(x=300, y=150, z=100, o_x=0, o_y=0, o_z=-1, theta=0)
```

The `assisted-setup-ufactory-pick-and-place` fragment includes `pick-marker` and `place-marker` sphere obstacles at the pick/place XY (z = 15 mm above the table). The user places the object at the pick-marker XY. The `scripts/compute_workspace.sh` helper converts TCP poses to physical mark positions if fingertip offset is needed (the grasp point sits 60 mm beyond the TCP along the gripper axis).

### Watch pose (camera park)

Used only by the optional object-detection phase. Parks above the workspace with the camera aimed down at the table (`o_z ≈ -0.93`) so the point cloud and color detections cover the workspace while staying within xArm6/7 reach:

| Pose  | x      | y    | z      | o_x   | o_y | o_z    | theta |
|-------|--------|------|--------|-------|-----|--------|-------|
| watch | 197.46 | 0.14 | 616.44 | 0.375 | 0   | -0.927 | -4.12 |

```python
WATCH_POSE = Pose(x=197.45970981685434, y=0.1396234792825357, z=616.4408111332061, o_x=0.3746224611726016, o_y=0.0007932389645242312, o_z=-0.9271771040944273, theta=-4.119648697216458)
```

## xArm850 poses

The standard poses are unreachable on an xArm850 without hitting joint constraints, so it uses this set instead — behind and to the right of the base rather than in front of it, and higher off the table.

| Pose  | x       | y       | z      | o_x     | o_y     | o_z     | theta |
|-------|---------|---------|--------|---------|---------|---------|-------|
| pick  | -215.0  | -380.0  | 189.0  | -0.4725 | -0.8799 | -0.0513 | 1.30  |
| place | 75.0    | -380.0  | 189.0  | 0.7925  | -0.6099 | 0.0078  | 1.30  |
| watch | -375.61 | -232.80 | 586.74 | 0.4185  | -0.7653 | -0.4890 | -3.74 |

`watch` is the camera-aiming pose, used only by the optional object-detection phase. The marker variables in the setup's Step 3.2 follow these x/y; `pick_z`/`place_z` match that model's reach height (139 mm in the fragment defaults).

## Module constants

xArm6 / xArm7 side grasp:

```python
PICK_POSE = Pose(x=300, y=-150, z=80, o_x=0.894, o_y=-0.447, o_z=0, theta=0)
PLACE_POSE = Pose(x=300, y=150, z=80, o_x=0.894, o_y=0.447, o_z=0, theta=0)
```

xArm6 / xArm7 top-down grasp (example for ~80 mm object; substitute `z = max(height/2 + 60, 60)`):

```python
PICK_POSE = Pose(x=300, y=-150, z=100, o_x=0, o_y=0, o_z=-1, theta=0)
PLACE_POSE = Pose(x=300, y=150, z=100, o_x=0, o_y=0, o_z=-1, theta=0)
```

xArm6 / xArm7 watch:

```python
WATCH_POSE = Pose(x=197.45970981685434, y=0.1396234792825357, z=616.4408111332061, o_x=0.3746224611726016, o_y=0.0007932389645242312, o_z=-0.9271771040944273, theta=-4.119648697216458)
```

xArm850:

```python
PICK_POSE = Pose(x=-215.0, y=-380.0, z=189.0, o_x=-0.4725, o_y=-0.8799, o_z=-0.0513, theta=1.30)
PLACE_POSE = Pose(x=75.0, y=-380.0, z=189.0, o_x=0.7925, o_y=-0.6099, o_z=0.0078, theta=1.30)
WATCH_POSE = Pose(x=-375.61, y=-232.80, z=586.74, o_x=0.4185, o_y=-0.7653, o_z=-0.4890, theta=-3.74)
```

Shared by both:

```python
APPROACH_MM = 100  # standoff above a pose before descending onto it
LIFT_MM = 150  # carrying height above a pose after grasping
```

## Requirements

- **Side grasp:** object center high enough that TCP z ≥ **80 mm** (standing height ≳ **160 mm** so `H / 2` ≥ 80); shorter table-top pieces need top-down instead — recommend it in Step 3.4, do not offer side
- **Top-down grasp:** TCP z ≥ **60 mm** (fingertip offset above the table); works for short objects whose center is near the table
- Both poses must be within the arm's reach envelope (see "Workspace boundaries" in `retrieve_skill` with `name` `obstacle-model` and `path` `references/placement-math.md`)

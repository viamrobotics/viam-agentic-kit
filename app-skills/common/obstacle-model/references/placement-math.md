# Obstacle placement math

Sizes and positions for obstacle components. Every example is the `attributes` of the add call and the `frame` inside the `patch` of the update call that follows it, as "Adding an obstacle" in `SKILL.md` describes.

## Coordinates

Positions are measured from the arm base, as "Coordinates" in `frame-system` describes: forward, back, left and right mean +x, -x, +y and -y. The formulas and examples below assume the arm's frame is `parent: "world"` with zero translation and the identity orientation. For any other arm frame, convert each obstacle's center and orientation into world coordinates as that section says.

- A frame's `translation` is the obstacle's center (with no `translation` inside the geometry). Anything standing on the table has its center at z = height / 2 above the table surface.
- A box's `x` runs front to back, `y` left to right, `z` bottom to top, when its orientation is the identity.

## Table

The table is a box whose top face is the table surface. Default, a 1200 × 800 × 30 mm table with the arm bolted to it at the center:

```json
"attributes": {
  "geometries": [
    { "type": "box", "x": 1200, "y": 800, "z": 30, "label": "table" }
  ]
}
```

```json
"frame": {
  "parent": "world",
  "translation": { "x": 0, "y": 0, "z": -15 },
  "orientation": { "type": "ov_degrees", "value": { "x": 0, "y": 0, "z": 1, "th": 0 } }
}
```

- `translation.z = -(thickness / 2)` puts the box below the table surface, so its top face lands at world z = 0. On a pedestal P mm tall, `translation.z = -P - thickness / 2`.
- The default is a placeholder until measured. With measured length `L` along the arm's x axis, width `W` along its y axis and thickness `T`: box `x: L, y: W, z: T`. `L` is the table's long side only when the arm faces along it: a 1200 × 800 mm table with the arm facing across it is `x: 800, y: 1200`.
- An arm that is not centered on the table: with `b` the distance from the arm base's center to the back (-x) edge and `a` the distance to the left (+y) edge, `translation.x = L/2 - b` and `translation.y = a - W/2`. For an arm 200 mm in from the back edge of a 1200 mm table, centered left to right: `translation.x = 600 - 200 = 400`, `translation.y = 0`.
- A machine that already has a table obstacle with a `frame.parent`, its own or from a fragment, needs that table changed rather than a second one; `read_machine_config` shows both kinds.

## Markers

A marker is a small sphere that shows a spot, such as where an object is picked up or set down, in the app's 3D scene. Each marker is its own component with its own frame and its own label.

```json
"attributes": { "geometries": [ { "type": "sphere", "r": 15, "label": "pick-marker" } ] }
```

```json
"frame": {
  "parent": "world",
  "translation": { "x": 300, "y": -150, "z": 15 },
  "orientation": { "type": "ov_degrees", "value": { "x": 0, "y": 0, "z": 1, "th": 0 } }
}
```

- A `place-marker` is the same sphere with `"label": "place-marker"` and its own x and y, e.g. `{ "x": 300, "y": 150, "z": 15 }`.
- The marker takes the spot's x and y; z = r puts the ball's bottom on the table surface.
- A marker is collision geometry like any obstacle: the planner keeps the arm and gripper out of it. On the table at the spot it fills z = 0 to 2r there, so a grasp whose gripper geometry comes within 2r of the table surface at that x and y collides with it and fails to plan. A smaller `r`, or a marker set beside the spot, leaves room for the grasp.

## Other obstacles

Anything else the arm could hit, such as a bin, fixture or piece of equipment, is one box component per item.

- The box encloses the real object; a box larger than the object is safer than one smaller.
- Geometry: the object's size (`x` along the x axis, `y` along y, `z` height). Frame translation: its center relative to the arm base, the measured x and y, and z = height / 2 for anything standing on the table.
- A box is solid: the planner cannot reach inside it. A container the arm reaches into is a floor and walls. On `rdk:builtin:obstacle` those can be several geometries on one component, each with its own `translation` and `orientation` relative to that component's frame, and each is planned around. Separate components are for shapes that should move independently.
- An object turned relative to the arm's axes takes `orientation` `{"type": "ov_degrees", "value": {"x": 0, "y": 0, "z": 1, "th": <degrees>}}`, counterclockwise seen from above.
- A mesh obstacle is a `viam:obstacle-pack:obstacle-from-mesh` component (api `rdk:component:generic`, module `viam:obstacle-pack`) with `attributes` `{"mesh_path": "<absolute path to a .ply file on the machine>"}`. Every face has to be a triangle, and vertex coordinates are read as meters relative to the file's own origin, which the component's frame places; the mesh is not centered on the frame. An optional `decimation_factor` of 2 or more replaces the mesh with an enclosing hull of at most 1/N as many triangles (the fractional part is dropped), and the component fails to build when that is under 12 triangles; a value between 0 and 1 crashes the obstacle-pack module.

## Walls and ceiling

A wall is a box with one thin side. Defaults: thickness `t` = 50 mm, height `h` = 2000 mm, 2000 mm long along the wall, centered on the arm's axis. `d` is the distance in mm from the arm base's center to the wall's inner face.

| Side | Geometry (mm) | Frame translation (mm) |
|---|---|---|
| forward (+x) | `x: t, y: 2000, z: h` | `{ "x": d + t/2, "y": 0, "z": h/2 }` |
| back (−x) | `x: t, y: 2000, z: h` | `{ "x": -(d + t/2), "y": 0, "z": h/2 }` |
| left (+y) | `x: 2000, y: t, z: h` | `{ "x": 0, "y": d + t/2, "z": h/2 }` |
| right (−y) | `x: 2000, y: t, z: h` | `{ "x": 0, "y": -(d + t/2), "z": h/2 }` |
| ceiling, `H` above the table | `x: 2000, y: 2000, z: t` | `{ "x": 0, "y": 0, "z": H + t/2 }` |

- The `t/2` term puts the wall's inner face exactly at the measured distance.
- The planner adds no clearance of its own. Subtracting a margin of 20 to 50 mm from `d` keeps the arm clear of the real wall instead of letting it touch; a `collision_buffer_mm` on a motion request does the same for one motion (see below).
- Heights count from the table surface at z = 0; on a pedestal P mm tall every z above shifts by -P. A wall that stands on a floor `F` mm below the table surface has `z: h/2 - F`.
- A wall not centered on the arm's axis shifts the along-wall coordinate (`y` for a forward or back wall, `x` for a side wall) to the wall's center.

Example, a wall 600 mm to the arm's right:

```json
"attributes": {
  "geometries": [
    { "type": "box", "x": 2000, "y": 50, "z": 2000, "label": "wall-right" }
  ]
}
```

```json
"frame": {
  "parent": "world",
  "translation": { "x": 0, "y": -625, "z": 1000 },
  "orientation": { "type": "ov_degrees", "value": { "x": 0, "y": 0, "z": 1, "th": 0 } }
}
```

## What plans around obstacles

| Motion path | Avoids configured obstacles | Notes |
|---|---|---|
| Motion service `Move`, and modules that call it | Yes | Checks the arm, and the gripper mounted on it, against every obstacle and frame `geometry` in the frame system (each needs a `frame`), plus any `world_state` obstacles the request passes; configured obstacles need none. `call_machine_api` with `api` `rdk:service:motion`, `resource_name` the motion service (`builtin` by default), `method` `Move` |
| Moving the gripper in the app's 3D scene | Yes | Plans with the motion service. Preview move draws the planned path and Execute plan runs it; the Move button plans and moves in one step |
| Arm `MoveToPosition` | Depends on the arm's driver | The UFactory xArm and SO-101 modules hand it to the builtin motion service, so they avoid configured obstacles and the gripper is checked too. RDK's `fake`, `simulated` and wrapper arms plan the arm's own model alone, and the Universal Robots module lets the UR controller plan, so they avoid nothing. Either way it targets the arm's flange, not the gripper |
| The arm's `move-to-position` test card in the app | In Motion service mode, yes | Motion service mode, the default when the machine has a motion service and the arm has a frame, plans with the motion service, with the pose in the world frame. Arm mode calls the arm's `MoveToPosition`, as in the row above. Either way it targets the arm's flange |
| Arm `MoveToJointPositions` | No | Joint-space command: joint limits only, no collision checking |

The `Move` request names the component to move and where it goes, e.g. `{"component_name": "<gripper>", "destination": {"reference_frame": "world", "pose": {"x": 300, "y": 0, "z": 200, "o_x": 0, "o_y": 0, "o_z": -1, "theta": 0}}}` (millimeters; the orientation vector with `theta` in degrees). `"extra": {"collision_buffer_mm": 30}` keeps every pair of geometries at least that far apart during that motion, except a pair already closer than that when the motion starts, which goes unchecked for the whole motion.

Planning without moving: `run_docommand` on the motion service (`resource_name` `builtin`) with `{"plan": "<the same Move request as a JSON string>"}` returns the planned trajectory (joint positions per step), or the planning error, and moves nothing. The value is a string, not an object, e.g. `{"plan": "{\"component_name\": \"gripper\", \"destination\": {\"reference_frame\": \"world\", \"pose\": {\"x\": 300, \"y\": 0, \"z\": 200, \"o_z\": -1}}}"}`. A target that puts some geometry of the arm or gripper inside the obstacle shows whether the planner sees it: the plan fails naming the obstacle (step 4 below) when it does, and succeeds when it does not. A gripper with no geometry has nothing at the target point itself, so a target inside a marker or a table, with the arm's links clear above it, plans either way.

## Workspace boundaries

- Target poses have to lie within the arm's reach. A pose too far from the base, or too close to it, fails to plan.
- A physical object that is not modeled as an obstacle is not avoided.

## Troubleshooting: motion planning fails

Causes: wrong table geometry, a target the arm cannot reach, a target or path inside or touching an obstacle (a marker at the grasp spot included), or a frame whose `parent` names no frame.

1. The table's box matches the measured size and its frame has `translation.z = -(thickness / 2)` (minus the pedestal height, if any).
2. The target pose lies within the arm's reach envelope. A target beyond the arm's longest reach fails with `asked for a pose too far max: <reach>, asked for: <distance>`; one within it that no joint configuration reaches fails with `zero IK solutions produced, goal positions appears to be physically unreachable`.
3. The target is clear of every obstacle, markers included: the planner rejects contact. A pair of geometries already touching or overlapping when a motion starts (closer than `collision_buffer_mm`, when one is set) is exempt from that check for the whole motion, so a gripper resting on the table is not kept off it on the way out.
4. A collision reads `robot constraint: violation between <A> and <B> geometries`, inside `all IK solutions failed constraints` when the goal pose itself collides, e.g. `violation between arm:wrist_link and table:table geometries`. The planner names an `rdk:builtin:obstacle` geometry `<component name>:<label>` (`geometry_<index>` when the entry has no label). A leftover single-geometry `viam:obstacle-pack:obstacle` is still named `<component name>_origin` (`<frame id>_origin` when the frame has an `id`), whatever its `label`. An arm or gripper link is `<component name>:<link>`. `get_world_state` shows where each obstacle's frame is; it does not copy an `rdk:builtin:obstacle`'s shapes onto that frame.
5. `Some frames are not linked to the world frame` fails every plan (viam-server 1.1.0 and later): a frame's `parent` names no frame.

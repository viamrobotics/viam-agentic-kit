---
name: set-up-obstacles
description: Configures static collision obstacles for Viam motion planning (tables, walls, bins, fixtures, ceilings and target markers) as rdk:builtin:obstacle components with add_machine_config_item and update_machine_config_item, and checks them with read_machine_config and get_world_state. Covers the two calls a new obstacle takes, its frame and geometry fields, placement formulas for tables, walls and markers, obstacles that come from a fragment, and why a saved obstacle can still be ignored by the planner. Relevant when a user asks to add, move, resize or remove an obstacle or collision geometry, or when an arm plans through something it should avoid.
---

# Set up obstacles

A static obstacle is a fixed 3D collision shape (a table, wall, bin, fixture, ceiling or keep-out box) that the motion planner routes around. On a Viam machine each new one is an `rdk:builtin:obstacle` component: a generic component built into viam-server whose shapes ride in a kinematic model. It is not an arm, gripper, motor, camera or sensor, and it moves nothing.

Further reading, loaded when a step needs it:

- [references/placement-math.md](references/placement-math.md): coordinates, orientation types, and sizes and positions for tables, walls, ceilings, markers, meshes and other obstacles; which motions avoid obstacles; planning failures.
- [references/fragments.md](references/fragments.md): obstacles that come from a fragment.
- [references/troubleshooting.md](references/troubleshooting.md): an obstacle that is saved but has no effect, and the tools that show why.

## The model

| Field | Value |
|---|---|
| `api` | `rdk:component:generic` |
| `model` | `rdk:builtin:obstacle` |
| module | none. Built into viam-server; omit `module_id` |
| `attributes` | `geometries`: one or more geometry objects. Required |

- **Several geometries, one component.** Each entry is planned around. They share the component's frame; a geometry's own `translation` and `orientation` offset that shape from the frame origin. The planner names each shape `<component>:<label>`. The component frame itself carries no geometry. A shape that should move on its own is still its own component. Internal frames named `<component>:<label>` sit at the component origin; the offset is on the geometry, so parenting another resource to one of those frames does not place it at the shape.
- **Shape in attributes, pose in the frame.** Do not set `frame.geometry` on this model. viam-server ignores it and warns; it does not replace `attributes.geometries`. A leftover `viam:obstacle-pack:obstacle` is the opposite: a `frame.geometry` there replaces `attributes.geometries`.
- **No frame, no obstacle.** Without a `frame`, or with a `frame` whose `parent` is empty, viam-server leaves the component out of the frame system. The component still runs and the config looks complete, but the planner never sees the shape and plans straight through it with no error.
- **viam-server 1.12.0 or later.** That release adds `rdk:builtin:obstacle`. Before `add_machine_config_item` for this model, call `read_machine_metadata` and read `part.user_supplied_info.version`. Compare the leading `major.minor.patch`; ignore a leading `v` and any suffix (`1.12.0-rc1` counts as 1.12.0). When it is **1.12.0 or higher**, add the builtin. When it is older, missing, or not numeric, do not create the component: tell the user they need to upgrade that part's RDK (viam-server) to **1.12.0 or later**. An older part has no such model, and adding one fails when the part applies the config. If a builtin obstacle is already on that part, say the same thing — it will not run until they upgrade. A fragment has no part version; tell the user every machine that imports it must be on 1.12.0 or later, and to upgrade any that are not, before this model is added there.
- **Meshes from a file.** This builtin cannot load a path. `viam:obstacle-pack:obstacle-from-mesh` (api `rdk:component:generic`, module `viam:obstacle-pack`) loads a PLY file that has to be on the machine's filesystem already; the config tools cannot upload it. Use it only for that case. See [references/placement-math.md](references/placement-math.md).
- **Older obstacles.** Configs from older setups and fragments may hold `viam:obstacle-pack:obstacle` (the registry module this replaces) or `erh:vmodutils:obstacle` (api `rdk:component:gripper`, module `erh:vmodutils`: grippers that publish geometries and fail every `Open` and `Grab`). Edit those in place. Do not create new ones. A new `rdk:builtin:obstacle`, being generic, cannot fill an attribute that names a gripper (such as a pick-and-place module's `gripper`).

## Geometry fields

Dimensions are in millimeters, and the shape is centered on the component's frame origin.

| `type` | Fields |
|---|---|
| `box` | `x`, `y`, `z`: edge lengths along the frame's axes |
| `sphere` | `r`: radius |
| `capsule` | `r`: radius; `l`: total length end to end, along the frame's z axis, at least `2 * r` (exactly `2 * r` is served as a sphere) |
| `cylinder` | `r`: radius; `l`: length along the frame's z axis; optional `capped` (default true) |

- `box`, `sphere`, `capsule` and `cylinder` are the shapes to use. A capsule shorter than `2 * r` does not parse.
- `type` is lowercase, and every dimension is a JSON number (`"x": "100"` fails). A box with a dimension left out is flat along that axis, with no error.
- Optional on any entry: `translation` (`{"x", "y", "z"}` in mm, shifting the shape off the frame origin), `orientation` (same form as a frame orientation) and `label`. The planner names the shape `<component>:<label>`. An empty label becomes `geometry_<index>`. A label cannot be `world`, cannot contain `:`, and cannot repeat on the same component. The examples here label each geometry with its component's name.
- A geometry entry has no `parent` field: a `parent` key inside a geometry is ignored and places nothing.
- An entry that does not parse (a capsule shorter than `2 * r`, an unknown `type`, a negative size, a duplicate or reserved label) fails the component's validation on the machine: the config still saves, and the component does not start. An empty or missing `geometries` list also fails validation (`geometries` is required).

## Frame fields

`frame` is a top-level field of the component, next to `attributes`, never inside it. Every number in it is a JSON number.

- `parent`: `"world"` for anything fixed in the room, or another component's frame name: that component's name, or its frame's `id` when the frame sets one (the component name then names no frame). An arm's frame name is the end of its kinematic chain, not its base: an obstacle whose `parent` is an arm hangs off the flange and moves with it. A `parent` that names no frame leaves the obstacle unlinked; from viam-server 1.1.0 the builtin motion service then refuses every plan on the machine with `Some frames are not linked to the world frame`, and older versions plan without the obstacle.
- `translation`: `{"x", "y", "z"}` in mm, the position of the obstacle's frame origin relative to the parent, along the parent's axes. Omitted axes are 0.
- `orientation`: `{"type": <type>, "value": <value>}`, relative to the parent. The identity, which keeps the obstacle's axes aligned with its parent's, is `{"type": "ov_degrees", "value": {"x": 0, "y": 0, "z": 1, "th": 0}}`, and a frame with no `orientation` gets it too. In `ov_degrees`, `x, y, z` is the direction the obstacle's z axis points (not all 0) and `th` the rotation about it in degrees: `{"x": 0, "y": 0, "z": 1, "th": 30}` turns an upright box 30 degrees counterclockwise seen from above. The other types (`ov_radians`, `euler_angles`, `quaternion`, `axis_angles`) are in [references/placement-math.md](references/placement-math.md).

**A frame that does not parse stops the whole part.** Neither the config tools nor the app's save path check a frame. The app parses every frame when it serves the part's config to viam-server, and one it cannot parse (an unknown orientation `type`, an orientation vector with `x`, `y` and `z` all 0 or left out, a string where a number goes, a `frame.geometry` that does not parse) fails the part's whole config. viam-server keeps running its previous config, and no other change to the part takes effect until the frame is fixed. A frame in a fragment does this to every machine that imports the fragment.

## Adding an obstacle

Check the part's viam-server version first (see **viam-server 1.12.0 or later** above). On a part older than 1.12.0, stop and tell the user to upgrade the RDK. Do not call `add_machine_config_item` for `rdk:builtin:obstacle` until they have.

`add_machine_config_item` has no `frame` input, and a `frame` put inside `attributes` is saved as an attribute, not as the component's frame. A new obstacle therefore takes two calls; between them it exists but is not in the frame system.

1. `add_machine_config_item` creates the component:

   ```json
   {
     "machine_id": "<id from list_machines>",
     "item_type": "component",
     "name": "wall-right",
     "api": "rdk:component:generic",
     "model": "rdk:builtin:obstacle",
     "attributes": {
       "geometries": [
         { "type": "box", "x": 2000, "y": 50, "z": 2000, "label": "wall-right" }
       ]
     }
   }
   ```

   - Omit `module_id`. Naming a registry module (such as `viam:obstacle-pack`) is refused: this model is built into viam-server. Nothing is added to `modules`.
   - `part_name` selects a part other than the main part; the second call takes the same `part_name`.
   - Spaces in a name become hyphens. The result's `name` is the stored form, and the second call uses it exactly (names are case-sensitive).

2. `update_machine_config_item` gives it a frame:

   ```json
   {
     "machine_id": "<same id>",
     "name": "wall-right",
     "patch": {
       "frame": {
         "parent": "world",
         "translation": { "x": 0, "y": -625, "z": 1000 },
         "orientation": { "type": "ov_degrees", "value": { "x": 0, "y": 0, "z": 1, "th": 0 } }
       }
     }
   }
   ```

`add_fragment_config_item` and `update_fragment_config_item` take the same item and patch with a `fragment_id` (from `read_machine_config`'s `resolved_fragments[].fragment_id`, `search_configuration_blocks` or `create_fragment`) in place of `machine_id`, and have no `part_name`. See [references/fragments.md](references/fragments.md).

## Changing or removing an obstacle

`update_machine_config_item` merges `patch` as a JSON Merge Patch:

- `{"frame": {"translation": {"z": -20}}}` changes `translation.z` and keeps the rest of the frame.
- A new size passes the complete `geometries` list. The shape stays centered on the frame origin, so a new height moves both faces: an obstacle standing on the table keeps its base on the surface when the patch also sets `frame.translation.z` to match: the new height / 2 (minus P when the arm stands on a pedestal P mm tall), and for the table `-P - (new thickness) / 2`. A wall cut from 2000 to 1500 mm: `{"attributes": {"geometries": [{"type": "box", "x": 2000, "y": 50, "z": 1500, "label": "wall-right"}]}, "frame": {"translation": {"z": 750}}}`.
- `{"frame": {"geometry": null}}` removes a frame geometry that was overriding `attributes.geometries`. `{"frame": null}` takes the obstacle out of the frame system, and unlike a delete or a rename it is not refused when another frame has the obstacle as `parent`; that frame is then unlinked.
- Changing an orientation's `type` is described in [references/placement-math.md](references/placement-math.md): keys of the old type's `value` carry over.
- Patching `name` renames the obstacle. It is refused in the same cases as a delete, and also when the new name breaks the naming rules or is already used on the part or a fragment it imports, or while an enabled fragment import fails to load. The geometry's `label` and any other resource's attribute that names the obstacle keep the old name.

`delete_machine_config_item` is refused while a frame on another component or service (on the part or in a fragment it imports) has the obstacle as `parent`, a job runs on it or a trigger watches it; the refusal names each of them. The result's `item` is the obstacle as it was stored, frame included. Deleting an `rdk:builtin:obstacle` removes no module. A leftover `viam:obstacle-pack` module entry stays on the part, and deleting it is refused while any component or service still uses one of its models.

Changing an obstacle's model, such as replacing an `erh:vmodutils:obstacle` or a `viam:obstacle-pack:obstacle`, is a delete, an add and a frame patch, in that order, since the old name is taken until the delete. Do that only when the user asks to convert. The delete result's `item` holds what to carry over: the old `frame.geometry` when the frame has one, otherwise each `geometries` entry, each keeping its `translation` and `orientation`, goes on the new component's `geometries`, and the new frame is the old frame without `geometry`. A frame on another resource whose `parent` is this obstacle's name or frame `id` still needs that name kept.

## Obstacles that come from a fragment

An obstacle that appears in `read_machine_config`'s `parts[].resolved_fragments[].config` of an enabled import, and not in `parts[].config`, belongs to the fragment. `update_machine_config_item` and `delete_machine_config_item` refuse it, and `add_machine_config_item` refuses a component of the same name. It changes through the import's variables, through the fragment itself, or through a builder override; [references/fragments.md](references/fragments.md) covers each.

## Checking the result

1. `read_machine_config`: the component is in `parts[].config.components` with `model` `rdk:builtin:obstacle`, `frame.parent` set and at least one entry in `attributes.geometries`. No `modules` entry is added for it.
2. A running part applies a saved config within its refresh interval (10 seconds by default). There is no module to download.
3. `get_world_state`: the obstacle is in `frames` under its component name (or its frame's `id`), with the `parent` its frame names and `pose_in_world`. That frame's `geometry` is empty: the shapes live in the kinematic model, named `<component>:<label>`, and this tool does not copy them onto the frame. `read_machine_api` `GetGeometries` lists them. A frame with an `error`, and an obstacle missing from `frames`, are covered in [references/troubleshooting.md](references/troubleshooting.md). An empty `geometry` on this model's frame is not, by itself, a missing shape.
4. The machine's **3D SCENE** tab in the Viam app, with the part online and the scene in Monitor or Move mode, is where the user compares the workspace to the real one. Planning is the check that the model is in the frame system: a target inside the obstacle fails naming `<component>:<label>` when the planner sees it ([references/placement-math.md](references/placement-math.md)).
5. [references/placement-math.md](references/placement-math.md) describes planning a motion without running it.

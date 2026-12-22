---
name: obstacle-model
description: How static collision obstacles for Viam motion planning work (tables, walls, bins, fixtures, ceilings and target markers) as rdk:builtin:obstacle components. The model and the viam-server version it needs, its geometries and frame, the two calls a new obstacle takes, changing and removing one, obstacles that come from a fragment, and checking that the planner sees it. Its reference files give placement formulas for tables, walls and markers, fragment obstacles, and why a saved obstacle can have no effect. Load it before adding, moving, resizing or removing an obstacle.
---

# Obstacle model

A static obstacle is a fixed 3D collision shape (a table, wall, bin, fixture, ceiling or keep-out box) that the motion planner routes around. On a Viam machine each new one is an `rdk:builtin:obstacle` component: a generic component built into viam-server whose shapes ride in a kinematic model. It is not an arm, gripper, motor, camera or sensor, and it moves nothing.

An obstacle's frame works like any component's frame. The frame fields, the geometry shapes, how a frame patch merges and the frame mistakes that stop a part's config are in `frame-system`.

Further reading, loaded when a step needs it:

- [references/placement-math.md](references/placement-math.md): sizes and positions for tables, walls, ceilings, markers, meshes and other obstacles; which motions avoid obstacles; planning failures.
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
- **viam-server 1.12.0 or later.** That release adds `rdk:builtin:obstacle`. Before adding this model on a machine, call `read_machine_metadata` and read `part.user_supplied_info.version`. Compare the leading `major.minor.patch`; ignore a leading `v` and any suffix (`1.12.0-rc1` counts as 1.12.0). When it is **1.12.0 or higher**, add the builtin. When it is older, missing, or not numeric (a git SHA, for example), do not create the component: tell the user they need to upgrade that part's RDK (viam-server) to **1.12.0 or later**. An older part has no such model, and adding one fails when the part applies the config. If a builtin obstacle is already on that part, say the same thing: it will not run until they upgrade. A fragment has no part version; tell the user every machine that imports it must be on 1.12.0 or later, and to upgrade any that are not, before this model is added there.
- **Meshes from a file.** This builtin cannot load a path. `viam:obstacle-pack:obstacle-from-mesh` (api `rdk:component:generic`, module `viam:obstacle-pack`) loads a PLY file that has to be on the machine's filesystem already; the config tools cannot upload it. Use it only for that case, and never invent a mesh path. See [references/placement-math.md](references/placement-math.md).
- **Older obstacles.** Configs from older setups and fragments may hold `viam:obstacle-pack:obstacle` (the registry module this replaces) or `erh:vmodutils:obstacle` (api `rdk:component:gripper`, module `erh:vmodutils`: grippers that publish geometries and fail every `Open` and `Grab`). Edit those in place. Do not create new ones, and do not convert one unless the user asks. A new `rdk:builtin:obstacle`, being generic, cannot fill an attribute that names a gripper (such as a pick-and-place module's `gripper`), and an obstacle's name never goes in one.

## Geometries

Each `geometries` entry is one of the shapes in "Geometry" in `frame-system` (`box`, `sphere`, `capsule` or `cylinder`, sized in millimeters), centered on the component's frame origin unless the entry's own `translation` moves it.

- A `cylinder` works here on every viam-server that has this model. Its optional `capped` defaults to `true`; `false` makes an open tube (a pot, a pipe) whose inside is free space, so only its wall collides. `GetGeometries` on an obstacle that holds an open cylinder returns an error, as it does for any cylinder on a part older than viam-server 1.18.0; the planner avoids the shapes either way.
- `label`: the planner names the shape `<component>:<label>`. An empty label becomes `geometry_<index>`. A label cannot be `world`, cannot contain `:`, and cannot repeat on the same component. The examples here label each geometry with its component's name.
- A geometry entry has no `parent` field: a `parent` key inside a geometry is ignored and places nothing. Do not copy a config that does this.
- An entry that does not parse (a capsule shorter than `2 * r`, an unknown `type`, a negative size, a duplicate or reserved label) fails the component's validation on the machine: the config still saves, and the component does not start. An empty or missing `geometries` list also fails validation.

## Adding an obstacle

Check the part's viam-server version first (**viam-server 1.12.0 or later** above). On a part older than 1.12.0, stop and tell the user to upgrade the RDK.

The add tools have no `frame` input, and a `frame` put inside `attributes` is saved as an attribute, not as the component's frame. A new obstacle therefore takes two calls on the same machine part or fragment; between them it exists but is not in the frame system, so make the second call right after the first, in the same turn. The examples show only the item: pass the machine or fragment as each tool's inputs ask.

1. `add_machine_config_item` on a machine, or `add_fragment_config_item` on a fragment, creates the component:

   ```json
   {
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
   - On a machine, `part_name` selects a part other than the main part; the second call takes the same `part_name`.
   - Spaces in a name become hyphens. The result's `name` is the stored form, and the second call uses it exactly (names are case-sensitive).

2. `update_machine_config_item` on a machine, or `update_fragment_config_item` on a fragment, gives it a frame:

   ```json
   {
     "name": "wall-right",
     "patch": {
       "frame": {
         "orientation": { "type": "ov_degrees", "value": { "x": 0, "y": 0, "z": 1, "th": 0 } },
         "parent": "world",
         "translation": { "x": 0, "y": -625, "z": 1000 }
       }
     }
   }
   ```

   A fixed obstacle's `parent` is `"world"`. When the geometry has no `translation` of its own, the frame's `translation` is the shape's center.

## Changing or removing an obstacle

The update tools merge `patch` into the stored obstacle as a JSON Merge Patch; "Changing a frame" in `frame-system` covers the frame, including a change of orientation type.

- A new size passes the complete `geometries` list. The shape stays centered on the frame origin, so a new height moves both faces: an obstacle standing on the table keeps its base on the surface when the patch also sets `frame.translation.z` to match: the new height / 2 (minus P when the arm stands on a pedestal P mm tall), and for the table `-P - (new thickness) / 2`. A wall cut from 2000 to 1500 mm: `{"attributes": {"geometries": [{"type": "box", "x": 2000, "y": 50, "z": 1500, "label": "wall-right"}]}, "frame": {"translation": {"z": 750}}}`.
- To move or turn the whole obstacle, patch its `frame`. To shift one shape relative to the others on the same component, set that geometry's `translation`.
- `{"frame": {"geometry": null}}` removes a frame geometry that was overriding `attributes.geometries` on a leftover `viam:obstacle-pack:obstacle`.
- Patching `name` renames the obstacle. It is refused in the same cases as a delete, and also when the new name breaks the naming rules or is already used on the part or a fragment it imports, or while an enabled fragment import fails to load. The geometry's `label` and any other resource's attribute that names the obstacle keep the old name.

`delete_machine_config_item` is refused while a frame on another component or service (on the part or in a fragment it imports) has the obstacle as `parent`, a job runs on it or a trigger watches it; the refusal names each of them. The result's `item` is the obstacle as it was stored, frame included. Deleting an `rdk:builtin:obstacle` removes no module. A leftover `viam:obstacle-pack` module entry stays on the part, and deleting it is refused while any component or service still uses one of its models.

Changing an obstacle's model, such as replacing an `erh:vmodutils:obstacle` or a `viam:obstacle-pack:obstacle`, is a delete, an add and a frame patch, in that order, since the old name is taken until the delete. Do that only when the user asks to convert. The delete result's `item` holds what to carry over: the old `frame.geometry` when the frame has one, otherwise each `geometries` entry, each keeping its `translation` and `orientation`, goes on the new component's `geometries`, and the new frame is the old frame without `geometry`. A frame on another resource whose `parent` is this obstacle's name or frame `id` still needs that name kept.

## Obstacles that come from a fragment

An obstacle that appears in `read_machine_config`'s `parts[].resolved_fragments[].config` of an enabled import, and not in `parts[].config`, belongs to the fragment. `update_machine_config_item` and `delete_machine_config_item` refuse it, and `add_machine_config_item` refuses a component of the same name. It changes through the import's variables, through the fragment itself, or through a builder override; [references/fragments.md](references/fragments.md) covers each.

## Checking the result

1. `read_machine_config` (`read_fragment_config` on a fragment): the component has `model` `rdk:builtin:obstacle`, `frame.parent` set (not empty, not missing) and at least one entry in `attributes.geometries`. No `modules` entry is added for it.
2. A running part applies a saved config within its refresh interval (10 seconds by default). There is no module to download.
3. `get_world_state`: the obstacle is in `frames` under its component name (or its frame's `id`), with the `parent` its frame names and `pose_in_world`. That frame's `geometry` is empty: the shapes live in the kinematic model, named `<component>:<label>`, and this tool does not copy them onto the frame. `read_machine_api` `GetGeometries` (`api` `rdk:component:generic`, the obstacle's name) lists them. A frame with an `error`, and an obstacle missing from `frames`, are covered in [references/troubleshooting.md](references/troubleshooting.md). An empty `geometry` on this model's frame is not, by itself, a missing shape; do not add `frame.geometry` to make one show.
4. The machine's **3D SCENE** tab in the Viam app, with the part online and the scene in Monitor or Move mode, is where the user compares the workspace to the real one. Planning is the check that the model is in the frame system: a target inside the obstacle fails naming `<component>:<label>` when the planner sees it ([references/placement-math.md](references/placement-math.md)).
5. [references/placement-math.md](references/placement-math.md) describes planning a motion without running it.

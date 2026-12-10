# Troubleshooting: an obstacle has no effect

The arm plans through a configured obstacle, or the obstacle is missing from `get_world_state` or the app's 3D scene.

## The tools that show why

- `read_machine_config` shows the saved config, including a missing or misplaced `frame`, which nothing else reports.
- `get_world_state` shows the frame system the part runs now. A frame's `api` is set when a running resource has the frame's name.
- `read_machine_api` with `method` `GetMachineStatus` (no `resource_name`) lists each resource's `state` (`STATE_READY`, `STATE_CONFIGURING`, `STATE_UNHEALTHY`, with an `error` when unhealthy) and each module's `state` and `error`.
- `read_machine_api` with `resource_name` set to the obstacle, `api` `rdk:component:generic` and `method` `GetGeometries` lists every `geometries` entry while the component runs, in protobuf JSON names (`dimsMm`, `radiusMm`, `lengthMm`). An `erh:vmodutils:obstacle` takes `api` `rdk:component:gripper`.
- `read_machine_logs` with `levels` `["error", "warn"]` reads one thing per `filter`:
  - the component name: its validation and build errors, including a missing `geometries` list, a bad geometry, or a label that is `world`, contains `:`, or repeats;
  - `obstacle-pack`: download and startup failures of a leftover `viam:obstacle-pack` module. An `rdk:builtin:obstacle` has no module, so this filter does not apply to it;
  - `could not apply new cloud config`: a config the part could not apply (viam-server 0.132.0 and later, and not for every cause; older versions log it only at debug level, which the tool does not return).

  It never shows viam-server's frame warnings (a missing `parent`, an unlinked frame, a frame viam-server fails to build, a `frame.geometry` ignored on `rdk:builtin:obstacle`): those are logged under `rdk.framesystem` or the component below error level, which the tool leaves out. A missing log line therefore does not clear a frame.

## Not in the frame system

An obstacle missing from `get_world_state`'s `frames`:

- No `frame`, an empty `frame.parent`, or `parent` written inside a geometry entry instead of the frame. A frame patch with `parent`, `translation` and `orientation` fixes it; a frame with only `parent` puts the obstacle's center at the parent's origin, unrotated.
- `frame` written inside `attributes`: viam-server reads it as an attribute. The frame goes at the top level of the component, and `{"attributes": {"frame": null}}` removes the stray copy.
- The part has not applied the saved config yet (the refresh interval is 10 seconds by default), or could not apply it: a frame anywhere on the part that does not parse keeps the part on its previous config.
- The obstacle is on another part: `get_world_state` reads the main part unless `part_id` or `part_name` names another.
- The frame has an `id`: it is listed under that id, not the component name.
- More than 100 frames: `get_world_state` lists the first 100 by name and sets `truncated`.
- An `erh:vmodutils:obstacle` that is not running is left out entirely.

## In the frame system with no shape

A frame listed with no `geometry`:

- No `api` on the frame: the component is not running, or the frame is listed under an `id` (`api` is matched by frame name). `GetMachineStatus` and `read_machine_logs` show why. Common causes: a geometry entry that does not parse, an empty `geometries` list, the part older than viam-server 1.12.0 (no `rdk:builtin:obstacle` model), or a leftover module still downloading or starting. When `part.user_supplied_info.version` is below 1.12.0, tell the user to upgrade that part's RDK to viam-server 1.12.0 or later; the builtin will not run until they do.
- An `rdk:builtin:obstacle` that is running still shows no `geometry` on its component frame. The shapes are in the kinematic model. `GetGeometries` lists them, and the planner names them `<component>:<label>`. An empty `geometry` here is expected.
- An `api` on a leftover `viam:obstacle-pack:obstacle` frame: the component runs, and either its `attributes.geometries` is empty or missing, which a patch with a complete `geometries` list fixes, or viam-server is older than 0.129.0 and never asks a generic component for its geometry.
- An `erh:vmodutils:obstacle` without a `frame.geometry` shows no `geometry` even while running, and is still planned around: its `geometries` entries are in the frame's kinematics, and `GetGeometries` lists them.
- The app's 3D scene, with the part offline or in Build mode (which the tab remembers across visits), draws frames from the config, where a shape in `attributes.geometries` is not shown.

## In the frame system with the wrong shape or place

- A `frame.geometry` on an `rdk:builtin:obstacle` is ignored. The planner uses `attributes.geometries`. `{"frame": {"geometry": null}}` only clears the ignored field.
- A `frame.geometry` on a leftover `viam:obstacle-pack:obstacle` replaces the attributes geometry. `{"frame": {"geometry": null}}` removes it.
- Several entries in one `geometries` list on `rdk:builtin:obstacle` are all planned around, each named `<component>:<label>`. On viam-server 1.12.0 or later the same is true of a leftover generic obstacle that reports several geometries. On an older part, only the first geometry of a `viam:obstacle-pack:obstacle` is planned around.
- A `parent` that names no frame: the frame is listed with an `error` in place of `pose_in_world`, and from viam-server 1.1.0 every plan on the machine fails with `Some frames are not linked to the world frame`. A fragment obstacle whose `parent` names another resource of the fragment loses that link under a prefixed import; see `references/fragments.md`.
- Translation and orientation are relative to the parent, along the parent's axes. A parent other than `world` moves the obstacle with it; an arm as `parent` means its flange.
- An obstacle from a fragment takes its shape and place from the fragment, its import's variables and any builder override in the part's `fragment_mods`; `update_machine_config_item` refuses it. See `references/fragments.md`.

## In the frame system, shaped, and still not avoided

- The motion ignores obstacles: see "What plans around obstacles" in `references/placement-math.md`.
- The arm or gripper already touched or overlapped the obstacle when the motion started: that pair is exempt from collision checking for the whole motion.

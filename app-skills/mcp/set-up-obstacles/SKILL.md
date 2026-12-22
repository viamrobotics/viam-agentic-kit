---
name: set-up-obstacles
description: Configures static collision obstacles for Viam motion planning (tables, walls, bins, fixtures, ceilings and target markers) over the Viam MCP server, as rdk:builtin:obstacle components on a machine or in a fragment. Says which machine, part and fragment each call names, and loads obstacle-model, which holds the model, the two calls a new obstacle takes, placement formulas for tables, walls and markers, obstacles that come from a fragment, and why a saved obstacle can still be ignored by the planner. Relevant when a user asks to add, move, resize or remove an obstacle or collision geometry, or when an arm plans through something it should avoid.
---

# Set up obstacles

Load `obstacle-model` first: call `retrieve_skill` with `name` `obstacle-model`. It holds the `rdk:builtin:obstacle` model and the viam-server version it needs, the two calls a new obstacle takes, changing and removing one, obstacles that come from a fragment and checking the result; its reference files hold the placement math and the troubleshooting. Frames are in `frame-system`. This skill adds what differs over the Viam MCP server.

## Which machine, part and fragment

- Every machine tool takes `machine_id`, the machine's id from `list_machines`. `part_name` selects a part other than the main part, and both calls that add an obstacle take the same `part_name`.
- Every fragment tool takes `fragment_id`, from `read_machine_config`'s `parts[].resolved_fragments[].fragment_id`, `search_configuration_blocks` or `create_fragment`. The fragment tools have no `part_name`.
- One conversation can change a machine and the fragments it imports. An obstacle that comes from a fragment can be changed in the fragment itself with `update_fragment_config_item`, which changes it on every machine that imports the fragment without a pinned version; `retrieve_skill` with `name` `obstacle-model` and `path` `references/fragments.md` gives the choices.

The first call of a new obstacle on a machine, with its `machine_id`:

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

The second call, `update_machine_config_item`, takes the same `machine_id` with the `name` and frame `patch` from `obstacle-model`.

## The whole config

`set_machine_config` replaces a part's whole saved config and needs its current `revision`. Change obstacles with the item tools instead: each changes one obstacle and keeps the rest, and a delete or a rename is refused while another frame, a job or a trigger still names the obstacle.

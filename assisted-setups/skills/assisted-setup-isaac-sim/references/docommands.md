# Isaac Sim DoCommands

Checked against `viam-labs:isaac-sim` v0.0.5. Run each with `call_machine_api`, method `DoCommand`, with the module payload inside `request.command`. For example, placing the block:

```json
{
  "resource_name": "sim-world",
  "api": "rdk:component:generic",
  "method": "DoCommand",
  "request": {
    "command": {
      "command": "set_prop_pose",
      "prop": "pick_block",
      "position": [0.3, 0, 0.025],
      "orientation_wxyz": [1, 0, 0, 0]
    }
  }
}
```

Tell the user they can also paste the inner payload into the DoCommand box on the world's card on the CONTROL tab.

## World (`rdk:component:generic`)

| Payload | What it does |
| --- | --- |
| `{"command": "status"}` | Reports the world's state, including `sim_time_s` and `perf` (`real_time_factor`, `step_ms`, `render_hz`). |
| `{"command": "play"}`, `{"command": "pause"}` | Runs or pauses the simulation. |
| `{"command": "reset"}` | Resets the simulation and returns each arm to its starting joints. Doesn't move props back; use `park_props`. |
| `{"command": "set_prop_pose", "prop": "pick_block", "position": [0.3, 0, 0.025], "orientation_wxyz": [1, 0, 0, 0]}` | Moves a prop to a pose in the world frame, position in meters, and stops it moving. |
| `{"command": "get_prop_pose", "prop": "pick_block"}` | Returns where the prop is now. |
| `{"command": "park_props", "props": ["pick_block"]}` | Returns the listed props to their configured spawn poses (for `pick_block`, its parking spot). |

## Arm (`rdk:component:arm`)

Use the standard arm methods (`GetJointPositions`, `MoveToJointPositions` in degrees) rather than DoCommands. `MoveToPosition` isn't supported; Cartesian moves go through the motion service.

## Gripper (`rdk:component:gripper`)

Use the standard gripper methods (`Open`, `Grab`). On the Lite6 they latch open or closed and return before the jaws finish moving.

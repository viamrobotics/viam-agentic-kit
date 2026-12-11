# MuJoCo DoCommands

Checked against `viam-labs:mujoco-sim` 0.22.0. Run each with `call_machine_api`, method `DoCommand`, with the module payload inside `request.command`. For example, a world reset:

```json
{
  "resource_name": "sim-world",
  "api": "rdk:component:generic",
  "method": "DoCommand",
  "request": { "command": { "command": "reset" } }
}
```

Tell the user they can also paste the inner payload (`{"command": "reset"}`) into the resource's Test card, under DoCommand.

## World (`rdk:component:generic`)

| Payload | Returns |
| --- | --- |
| `{"command": "status"}` | `{playing, sim_time, real_time_factor, slips, warnings}` |
| `{"command": "play"}`, `{"command": "pause"}` | `{"ok": true}` |
| `{"command": "reset"}` | `{"ok": true}`. Arms go home and non-fixed props return to their spawn poses. Obstacles don't move. |
| `{"command": "set_prop_pose", "prop": "pick_block", "position": [0.3, 0.05, 0.02], "orientation_wxyz": [1, 0, 0, 0]}` | The prop's new pose. Position in meters. Rejected for fixed props. |
| `{"command": "get_prop_pose", "prop": "pick_block"}` | `{prop, pose: {position, orientation_wxyz}}` |
| `{"command": "park_props", "props": ["pick_block"]}` | Returns the listed props to their spawn poses. |
| `{"command": "measure", "prop": "pick_block"}` | `{prop, size_m, center_m, top_z_m}` in the world frame. |

Non-fixed props keep their current pose across config edits. After changing a prop's `position` in config, run `reset` to move it there.

`real_time_factor` is sim seconds per wall second; well under 1 means the computer can't keep up with the scene.

## Gripper (`rdk:component:gripper`)

| Payload | Returns |
| --- | --- |
| `{"command": "measure"}` | `tcp_mm`, `jaw_gap_mm` and `finger_reach_mm` (each `{open, closed}`); for suction, `cup_diameter_mm` and `tcp_mm`. `tcp_mm` is the value for the gripper frame's `translation.z`. |
| `{"command": "position"}` | `{"position": 0-100, "input": 0 or 1}`: jaw opening as a percentage (100 is open) and the latched open/close command. |

## Arm (`rdk:component:arm`)

Use the standard arm methods (`GetJointPositions`, `MoveToJointPositions` in degrees) rather than DoCommands.

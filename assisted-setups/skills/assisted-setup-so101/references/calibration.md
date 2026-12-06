# SO-101 Calibration (DoCommands)

Calibration runs on the **calibration sensor** (`devrel:so101:calibration`). Run each payload with `call_machine_api` (`method: "DoCommand"`, `api: "rdk:component:sensor"`) **alone**. The user Approves; you interpret the tool result — never ask them to paste DoCommand JSON into chat, and never use Quick test for this flow.

```json
{
  "resource_name": "<calibration sensor name>",
  "api": "rdk:component:sensor",
  "method": "DoCommand",
  "request": { "command": { "command": "start" } }
}
```

Saving the file is not enough. A running arm keeps the **old in-memory map** until you `reload_calibration` (or fully reconfigure). Always reload the arm after save, then go to the **motion smoke test** (Step 6). Do **not** assume reload turns torque back on — calibration `start` leaves torque off, and reload only loads the map.

## State machine

`idle` → `started` → `homing_position` → `range_recording` → `completed` → (after save) `idle`

On failure: `error` — DoCommand `{"command": "abort"}` or `{"command": "reset"}` and restart.

## Commands

| Command | When | Module payload (`request.command`) |
|---------|------|-------------------------------------|
| Start | `idle` / `completed` / `error` | `{"command": "start"}` |
| Set homing | `started` (arm positioned at center) | `{"command": "set_homing"}` |
| Start range recording | `homing_position` | `{"command": "start_range_recording"}` |
| Stop range recording | `range_recording` | `{"command": "stop_range_recording"}` |
| Save | `completed` | `{"command": "save_calibration"}` |
| Abort | any | `{"command": "abort"}` |

Utility: `{"command": "get_current_positions"}` (raw ticks). After a **bad prior** calibration, the **degree** fields on that call are misleading — use the physical homing checklist, then verify with arm `GetJointPositions` **after** reload.

Arm (after save), `api: "rdk:component:arm"`:

```json
{ "command": "reload_calibration" }
```

## Homing pose (this pose becomes software 0°)

With torque disabled after `start`, the arm is limp — use `confirm_and_continue` so they check **Support the arm** / **Clear workspace** before Approve.

`set_homing` records **wherever the arm is now** as 0° for every joint. If the base is rotated or the wrist is folded, later go-tos will reject poses that look physically fine.

Show the reference image before asking them to pose the arm:

![Expected SO-101 homing pose in the 3D scene — vertical upper arm, horizontal forearm, gripper forward](https://storage.googleapis.com/ai-assistant-assets/so101-homing-pose.webp)

Require **true mid-travel** on every joint to match that pose:

- **Shoulder Pan:** facing straight forward, midway through rotation
- **Shoulder Lift:** mid-travel (vertical — not folded against the base)
- **Elbow:** mid-travel (~90° as in the image; not fully straight or fully folded)
- **Wrist Flex:** **mid-travel, not folded** to either stop
- **Wrist Roll:** neutral
- **Gripper:** closed

`confirm_and_continue` alone with those checks as separate actions (at least pan-forward, wrist-flex mid, remaining joints at center). Then Propose `set_homing`. Do not set homing until they confirm.

## Range recording

After `start_range_recording`, they slowly move **every** joint to its **mechanical** end stops (not a cable snag or table hit). `wrist_roll` may travel nearly a full turn; the other joints should **not**. When finished, `confirm_and_continue` alone (**Finished moving every joint through its mechanical range**), then Propose `stop_range_recording`.

### Interpreting `stop_range_recording`

A successful stop has `"success": true` and `"state": "completed"` in the **tool result**, plus a `ranges` object of per-joint min/max/`range` (tick span).

**Inspect `ranges` yourself. Do not dump the JSON (or the word `completed`) to the user.** Summarize pass/fail in one sentence.

Sanity (soft — warn and redo recording, do not save yet):

| Signal | Meaning |
|--------|---------|
| Joint other than `wrist_roll` with `range` ≳ 3800, or min≈0 and max≈4095 | Likely wrapped past the mechanical stop — redo range recording |
| Typical healthy spans (pan/lift/elbow/wrist_flex/gripper) | Often ~1500–3000 ticks |
| `wrist_roll` near 0–4095 | OK |

If spans look wrong, tell them which joint looked like a wrap, `abort`/`start` again from homing if needed, and re-record. Only on a sane completed result Propose `save_calibration`.

**Do not:**
- Ask them to paste the DoCommand response
- Restate or pretty-print the `ranges` JSON
- Loop confirmation text

If `success` is false or `state` is `error`, stay on this step and use abort/reset.

## After save: reload, then motion test

Calibration `start` disables torque; `save_calibration` and `reload_calibration` do **not** re-enable it. Do **not** tell the user the arm is holding after reload, and do **not** run `set_torque` / `enable: false` or ask them to recenter before the smoke test.

1. Confirm save from the tool result. Note `calibration_file`. **Now** set the **arm** `calibration_file` to that path (relative paths resolve under `$VIAM_MODULE_DATA`) — do not leave the arm without it after a successful first save. The gripper has no `calibration_file` — it uses the arm's bus and calibration.
2. `suggest_save` if you staged arm/gripper; continue after reconfigure.
3. **Always** `call_machine_api` arm DoCommand `{"command": "reload_calibration"}` **alone**. Saving writes the file/servos; the running arm keeps the old map until this (or a full reconfigure). Do not skip. Do not advance on a failed reload.
4. Continue to **Step 6** in `SKILL.md`: workspace clear → `set_torque` / `enable: true` → `MoveToJointPositions`. Do **not** teach poses.

If the motion test later fails with joint range errors, use troubleshooting in `SKILL.md`: disable torque, recenter at the homing pose, `GetJointPositions` (expect ~0° ±15°), then recalibrate if needed.

## Two different “limits”

| Layer | Source | Role |
|-------|--------|------|
| Kinematic min/max (degrees) | Arm SVA (`GetKinematics`) | Enforced on go-to / `MoveToJointPositions` |
| Servo calibration | `homing_offset` + `range_min`/`range_max` | Maps raw ticks → degrees |

The planner rejects poses outside **kinematic** degree limits. Those degrees only match the real arm if homing is correct **and** the arm has loaded the saved file. Users can often back-drive past the declared degree range; that does not mean the model is wrong — it usually means zero is shifted.

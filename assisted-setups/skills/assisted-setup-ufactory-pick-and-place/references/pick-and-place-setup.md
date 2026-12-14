# Hardware Setup

Adding this setup's hardware components to a Viam machine config. Organized by hardware family — consult the section(s) matching the hardware detected in the user's config or described by the user.

## UFactory xArm + Gripper

### Prerequisites

- A UFactory xArm six-axis robotic arm (xArm6, xArm7, or xArm850), mounted flat on a table
- UFactory finger gripper, mounted on the arm
- An on-robot computer connected to the arm (e.g., System76 Meerkat)

### Qualifying arm models

- `viam:ufactory:xArm6`
- `viam:ufactory:xArm7`
- `viam:ufactory:xArm850`

### Component configuration

The arm may already be in the config (e.g. the user added a qualifying xArm, which can trigger this assisted setup) or you add it in Step 1 when none is present — **never add a second qualifying xArm if one is already present**, and never delete the existing one. The gripper is supplied by the setup fragment (model `viam:ufactory:gripper`, default name `gripper-1`), which wires its `arm` attribute and frame parent to the arm through the `arm_name` variable.

- **ARM attributes**: `host` = the xArm controller's IP address. Ask the user for it — it is a fact only they have — and set it on the arm component. If they cannot provide it yet, use a placeholder (e.g. `192.168.1.200`); the arm shows a connection error until the real IP is set, which is expected, not a failure. Also set `use_urdfs` to `true` on every xArm model, so motion planning uses the arm's URDF kinematics. Leave `port`, `speed_degs_per_sec`, and `acceleration_degs_per_sec_per_sec` unset.
- **GRIPPER attributes**: `arm` = the arm's name (set via the fragment's `arm_name` variable).

If a placeholder was used, set `host` to the real IP as soon as the user provides it; the connection error should clear on save.

Frame values for both components are in `retrieve_skill` with `name` `frame-system` and `path` `references/arm-frames.md`.

### Minimal arm + gripper configuration

```json
{
  "components": [
    {
      "name": "arm-1",
      "api": "rdk:component:arm",
      "model": "viam:ufactory:xArm6",
      "attributes": {
        "host": "192.168.1.200",
        "use_urdfs": true
      },
      "frame": {
        "parent": "world",
        "translation": { "x": 0, "y": 0, "z": 0 },
        "orientation": {
          "type": "ov_degrees",
          "value": { "x": 0, "y": 0, "z": 1, "th": 0 }
        }
      }
    },
    {
      "name": "gripper-1",
      "api": "rdk:component:gripper",
      "model": "viam:ufactory:gripper",
      "attributes": {
        "arm": "arm-1"
      },
      "frame": {
        "parent": "arm-1",
        "translation": { "x": 0, "y": 0, "z": 105 },
        "orientation": {
          "type": "ov_degrees",
          "value": { "x": 0, "y": 0, "z": 1, "th": 0 }
        }
      }
    }
  ]
}
```

### Troubleshooting: arm not responding after configuration

Cause: Incorrect IP address or network connectivity issue.
Solution:

1. Verify the xArm controller's IP is correct
2. Check Ethernet connection between on-robot computer and controller
3. Review LOGS tab for connection errors

## Intel RealSense D435

Added in the optional object-detection phase (SKILL step 6), not in the base setup.

### Prerequisites

- Intel RealSense depth camera (e.g. D435), mounted on the arm near the end effector
- USB connection to the on-robot computer

### Component configuration

Model `viam:camera:realsense` (module `viam:realsense`), attributes `{"sensors": ["color", "depth"]}` — both streams are required so the segmenter can build point clouds.

```json
{
  "name": "camera-1",
  "api": "rdk:component:camera",
  "model": "viam:camera:realsense",
  "attributes": {
    "sensors": ["color", "depth"]
  }
}
```

Frame: parent the camera to the **arm's end** (`parent` = the arm's name, the same attachment the gripper uses) with the translation the user measures from the arm flange to the camera; see `retrieve_skill` with `name` `frame-system` and `path` `references/arm-frames.md`.

### Troubleshooting: camera not detected

Cause: RealSense not connected or driver missing.
Solution:

1. Verify USB connection to on-robot computer
2. Check that the RealSense module is downloaded from the registry
3. Review LOGS for camera initialization errors

## Orbbec Astra2

Added in the optional object-detection phase (SKILL step 6), not in the base setup.

### Prerequisites

- Orbbec Astra2 depth camera, mounted on the arm near the end effector
- USB connection to the on-robot computer
- The camera's serial number (printed on the device)

### Component configuration

Model `viam:orbbec:astra2` (module `viam:orbbec`). `serial_number` is **required** — a fact only the user has, printed on the device, so ask for it (a fill-in field, no candidate values). The optional `sensors` struct can pin resolutions/formats; the defaults are fine for detection, and the camera exposes both color and depth.

```json
{
  "name": "camera-1",
  "api": "rdk:component:camera",
  "model": "viam:orbbec:astra2",
  "attributes": {
    "serial_number": "AARY14100EF"
  }
}
```

Frame: same as the RealSense — parent to the arm's end with the user's flange-to-camera translation.

### Troubleshooting: Orbbec camera not detected

Cause: Camera not connected, wrong serial number, or udev rules not installed.
Solution:

1. Verify the USB connection and that the `serial_number` matches the device (it is logged on module startup)
2. Check that the `viam:orbbec` module is downloaded from the registry
3. On Linux, ensure the module's udev rules were installed; review LOGS for initialization errors

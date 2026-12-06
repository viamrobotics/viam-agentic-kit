#!/usr/bin/env bash
#
# Computes workspace coordinates for pick and place poses.
#
# The gripper TCP poses are defined in the world frame. The physical grasp
# point sits 60 mm beyond the TCP along the gripper axis. This script
# calculates those physical mark positions from the pose constants.
#
# Usage:
#   bash scripts/compute_workspace.sh [pick_x pick_y pick_z place_x place_y place_z]
#
# Defaults to the standard poses if no arguments are given.

set -euo pipefail

# Default pose constants (TCP in world frame, mm)
PICK_X=${1:-300}
PICK_Y=${2:--150}
PICK_Z=${3:-80}
PLACE_X=${4:-300}
PLACE_Y=${5:-150}
PLACE_Z=${6:-80}

# Fingertip offset beyond TCP along gripper axis (mm)
FINGERTIP_OFFSET=60

# The gripper axis is radially outward from the arm base.
# For each pose, compute the direction and offset the mark position.

echo "=== Pick and Place Workspace Coordinates ==="
echo ""
echo "TCP Poses (world frame, mm):"
echo "  Pick:  x=$PICK_X  y=$PICK_Y  z=$PICK_Z"
echo "  Place: x=$PLACE_X  y=$PLACE_Y  z=$PLACE_Z"
echo ""

# Compute physical mark positions using Python for floating-point math
python3 -c "
import math

pick_x, pick_y = $PICK_X, $PICK_Y
place_x, place_y = $PLACE_X, $PLACE_Y
offset = $FINGERTIP_OFFSET

# Pick direction (radially outward from base)
pick_r = math.sqrt(pick_x**2 + pick_y**2)
pick_mark_x = pick_x + offset * (pick_x / pick_r)
pick_mark_y = pick_y + offset * (pick_y / pick_r)

# Place direction
place_r = math.sqrt(place_x**2 + place_y**2)
place_mark_x = place_x + offset * (place_x / place_r)
place_mark_y = place_y + offset * (place_y / place_r)

print('Physical Mark Positions (measure from arm base center):')
print(f'  Pick mark:  x={pick_mark_x:.0f} mm forward, y={abs(pick_mark_y):.0f} mm to the arm\\'s {\"right\" if pick_mark_y < 0 else \"left\"}')
print(f'  Place mark: x={place_mark_x:.0f} mm forward, y={abs(place_mark_y):.0f} mm to the arm\\'s {\"right\" if place_mark_y < 0 else \"left\"}')
print()
print('Approach standoff: 100 mm above each pose')
print('Carrying height:   150 mm above table')
print()
print(f'Block requirement: taller than $PICK_Z mm so vertical faces span the grasp height')
"

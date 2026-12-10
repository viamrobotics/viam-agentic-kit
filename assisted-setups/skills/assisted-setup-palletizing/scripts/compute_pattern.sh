#!/usr/bin/env bash
#
# Compute a pack pattern from box HxWxD and pallet size.
#
# Usage:
#   bash scripts/compute_pattern.sh \
#     box_w box_d box_h pallet_length pallet_width pallet_top_z layers \
#     [fingertip_offset_mm] [min_tcp_z_mm] [place_gap_mm] [aligned|rotate]
#
# Optional offsets default to UFactory 60 / 60. UR: 40 / 50. SO-101: 30 / 40.
# place_gap_mm defaults to 0 (vacuum). Finger stock defaults: xArm/2F 35, SO-101 20.
# Prints columns, rows, slot count, pick TCP z, and the first-layer centers.

set -euo pipefail

BOX_W=${1:?box width mm along +x}
BOX_D=${2:?box depth mm along +y}
BOX_H=${3:?box height mm along +z}
PALLET_L=${4:?pallet length mm along +x}
PALLET_W=${5:?pallet width mm along +y}
PALLET_TOP=${6:?pallet top z mm}
LAYERS=${7:?layer count}
OFFSET=${8:-60}
MIN_TCP=${9:-60}
PLACE_GAP=${10:-0}
PATTERN=${11:-aligned}

python3 -c "
from math import floor

box_w, box_d, box_h = float('$BOX_W'), float('$BOX_D'), float('$BOX_H')
pallet_l, pallet_w = float('$PALLET_L'), float('$PALLET_W')
pallet_top, layers = float('$PALLET_TOP'), int(float('$LAYERS'))
offset, min_tcp = float('$OFFSET'), float('$MIN_TCP')
gap = float('$PLACE_GAP')
pattern = '$PATTERN'.strip().lower()
if gap < 0:
    raise SystemExit('place_gap_mm must be zero or greater')
if pattern not in ('aligned', 'rotate'):
    raise SystemExit('pattern must be aligned or rotate')

def packed(n, extent):
    n = int(n)
    if n <= 1:
        return float(extent) if n == 1 else 0.0
    return n * float(extent) + (n - 1) * gap

def fit_count(span, extent):
    if extent <= 0 or span + 1e-9 < extent:
        return 0
    return int((span + gap) // (extent + gap))

pitch_x = box_w + gap
pitch_y = box_d + gap
columns = int(floor((pallet_l + gap) / pitch_x))
rows = int(floor((pallet_w + gap) / pitch_y))
print('=== Palletizing pack pattern ===')
print()
print(f'Box:    W={box_w:.0f}  D={box_d:.0f}  H={box_h:.0f} mm')
print(f'Pallet: {pallet_l:.0f} x {pallet_w:.0f} mm, top z={pallet_top:.0f}')
print(f'Gap:    {gap:.0f} mm between box faces (0 = vacuum / touching)')
print(f'Grid:   {columns} columns x {rows} rows x {layers} layers ({pattern})')
if pattern == 'aligned':
    print(f'Slots:  {columns * rows * layers}')
print()
if columns < 1 or rows < 1:
    print('ERROR: box plus gap does not fit on the pallet along at least one axis.')
    raise SystemExit(1)

pick_tcp = max(box_h / 2 + offset, min_tcp)
print(f'Pick TCP z (table top z=0): {pick_tcp:.0f} mm')
print()
print('Layer 0 slot centers (relative to pallet center):')
for row in range(rows):
    for col in range(columns):
        x = (col - (columns - 1) / 2) * pitch_x
        y = (row - (rows - 1) / 2) * pitch_y
        zc = pallet_top + 0.5 * box_h
        ztcp = max(zc + offset, min_tcp)
        print(f'  col {col} row {row}: dx={x:.1f} dy={y:.1f}  box_center_z={zc:.1f}  tcp_z={ztcp:.1f}')

if pattern != 'rotate':
    raise SystemExit(0)

span_x = packed(columns, box_w)
span_y = packed(rows, box_d)
rot_c = fit_count(span_x, box_d)
rot_r = fit_count(span_y, box_w)
print()
print('Rotate, fitted inside the even-layer footprint (not a swapped overhang):')
print(f'  even span {span_x:.0f} x {span_y:.0f} mm')
print(f'  odd grid  {rot_c} columns x {rot_r} rows (box {box_d:.0f} along +x, {box_w:.0f} along +y, theta=90)')
if rot_c < 1 or rot_r < 1:
    print('  ERROR: turned box does not fit on the layer below.')
    raise SystemExit(1)

long_edge = max(box_w, box_d)
short_edge = min(box_w, box_d)
opening = max(gap, long_edge - 2 * short_edge)
side = 2 * short_edge + opening
if box_w >= box_d:
    f_cols, f_rows, f_rc, f_rr = 1, 2, 2, 1
else:
    f_cols, f_rows, f_rc, f_rr = 2, 1, 1, 2
print()
print('2x2 demo + rotate installs this log-cabin instead of the grid above:')
print(f'  square side {side:.0f} mm, {f_cols}x{f_rows} even, {f_rc}x{f_rr} odd, 2 boxes a layer')
print('  turned ends land on the outer faces; the center stays open')
"


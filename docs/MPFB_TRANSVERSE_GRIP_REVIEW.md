# MPFB reference-driven transverse dumbbell grip

2026-12-03 · FMS-11 · local branch `codex/mpfb-transverse-dumbbell-grip` from `9b4d336`.

**Static grasp BLOCKED.** The transverse frame gives the palm and thumb
coherent barrel contact and clears both dumbbell heads. The four distal finger
pads remain outside the 2 mm band after the independent fit and one coupled
refinement. The exported endpoint illustrates an incomplete hold. Movement is
unassessed and human approval is pending. Handhold and bilateral work remain
blocked. [Matched 960 and 320 px views](../outputs/hand-capabilities/transverse-grip-proof/review.html) ·
[Static transverse endpoint](../outputs/hand-capabilities/transverse-grip-proof/coupled-refinement.glb) ·
[Preserved comparison GLB](../outputs/hand-capabilities/transverse-grip-proof/baseline.glb).

## Reference and target

The reference packet is `dumbbell-wrist-curl`, grip `supinated-closed`, source
`ref.fff8fe1c93a7`. In the inspected StrengthLog frames, especially frames 26
and 39, a single palm turns upward, the dumbbell crosses it, and the visible
fingers close around the barrel. The supported forearm and wrist are visible
in the three-quarter source view. The dumbbell heads and the view angle leave
the exact finger-root seat, distal pads and thumb contact partly occluded.
The tested grip uses a transverse handle adjacent to the roots, palm support,
wrap toward the cylinder, and thumb opposition. Its exact station, contact
bands and joint limits are engineering choices. Power-wrap terminology follows
Feix and colleagues. [Publisher demonstration](https://www.strengthlog.com/dumbbell-wrist-curl/) ·
[Original grasp taxonomy](https://www.eng.yale.edu/grablab/pubs/Feix_THMS2016.pdf#page=5) ·
[Verified local frame sheet](../work/reference-media/previews/70bd75b920dffdfa5b83ef1d9aa9a74344838d893b8d40dbd8ebfd526a6685ef.png).

The reference is for internal comparison. The studio artifact contains the
original procedural equipment and MPFB geometry only. The original catalog,
goblet variation and archived deformation reports are preserved.

## Compatibility and coordinate frame

| Measurement | Existing mesh |
| --- | ---: |
| Shaft radius | 17.000 mm |
| Exposed shaft / gap between inner head faces | 141.000 mm |
| Head radius / axial thickness | 55.000 / 55.000 mm |
| Head-center spacing | 196.000 mm |
| MCP row projected along shaft | 69.645 mm |
| Volar palm proxy projected along shaft | 91.916 mm |
| Preshaped skin span in the head-radius slab | 136.365 mm |

Both heads retain their faceted cylindrical profile. The width check uses the
actual skin intersecting the head-radius slab and an axial interval calculation
with the exported convex head planes. The open thumb blocks the sampled neutral
entry. Using only the thumb transforms from the existing 1.60 s bare-hand
sample opens a **39.387–43.422 mm** allowable axial interval. Stage A takes its
midpoint. Both heads then have measurable clearance. In the closest
collision-free fits the smaller head gap remains **0.200 mm**. The fit therefore
has little axial headroom. The wrist and forearm are separately measured for
both heads. [Head and wrist distances](../outputs/hand-capabilities/transverse-grip-proof/validation.json).

The wrist origin is `(0.199661, 1.154813, 0.300134)` m. X follows the
index-to-little MCP row toward the thumb side and lies in world horizontal.
Y is volar and Z runs toward the roots. The shaft is seated approximately
9.35 mm proximal to the median root station along Z. The center is
`(0.224485, 1.197087, 0.395539)` m and the shaft direction is
`(0.984041, 0, 0.177944)`. This is the one new palm-defined station. No fixed
pose placement search was rerun. The setup records the four actual MCP/PIP/DIP
positions, adjacent bone lengths, forearm transforms, and thumb opposition
direction. Its diagram shows the palm plane, shaft and local flexion
directions. [Exact frame and joint spans](../outputs/hand-capabilities/transverse-grip-proof/grip-frame.json) ·
[Measured distal extents](../outputs/hand-capabilities/transverse-grip-proof/geometry-audit.json).

| Finger | MCP–PIP | PIP–DIP | DIP to terminal skin proxy |
| --- | ---: | ---: | ---: |
| Index | 27.368 mm | 24.885 mm | 29.229 mm |
| Middle | 36.708 mm | 29.462 mm | 28.343 mm |
| Ring | 32.525 mm | 26.570 mm | 30.251 mm |
| Little | 23.129 mm | 17.115 mm | 22.181 mm |

## Three stages at the same shaft frame

1. **Palm setup.** The new barrel seats near the root row. Both heads clear
   the hand and forearm by at least 2.286 mm. The clearance preshape still
   intersects the shaft through the thumb. Its 13.352 mm vertex depth and
   102 proper crossings at margin are recorded as setup defects.
2. **Finger and thumb fit.** The already verified distributed palm-up arm
   and wrist transforms are held. Each finger uses skin-informed MCP/PIP/DIP
   axes and its own pad and measured bones. The thumb uses the validated
   compound CMC axes plus its two distal axes. The constrained fit solves
   against the actual polygonal shaft and both heads. It removes all measured
   penetration and crossings and establishes a real thumb patch.
3. **Coupled refinement.** One bounded adjustment allows at most 15° per
   finger joint around the previous solution, with the thumb, wrist and
   equipment held. Both middle and ring reach this refinement bound. The
   index and little finger reach deformation or clearance constraints.

All new GLBs copy the existing calibrated MPFB geometry, four-weight repair
and inverse binds. The static exports contain flexed joints with the original
linear skin and no added corrective targets. There is no new motion clip.

## Measured contact and limiting edges

| Region | Palm setup gap | Individual fit gap | Coupled fit gap | Coupled connected patch |
| --- | ---: | ---: | ---: | ---: |
| Palm | 1.092 mm | 1.240 mm | 1.360 mm | 157 faces, 979.28 mm² |
| Distal thumb | 0.000 mm | 0.325 mm | 0.325 mm | 7 faces, 33.15 mm² |
| Index | 50.810 mm | 11.903 mm | 11.859 mm | 0 |
| Middle | 74.425 mm | 74.425 mm | 55.461 mm | 0 |
| Ring | 69.829 mm | 69.829 mm | 49.225 mm | 0 |
| Little | 42.998 mm | 27.522 mm | 27.522 mm | 0 |

Each accepted contact needs at least three welded edge-connected faces. Each
face is screened at its corners and centroid. Palm and thumb use 5 mm bands.
Each digit uses the established 2 mm band and an opposing normal dot ≤ −0.5.
The measured palm and thumb patch median dots in the coupled endpoint are
−0.960 and −0.706. The setup thumb gap of zero records intersecting geometry.
The fitted thumb patch is separate contact evidence supported by zero measured
depth, zero proper equipment crossings and zero screened hand self-crossings.
The distal thumb-to-index surface gap in the coupled fit is 42.279 mm.
[Exact witnesses and all checks](../outputs/hand-capabilities/transverse-grip-proof/validation.json).

Existing limits are unchanged. These include <3 mm penetration, zero proper
crossings at 0.1 mm margin, 0.5–2× eligible edges and ≥0.1× tested triangle
area. The coupled fit preserves the wrist and forearm transforms exactly.
Its wrist boundary minimum is 0.750× and hand minimum is **0.500020×**.
The old forearm diagnostic remains outside the scoped wrist gate at 0.331573×.
The refined pose visibly holds the shaft at the palm and thumb. The fingertips
remain in a shallow, open curl compared with the reference's closing silhouette.

The index PIP/DIP transition reached the limit in the individual fit. The
coupled fit moved the limiting index edge to the MCP/PIP transition and also
loaded the little-finger distal transition to the limit. The archived 3 s bare
pose reaches 0.071× on this same skin with its corrective targets disabled.
These measurements support testing grip-aware deformation together with the IK.
The finite fit budget leaves other feasible joint configurations unverified.
[Edge and raw-skin audit](../outputs/hand-capabilities/transverse-grip-proof/geometry-audit.json) ·
[Passing corrected bare-hand control](HAND_THUMB_REFINEMENT_REVIEW.md).

## Next decision

Use **coupled grip IK with the existing pose-dependent deformation evaluated
inside the solve** as the next isolated experiment. Keep the transverse shaft
frame and equipment fixed and use the six actual contact regions plus both head
checks. This tests whether the current MPFB representation can close the pads
with its established deformation support. The measured head clearances support
retaining this equipment.

## Verification

- **292 unit tests PASS** in 86.958 s, including four focused tests for
  constraint retention, contact normals and shaft-face selection.
- Independent builds reproduce four GLBs and three JSON reports byte for
  byte. The audit checks all 24 closest-point witnesses against their exact
  hand and equipment triangles. It verifies unchanged skin attributes, binds,
  and equipment geometry for each new export. [Geometry and reproduction audit](../outputs/hand-capabilities/transverse-grip-proof/geometry-audit.json).
- glTF validation recorded zero errors. The original has one inherited warning
  and the calibrated exports have the same five warnings as their source.
  Blender 4.5.11 LTS compared all 70,959 posed vertices per GLB with maximum
  mesh error **1.229 µm**. Chromium 145.0.7632.6 matched all 164 joint and
  equipment transforms per case and captured 146 PNGs across both matched
  profiles. [Blender](../outputs/hand-capabilities/transverse-grip-proof/blender-parity.json) ·
  [Browser](../outputs/hand-capabilities/transverse-grip-proof/browser-parity.json) ·
  [Visual assessment](../outputs/hand-capabilities/transverse-grip-proof/visual-review.json).
- **22,797 protected files** match seven inventories, including the archived
  fist and goblet controls, previous placement evidence, the 1,139-file original
  equipment baseline, and the six user edits. [Preservation audit](../outputs/hand-capabilities/transverse-grip-proof/preservation.json).

## Reproduction

Use fresh run names and the pinned local source artifacts.

```powershell
python reference-library/tools/lookup.py --variation dumbbell-wrist-curl --format json
python studio/hand_transverse_grip.py --run transverse-grip-new
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_contact_blender.py -- transverse-grip-new
Get-ChildItem outputs/hand-capabilities/transverse-grip-new/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_contact_capture.mjs --run transverse-grip-new --capture-label contact
node studio/hand_capabilities_capture.mjs --run transverse-grip-new --capture-label context
python studio/hand_transverse_grip_review.py --run transverse-grip-new
python -m unittest discover -s tests -v
```

For the interactive local viewer, start `python -m http.server 8765 --bind 127.0.0.1`
from the checkout. [Rotatable grip comparison](http://127.0.0.1:8765/studio/hand-capabilities.html?run=transverse-grip-proof).

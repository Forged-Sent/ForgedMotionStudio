# MPFB finger-pad seating and joint contours

2026-11-28 · branch `codex/hand-pad-seating` · parent `e2a58fd`.

**Sampled technical PASS. Visual PARTIAL. Human review pending.**

The experiment brings the four sampled finger-pad regions closer to the palm.
The visual change is modest. The knuckles remain rounded, crease definition is
weak and the extended thumb leaves an open silhouette. Visual status is
**PARTIAL** and human review is pending. Handhold and bilateral work remain blocked.

## Pose and reference scope

The [four-weight derivative](HAND_CROSS_WEIGHT_REVIEW.md) is the control. Its
actual palm, three-quarter, side and dorsal views and the prior cached fist
photograph were inspected. The photograph provides a qualitative reference for
compact closure. Its oblique view cannot establish angles or pad placement.

Both clips use identical repaired runtime weights, reference weights, base
positions, normals, topology and calibrated binds. The four-weight repair is
applied through the same checked binary helper. A rotation-vector adjustment at
each MCP steers the pad toward the palm. A separate trial adds 2° of axial
cupping at the ring metacarpal. PIP/DIP rotation tracks and thumb are preserved.
The existing pose-dependent deformation is baked by the same exporter.

| Finger | MCP rotation-vector increments in degrees (flexion, along digit, third axis) |
| --- | --- |
| Index | 0.25, 0, 0 |
| Middle | 0.8, 2, −1 |
| Ring | 0.4, 0, 0 |
| Pinky | 0.5, 1, −1 |

The components combine into one local axis and angle per knuckle using the
neutral rest frame. They are not sequential Euler rotations. The 2° ring cup
uses the neutral wrist-to-middle-MCP direction. The original closure timing
scales these rotations through the six-second open/close cycle.

Endpoint probes changed one knuckle or metacarpal at a time before combining
increments. Another 0.6° of pure index flexion produced 18 proper crossings
and 12 crossings beyond the existing margin. A 4° cupping trial also intersected
when combined with fuller knuckle closure. The [MCP sweep](../outputs/hand-pad-seating/sweep.json)
and [cupping sweep](../outputs/hand-pad-seating/cup-probe.json) record the
engineering counterexamples. This comparison uses the same fitted hand and
fixed pad samples throughout.

| Finger | Pad median (baseline → selected) | Pad p90 (baseline → selected) |
| --- | ---: | ---: |
| Index | 2.72 → 2.56 mm | 4.39 → 4.22 mm |
| Middle | 3.42 → 2.74 mm | 5.14 → 4.63 mm |
| Ring | 3.15 → 2.67 mm | 5.83 → 5.60 mm |
| Pinky | 3.07 → 2.76 mm | 4.66 → 4.36 mm |

The sampled fraction with opposing surface normals is unchanged for each pad.
The ring cup lowers the ring median from 2.90 to 2.67 mm compared with knuckle
rotation alone. The ring p90 stays around 5.60 mm. The patch measurements quantify
proximity and orientation. Several regions still float above the palm.

## Contour evidence

Surface movement alone can make a joint look reshaped as the finger rotates.
The report compares fixed rest patches in each pose's joint-local frame to
remove rigid movement. It measures wrapped dihedral changes between complete,
consistently wound neighboring triangles. The fixed patches use digit-chain
ownership above 0.7, a longitudinal band of ±6 mm and radius below 18 mm. The
MCP patch also includes its metacarpal. The report records the sampled indices
and maximum-change edge for each joint.

In the combined candidate the largest MCP patch residual is approximately
0.46 mm and the largest MCP dihedral change is approximately 1.64°. Median
changes are smaller. Distal-joint residuals are below 0.1 µm at the measured
endpoint. The matched renders show subtly tighter seating. The intrinsic
measurements do not establish improved skin creases or anatomical fidelity.

## Validation

- The 251-test suite passes, including repaired-skin, unchanged PIP/DIP rotation
  and per-pad distribution regressions.
- Both decoded cycles pass 361-phase deformation and 37 half-key approximation
  checks. The candidate edge range is 0.571569–1.906381 and maximum approximation
  error is 3.016 µm. Both cycles close their loops exactly.
- Both cycles pass 133 dense collision and isolation samples each, with extra
  sampling near closure. No proper or margin crossings were detected within
  the evaluated left-hand surface. Thumb and outside-hand displacement against
  matched controls are zero. Coplanar overlap, containment and continuous collision
  remain outside this sampled check.
- Static isolated PIP/DIP rotations match the repaired controls. The re-export
  discrepancy is at most 0.004 µm, inside the unchanged 10 µm limit. The added
  metacarpal channel is neutral in those controls.
- Blender 4.5.11 passes 34 checks across all ten exports. The largest surface
  error is 1.383 µm. The glTF validator reports zero errors per file with the
  existing non-root skin warning and four zero-weight joint index warnings.
- Three.js passes all ten exports, including the four repaired vertices, with
  a maximum error of 0.204 µm. Playback, stepping, orbit, reload and video-only
  preview checks pass. The 40 screenshots and four 320-pixel loops retain the
  same camera presets. The decoded closed frame confirms the visual change
  remains subtle at this size.
- The preservation audit covers 16,589 existing files and separately confirms
  the original 1,139-file baseline. Both checks pass.

## Review and reproduce

- [Interactive comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-pad-seating-01). Choose a mode and click **Load comparison**.
- [Screenshot gallery](http://127.0.0.1:8765/outputs/hand-capabilities/deform-pad-seating-01/capture-complete/review.html) and [320-pixel looping Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-pad-seating-01/capture-complete/preview.html).
- [Candidate animated GLB](../outputs/hand-capabilities/deform-pad-seating-01/cycle-native.glb), [closed three-quarter comparison](../outputs/hand-pad-seating/pilot-full-three.png) and [side comparison](../outputs/hand-pad-seating/pilot-full-side.png).
- [Pad, contour and isolation report](../outputs/hand-capabilities/deform-pad-seating-01/pad-validation.json) and [deformation and approximation report](../outputs/hand-capabilities/deform-pad-seating-01/cycle-validation.json).
- [Blender report](../outputs/hand-capabilities/deform-pad-seating-01/flexion-native.json), [unit tests](../outputs/hand-pad-seating/tests.log) and [preservation audit](../outputs/hand-pad-seating/preservation.json).
- [Detailed visual observations](../outputs/hand-pad-seating/visual-review.json).
- [Browser report](../outputs/hand-capabilities/deform-pad-seating-01/capture-complete/report.json) and [decoded 320-pixel frame](../outputs/hand-pad-seating/closed-preview.png).

Use a fresh run name. Validation compares against the pinned repaired run.

```powershell
python studio/hand_pad_seating.py --run deform-pad-seating-new
python studio/hand_pad_seating.py --run deform-pad-seating-new --validate
python studio/hand_mcp_web_native.py --run deform-pad-seating-new --report flexion-native.json
Get-ChildItem outputs/hand-capabilities/deform-pad-seating-new/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python -m http.server 8765 --bind 127.0.0.1
# In another shell:
node studio/hand_mcp_web_capture.mjs deform-pad-seating-new capture-complete
python -m unittest discover -s tests -v
```

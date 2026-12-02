# Matched MPFB and LibHand fist comparison

2026-12-02 · FMS-11 · `codex/independent-fist-comparison` from `0bff9a2`.

**Technical PARTIAL. Visual PARTIAL. Human review pending.** The MPFB cycle
retains its existing technical PASS. LibHand's authored full fist fails the
same deformation and crossing limits. The closed side views show an opening
beside the thumb on both hands. LibHand's index and middle pads sit farther
from the palm and its thumb projects above the curled fingers. Keep the MPFB
cycle as the technical reference for a relaxed fist. Handhold, equipment
interaction and bilateral fitting remain blocked.

[Interactive comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-fist-comparison-02) ·
[Matched renders](http://127.0.0.1:8765/outputs/hand-capabilities/deform-fist-comparison-02/capture/review.html) ·
[Closed comparison sheet](../outputs/hand-capabilities/deform-fist-comparison-02/capture/closed-comparison-review.png) ·
[320-pixel side comparison](../outputs/hand-capabilities/deform-fist-comparison-02/capture/closed-comparison-320.png) ·
[LibHand closed GLB](../outputs/hand-capabilities/deform-fist-comparison-02/libhand-closed.glb).

## Source and alignment

The pinned MPFB control is `deform-opposition-close-cycle-02/cycle-native.glb`,
SHA-256 `2942b3d395bce596edfc784894841725c5ce7301017f3d43619122631537ce31`.
The comparison reuses that byte-identical GLB and its existing camera targets.
Playback of the selected reference phase is held for each static comparison.
[MPFB scope and prior dense audit](HAND_THUMB_OPPOSITION_REVIEW.md).

LibHand is a dedicated hand rig with 22 bones and 35,150 vertices. Its original
Blender and OGRE files share the same hierarchy. Reading the pinned Git objects
recovered the authored fist, relaxed and open poses from outside the sparse
checkout. The published images were examined as qualitative references. The
actual pose inputs are the source angles. The earlier LibHand study used generic
bend angles. [LibHand source revision](https://github.com/libhand/libhand/tree/d4e85aea22cd4e591e97befb3a24ab37dcd05664) ·
[Authored fist](https://raw.githubusercontent.com/libhand/libhand/d4e85aea22cd4e591e97befb3a24ab37dcd05664/poses/fist.yml) ·
[Previous study](HAND_DEFORMATION_REVIEW.md#independent-libhand-reference).

- The comparison aligns the wrist, radial direction and palm normal. One
  uniform scale of **0.055532 m per LibHand unit** matches the MPFB wrist-to-middle
  MCP span of **108.762 mm**. The right-to-left reflection reverses triangle
  winding once. The remaining proportions and the short LibHand forearm cuff
  reflect the source model. [Alignment input](../outputs/hand-capabilities/deform-fist-comparison-02/input.json) ·
  [Native evidence](../outputs/hand-capabilities/deform-fist-comparison-02/native.json).
- The closed pose uses the authored local angles. The open preset uses the
  authored digit rotations with its 69° metacarpals rotation held at the relaxed
  pose for wrist matching. The half pose interpolates the compared open and
  closed angles at 50%. The relaxed preset provides a control. MPFB is sampled
  at 0, 1.6 and 3 seconds. LibHand's stored display-camera rotations are set aside
  in favor of the shared MPFB camera positions, lenses, lighting and neutral
  material. [Matched view report](../outputs/hand-capabilities/deform-fist-comparison-02/capture/report.json).
- Native Blender evaluates the source skin with all weights. There are 3,210
  vertices with more than four influences and some have nine. The four local
  static exports carry the evaluated surfaces, including the original 70,298
  triangles and per-vertex normals. The independent OGRE forward-kinematics
  check confirms the source poses in Blender before export. [Native and source hashes](../outputs/hand-capabilities/deform-fist-comparison-02/native.json).

## Technical checks

The candidate uses the existing 0.5–2.0× edge band, 10% minimum triangle area,
proper nonadjacent triangle crossing test, 0.1 mm crossing margin and 10 µm
position parity. LibHand strain is relative to its original relaxed geometry.
That pose is already slightly curled. A second strain analysis records the
open-preset-to-fist change. The comparison presents four static poses and retains
the separate MPFB 5,761-sample motion audit. [Numerical report](../outputs/hand-capabilities/deform-fist-comparison-02/comparison-validation.json).

| LibHand pose | Whole-hand edge range | Minimum thumb-web edge | Triangles below 10% area | Proper crossings | Crossings meeting margin | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Open | 0.108–2.376× | 0.108× | 22 | 998 | 631 | FAIL |
| Relaxed | 1.000–1.000× | 1.000× | 0 | 0 | 0 | PASS |
| Half closure | 0.360–1.468× | 0.476× | 0 | 525 | 397 | FAIL |
| Full fist | 0.032–1.940× | 0.442× | 36 | 1,378 | 1,059 | FAIL |

The worst closed edge joins vertices dominated by the middle MCP and PIP.
The authored finger PIP bends span about 93–107° relative to LibHand's
precurled bind. The source thumb angles return to zero in its authored fist.
This fixture establishes compression and overlap in the original skinned
surface under the authored pose. The study does not isolate how much of that
behavior is due to the fixed joint pivots, original blend weights or topology.
[Authored joint values and measurements](../outputs/hand-capabilities/deform-fist-comparison-02/native.json).

Joint agreement between the OGRE bind calculation and Blender was within
**0.172 µm**. The exported surfaces preserve triangle identity and winding.
The largest native-to-GLB vertex difference was **0.067 µm**. Blender reimport
reported zero difference at its stored position precision. Chromium agreed
within **0.170 µm** across the eight rendered surfaces and passed synchronized
rotation and preset camera matching. All four new GLBs passed Khronos validation
with zero errors or warnings. [Blender report](../outputs/hand-capabilities/deform-fist-comparison-02/blender-import.json) ·
[Browser report](../outputs/hand-capabilities/deform-fist-comparison-02/capture/report.json) ·
[GLB validation example](../outputs/hand-capabilities/deform-fist-comparison-02/libhand-closed.glb.gltf.json).

## Visual findings and decision

The open and half-closed LibHand views show a broad palm and a well-defined thumb
base. From three quarters the closed fingers form a compact silhouette. In
profile, LibHand narrows the pocket beside the thumb. The upright thumb reaches
knuckle height and the pocket remains visible at 320 pixels. The palm view shows
the MPFB fingertips sitting closer to the palm. [Full fist palm view](../outputs/hand-capabilities/deform-fist-comparison-02/capture/closed-palm-libhand.png) ·
[Full fist side view](../outputs/hand-capabilities/deform-fist-comparison-02/capture/closed-side-libhand.png).

| Closed nearest-surface measurement | MPFB | LibHand |
| --- | ---: | ---: |
| Thumb to index, minimum / median | 2.00 / 5.41 mm | 1.11 / 12.10 mm |
| Index pad to palm, median | 2.66 mm | 10.65 mm |
| Middle pad to palm, median | 2.74 mm | 8.45 mm |
| Ring pad to palm, median | 2.67 mm | 4.98 mm |
| Little pad to palm, median | 2.76 mm | 1.67 mm |

The distance probes use analogous distal-pad and palm regions on each mesh.
They measure surface proximity. The small LibHand minimum in particular occurs
in a pose with extensive crossings, and the median remains higher. Each
hand's contact and strain values retain its original topology and all measured
failures. The comparison favors preserving the MPFB reference. A future hand
candidate would need an independently controlled thumb and a demonstrated full
closure with collision-free pad seating under the same limits before any
wrist-attachment or character replacement work.

## Tests and preservation

All 275 unit tests and eight viewer loading regressions passed. The prior
thumb-opposition run still loads through the regular viewer. The preservation
audit found zero differences covering 1,528 current checkpoint and LibHand
files, 21,639 earlier protected files and the separate 1,139-file equipment
baseline. A fresh build reproduced all five GLBs, the manifest and the
comparison report byte-for-byte. [Unit tests](../outputs/hand-capabilities/deform-fist-comparison-02/unit-tests.log) ·
[Prior viewer check](../outputs/hand-opposition/independent-fist-viewer-regression/report.json) ·
[Rebuild check](../outputs/hand-capabilities/deform-fist-comparison-02/rebuild.json) ·
[Preservation audit](../outputs/hand-capabilities/deform-fist-comparison-02/preservation.json).

## Reproduce locally

Use the pinned LibHand research checkout, the preserved MPFB output and a fresh
run name. The build writes the static comparison and exits `2` for the observed
deformation PARTIAL. The separate browser and GLB checks validate the transport
and presentation of that evidence.

```powershell
python studio/hand_fist_comparison.py --run deform-fist-comparison-repro
Get-ChildItem outputs/hand-capabilities/deform-fist-comparison-repro/libhand-*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python -m unittest discover -s tests -v
python -m http.server 8765 --bind 127.0.0.1
# In a second terminal:
node studio/hand_fist_capture.mjs deform-fist-comparison-repro
node studio/hand_viewer_reliability_check.mjs
```

Model credit is **Marin Šarić / LibHand, CC BY 3.0 Unported**. The local bundle
contains both model attribution and the source notice with its academic citation
terms. The experiment uses the existing Blender and viewer dependencies.
[Model and source license terms](https://www.libhand.org/license.html) ·
[Attribution and changes](../outputs/hand-capabilities/deform-fist-comparison-02/ATTRIBUTION.md).

# Isolated MPFB knuckle and crease correction

2026-11-28 · branch `codex/hand-knuckle-creases` · parent `7a2c6e5`.

**Sampled technical PASS. Visual PARTIAL. Human approval pending.**

The [repaired pad-seating cycle](HAND_PAD_SEATING_REVIEW.md) is the control. The
selected correction gives the exposed knuckles a slightly firmer outline and
adds a shallow fold on the palm side of the fingers' middle joints. The difference
is clearest in close-up. Joint creases are still understated and some are
occluded in the closed pose. **Visual PARTIAL. Human approval pending.**
Handhold and bilateral work remain blocked.

## Isolated surface change

The cached fist photograph and actual prior three-quarter and detailed joint
renders supplied qualitative cues for a compact silhouette and subtle folds.
The oblique photograph cannot establish groove dimensions or some of the
individual joints. The experiment uses geometric joint frames and fixed weld
groups from the MPFB source to define the correction.

- A smooth raised patch adds volume over the dorsal MCP and PIP joints.
- A shallow groove and smaller lip model the palmar PIP fold.
- The pad, fingertip and palm proxies and their incident triangles are frozen,
  along with thumb and outside-hand regions. Split vertices share the protection
  mask. Local normal changes come from the difference between the old and new
  geometric normals. They are transported back through the same skin map as the
  positional correction.

The derivative adds one sparse position/normal morph to the existing GLB. It
preserves the original binary payload, bind mesh, skin, four repaired weights,
joint tracks and all prior morph columns. The extra coefficient rises smoothly
as the closure driver passes 0.55 and falls during release. Both isolated PIP
and PIP/DIP comparison files are byte-identical copies of the passing controls.

An initial dorsal MCP and palmar PIP trial was barely visible in the exposed
joint view. A second trial added dorsal PIP definition. Both the moderate and
stronger second trials passed static screens. The stronger trial produced a
slightly scalloped outline and up to 0.98 mm movement. The moderate trial has
up to 0.54 mm closed-pose motion and a maximum 16.43° local dihedral change.
These are geometric observations, with visual appearance judged separately.

## Preservation and validation

The new shape does not move the pad, fingertip or palm positions used to measure
the improved seating. Their measured distances, contact orientation and sample
coverage match the source at the checked phases. The source closed pad medians
remain about 2.56, 2.74, 2.67 and 2.76 mm for index through pinky. These pad
proxies do not imply full surface contact.

The position and normal morphs preserve the original PIP/DIP pose, four-weight
repair and thumb. Pose-dependent changes are scoped to this tested clip. The
existing deformation, collision, isolation and correspondence limits remain
in force. The collision screen samples nonadjacent hand triangles and excludes
coplanar overlaps and containment. This is a finite-time test.

- The candidate passes 361 deformation samples and 133 collision checkpoints.
  Edge ratios are 0.571569–1.927165. There are zero proper or margin crossings.
  No affected face reverses against the corresponding source face at the
  deformation phases. The minimum direction dot is 0.9550.
- Protected vertices are exactly equal at 462 decoded times, including 37
  half-key phases. The contour activates over 1,253 position vertices. Sampled
  pad measures and the thumb/outside-hand surface have zero change. The loop
  closes exactly. Maximum deviation from the intended additive field is
  0.065 µm, below the unchanged 10 µm limit.
- The independent boundary audit samples 1,869 vertices in the position support
  and its halo. Minimum shading-to-geometric normal dot is 0.9971. The 196
  affected split-position groups show zero added separation across seven tested
  phases. Normal validation here uses decoded data and the skin transform.
  Blender and browser parity checks measure positions and joints separately.
- A scalar endpoint test caught a double-precision activation value 1.3e−15
  above 1. The corrected formula is bounded and reproduces every stored float32
  coefficient exactly. The immutable generated GLBs retain the earlier exporter
  revision recorded in the primary validation report. Its source is archived in
  the local evidence folder.
- The preservation audit found no changes in 17,413 existing files and the
  original 1,139-file baseline.
- Blender 4.5.11 passes 28 sampled checks across eight files, with a maximum
  surface discrepancy of 1.358 µm. glTF validation reports zero errors and the
  five inherited hierarchy and zero-weight slot warnings per file.
- Three.js passes all eight files with maximum position discrepancy 0.204 µm.
  Playback, stepping, rotation, reloading and video-only preview checks pass.
  The capture contains 33 screenshots and four 320-pixel loops. The decoded
  preview frame shows a subtle difference at that size. The added target and
  coefficient data increase the animated GLB by 240,360 bytes.
- The final unit suite passes all 254 tests.

## Review and reproduce

- [Interactive comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-knuckle-crease-01). Click **Load comparison** and choose **PIP close-up** to inspect the selected joint.
- [Detailed close-up](../outputs/hand-knuckle-creases/pilot-02-full-joint.png), [stronger trial](../outputs/hand-knuckle-creases/pilot-02-stress-joint.png), [image gallery](http://127.0.0.1:8765/outputs/hand-capabilities/deform-knuckle-crease-01/capture-complete/review.html) and [320-pixel looping Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-knuckle-crease-01/capture-complete/preview.html).
- [Animated candidate GLB](../outputs/hand-capabilities/deform-knuckle-crease-01/cycle-native.glb) and [validation report](../outputs/hand-capabilities/deform-knuckle-crease-01/crease-validation.json).
- [Normal, seam and stored-activation audit](../outputs/hand-capabilities/deform-knuckle-crease-01/crease-boundary-audit.json), [archived build source](../outputs/hand-knuckle-creases/export-source.py) and [preservation audit](../outputs/hand-knuckle-creases/preservation.json).
- [Blender report](../outputs/hand-capabilities/deform-knuckle-crease-01/flexion-native.json).
- [Browser report](../outputs/hand-capabilities/deform-knuckle-crease-01/capture-complete/report.json), [final unit tests](../outputs/hand-knuckle-creases/tests-final.log) and [decoded preview frame](../outputs/hand-knuckle-creases/closed-preview.png).
- [Final pilot](../outputs/hand-capabilities/deform-crease-pilot-02/crease-validation.json) and [initial pilot](../outputs/hand-capabilities/deform-crease-pilot/crease-validation.json).

Use a fresh output name. The source is the pinned `deform-pad-seating-01` run.

```powershell
python studio/hand_knuckle_creases.py --probe
python studio/hand_knuckle_creases.py --run deform-knuckle-crease-new
python studio/hand_knuckle_creases.py --audit-run deform-knuckle-crease-new
python studio/hand_mcp_web_native.py --run deform-knuckle-crease-new --report flexion-native.json
Get-ChildItem outputs/hand-capabilities/deform-knuckle-crease-new/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python -m http.server 8765 --bind 127.0.0.1
# In another shell:
node studio/hand_mcp_web_capture.mjs deform-knuckle-crease-new capture-complete
python -m unittest discover -s tests -v
```

# Isolated thumb articulation and one-hand support

**2026-11-23 — Thumb articulation engineering PASS; equipment appearance PARTIAL.
Human approval pending. Bilateral optimization remains BLOCKED.**

This continues [the individual-hand milestone](MPFB_HAND_CAPABILITIES_REVIEW.md)
from `a97e9e3`. The existing mesh, normals, topology, skin weights, inverse binds,
equipment geometry and contact tolerances are unchanged. No new exercise,
bilateral fit, anatomical remodel or Heatsy change was attempted.

## Bounded experiment

Only `finger1-1.L`, the existing thumb-root joint, rotates. Its descendants retain
their local transforms; every other body joint retains the reviewed palm-up
pose. The axis is derived from exported geometry: thumb-root-to-next-joint
direction crossed with the palm normal. It is oblique to the bone-local axes,
not simply local X. Negative angles lower the thumb toward the palm plane.
This is a measured engineering swing, not established clinical opposition or a
physiological range recommendation.

| Thumb angle | Technical | Thumb-web edge range / rest | Coordinator visual review |
| --- | --- | --- | --- |
| −15° | PASS | 0.670–1.600× | PASS for isolated modest lowering |
| −20° | PASS | 0.587–1.802× | PASS for isolated bounded lowering; web slightly taut |
| +15° control | PASS | 0.514–1.819× | PARTIAL: increased root hollow, not selected |
| −30° control | FAIL | 0.450–2.200× | PARTIAL: tensioned web; rejected technically |
| +30° control | FAIL | 0.294–2.753× | FAIL: abrupt thumb-root/web distortion |

The fixed deformation screens remain **0.5–2.0×** for edges at least 0.5 mm long
and at least **0.1×** rest triangle area. Analytic samples at 5° increments and the
endpoint also pass through −20°. These are discrete numerical samples, not an
exported animation or continuous collision guarantee.

The validator independently derives the requested world rotation from base joint
positions, transports the thumb hierarchy, and skins the entire unchanged mesh.
It does not trust producer-supplied target matrices. Predicted and exported
surfaces agree within **0.587 µm** across the initial ±15/±30 trials. All other
joint-local transforms must remain unchanged. The original rigid-hand check is
retained for old cases; articulated cases separately check rigid vertices with
zero thumb influence and the full predicted skinning result. Thumb/web screens
and disjoint thumb–palm/index proper-crossing checks remain additional gates.

## Equipment result

An isolated thumb case must pass technical and rendered-image review before the
builder may reuse it with equipment. Its regenerated GLB must match the reviewed
bytes. The existing nine-centerline, equipment-only placement is unchanged; it
fits the original cylinder envelopes above the actual deformed surface, then
independent validation measures the exported polygonal equipment surfaces.

| Open-hand support fixture | Actual palm/shaft gap | Measured equipment penetration | Technical | Visual |
| --- | --- | --- | --- | --- |
| Previous unchanged thumb | 6.678 mm | 0 mm | FAIL | FAIL |
| −15° thumb root | 2.691 mm | 0 mm | PASS | PARTIAL |
| −20° thumb root | 2.035 mm | 0 mm | PASS | PARTIAL |

The contact limit remains **<5 mm** and the penetration limit **<3 mm**. No
intentional penetration or equipment resizing was used to obtain the improvement.
The detailed context still makes the shaft look elevated near the heel of an
open palm. This is not yet convincing cupped support, a closed grasp or proof of
load-bearing stability. Numerical PASS does not promote the visual status.

## Remaining cause and stopping decision

The −20° shaft-envelope limiter is vertex 56590 (coincident with 56589), with
**74.3% thumb-root** but only **4.9% second-thumb-joint** influence. The nearest
palm vertex, 17123, has **zero distal-thumb influence**. The next limiting base
vertex, 25532, also has zero distal-thumb influence and permits only **0.518 mm**
additional lowering at the same placement even if the current limiter vanished.
The exported-geometry investigation is recorded in
`outputs/hand-capabilities/thumb-support20/limiter-analysis-verified.json`.

This explains why more distal thumb bending is unlikely to close the visible
gap in this fixture. The root and palm/web region now limits placement. The
remaining issue is not demonstrated missing skeletal DOF or a failed global
coordinate transform. Larger root angles visibly/numerically degrade a mixed
skin transition; weights and topology remain coupled, not independently proven
defective. The experiment does not establish that no other hand pose can work.

Stop the angle sweep here. The next bounded milestone is **isolated finger/palm
cupping and a stable one-hand contact arrangement**, with thumb-base clearance
retained. Test one articulation at a time before combining a pose. Do not resume
bilateral optimization, change the mesh/weights, or loosen contact/deformation
limits based on this result.

## Evidence and reproduction

Final selected candidate: `outputs/hand-capabilities/thumb-support20/`.

- `one-hand-support.glb`: selected static equipment case.
- `thumb-plane-m20.glb`: the same thumb articulation without equipment.
- `manifest.json`, `validation.json`, `visual-review.json`: separate, hash-bound
  production, technical and coordinator-visual evidence.
- `capture/reviewed/`: 960/320 palm, dorsal, side, three-quarter, arm-context and
  UI screenshots; browser parity, served hashes and lifecycle evidence.
- `review.html`: lightweight image comparison including matched before/after
  context views, with links to detailed images and the rotatable viewer.

The full isolated-angle packet is under `outputs/hand-capabilities/thumb-refine/`.
Earlier `thumb-probe` and `thumb-support15` evidence remains intact. The first
probe capture detected a concurrently completed validation file and failed
closed; its successful `capture/validated/` replacement is retained separately.
The first limiter diagnostic used the wrong assumed equipment-local normal and
is explicitly marked rejected; the verified report uses the exported world hand
frame. This diagnostic correction did not alter any pose or acceptance result.

From the repository root, using the existing local reviewed prerequisite packets:

```powershell
# Fresh isolated trials, no equipment:
& work/toolchain/blender-4.5.11-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 -P studio/hand_capabilities.py -- --run new-thumb-trials --support-from final --thumb-tests
python studio/hand_capabilities_validate.py outputs/hand-capabilities/new-thumb-trials/manifest.json

# Reproduce the selected equipment candidate from the reviewed thumb packet:
& work/toolchain/blender-4.5.11-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 -P studio/hand_capabilities.py -- --run new-thumb-support --support-from final --thumb-support-from thumb-refine --thumb-pose thumb-plane-m20
python studio/hand_capabilities_validate.py outputs/hand-capabilities/new-thumb-support/manifest.json
node studio/validate_gltf.mjs outputs/hand-capabilities/new-thumb-support/one-hand-support.glb
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_capabilities_capture.mjs --run new-thumb-support
python -m unittest discover -s tests -v
python -m http.server 8765 --bind 127.0.0.1
```

The aggregate validator still exits **2 / PARTIAL** because intentionally failed
controls remain included. The selected support case passes its technical checks.
Missing or stale review never grants visual approval. A newly changed thumb pose
needs its own actual image review, not copied approval. Builds and captures
refuse to overwrite an existing destination.

Viewer: `http://127.0.0.1:8765/studio/hand-capabilities.html?run=thumb-support20&case=one-hand-support`.
Comparison: `http://127.0.0.1:8765/outputs/hand-capabilities/thumb-support20/review.html`.
These are static studies; no new MP4 or animated exercise is claimed.

## Validation and preservation

- **159 unit tests PASS in 46.296 s**, including wrong-axis/unexpected-digit/mesh
  rejection and reviewed-thumb byte gates.
- **15 GLB validations PASS** across the nine-case angle packet and six-case
  selected support packet: zero errors; the existing disclosed skinned-mesh
  non-root warning remains. Other consumers are untested.
- A fresh `thumb-reproduce` build reproduces all six selected-packet GLB hashes
  with the same generator hash.
- Chromium **145.0.7632.6**: final reviewed capture has **67 screenshots**;
  163 nodes per case agree within **0.997 µm**, below the unchanged 10 µm gate.
  All five missing/stale sidecar scenarios fail closed for the relevant status.
- Peak one loaded asset/mixer, three geometries, one texture, two programs;
  all reach zero on disposal. This is a lifecycle measurement, not a frame-rate
  or mobile performance claim.
- The task-start **2,660-file** hash inventory, including all previous protected
  assets and individual-hand evidence, remains unchanged. Six existing user
  edits remain unstaged. Generated outputs and cached references stay local.

Pinned toolchain/source provenance is inherited from the
[individual-hand report](MPFB_HAND_CAPABILITIES_REVIEW.md). The existing exact
goblet reference packet was rechecked and inspected; it does not establish this
horizontal one-hand diagnostic as an exercise technique. Movement, anatomy,
public use and human approval remain unapproved. Strong-model geometry and
integration ownership was retained; no unsupported lower-cost savings claimed.

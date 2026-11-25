# Reusable hand deformation review

2026-11-25 · continuation of `386a6dc` · `codex/reusable-hand-deformation`.

**PARTIAL: reusable implementation delivered; natural full fist FAIL; agent visual
assessment PARTIAL; human/anatomical approval PENDING.** The isolated middle-PIP
cycle remains a scoped technical PASS. Handhold reintegration, equipment contact,
bilateral fitting and exercise promotion remain blocked. No protected mesh,
equipment, Heatsy result or tolerance was replaced.

## Review the result

- [Interactive comparison and arbitrary joint controls](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-reusable-portable).
- [Eight standard-GLB 320 px video loops](http://127.0.0.1:8765/outputs/hand-capabilities/deform-reusable-portable/capture-reviewed/preview.html).
- [Two development reference loops](http://127.0.0.1:8765/outputs/hand-capabilities/deform-reusable-portable/live-reviewed/preview.html).
- [Before](../outputs/hand-capabilities/deform-reusable-portable/capture-reviewed/full-original-palm-960.png),
  [after](../outputs/hand-capabilities/deform-reusable-portable/capture-reviewed/full-compact-palm-960.png),
  [three-quarter exact-reference comparison](../outputs/hand-capabilities/deform-reusable-portable/live-final/three-exact.png).
- [PIP GLB](../outputs/hand-capabilities/deform-reusable-portable/pip-compact.glb),
  [full-hand GLB](../outputs/hand-capabilities/deform-reusable-portable/full-compact.glb),
  [independently timed GLB](../outputs/hand-capabilities/deform-reusable-portable/heldout-compact.glb).

The existing viewer retains synchronized cameras, playback, frame stepping,
weights, skeleton and strain overlays. New controls select a digit, MCP/PIP/DIP
angles, held-out presets, corrective toggling, wireframe and exact reference.
Live RBF evaluation and CPU DQS are explicitly **development-only**. Ordinary
exported clips use standard skeletal and morph-weight animation. Slider bounds
are construction bounds, not a claim that every pose inside them is valid.

## Implementation and diagnosis

[Methods and license research](HAND_REUSABLE_METHODS.md) assessed angle-driven
shapes, PSD/RBF interpolation, weight calibration, volume preservation and sparse
storage against primary sources. No external add-on or restricted model was
integrated. Existing NumPy/SciPy, Blender 4.5.11 and Three.js r170 were reused.
Research and native/reference review were delegated; integration and acceptance
claims were independently reviewed by the coordinator. No cost saving is claimed.

The implementation separates [calibration](../studio/hand_rig_calibration.py),
[fixed correction construction](../studio/hand_reusable.py),
[bounded MCP coupling](../studio/hand_reusable_coupling.py),
[export](../studio/hand_reusable_export.py) and validation. Calibration estimates
joint centres from mesh cross sections, compensates child rest transforms and
redistributes each digit's existing influence mass longitudinally. These are
engineering estimates, not measured anatomical axes. Topology is unchanged.

The four-influence limit was a real obstacle: preserving neighbouring palm/digit
influences left 127–279 vertices per digit unmodified in the bounded four-slot
experiment. An offline eight-influence reference removes those skips; 740 vertices
use more than four influences. Runtime GLB skinning remains four-influence LBS;
pre-skin corrective targets reproduce the richer authoring surface approximately.
Weights are normalized and neutral positions are preserved within about 0.14 µm.

Each digit has a fixed 112-pose MCP/PIP/DIP grid. Joint position/normal residuals
are decomposed into 12 SVD directions and driven by cubic RBF interpolation over
angles. A separate fixed 81-pose, four-MCP grid contributes 12 coupled directions.
It does not model every cross-digit MCP/PIP/DIP interaction. The held-out poses
and clip timing do not generate or refit any corrective shapes. Frozen NPZ data
and their hashes are recorded in `outputs/hand-reusable/library-*/library.json`.

The successful PIP library uses the previous centred-pivot/wide-weight reference.
Its 13 internal targets become 25 exported targets. The full library has 61
internal targets and 121 exported targets. Positive/negative target pairs preserve
signed basis contributions using nonnegative weights. This addresses an observed
negative-weight range clipping issue in the pinned Blender importer: its range
calculation examines only the first weight. The prior signed export failed native
parity by about 2 mm; the paired export passes the unchanged 10 µm gate.

Normal discontinuities at duplicated mesh seams were reduced by area-weighted
normals on rest-welded vertices, transformed back through the actual linear
skinning normal map. Neutral **positions** are preserved; neutral normal shading
is intentionally corrected. No topology changes or lighting tricks hide geometry.
The local bulging/rounding remains visible in shaded and wireframe comparisons.

There are two remaining geometric mechanisms:

1. Even exact DQS with expanded weights fails some full-hand configurations.
   The distinct-finger trajectory fails 33/121 deformation samples, minimum edge
   ratio **0.472403**, below the unchanged 0.5 threshold. A witness edge between
   vertices 51739/66031 has different middle-finger joint mixtures. A separately
   phased trajectory passes this deformation-only screen, minimum **0.545243**;
   this is not continuous collision or anatomical acceptance.
2. Compact independent-digit corrections still miss nonlinear shared influences.
   Full-fist approximation error reaches **3.266 mm** at a vertex shared by middle
   and ring distal joints. The MCP-only coupling basis does not resolve it.

Evidence: [limiting witnesses](../outputs/hand-reusable/limiting-witnesses.json)
and [reference motion screen](../outputs/hand-reusable/reference-motion-screen.json).
These findings do not establish that MPFB topology is fundamentally unsuitable.

## Independent validation

| Capability / gate | Observed result |
| --- | --- |
| Isolated PIP standard clip | **PASS**, 361 samples, min edge 0.553389, zero proper crossings at five phases |
| Full distinct-finger clip | **FAIL**, 131/361 failed samples, min edge 0.462164; sampled crossings zero |
| Independently timed combined clip | **FAIL**, 54/361 failed samples, min edge 0.450167; sampled crossings zero |
| Four unseen isolated PIP angles | **PASS**; worst dense-reference approximation 0.0659 mm |
| Unseen single-digit MCP/PIP/DIP combinations | Several scoped passes; approximation 0.0088–0.2320 mm |
| Hook pose | **FAIL**, min edge 0.4823 |
| Fresh asynchronous combined pose | Scoped deformation PASS, but reference approximation 2.4874 mm |
| Full fist, cup, thumb opposition, pinch, spread+flexion | Full fist fails; remaining capabilities **NOT VERIFIED / not implemented** |
| Six GLB schema checks | Zero errors; inherited non-root skin warning, plus unused zero-weight joint-slot warnings on PIP export |
| Final Blender export correspondence | **PASS**, six clips × five phases, worst vertex error **1.4355 µm** |
| Browser correspondence | **PASS**, 9,987 vertices × 11 phases per clip, worst **0.2039 µm** |
| Live arbitrary pose correspondence | **PASS**, three poses; compact 0.2039 µm, CPU exact reference 1.3003 µm |
| Native eight-influence authoring reference | Vertex correspondence PASS; overall **PARTIAL** because separate rest-matrix component gate is 1.68e-5 |
| Automated tests | **217 PASS**, 86.090 s; sparse decode, saved-grid driver, calibration, normals, paired-weight interpolation included |
| Playback/lifecycle | Repeated seeks, closed holds, live-to-baked restoration, pause/step, bounded resources and fail-closed status checks PASS |
| Preservation/reproduction | 10,845 protected files unchanged; three reconstructed NPZ libraries and six rebuilt GLBs byte-identical |

Approximation to DQS is distinct from native/browser representation correspondence.
The latter still uses 10 µm. Collision tests sample five phases, not every frame.
Geometric ratios are not physiological joint limits, local-volume measurements or
proof of natural skin folds. Thumb/web articulation, continuous collision safety,
normal correspondence across renderers and mobile performance remain unverified.

Agent inspection covered actual shaded palm/side/dorsal/three-quarter captures,
wireframe, detailed PIP crops and decoded 320 px MP4 frames. Pinching and shading
improve; thick rounded finger contours, web transitions and the unchanged outward
thumb prevent a convincing fist. Some inherited camera presets include the other
hand or crop fingertips; rotate the comparison to inspect the complete surface.
No human approval is inferred. Relaxed/open anatomy remains pending review.
The [agent visual record](../outputs/hand-reusable/visual-review.json) hashes the
inspected images separately from automated validation.

## Size and performance

Decimal MB; complete standalone GLBs include body/rig and duplicate their fixed
library when distributed separately. A multi-clip release bundle is not built.

| Representation | GLB bytes | Targets | Sparse morph payload | Added weight channel |
| --- | ---: | ---: | ---: | ---: |
| Previous dense PIP | 63,935,624 | 33 | Dense | Path-specific |
| Original PIP mesh/rig/clip | 5,977,404 | 0 | 0 | 0 |
| Reusable PIP | 9,590,236 | 25 | 1,857,856 | 18,824 |
| Original full mesh/rig/clip | 6,010,604 | 0 | 0 | 0 |
| Reusable full | 15,748,492 | 121 | 7,829,440 | 88,328 |

Full and independently timed exports share the same fixed morph payload. Sparse
encoding reduces transfer size but Three expands arrays: measured position/normal
morph CPU storage is **42.58 MB PIP / 206.06 MB full**. GPU memory was not measured.
On this headless desktop, pair load times were 1.17–2.42 s, compact playback rAF
intervals 16.7 ms p50/p95. CPU reference was slower, approximately 33–50 ms rAF
intervals across captures; its update costs vary and are not GPU timing. No mobile
or browser-family compatibility claim follows. All ten MP4s are 320×320, 180 frames,
30 fps, six seconds; both preview pages play without loading Three.js or GLBs.

Library construction took 69.75 s PIP, 264.64 s full plus 44.01 s MCP coupling.
Exporting another full clip from the fixed library took about 2.0 s. See
[build measurements](../outputs/hand-capabilities/deform-reusable-portable/build.json),
[browser report](../outputs/hand-capabilities/deform-reusable-portable/capture-reviewed/report.json),
[live report](../outputs/hand-capabilities/deform-reusable-portable/live-final/report.json),
[audit](../outputs/hand-reusable/final-audit.json) and
[tests](../outputs/hand-reusable/tests.log). The preservation snapshot excludes
append-only server-error logs from the outset and includes the six pre-existing
user edits; those edits are not part of this commit.

## Reproduction and next milestone

Run from the repository with its existing dependencies and local toolchain.
Use fresh output names; generators refuse to overwrite evidence.

```powershell
python studio/hand_reusable.py --run library-pip-new --kind pip --rank 12
python studio/hand_reusable.py --run library-full-new --kind full --rank 12
python studio/hand_reusable_coupling.py outputs/hand-reusable/library-full-new --run library-full-coupled-new
python studio/hand_reusable_validate.py outputs/hand-reusable/library-full-coupled-new --fresh
python studio/hand_reusable_export.py --run deform-reusable-new --pip-library outputs/hand-reusable/library-pip-new --full-library outputs/hand-reusable/library-full-coupled-new
python studio/hand_lab_validate.py --run deform-reusable-new
python studio/hand_lab_native.py --run deform-reusable-new
Get-ChildItem outputs/hand-capabilities/deform-reusable-new/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python studio/hand_lab_browser_reference.py --run deform-reusable-new --extended
python studio/hand_reusable_browser_reference.py --run deform-reusable-new
python -m http.server 8765 --bind 127.0.0.1
# In another shell, with the server running:
node studio/hand_lab_capture.mjs deform-reusable-new capture-reviewed
node studio/hand_reusable_capture.mjs deform-reusable-new live-reviewed
python -m unittest discover -s tests -v
```

Choose **offline reusable deformation with an exact authoring reference** as the
continuation. First resolve the witnessed mixed-joint compression and contour in
the exact reference, then validate complete natural closure and thumb opposition.
Only after that should additional coupled compression bases or a hand-local runtime
representation be evaluated. The current CPU reference is diagnostic, not a proposed
production replacement. Do not add Handhold cylinder fitting until these prerequisites
and the existing review gates pass. Bilateral work remains blocked.

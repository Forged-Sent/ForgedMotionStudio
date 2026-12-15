# MCP and palm-web investigation

2026-11-26 · branch `codex/mcp-palm-web` · parent `0183a9b`.

**Scoped technical PASS; visual PARTIAL; human/anatomical approval PENDING.**
One bounded axis strategy removes the isolated middle-MCP compression failure
and visibly softens the local crease. It does not produce an accepted natural
fist. The previous PIP/PIP-DIP profile, source assets and thresholds are preserved.
Handhold, equipment fitting and bilateral work remain blocked.

## Finding and causal limits

The reproducible failure is edge **38395–47559**, rest length **4.159913 mm**,
with incident triangles **74562** (`47559,16276,38395`) and **74563**
(`47559,38395,67057`). Middle MCP60 alone compresses it to **0.496346×**.
Index MCP60 alone expands it to 1.230326×; flexing both gives 0.740288×.
PIP84/DIP49 alone leaves this particular edge at 1.000008×. These controls
separate the web failure from the previously corrected interphalangeal failure.

The current closure axis is inferred from the quaternion difference between
`thumb-plane-m20.glb` and `close-composite.glb`; that is a compound pose direction,
not an independently measured anatomical flexion axis. Middle MCP local axis
`[0.982909253, 0.000000530, 0.184090740]` is **10.6081°** from local X.
MPFB's local `defaultfingerhelpers.py` assigns first-segment X limits −10°..90°,
Y −5°..5° and Z −20°..20°, supporting X as its principal flexion convention.
This supports testing X; it does **not** prove the inferred direction anatomically
wrong or certify the native axis for this derivative rig.

The retained experiment changes only **`finger3-1.L` to local +X**. The index
axis and all other axes are unchanged. The fixed calibrated pivots, expanded
reference weights, runtime4 weights, source positions and thumb tracks are held
constant. No smoothing or proportions adjustment was performed. One strategy
was evaluated; no localized weight edit or additional pose-shape repair was fitted.

The axis intervention establishes a causal contribution from the transform/pose
convention interacting with mixed root weights. It does not establish a unique
root cause. At vertex38395, middle proximal ownership is 73.368%, middle
metacarpal22.862%, index proximal2.306%, index metacarpal1.129% and index PIP0.335%.
At47559 the corresponding values are 56.182%,23.108%,12.801%,7.549%,0.360%.
That differential ownership responds strongly when only one root rotates.

The calibrated middle pivot is `[0.5425147,1.0128601,0.28968623]` metres.
Its inherited shift from the source is approximately `[−9.355,−5.738,−3.542]` mm;
the index shift is `[−5.524,−6.837,−3.730]` mm. These are previous cross-section
estimates, not measured anatomical joint centres. World×inverse-bind residual
is **8.842e−7** maximum component in the current all-joint probe: no gross bind
corruption was found, but anatomical pivot placement remains unverified.

The witness has regular, consistently wound rest topology: its ten-face one-ring
has areas about2.858–3.979 mm² and minimum triangle angles30.85–38.57°.
There are no coincident duplicate endpoints. The source web silhouette is already
polygonal. Current evidence does not demonstrate insufficient topology or missing
skeletal degrees of freedom as the cause of this threshold failure.

## Measured comparison

The 0°..60° sweep uses0.5° intervals, followed by24 bisection steps at the first
failing interval. Original witness ratios decrease monotonically; the engineering
threshold crossing is bracketed by **59.422430158°..59.422430187°**. The candidate
has no witness crossing in that interval. This is numerical onset, not the first
perceptible skin defect; the visible crease changes continuously.

| Middle MCP60 measurement | Current reference | Native-X candidate |
| --- | ---: | ---: |
| Whole-hand minimum ordinary edge ratio | 0.496346 | **0.548193** |
| Witness38395–47559 ratio | 0.496346 | **0.566135** |
| One-ring minimum triangle area ratio | 0.563510 | **0.681882** |
| Minimum transported-frame normal dot | 0.833611 | **0.913473** |
| Largest absolute one-ring dihedral change | 33.431° | **22.748°** |
| Sampled middle-root vertex→index-root triangles | 6.592 mm | 7.616 mm |
| Local coincident-rest seam gap | 0 | 0 |

The candidate's new worst edge is **25235–25291**, not the original witness.
There are no transported-frame reversals in the measured witness patch. A
transported-normal dot is a material-frame fold indicator, not proof of a 3D
volume inversion. Dihedral comparisons are rigid-rotation invariant. Root samples
use fixed majority-influence MCP slabs (289 index and138 middle vertices); their
vertex-to-triangle distances are sampled separation indicators, not full surface
clearance or contact acceptance. The connected web itself is not a collision gap.

The candidate changes the actual trajectory: maximum surface displacement from
the previous pose is **15.619 mm** at middle MCP60 and **8.077 mm** at the fist
endpoint. It must therefore receive pose-direction review before promotion. This
is not a deformation-only change at identical world joint transforms.

Detailed evidence: [local diagnostics](../outputs/hand-capabilities/deform-mcp-web-01/web-diagnostics.json),
[root-surface samples and new worst edge](../outputs/hand-capabilities/deform-mcp-web-01/web-root-surfaces.json),
[provenance/preservation within exports](../outputs/hand-mcp-web/provenance.json).

## Regressions, export and performance

- **232 unit tests PASS**; new tests reproduce the MCP failure, require preserved
  PIP90/PIP84-DIP49 geometry, check single-axis isolation, transported normals,
  seam reporting, onset bracketing and output scope.
- Both current and candidate exact hybrid trajectories pass **361 samples** each
  for full and independently phased held-out motion: minima **0.573751×** and
  **0.586904×**, respectively, with zero failed samples. All five collision
  checkpoints per trajectory have **zero proper and zero margin crossings**.
- The original 0.5–2.0 ordinary-edge gate,0.1 area ratio,0.1 mm crossing margin
  and10 µm correspondence limits remain unchanged. Collision checks do not cover
  coplanar overlap, containment or all times continuously.
- Twelve static GLBs pass glTF schema validation: **zero errors**, one existing
  non-root-skinned-mesh warning each. They preserve base POSITION/NORMAL,
  runtime JOINTS/WEIGHTS, triangle order, joint names and thumb tracks exactly.
  Inherited calibrated binds are represented at float32 precision.
- Exact hybrid→decoded static export discrepancy is at most **0.011 µm**.
  Three.js checks9,987 vertices ×3 times ×12 files: maximum **0.204 µm**.
  Native Blender4.5.11 checks all vertices/joint heads at those times: maximum
  surface **1.358 µm**, joint **0.957 µm**. Native surface correspondence is
  symmetric nearest-vertex, not a topology/winding proof.
- The earlier exact-reference viewer also reproduces its four-case,11-phase
  browser comparison at **1.596 µm**, including its existing video-only previews.
- The prior strict native-reference rest-matrix **PARTIAL** remains unchanged
  (maximum component1.68085e−5). This milestone's static GLB import probe is a
  different test; its rest-matrix maximum8.73208e−6 does not supersede that result.
- Protected audit: **13,838 existing files unchanged**, including six user edits;
  original **1,139-file baseline unchanged**.
- Local measurements:12 static exports about12.29 s; four361-sample reference
  regressions240.82 s. Each GLB is about6.204 MB. Browser morph arrays are1,703,016
  bytes per model. Repeated selection retains1 geometry,2 textures and2 shader
  programs per slot, with no observed growth. No mobile benchmark is claimed.

These GLBs contain one exact static pre-skin position/normal morph and constant
weights, plus the posed skeleton. They contain the corrected surface without a
CPU sidecar. They are **static diagnostic bakes**, not a new reusable corrective
library, a validated animation between poses or an integrated production axis.
The continuous regression evaluates the exact hybrid separately.

Reports: [trajectory checks](../outputs/hand-capabilities/deform-mcp-web-01/web-regression.json),
[export checks](../outputs/hand-capabilities/deform-mcp-web-01/lab-validation.json),
[browser](../outputs/hand-capabilities/deform-mcp-web-01/capture-complete/report.json),
[native](../outputs/hand-capabilities/deform-mcp-web-01/web-native-final.json),
[prior viewer regression](../outputs/hand-capabilities/deform-contours-04/capture-mcp-regression/report.json),
[tests](../outputs/hand-mcp-web/tests-final.log),
[protected audit](../outputs/hand-mcp-web/preservation-final.json).

## Visual assessment and decision

Actual palm, dorsal, side, three-quarter, web, complete hand/forearm and320-pixel
renders were inspected, including neutral, isolated MCP and full endpoint poses.
The crease beneath the middle root is softer and the web pinch is reduced.
The full-fist difference is modest. The open pose is unchanged. The thumb stays
extended, fingers remain rounded with weak joint landmarks, and the palm and web
lack natural skin folds. Wrist continuity is unchanged in the inspected views.
At320 pixels the overall silhouette still fails to convey a natural closed fist.

The previously inspected private [fist photograph](../outputs/hand-contours/reference/fist.jpg)
was re-inspected as a qualitative reference, with its existing
[reference context](HAND_REFERENCE_CONTOURS_REVIEW.md). Its closed thumb and skin
folds reinforce those remaining limitations; no joint coordinates or movement
prescription were inferred. No third-party image was added to distributable assets.
The [visual review record](../outputs/hand-mcp-web/visual-review.json) identifies
the actual inspected files by hash; generating57 screenshots does not mean each
one received a separate visual approval.

Retain the axis candidate for review because its local technical and visible
improvement is reproducible. **Do not promote it automatically.** Continue MPFB
with a targeted review of the middle-finger flexion plane and knuckle trajectory,
then natural joint contours/skin folding and thumb closure as separate work.
Current evidence does not justify character replacement, global reweighting or
a larger corrective fit. Handhold, equipment grasps and bilateral remain blocked.

## Review and reproduce

- [Interactive comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-mcp-web-01): select a pose, Load comparison, drag to rotate; witness and silhouette toggles are optional. Time controls are disabled for static exports.
- [Image gallery](../outputs/hand-capabilities/deform-mcp-web-01/capture-complete/review.html), including57 matched screenshots and320-pixel views.
- [Annotated web](../outputs/hand-capabilities/deform-mcp-web-01/capture-complete/middle-web.png) · [unmarked web](../outputs/hand-capabilities/deform-mcp-web-01/capture-complete/middle-web-unmarked.png) · [full fist](../outputs/hand-capabilities/deform-mcp-web-01/capture-complete/full-palm.png).
- Middle-MCP [before GLB](../outputs/hand-capabilities/deform-mcp-web-01/middle-original.glb) / [candidate GLB](../outputs/hand-capabilities/deform-mcp-web-01/middle-native.glb).
- Fist endpoint [before GLB](../outputs/hand-capabilities/deform-mcp-web-01/full-original.glb) / [candidate GLB](../outputs/hand-capabilities/deform-mcp-web-01/full-native.glb).

Use fresh names; scripts refuse to overwrite existing evidence:

```powershell
python studio/hand_mcp_web.py --run deform-mcp-web-new
python studio/hand_mcp_web.py --run deform-mcp-web-new --diagnose
python studio/hand_mcp_web.py --run deform-mcp-web-new --roots
python studio/hand_mcp_web.py --run deform-mcp-web-new --regression
python studio/hand_mcp_web_native.py --run deform-mcp-web-new --report web-native-final.json
Get-ChildItem outputs/hand-capabilities/deform-mcp-web-new/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python -m http.server 8765 --bind 127.0.0.1
# Another shell:
node studio/hand_mcp_web_capture.mjs deform-mcp-web-new capture-complete
python -m unittest discover -s tests -v
```

The earlier `capture-final` timeout is preserved: capture mode hid the controls
before the automation attempted to click them. The completed capture invokes
the same handlers while hidden and passes; it did not alter rendered geometry.
Existing MP4s, equipment demonstrations, Heatsy evidence and PIP libraries remain
untouched. No new exercise or video is claimed by this static investigation.

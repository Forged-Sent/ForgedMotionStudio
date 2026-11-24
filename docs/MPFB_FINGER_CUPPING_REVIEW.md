# Isolated finger and palm cupping

**2026-11-23 — Small cupping articulation engineering PASS; one-hand support
appearance PARTIAL. Movement not assessed; human approval pending. Bilateral
optimization remains BLOCKED.**

Continues the [validated thumb milestone](MPFB_THUMB_ARTICULATION_REVIEW.md)
at `4518b64`, on local branch `codex/mpfb-finger-cupping`. The fixed −20° thumb
pose, source mesh attributes/topology, weights, inverse binds and equipment
geometry are preserved. No exercise animation, Heatsy repair or catalog asset
was replaced. These are experimental static diagnostics, not exercise guidance.

## What was tested

Six individual changes were exported, independently validated, and inspected at
960 and 320 pixels before combining their exact reviewed increments. Finger
axes use current root-to-child direction crossed with the fixed palm normal;
ulnar ray rotations use the fixed wrist-to-middle-MCP direction. Positive 15°
finger flexion lifts the digits; negative 10° ray rotation raises the ulnar
border. Neither axis is assumed to equal a bone-local Euler axis.

| Case | Rotation | Whole-hand edge range / rest | Engineering result |
| --- | --- | --- | --- |
| Index MCP | `finger2-1.L`, +15° | 0.523–1.802× | Technical and isolated contour PASS |
| Middle MCP | `finger3-1.L`, +15° | 0.587–1.802× | Technical and isolated contour PASS |
| Pinky MCP | `finger5-1.L`, +15° | 0.587–1.802× | Technical and isolated contour PASS |
| Middle PIP | `finger3-2.L`, +15° | 0.532–1.802× | Technical and isolated contour PASS |
| Pinky ray | `metacarpal4.L`, −10° | 0.587–1.802× | Technical and isolated contour PASS |
| Ring ray | `metacarpal3.L`, −10° | 0.587–1.802× | Technical and isolated contour PASS |
| Combined | Reviewed rays before fingers, parent before child | 0.537–1.802× | Technical PASS; coherent small cup, not a closed grasp |

The combined pose retains an extended ring finger and an uneven, open finger
contour. Index-base and middle-PIP compression are already near the unchanged
0.5× lower gate; increasing those angles was not justified by this evidence.

The validator independently reconstructs every expected joint transform and
the full skinned mesh. Maximum composite surface prediction error is **0.268 µm**.
All three thumb joint local/world matrices and **777 pure-thumb vertices** are
exactly unchanged. Mixed thumb/palm vertices move by up to **0.734 mm** under
their original weights; “fixed thumb” does not mean that every shared web vertex
is frozen. Unaffected body vertices are also checked independently.

Whole-hand, palm, moved-region, joint-boundary and expanded one-ring deformation
checks pass. No proper crossings were detected among the tested disjoint
majority-weight digit/palm triangle sets. These masks are engineering regions,
not anatomical ground truth. Mixed-region faces, coplanar contact and containment
are not a complete self-collision test. Cupping is tested at static endpoints;
no continuous cupping animation or intermediate contact guarantee is claimed.

## Equipment results and cause assessment

| Fixture | Actual palm-to-equipment surface gap | Maximum measured body/hand vertex penetration | Technical | Visual |
| --- | --- | --- | --- | --- |
| Prior fixed-thumb shaft support | 2.035412 mm | 0 mm | PASS | PARTIAL |
| Cupped shaft support | 2.035410 mm | 0 mm | PASS | PARTIAL: fingers still do not hold the shaft |
| Separate upright lower-head support | 2.616952 mm | 0 mm | PASS | PARTIAL: resembles balancing, insufficient visible restraint |

The first two rows are the matched before/after comparison. The third is a
**different static contact fixture**, not an improvement to the shaft grip or
an implementation of goblet upper-head support. Only the rigid equipment
placement differs: its original lower outer endcap rests over the proximal
palm/finger region. Actual polygonal endcap triangles are measured independently.
The unchanged contact gate is **<5 mm**; vertex penetration is **<3 mm**.
Neither surface proximity nor zero sampled penetration proves physical stability,
friction, force balance, secure finger closure or an intersection-free continuum.

The six cupping subtrees do not control the shaft's limiting thenar vertices.
Additional radial-ray predictions were bounded to +10°, then +5°; they were
analytical checks only, without exported GLBs or visual approval:

- Index ray +10° and +5° fail deformation (whole-hand ranges 0.445–2.343× and
  0.484–2.069× respectively).
- Middle ray +10° fails (maximum 2.174×); +5° passes deformation but slightly
  worsens the predicted shaft gap. None improves contact. These predictions
  were rejected, not added to the selected pose.

Existing skeletal degrees of freedom can produce these small bends. Independent
Blender/export/consumer parity provides no evidence of a coordinate-transform
fault. The remaining limitation involves which surface vertices the joints
influence and how the fixed mesh deforms under those weights. This experiment
does **not** distinguish skin-weight quality from topology/proportions as a
unique root cause; no mesh or weight intervention was made. A larger angle
sweep would risk compression without evidence that it fixes the support region.

Next milestone: inspect the limiting thenar/index-web triangles and their weight
gradients against matched hand references, then choose a bounded one-hand pose
experiment. Review the missing ring/distal closure separately before any new
combination. Keep the thumb and geometry frozen unless a later task explicitly
authorizes changes. Bilateral optimization remains blocked until convincing
single-hand support receives the required technical and visual review.

## Evidence, validation and reproducibility

All generated evidence stays local under `outputs/hand-capabilities/`:

- `cup-probe/`: six isolated cases, validation, 122 initial captures and review.
- `cup-composite/`: reviewed combination, 133 initial captures,
  `radial-analysis.json`, glTF summary and preservation record.
- `cup-shaft/`: `one-hand-support.glb`, original shaft contact, matched
  before/after review and 960/320 images under `capture/reviewed/`.
- `cup-flat-head/`: distinct upright `one-hand-support.glb`, review and captures.
- `cup-reproduce/`: fresh flat-head run reproduces all seven GLB hashes.

Run `python -m unittest discover -s tests -v`: **167 tests PASS, 74.507 s**.
Added regressions cover allowed articulation joints/axes, reviewed component
bytes, independent full-mesh/frozen-thumb validation, lower outer endcap
selection including reversed orientation, and conservative placement that
reports a contact failure rather than hiding a body blocker.

glTF validation: **14 unique GLBs covering 37 case entries, zero errors**, in
11.866 s. `NODE_SKINNED_MESH_NON_ROOT` retains the existing local-preview
disposition; `UNUSED_OBJECT` and `NODE_EMPTY` are informational. Case validation
retains the deliberate wrist-only failing control, so aggregate status remains
PARTIAL and validator exit code **2** is expected, never full acceptance.

Chromium **145.0.7632.6**: 163-node browser parity per case, maximum **0.997 µm**,
below the unchanged 10 µm limit. Each seven-case equipment capture uses at most
one live asset/mixer, three geometries, one texture and two programs; final
cleanup returns tracked resources to zero. Missing/stale review checks preserve
unreviewed status. These are resource counts, not frame-rate or mobile benchmarks.

The task-start inventory covers **3,256 protected files**, including the original
1,139-file baseline and previous hand/thumb evidence; all remain byte-identical.
Six pre-existing user edits remain outside the task commit. No generated outputs
are committed. Strong-model agents handled independent validation and bounded
read-only/capture work; lower-cost capability headroom was not demonstrated, so
no cost savings are claimed. Coordinator reviewed geometry, actual images,
integration and final status; human approval is still pending.

Pinned tools: Blender **4.5.11 LTS**, bundled NumPy **1.26.4**. Source body GLB SHA256
`d5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7`;
dumbbell `eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d`;
fixed-thumb GLB `9fdd880d83167e3ebc034f62fd85cbad62767331542e71dbd93dab4035771436`.
Each manifest records producer/tool revisions; validation and capture reports
bind the exact inputs by SHA256. Original licenses/provenance remain intact.

Use a **new** run name; existing evidence is never overwritten. In PowerShell:

```powershell
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_capabilities.py -- --run cup-new-probe --support-from final --thumb-support-from thumb-refine --thumb-pose thumb-plane-m20 --cup-tests
# After technical and rendered review of every component:
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_capabilities.py -- --run cup-new-composite --support-from final --thumb-support-from thumb-refine --thumb-pose thumb-plane-m20 --cup-combine-from cup-probe --cup-pose cup-composite
# Reproduce original shaft fixture from the reviewed composite:
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_capabilities.py -- --run cup-new-support --support-from final --thumb-support-from thumb-refine --thumb-pose thumb-plane-m20 --cup-support-from cup-composite --cup-pose cup-composite
# For the distinct upright fixture, add: --support-surface lower-head-base
python studio/hand_capabilities_validate.py outputs/hand-capabilities/cup-new-support/manifest.json
node studio/validate_gltf.mjs outputs/hand-capabilities/cup-new-support/one-hand-support.glb
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_capabilities_capture.mjs --run cup-new-support
```

Local review: [shaft comparison](http://127.0.0.1:8765/outputs/hand-capabilities/cup-shaft/review.html),
[isolated cases](http://127.0.0.1:8765/outputs/hand-capabilities/cup-probe/review.html),
[combined cup](http://127.0.0.1:8765/outputs/hand-capabilities/cup-composite/review.html),
[separate flat-head fixture](http://127.0.0.1:8765/outputs/hand-capabilities/cup-flat-head/review.html).
The rotatable viewer is `http://127.0.0.1:8765/studio/hand-capabilities.html?run=cup-shaft`;
select **One-hand shaft support** and **Arm context** to see the complete implement.
Static diagnostics add no new MP4; the existing squat/goblet videos remain unchanged.

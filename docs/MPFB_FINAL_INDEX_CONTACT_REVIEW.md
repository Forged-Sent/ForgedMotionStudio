# MPFB index-pad contact | Fixed transverse dumbbell

December 5, 2026 · Static study from `bea9cf1`

| Gate | Result |
| --- | --- |
| Six-region static technical contact | **PARTIAL.** The index progressed from zero qualifying faces to two edge-connected faces. The gate needs three. |
| Deformation, clearances and collisions | **PASS** for the stored near-miss. Both heads clear the arm and all five original contact patches still qualify. |
| Engineering visual | **PARTIAL.** The index looks slightly more seated at detailed scale. The remaining pad gap is hard to judge at 320 px. |
| Robustness | **NOT RUN.** The full static gate did not pass. |
| Human approval | **PENDING.** Movement remains unevaluated. Exercise animation, Handhold and bilateral fitting stay blocked. |

[Matched 960 and 320 px gallery](../outputs/hand-capabilities/final-index-reviewed/review.html) · [Five-region checkpoint GLB](../outputs/hand-capabilities/final-index-reviewed/control.glb) · [Rejected two-face GLB](../outputs/hand-capabilities/final-index-reviewed/index-rejected.glb) · [Sealed technical record](../outputs/hand-capabilities/final-index-reviewed/validation.json)

## A. Classify the original index faces

The `dumbbell-wrist-curl` packet and archived StrengthLog preview `ref.fff8fe1c93a7`, frames 26 and 39, show the transverse, underhand orientation. The head and viewing angle obscure the index pad. The target for this study comes from the actual exported tissue and exposed shaft in the [five-region checkpoint](MPFB_LITTLE_FINGER_REACH_REVIEW.md) and the [transverse frame](MPFB_TRANSVERSE_GRIP_REVIEW.md).

The control has a **0.281 mm** closest triangle gap. All **31** selected pad faces fail the per-face distance rule and **14** also fail the opposed-normal rule. All four samples per face lie inside the exposed shaft span. No pad triangle enters the shaft solid. The closest pair of neighboring faces `65598` and `65599` each has one corner at **2.010750 mm**. The best oriented three-face group is `65556`, `65557`, `65599`. Its worst corner is **3.310529 mm** away and its least-opposed normal dot is **−0.719850**, so this group primarily lacks distance coverage. The pad's posed/rest area ratios stay near 1× and its normalized triangle qualities span 0.394–0.932.

| Control face | Corner A mm | Corner B mm | Corner C mm | Centroid mm | Largest normal dot | Classification |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 65598 | 2.01075 | 1.27448 | 0.28105 | 1.17102 | −0.83102 | Near. One corner fails. |
| 65599 | 2.01075 | 0.28105 | 0.93487 | 1.06499 | −0.82458 | Near. Shares the failing corner. |
| 65556 | 3.31053 | 2.01075 | 0.93487 | 2.07482 | −0.71985 | Adjacent. Two corners and centroid fail. |
| 65557 | 3.31053 | 0.93487 | 2.15822 | 2.13454 | −0.80903 | Adjacent. Two corners and centroid fail. |
| 65731 | 11.25083 | 8.84374 | 9.64160 | 9.90666 | −0.03893 | Distance and normal fail. |

The full tables list every corner and centroid and its normal dot and exposure, welded neighbors, qualifying component, shaft penetration, head gaps, edge ratios and triangle quality. [Control face table](../outputs/hand-capabilities/final-index-reviewed/index-control-faces.csv) · [Near-miss face table](../outputs/hand-capabilities/final-index-reviewed/index-rejected-faces.csv)

## B. Targeted articulation and shaft obstruction

The only moving bones are `finger2-1.L`, `finger2-2.L` and `finger2-3.L`. Their neutral flexion axes are the ones sampled from the calibrated MPFB rig. The initial bone centers, local axes and held world axes are recorded in the experiment. The steering axis is the cross product of the neutral MCP flexion axis and neutral MCP–PIP direction. Its sign points the rotational lever at the limiting triplet sample toward that sample's actual nearest lateral shaft point. The resulting world direction is `(-0.038459, 0.988036, -0.149352)`. Both steering signs were evaluated within the same local window. [Joint and steering measurements](../outputs/hand-capabilities/final-index-reviewed/index-experiment.json)

The 980-pose grid used ±4° at MCP, ±6° at PIP, −6° to 0° at DIP since DIP starts at its sampled upper angle, and ±3° of steering. It kept the prior total MCP bound and evaluated the existing hybrid deformation at every pose. Every one of the 162 grid poses that qualified at the index pad had a proper shaft crossing at the unchanged 0.1 mm margin. Twenty-one also exceeded the existing 3 mm depth limit. In those 162 poses the nearest moved shaft vertex had signed clearance between **−3.690 and −0.866 mm**. The same-pose exact collision audit confirms the result independently of the conservative 0.2 mm solver guard. [Grid obstruction counts](../outputs/hand-capabilities/final-index-reviewed/grid-actual-collision.json)

## C. One local refinement

One bounded refinement started at the closest safe grid pose. It adjusted only the same three bones and steering parameter. The exported near-miss kept both previous corrective targets and appended one sparse position/normal target for the evaluated index region. The new pre-skin position delta was at most **0.2503 mm**. All geometry acceptance tolerances stayed fixed.

| Parameter | Control | Rejected near-miss | Change |
| --- | ---: | ---: | ---: |
| MCP flexion | 5.512288° | 5.012288° | −0.500000° |
| PIP flexion | 63.610566° | 64.740682° | +1.130116° |
| DIP flexion | 42.000001° | 42.000001° | 0° |
| MCP steering | 0° | −3° | −3° |

Faces `65598` and `65599` now qualify as a welded pair covering **7.538 mm²**, with worst sample **1.757 mm**. The next connecting face still has a corner at **2.998030 mm**, even though its centroid is **1.835599 mm**. The index's closest point is already **0.200 mm** clear. The fit reached the shaft clearance guard, the tested steering boundary and the sampled DIP upper bound. The three tested stages show a local conflict between seating enough of this curved pad and clearing the shaft. They leave feasibility outside the tested articulation envelope open. [Face overlay at 960 px](../outputs/hand-capabilities/final-index-reviewed/index-rejected-index-pad-960.png)

## Six-region measurements

The table reports closest surface gap in mm followed by the number of fully qualifying faces in the largest welded component. The unchanged index gate requires at least three connected faces, all three corners and centroid within 2 mm, opposed normals at dot ≤ −0.5 and all four samples on the exposed shaft.

| Region | Preserved checkpoint | Rejected near-miss |
| --- | ---: | ---: |
| Palm | 1.646 / 99 | 1.626 / 99 |
| Thumb | 0.325 / 7 | 0.325 / 7 |
| Index | 0.281 / 0 | 0.200 / 2 |
| Middle | 0.277 / 5 | 0.277 / 5 |
| Ring | 0.496 / 11 | 0.496 / 11 |
| Little | 0.735 / 11 | 0.735 / 11 |

All original face IDs still qualify in each of the five patches. The index influences 97 of the original 99 palm faces. Their vertices moved by at most **0.224 mm**. The wider palm region moved by up to **0.342 mm** and the thumb/index web by **0.040 mm**. The other four patches are point-for-point identical. The exact index/thumb and index/middle gaps are **34.939 mm** and **3.319 mm**, with zero proper crossings. The wrist, forearm and dumbbell frame remain exact.

## Clearances and deformation

- The negative head clears the arm by **0.500127 mm**, exactly matching the little-finger checkpoint. The positive head clears by **1.018983 mm**. Both have zero proper crossings. [Little-finger head detail](../outputs/hand-capabilities/final-index-reviewed/index-rejected-little-head-960.png)
- The near-miss has **zero** measured body vertex penetration, proper equipment crossings and proper hand self-crossings at the existing 0.1 mm margin. No measured index pad face enters the shaft solid.
- Hand edge ratios remain **0.578209–1.609711×**, with zero eligible edges outside 0.5–2× and no triangle below the 0.1× area limit. The wrist boundary and thumb web pass. The inherited forearm compression diagnostic remains 0.331573× outside the scoped hand gate.
- The selected export preserves 164 world node transforms, 69,122 body vertex positions, the source binary prefix, rest geometry, runtime weights and inverse binds. The maximum decoded position error is 0.00216 µm. [Measured export and region checks](../outputs/hand-capabilities/final-index-reviewed/validation.json)

## Visual review and robustness

The preserved control and the rejected near-miss share their cameras at 960 and 320 px. In the whole dumbbell, palm and dorsal views the poses read similarly. The detailed index projection shows the two newly qualifying pad faces and the remaining corner. The thumb/index web and little-finger/head crops show where the other contacts and clearance were preserved. No index pose earned acceptance. [Before detail](../outputs/hand-capabilities/final-index-reviewed/control-index-pad-960.png) · [After detail](../outputs/hand-capabilities/final-index-reviewed/index-rejected-index-pad-960.png) · [Full matched gallery](../outputs/hand-capabilities/final-index-reviewed/review.html)

The sensitivity perturbations require a full static pass. The stored near-miss already has a **0.998 mm** shortfall on the best connected triplet. The nearby trials establish a local tradeoff with shaft penetration. Continuous reach, force-bearing contact and motion remain unverified.

## Validation and preservation

- **304 unit tests** pass, including six new checks for per-corner qualification, convex solid penetration, steering direction, bounded DIP sampling, stale consumer evidence and contradictory geometry decisions.
- Both static GLBs and the manifest reproduced byte for byte. The five-region archived GLB is also preserved byte for byte and retains its own [reproduction evidence](MPFB_LITTLE_FINGER_REACH_REVIEW.md#validation-and-visual-review).
- glTF reports zero errors with the same five inherited warnings per asset. Blender 4.5.11 reaches **1.254 µm** maximum surface error. Chromium checks 70,959 skinned vertices per asset within **0.2774 µm**. Both browser capture profiles and resource lifecycle checks pass. Geometry and consumer artifacts are hash-bound in the [technical record](../outputs/hand-capabilities/final-index-reviewed/validation.json).
- **23,351 protected files** matched their recorded hashes, including the passing little-finger fixtures and six existing working-tree edits. [Preservation audit](../outputs/hand-capabilities/final-index-reviewed/preservation.json)

## Reproduce

Run from the checkout with the pinned local fixtures, Blender and Playwright Chromium. Use a fresh run name.

```powershell
$indexRun = 'final-index-new'
$env:OPENBLAS_NUM_THREADS = '1'
python studio/hand_final_index_contact.py --run $indexRun
foreach ($indexCase in 'control', 'index-rejected') {
    node studio/validate_gltf.mjs "outputs/hand-capabilities/$indexRun/$indexCase.glb"
}
& 'work/toolchain/blender-4.5.11-windows-x64/blender.exe' --background --factory-startup -P studio/hand_contact_blender.py -- $indexRun
node studio/hand_contact_capture.mjs --run $indexRun --capture-label contact --surface-parity
node studio/hand_capabilities_capture.mjs --run $indexRun --capture-label context
python studio/hand_final_index_review.py --run $indexRun --seal
python studio/hand_final_index_review.py --run $indexRun
python -m unittest discover -s tests -v
```

## Recommended next milestone

Evaluate one grip-specific distal pad corrective on the preserved head-clear pose. Target the remaining corner on the third face while holding the already-near surface, the five validated patches and the same collision and deformation gates. Review the held result before advancing the exercise or any bilateral work.

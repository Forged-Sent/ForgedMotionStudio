# MPFB coupled grip IK | Fixed transverse dumbbell

December 3, 2026 · Local static technical experiment · Input checkpoint `5bf5530`

| Status | Result |
| --- | --- |
| Static grasp | **BLOCKED.** Palm, thumb, middle and ring meet their contact gates. Index and little do not seat qualifying patches. |
| Deformation and collision | **PASS** in the existing hand, wrist boundary and thumb-web scope. Both heads clear the arm. |
| Engineering visual | **PARTIAL.** The middle and ring fingers wrap visibly. The little finger remains raised and the index reads as a shallow curl. |
| Movement and force stability | **NOT EVALUATED.** The comparison contains static holds. |
| Human approval | **PENDING.** Handhold and bilateral work remain **BLOCKED**. |

## Reference and method

Reviewed the `dumbbell-wrist-curl` packet and local StrengthLog preview `ref.fff8fe1c93a7`, frames 26 and 39. They show the underhand orientation and transverse equipment. The individual pad surfaces and thumb contact are partly occluded. The shaft station, exact pose and support constraints come from the [preserved transverse study](MPFB_TRANSVERSE_GRIP_REVIEW.md).

The experiment starts at the exact exported `coupled-refinement.glb` pose. It changes the twelve existing left index, middle, ring and little finger rotations together within their recorded individual bare-hand intervals. It uses each prior calibrated local flexion axis and the full sampled engineering interval for each joint. The previous ±15° limit was specific to that iteration's search. These intervals do not establish physiological joint limits.

Every trial evaluates the [existing hybrid reference surface](../studio/hand_reference_contours.py) with calibrated dual-quaternion skinning on the left non-thumb core and runtime linear skinning elsewhere. The reference's bind matrices and rest geometry exactly match the frozen asset. The archived compact library uses the same binds and joint indices, but eight stored weight components predate the validated repair of four vertices. The exact repaired-state evaluator avoids using those archived weights or interpolating bare-hand timeline morphs at the equipment pose. The fit uses actual deformed tissue faces, prioritizes welded three-face shaft patches and constrains hand compression, expansion, triangle area, solid clearance, and the existing palm and thumb patches.

One SLSQP invocation took **58.46 s** for 52 iterations and 1,376 reference surface evaluations on the local Windows run with one BLAS thread. It evaluated 6,918 vertices per trial, 6,662 in the dual-quaternion core. A single sparse static pre-skin morph encodes the selected pose for ordinary glTF skinning. Its maximum displacement in posed space is **4.560 mm** relative to linear skinning at identical joint angles. The comparison exports the frozen control, corrected fit and the same solved angles with the corrective disabled.

## Technical validation

Nearest triangle gap in mm, followed by qualifying connected face count. The original bands are 5 mm for palm and thumb and 2 mm for finger pads. A patch needs three welded edge-connected faces with all corners and centroids inside the lateral shaft span and normals opposed by a dot product of at most −0.5.

| Region | Frozen control | Corrected coupled IK | Same solved angles, linear skin |
| --- | ---: | ---: | ---: |
| Palm | 1.360 / 157 | 1.646 / 99 | 1.258 / 164 |
| Thumb | 0.325 / 7 | 0.325 / 7 | 0.325 / 7 |
| Index | 11.859 / 0 | 0.281 / 0 | 0.280 / 0 |
| Middle | 55.461 / 0 | 0.277 / 5 | 0.275 / 5 |
| Ring | 49.225 / 0 | 0.496 / 11 | 0.494 / 11 |
| Little | 27.522 / 0 | 25.694 / 0 | 25.795 / 0 |

The index witness is within 2 mm. Even the best index face has a sample at 2.01075 mm, so zero index faces meet the full distance rule. The little finger ends at its DIP upper bound and near its MCP lower bound. At the selected pose the negative head clearance constraint is active on little-finger vertex `66418`, and the shaft clearance constraint is active on distal index vertex `14395`. Both are optimizer guards at 0.2 mm. This identifies the active limits of the selected solution. Feasibility across other flexion planes and approaches remains unknown. [Pad diagnostics](../outputs/hand-capabilities/coupled-grip-ik-proof/contact-analysis.json)

The corrected export has **zero** measured equipment penetration and **zero** proper skin/equipment or hand self-crossings at the original 0.1 mm crossing margin. The original depth limit is <3 mm. Both heads remain clear by 0.200 and 1.019 mm, respectively. The hand's tested edge ratios range from **0.578209× to 1.609711×**, within 0.5–2×, with no tested triangles below 0.1× area. At the same angles, linear skinning reaches **0.062919×**, with 66 compressed edges, two collapsed triangles and 18 proper hand self-crossings. The existing forearm diagnostic still reaches 0.331573× on the byte-preserved arm, outside the scoped hand deformation gate.

## Export, consumer and preservation checks

- **Python:** 296 tests passed, including the four new contact topology, normal/exposure and static morph checks. Re-evaluating the full reference at the selected pose exactly matches the trial subset. Decoded candidate vertices match the reference to 0.000151 µm.
- **glTF:** All three files have zero schema errors and the same five inherited warnings. The skinned node is below the root and four recorded accessor slots have nonzero joint indices with zero weights.
- **Blender 4.5.11 LTS:** All three imports pass the 10 µm correspondence gate. The corrected candidate's maximum symmetric nearest-vertex gap is 1.254 µm. The equipment vertices and joint locations pass the same threshold.
- **Chromium 145 / Three.js:** Both matched capture profiles pass. The contact run compares 70,959 skinned vertices per GLB and reaches 0.2774 µm maximum error. It also checks camera identity, overlay endpoints, bounded resource ownership and disposal.
- **Preservation:** 23,026 unique protected files and all six pre-existing unstaged edits match their recorded hashes. The candidate preserves the source binary payload as an exact prefix, the rest geometry, topology, inverse binds, runtime weights, equipment mesh and shaft transform. 155 non-finger node transforms and 2,564 forearm, wrist-boundary and majority-thumb vertices are identical. Adjacent index-side web tissue can move with the finger rotations.

## Visual evidence and reproduction

The 960 px palm and finger-detail views show the middle and ring pads wrapping onto the shaft. The three-quarter view at 320 px preserves the improvement over the open control, but its perspective can make the floating index look seated. The palm view makes the raised little finger visible. The detailed same-angle A/B shows some root pinching with linear skinning. This distinction is subtle in the 320 px silhouette.

Open the [local matched gallery](../outputs/hand-capabilities/coupled-grip-ik-proof/review.html) for 320 and 960 px views and [measurement records](../outputs/hand-capabilities/coupled-grip-ik-proof/validation.json). The [corrected GLB](../outputs/hand-capabilities/coupled-grip-ik-proof/coupled-dqs.glb) is an experimental static surface. See the [source and constraints](../studio/hand_coupled_grip_ik.py) for the single solve. The `outputs` runs and upstream reference media stay local.

Run from the repository root with the existing generated fixtures, Python dependencies, installed pinned Blender and Playwright Chromium. Choose a fresh run name for each reproduction.

```powershell
$gripRun = 'coupled-grip-ik-repro'
$env:OPENBLAS_NUM_THREADS = '1'
python studio/hand_coupled_grip_ik.py --run $gripRun
foreach ($gripCase in 'control', 'coupled-dqs', 'same-angles-lbs') {
    node studio/validate_gltf.mjs "outputs/hand-capabilities/$gripRun/$gripCase.glb"
}
& 'work/toolchain/blender-4.5.11-windows-x64/blender.exe' --background --factory-startup -P studio/hand_contact_blender.py -- $gripRun
node studio/hand_contact_capture.mjs --run $gripRun --capture-label contact --surface-parity
node studio/hand_capabilities_capture.mjs --run $gripRun --capture-label context
python studio/hand_transverse_grip_review.py --run $gripRun
python -m unittest discover -s tests -v
python -m http.server 8765 --bind 127.0.0.1
```

The observed build result is `BLOCKED`. Use the live [rotatable proof](http://127.0.0.1:8765/studio/hand-capabilities.html?run=coupled-grip-ik-proof&case=coupled-dqs) or substitute the fresh run for a reproduction.

## Next decision

Characterize little-finger pad reach and negative-head clearance at this fixed station. Distinguish the sampled hinge plane from the hard geometry of the negative head before authorizing further fitting. Keep both established patches, the strict index patch requirement and all review gates in place.

# Localized MPFB index pad and fixed-shaft grip decision

December 5, 2026 · Local static experiment from `e80168c`

| Review | Outcome |
| --- | --- |
| Held-pose geometry | **STATIC TECHNICAL PASS.** Four connected index faces qualify and all five other patches retain their original faces. |
| Engineering visual | **PLAUSIBLE in the held view.** The index pad reads as rounded beside the middle finger. |
| Nearby static poses | **PARTIAL.** Four of seven single-axis perturbations retain every measured gate. |
| Movement and load-bearing behavior | **NOT EVALUATED.** |
| Human approval | **PENDING.** Exercise animation, Handhold and bilateral progression remain blocked. |

[Matched gallery](../outputs/hand-capabilities/index-pad-corrective-reviewed/review.html) · [Frozen two-face GLB](../outputs/hand-capabilities/index-pad-corrective-reviewed/control.glb) · [Localized corrective GLB](../outputs/hand-capabilities/index-pad-corrective-reviewed/index-candidate.glb) · [Sealed static measurements](../outputs/hand-capabilities/index-pad-corrective-reviewed/validation.json)

## Local surface diagnosis

The archived `dumbbell-wrist-curl` packet, StrengthLog preview `ref.fff8fe1c93a7` at frames 26 and 39, establishes a transverse underhand orientation. The dumbbell head and camera obscure the distal pad at the contact point. The existing fixture and actual exported tissue therefore define this contact trial. See the [transverse frame](MPFB_TRANSVERSE_GRIP_REVIEW.md) and [two-face near-miss](MPFB_FINAL_INDEX_CONTACT_REVIEW.md).

| Role | Actual face IDs and vertices |
| --- | --- |
| Original connected pair | `65598 = [47237, 65936, 51686]` and `65599 = [47237, 51686, 14366]` |
| Next connecting face | `65556 = [65931, 47237, 14366]` shares edge `47237–14366` with `65599` |
| Other face sharing the limiting corner | `65557 = [65931, 14366, 51658]` shares edge `65931–14366` with `65556` |
| Full one-ring of the limiting corner | `65552`, `65553`, `65555`, `65556`, `65557`, `65558` |

Vertex `65931`, welded ID `48389`, is weighted entirely to `finger2-3.L`. The opposite near-contact vertex `51686` stayed fixed. The best triplet's bad corner sampled **2.998030 mm** from the lateral shaft. The exact triangle closest-point vector gives **2.998033 mm**, oriented almost entirely across the shaft, with local unit direction `(0.000000, −0.608761, −0.793353)`. Its dot with the weld-smoothed tissue normal is **0.718**. The shaft's vertex radius is **17.000 mm**, with **141.000 mm** of exposed length. The check uses the actual polygonal sides and end geometry. [Full vertex, face and displacement inventory](../outputs/hand-capabilities/index-pad-corrective-reviewed/feasibility.json)

## One preflight and one corrective

The correction moves a connected region of the distal pulp in the measured direction. The compact geodesic taper ends at **8.497 mm**, where the first reachable welded vertex leaves the distal, pad-facing support. A second smooth taper anchors the existing near-contact tissue at **0.200 mm** of signed shaft clearance. Both tapers go to zero with zero boundary slope. UV duplicates receive the same world-space displacement.

The exact direction and a target gap of **1.800 mm** give **1.198 mm** of movement at the limiting corner. The signed-distance taper bounds displacement by **0.803** of each vertex's excess clearance above the fixed anchor, and the spatial taper can only reduce it. This establishes a vertex margin. The preflight separately checked the whole triangles and their neighborhood, including convex shaft entry, proper crossings, head clearance, the original faces and mesh deformation. All preflight checks passed before the GLB corrective was written.

The single `LocalizedIndexPad` target adds sparse POSITION and NORMAL deltas on top of the three archived targets. It moves **27 exported positions in 24 welded groups**, affects **69 triangles** and updates **54 normals**, including the adjacent shading ring. The three older morph targets and original binary payload remain intact. The rest mesh, topology, weights, inverse binds, equipment transform and all **167** node transforms match the control. **70,932** exported positions remain identical. The maximum exported position error against the preflight surface is **0.000029 µm**. [Geometry and export records](../outputs/hand-capabilities/index-pad-corrective-reviewed/validation.json)

## Exported contact and deformation

| Region | Two-face control gap / faces | Corrective gap / faces |
| --- | ---: | ---: |
| Palm | 1.626 mm / 99 | 1.626 mm / 99 |
| Thumb | 0.325 mm / 7 | 0.325 mm / 7 |
| Index | 0.200 mm / 2 | 0.200 mm / 4 |
| Middle | 0.277 mm / 5 | 0.277 mm / 5 |
| Ring | 0.496 mm / 11 | 0.496 mm / 11 |
| Little | 0.735 mm / 11 | 0.735 mm / 11 |

The gaps in the table are each region's closest pad witness. The four connected index faces `65556`, `65557`, `65598` and `65599` cover **14.639 mm²**, up from **7.538 mm²**. The corner and centroid samples span **0.200–1.800 mm**, with **1.132 mm** median and **1.800 mm** worst corner. Median normal dot is **−0.958** and least-opposed dot is **−0.946**. All original qualifying faces remain valid. The minimum across the entire index digit and all dumbbell surfaces is **0.074 mm** in both cases. The index–thumb and index–middle gaps remain **34.939 mm** and **3.319 mm**. [Before face table](../outputs/hand-capabilities/index-pad-corrective-reviewed/index-control-faces.csv) · [After face table](../outputs/hand-capabilities/index-pad-corrective-reviewed/index-candidate-faces.csv)

Both head clearances remain **0.500127 mm** on the little-finger side and **1.018983 mm** at the other end. There is zero measured central-pose penetration and zero proper equipment and hand self-crossings at the 0.1 mm margin. No moved triangle enters the shaft solid. The calibrated hand passes the existing **0.5–2.0×** edge and **0.1×** area gates. Whole-hand edge ratios stay **0.578209–1.609711×**.

The corrected neighborhood spans **0.886–1.196×** edge length and **0.867–1.235×** triangle area relative to rest. Its maximum edge change from the held control is **19.59%**. There are no reversed faces, and the largest affected face turn is **16.34°**. The 44 edges that straddle the support boundary span **0.932–1.059×** rest length, with a maximum displacement gradient of **0.120 mm/mm**. Wrist and forearm surfaces remain fixed. The inherited **0.331573×** forearm edge minimum is still outside the scoped hand deformation gate. [Preflight neighborhood and boundary measurements](../outputs/hand-capabilities/index-pad-corrective-reviewed/feasibility.json)

## Matched visual review

The 960 px fingers view shows a rounded index pad beside the middle finger, with no obvious new pointed corner, flattening or crease. The shift is subtle even in the detailed views. The 320 px palm, dorsal and three-quarter silhouettes read consistently with the two-face control. The side camera shows where the head can occlude the contact, so the comparison includes targeted pad, thumb-web, and little-finger clearance views as well as a whole-arm view of both heads. The annotated pair projects the exact modified triangles. [320 px comparison](../outputs/hand-capabilities/index-pad-corrective-reviewed/localized-index-comparison-320.png) · [Detailed comparison](../outputs/hand-capabilities/index-pad-corrective-reviewed/localized-index-comparison-960.png)

## Static sensitivity

Each of the seven probes changes one input and holds the exported corrective at its fixed coefficient. The unperturbed grip preserves every original face. All probes keep a four-face index patch and both heads clear. Three fail collision or original-face preservation. The central export retains the original MCP, PIP, DIP and steering values.

| Probe | Result | Index-to-equipment minimum | Negative / positive head gap | Observation |
| --- | --- | ---: | ---: | --- |
| PIP −0.25° | PASS | 0.235 mm | 0.500 / 1.019 mm | Four index faces, all original patches retained |
| PIP +0.25° | FAIL | 0 mm | 0.500 / 1.019 mm | Five proper shaft crossings despite zero vertex depth |
| DIP −0.25° | PASS | 0.146 mm | 0.500 / 1.019 mm | The central pose starts at the prior DIP upper bound |
| Shaft radially toward pad 0.10 mm | FAIL | 0 mm | 0.500 / 1.019 mm | Five proper crossings and two original palm faces lost |
| Shaft radially away from pad 0.10 mm | FAIL | 0.173 mm | 0.500 / 1.019 mm | Two original little-finger faces lost |
| Shaft axially −0.10 mm | PASS | 0.074 mm | 0.600 / 0.919 mm | Four index faces, all original patches retained |
| Shaft axially +0.10 mm | PASS | 0.074 mm | 0.400 / 1.119 mm | Four index faces, all original patches retained |

All seven retain the whole-hand **0.578209–1.609711×** edge range. These probes establish a narrow static margin, especially in PIP flexion and radial alignment. Continuous motion remains unevaluated. [Probe details and per-face retention](../outputs/hand-capabilities/index-pad-corrective-reviewed/robustness.json)

## Validation and preservation

- **307 unit tests** passed, including the three corrective tests for taper limits, clearance bounds and face reversals.
- Both GLBs pass glTF validation with zero errors and five inherited warnings apiece. Blender 4.5.11 LTS agrees with the decoded candidate to **1.254 µm**. Chromium 145 compares all **70,959** skinned vertices within **0.2774 µm**. The existing tolerance is 10 µm. Both browser profiles pass matched capture and resource lifecycle checks. [Hash-bound consumer results](../outputs/hand-capabilities/index-pad-corrective-reviewed/validation.json)
- The repeat build uses the same field, with no additional shape or articulation trials. It reproduces the two static GLBs byte for byte. The separate [five-region fixture](MPFB_LITTLE_FINGER_REACH_REVIEW.md) and [near-miss evidence](MPFB_FINAL_INDEX_CONTACT_REVIEW.md) remain independently reproducible.
- **23,600 protected files** match their recorded hashes, including the prior experiments and six existing unstaged edits. [Preservation audit](../outputs/hand-capabilities/index-pad-corrective-reviewed/preservation.json)

## Reproduce

Use the pinned files already present in the checkout. Choose a fresh run name.

```powershell
$padRun = 'index-pad-corrective-new'
$env:OPENBLAS_NUM_THREADS = '1'
python studio/hand_index_pad_corrective.py --run $padRun
foreach ($padCase in 'control', 'index-candidate') {
    node studio/validate_gltf.mjs "outputs/hand-capabilities/$padRun/$padCase.glb"
}
& 'work/toolchain/blender-4.5.11-windows-x64/blender.exe' --background --factory-startup -P studio/hand_contact_blender.py -- $padRun
node studio/hand_contact_capture.mjs --run $padRun --capture-label contact --surface-parity
node studio/hand_capabilities_capture.mjs --run $padRun --capture-label context
python studio/hand_final_index_review.py --run $padRun --seal
python studio/hand_index_corrective_review.py --run $padRun
python -m unittest discover -s tests -v
```

## Architectural decision

Retain MPFB and the existing portable corrective path for this experimental held grasp. The next milestone is one isolated movement-feasibility test that tracks the same accepted patches and prevents the measured PIP and radial crossings. Use this static corrective as the control. Keep exercise animation and bilateral fitting behind their existing review gates.

# MPFB transverse grip movement feasibility

## Decision

| Gate | Result |
| --- | --- |
| Frozen six-region control | **Static technical PASS.** The export is byte-identical to the six-region control at `0f2ef3f`. |
| Nearby parameter robustness | **PARTIAL.** Six of 14 single-axis probes preserve every gate. |
| Isolated motion | **Technical PASS.** All 135 sampled GLB times preserve the six patches and the inherited geometric gates. Coherent translation passes independently. |
| Movement feasibility for exercise integration | **B · PARTIAL.** The tested articulation is small and has little clearance or contact margin. |
| Visual and human review | **Visual PARTIAL.** The hold reads underhand and the motion is barely visible at 320 px. Human, anatomy and exercise approval remain pending. |
| Handhold and bilateral | **BLOCKED.** |

## Static control

| Region | Connected qualifying faces |
| --- | ---: |
| Palm | 99 |
| Thumb | 7 |
| Index | 4 |
| Middle | 5 |
| Ring | 11 |
| Little | 11 |

The index patch measures **14.639 mm²** across faces `65556`, `65557`, `65598` and `65599`. The localized corrective moves the surface by at most **1.198 mm**. Both heads clear the hand and forearm by **0.500 mm** and **1.019 mm**. There is zero measured vertex penetration, triangle entry into the shaft, or proper equipment/hand crossing in the inherited scope. The minimum entire index-to-equipment gap is **0.073820 mm**. The closest thumb and middle finger tissue to the index is **34.939 mm** and **3.319 mm**, respectively.

The archived contact, head, deformation and equipment-transform records reproduced exactly. The frozen control SHA-256 is `8840193fb0a0e6f7cfb07029d136f64c332154145ef82f4633a4a8dd859aac70`. The report records the complete archive and axis-calibration fingerprints. The inspected [reference packet](../reference-library/packets/README.md) for `dumbbell-wrist-curl` identifies an underhand transverse shaft. The local StrengthLog preview `ref.fff8fe1c93a7` shows a supported forearm. Shaft occlusion prevents using it to assign individual pad targets or wrist angles, and this study does not recreate the exercise. [Static GLB](../outputs/hand-capabilities/grip-motion-reviewed/control.glb) · [Exact static measurements](../outputs/hand-capabilities/grip-motion-reviewed/static-control.json)

## Sensitivity and active constraints

All offsets are relative to the frozen hold. Each test changes a single joint or shaft coordinate. Corrective-weight comparisons are separate. The calibrated DIP is already at the prior 42° upper bound, so the DIP probes extend only.

| Variable | Passing offsets | Failing offsets and reason |
| --- | --- | --- |
| Index MCP | −0.25° | −0.50° loses two index faces. +0.25° and +0.50° cross the shaft. |
| Index PIP | −0.25°, −0.125° | −0.40° loses two index faces. +0.125° gives four proper crossing pairs. +0.25° gives five. |
| Index DIP | −0.50°, −0.35°, −0.25° | At −0.50° the worst index sample is already 1.998835 mm within the 2 mm band. |
| Shaft radial displacement | Neither ±0.10 mm offset | Toward the index pad gives five crossings and loses two palm faces. Away from that pad loses two little-finger faces. |

Faces `65556` and `65557` fail at shared index vertex `65931` as MCP or PIP extension opens the distal pad gap. Positive PIP flexion pushes three neighboring faces into the shaft. At +0.25°, body face `65616` (vertices `14366, 51686, 65939`) crosses equipment faces `27, 28`. Face `65618` (`51686, 14395, 47241`) also crosses `27, 28`, and face `65619` (`51686, 47241, 65939`) crosses `27`. All equipment faces are in primitive `0`. A vertex-only test gives **0 mm** intrusion at this pose. At +0.50° MCP, vertex `51686` reaches **0.001831 mm** into the convex shaft and six proper pairs also fail.

Moving the shaft toward the index repeats those five pairs and takes palm faces `77730` and `77731` beyond the 5 mm band at shared vertex `43251` (5.017755 mm). Moving it away loses little-finger faces `70016` and `70017` at shared vertex `15250` (2.020720 mm). Both heads, thumb and middle tissue separation, and the scoped deformation limits survive the probes. These failures come from gaps and local surface entry. In particular, an improved nearest index-pad distance can coincide with a shaft crossing. [Sensitivity matrix](../outputs/hand-capabilities/grip-motion-reviewed/sensitivity.csv) · [Exact witnesses and gate results for every probe](../outputs/hand-capabilities/grip-motion-reviewed/sensitivity.json)

## Tested movement and corrective

**Fixed shaft.** Only the left index MCP is driven. It extends from 0° to −0.25° relative to the control and returns over two seconds. Index PIP and DIP retain their local rotations. All non-index, wrist, forearm and equipment transforms are frozen. A full-weight corrective passes at −0.25° with a worst index sample of 1.917 mm. With a coefficient of 0.975, that end pose also passes at 1.947 mm. At the static angles, coefficients of zero and 0.5 lose the same two index faces. A coefficient of 0.85 passes with about 0.020 mm of remaining index gap margin. Reducing the coefficient to 0.95 does not clear +0.25° MCP flexion.

At full corrective strength, peak extension leaves 0.083 mm in the index contact band. A 2.5% taper changes the largest measured corrective displacement by about 0.030 mm, leaving about 0.053 mm in that band at the sampled peak. All 17 pre-export corridor samples pass. The export makes the fourth weight proportional to extension, from 1.000 at rest to 0.975 at the peak. The first three weights stay exactly 1.0. This local rule is limited to the measured interval. The existing POSITION/NORMAL targets, skin, original transforms and geometry bytes carry through. The decoder verifies actual quaternion and weight interpolation after export, with extra subframe samples near peak extension, and compares the loop boundary against the static grip. [Analytic preflight](../outputs/hand-capabilities/grip-motion-reviewed/corridor-preflight.json) · [Decoded path measurements](../outputs/hand-capabilities/grip-motion-reviewed/path.json) · [Animated GLB](../outputs/hand-capabilities/grip-motion-reviewed/index-motion.glb)

| Decoded path measure | Observed bound |
| --- | ---: |
| Samples / distinct decoded geometries / keys | 135 / 61 / 17 |
| Peak index displacement / largest intersample step | 0.233 mm / 0.00648 mm |
| Index-to-equipment minimum | 0.07382 mm |
| Contact-band margin, palm / thumb / index | 0.0322 / 0.3061 / 0.0531 mm |
| Contact-band margin, middle / ring / little | 0.4609 / 0.1096 / 0.0659 mm |
| Smallest shaft exposure margin | 2.9816 mm at the little finger |
| Least-opposed contact sample | Dot −0.6939 at the thumb, against a maximum of −0.5 |
| Head clearance minima | 0.5001 mm / 1.0190 mm |
| Thumb-to-index / middle-to-index minima | 34.9391 mm / 3.3189 mm |
| Global hand edge ratios / local corrective minimum area ratio | 0.57821–1.60971× / 0.86708× |
| Largest local corrective face rotation relative to the control | 0.640° |
| Vertex penetration / proper equipment crossings / hand self-crossings / changed faces entering solid shaft | 0 mm / 0 / 0 / 0 |
| First–last decoded vertex equality / maximum distance from the static control at the seam | Exact / 0.958 nm |

All control faces remain qualified. The inherited lower-forearm minimum edge ratio is 0.331573× and stays outside the scoped hand, wrist-boundary and thumb-web deformation gate. There are no screened collapsed triangles in those three regions. Finite sampling establishes this envelope at the stated resolution. It leaves unmeasured motion and grip forces outside the result.

**Coherent rigid control.** Five samples translate every scene root by up to +2 mm X and +1 mm Y (2.236 mm total). The relative hand-to-shaft surface changes by less than one nanometre, near the bound expected from floating-point skin weights. Both heads and all six patches retain their measured clearances and contacts. Wrist and finger joint configurations stay fixed relative to the character. Physically loading the shaft or articulating the wrist relative to the rest of the arm would require a separate experiment. [Rigid control report](../outputs/hand-capabilities/grip-motion-reviewed/rigid-control.json) · [Rigid endpoint GLB](../outputs/hand-capabilities/grip-motion-reviewed/rigid-control.glb)

## Visual evidence

The matched palm and three-quarter views show how the fingers wrap the shaft and how the thumb supports it from the opposite side. The detailed view shows no visible change in the forearm or gross silhouette at peak extension. The small motion is subtle even in close-up and barely reads at 320 px. The little-finger tip retains a sharp fold. The shaft and heads occlude some edges of the contact regions. Projected outlines identify those regions for review. [Local review page](../outputs/hand-capabilities/grip-motion-reviewed/review.html) · [Static 960 px](../outputs/hand-capabilities/grip-motion-reviewed/control-three-960-patches.png) · [Peak 960 px](../outputs/hand-capabilities/grip-motion-reviewed/index-motion-three-960-patches.png) · [Static 320 px](../outputs/hand-capabilities/grip-motion-reviewed/control-three-320-patches.png) · [Peak 320 px](../outputs/hand-capabilities/grip-motion-reviewed/index-motion-three-320-patches.png)

The 320 × 320 H.264 Quick Peek contains 60 frames at 30 fps in 22,510 bytes, with 56 distinct decoded frames and equal first and last frames. Chromium plays and loops the review page video without requesting Three.js or a GLB. The full frame strip supports review of the whole trajectory. The `Fixed-shaft index extension` case in the existing viewer exposes orbit, zoom, play, pause and scrubbing. Its shared playback help still refers to bare-hand cycles. [Quick Peek MP4](../outputs/hand-capabilities/grip-motion-reviewed/quick-peek.mp4) · [Frame strip](../outputs/hand-capabilities/grip-motion-reviewed/trajectory-frames.png) · [Little-finger/head crop](../outputs/hand-capabilities/grip-motion-reviewed/index-motion-little-head-960.png) · [Wrist and forearm](../outputs/hand-capabilities/grip-motion-reviewed/capture/index-motion-1000ms-wrist-960.png)

## Technical verification and preservation

- **311 unit tests passed** in 114.3 s, including four targeted movement regressions. The complete offline geometry build took **833 s** with one OpenBLAS thread. The Chromium session measured parity, exercised the viewer, made 70 screenshots, and encoded the Quick Peek in **26.0 s** on the same workstation.
- All eight GLBs validate with **zero errors and the same five warnings as the static control**. Warnings cover skinned mesh parenting and joint indices with zero weights. The accepted static asset is byte-identical.
- Blender 4.5.11 LTS and Chromium 145 compare all 70,959 exported body vertices, the rig joints and the dumbbell at nine motion times, including subframes. The strict **10 µm** correspondence gate is preserved. The maximum animated body-surface errors are **1.254 µm in Blender** and **0.278 µm in Chromium**. [Blender report](../outputs/hand-capabilities/grip-motion-reviewed/blender-parity.json) · [Chromium and resource report](../outputs/hand-capabilities/grip-motion-reviewed/capture/browser.json)
- **23,753 files** match all recorded protection hashes, including the original 1,139-file equipment baseline, previous hand/Heatsy evidence, and six existing working-tree edits. [Preservation report](../outputs/hand-capabilities/grip-motion-reviewed/preservation.json)

## Reproduction

Run these commands from the repository root with the pinned input archives, the existing Python geometry dependencies, Blender 4.5.11, Chromium for Playwright 1.58.2, and `ffmpeg`/`ffprobe` available. Choose an unused run name for a repeat. Keep old evidence intact.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$run='grip-motion-reproduction'
python studio/hand_grip_motion.py --run $run
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --python-exit-code 1 --python studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
Get-ChildItem "outputs/hand-capabilities/$run" -Filter '*.glb' | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python studio/hand_grip_motion_review.py overlays --run $run
python studio/hand_grip_motion_review.py seal --run $run --preservation work/grip-motion-preservation-final.json --visual-notes 'Record the observed visual result here.'
python -m unittest discover -s tests -v
python -m http.server 8765 --bind 127.0.0.1
```

Use the run name in `http://127.0.0.1:8765/studio/hand-capabilities.html?run=grip-motion-reproduction&case=index-motion`. Use `python studio/hand_grip_motion_review.py seal` with the run name, a current protected-file audit and an observed visual note to create the status sidecars and video-only review page. Human approval remains pending.

## Next milestone

Preserve the static fixture and isolated clip. Run one offline contact-aware one-hand trajectory feasibility trial on the same dumbbell. Coordinate shaft and palm motion while constraining the wrist and the six accepted contact regions. Before larger motion, require that it survives explicit perturbations on both sides of the trajectory and passes the same exported surface, collision and deformation checks. Keep exercise integration behind that result and human review.

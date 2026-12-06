# MPFB articulated grip transport

**Decision · PARTIAL.** The palm attachment transports the six-region grip across the sampled 20° elbow arc. The full motion gate fails on elbow and forearm deformation and arm self-crossings. This fixture has no fully passing articulated interval from the held pose. It remains an experimental contact attachment, with exercise, bilateral fitting and human approval blocked.

## Attachment and trial

The input is the reviewed six-region hold from `ca6c509`, SHA-256 `8840193fb0a0e6f7cfb07029d136f64c332154145ef82f4633a4a8dd859aac70`. The area-weighted centroid of the 99 retained palm faces defines the origin. The existing grip frame defines the right-handed axes in across, normal, longitudinal order. The attachment records two constant, scale-free transforms in metres, `wrist_from_palm` and `palm_from_equipment`. At a pose, the wrist's rigid world transform composed with those two matrices gives the dumbbell transform. This makes the same calibrated attachment usable with different motion paths for this rig and grip. A different rig, grasp or equipment setup requires a fresh calibration.

The plane comes from `upperarm02.L → lowerarm01.L → lowerarm02.L` in the frozen pose. Only `lowerarm01.L` flexes in local rotation. The elbow pivot, shoulder, torso, wrist local orientation and finger poses stay fixed. The four prior corrective coefficients stay at 1.0. The equipment follows the palm and retains its original geometry and size. The trial evaluates geometry only. The inspected `dumbbell-wrist-curl` reference `ref.fff8fe1c93a7` supports the underhand grip context. Its supported forearm and occluded grip supply no elbow trajectory or pad-angle measurements for this trial. [Attachment data](../outputs/hand-capabilities/grip-articulated-transport/attachment.json)

## Exported geometry and failure scope

The experiment exports and reloads 12 independent static GLB snapshots at 0°, 0.25°, 0.5°, 1°, 2.5°, 5°, 7.5°, 10°, 12.5°, 15°, 17.5° and 20° of elbow flexion above the control. At each snapshot the decoded mesh is skinned before running the existing six-region validator. The original connected patches, contact bands, shaft exposure, normal tests, penetration limits, hand self-crossings and head clearance rules stay in force. The GLB document can differ only at the elbow rotation and the dumbbell rotation and translation. The source binary payload is checked byte-for-byte.

The arm check applies the existing 0.5–2.0× edge bounds and 0.1× triangle-area floor to the forearm and the faces spanning the elbow. Transition faces include nonzero skin influences on both sides of the actuated subtree. The arm self-crossing check uses the existing welded-adjacency exclusion and 0.1 mm proper-crossing margin for changing relationships between transition, transported and stationary faces. Pairs wholly inside one stationary or transported group have no relative skeletal articulation. The existing hand check also runs separately at every pose. [Complete sample and witness report](../outputs/hand-capabilities/grip-articulated-transport/transport-validation.json) · [Compact table](../outputs/hand-capabilities/grip-articulated-transport/transport.csv)

## Contact and clearance | PASS at all 12 sampled poses

The measured elbow bend changes from **90.000° to 110.000°**. The wrist moves **92.803 mm** and the dumbbell center moves **126.790 mm**. Each original contact face remains qualified. The maximum measured movement of any retained patch vertex in dumbbell coordinates is **0.0871 µm**. The four grip correctives keep their original geometry and coefficients.

| Contact region | Retained faces | Smallest distance-band margin |
| --- | ---: | ---: |
| Palm | 99 | 0.032245 mm |
| Thumb | 7 | 0.306003 mm |
| Index | 4 | 0.199990 mm |
| Middle | 5 | 0.460833 mm |
| Ring | 11 | 0.109553 mm |
| Little | 11 | 0.065882 mm |

The least-opposed sample has a normal dot product of −0.693901 against a limit of −0.5. The smallest exposed-span margin is 2.982 mm at the little finger. The minimum shaft clearance is **0.073814 mm**. The negative head's minimum is **0.500126 mm**, measured on the little finger. The positive head's minimum is **1.018982 mm**. Whole-body vertex penetration, proper equipment crossings, changed-face shaft entry and proper hand self-crossings are zero in the existing scope. The wrist boundary remains within **0.749996–1.479267×** of rest edge length.

## Articulated arm gate | BLOCKED

The expanded arm measurements find **21 compressed transition edges** and **98 proper arm self-crossing pairs** at the held pose. The older forearm diagnostic reproduces its **0.331573×** minimum with seven compressed edges. Those measurements describe the old input under the new arm scope. Its six-region static grip result remains valid.

| Flexion above hold | Minimum elbow edge ratio | Elbow edges below 0.5× | Elbow triangles below 0.1× area | Arm self-crossing pairs at the 0.1 mm margin |
| ---: | ---: | ---: | ---: | ---: |
| 0° | 0.331573× | 21 | 0 | 98 |
| 0.5° | 0.334869× | 22 | 0 | 98 |
| 7.5° | 0.329325× | 28 | 1 | 120 |
| 15° | 0.269517× | 37 | 7 | 131 |
| 17.5° | 0.254201× | 37 | 7 | 134 |
| 20° | 0.242041× | 39 | 6 | 131 |

The first sampled new compressed edge is `38746–67166` at +0.5°. The first sampled collapsed triangle is `[67173, 16419, 38756]` at +7.5°. At +20°, the worst measured edge `38748–47571` measures 2.000 mm against 8.262 mm in the rest mesh. Both vertices blend `upperarm02.L` and `lowerarm01.L`. The worst measured triangle area is 0.020738× at +15°. The largest passing sampled grip prefix is +20° and the fully passing arm-plus-grip prefix is empty. These thresholds apply to discrete samples. The exact onset between samples remains unknown.

## Comparison and scope of the decision

The [archived rigid control](../outputs/hand-capabilities/grip-motion-reviewed/rigid-control.json) translates everything together by 2.236 mm. All six regions qualify with at most 0.308 nm relative surface drift. It supplies a stationary-shape control for this analysis. The 20° elbow trial measures 1,322 faces spanning the elbow transition and records shape changes there. The retained palm and digit patches all lie in the transported subtree. Their very small dumbbell-relative motion and positive contact margins coexist with deformation at the elbow.

The exported samples establish the measured contact range. Continuous interpolation, wrist articulation relative to the forearm and exercise movement remain unverified. The failed arm gate keeps the new animation, rendered comparisons and looping preview ineligible. The static and rigid control results retain their original scope.

## Technical verification and preservation

- **315 unit tests passed**, including four new palm-frame and transport tests. The measurement run took 192.3 s with one OpenBLAS thread, and the full test suite took 157.8 s.
- Khronos validation found zero errors and the five inherited warnings in each of the 12 temporary static GLBs. Their hashes match the measured poses. Independent Blender 4.5.11 LTS and Chromium 145 checks at 0°, 10° and 20° stayed within 10 µm. The largest verified skin-surface discrepancies were 1.468 µm in Blender and 0.278 µm in Chromium. These are static import checks. [Consumer validation](../outputs/hand-capabilities/grip-articulated-transport/consumer-validation.json)
- All **24,008 protected file hashes** match, including the previous movement evidence, the original static grip and the six pre-existing working-tree edits. [Preservation audit](../outputs/hand-capabilities/grip-articulated-transport/preservation.json)

## Reproduction

From the repository root with the reviewed control archives available, choose a fresh run name.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
python studio/hand_grip_transport.py --run grip-articulated-transport-repro
python -m unittest discover -s tests -v
```

The report retains the hash of each decoded pose. The temporary GLBs are scoped to the measurement run.

## Recommended next milestone

Investigate a coordinated grip-and-arm solver that preserves the calibrated palm attachment and explicitly constrains elbow and forearm deformation and collisions. The current attachment already preserves the measured contact patches. A useful solver comparison must show that shoulder, elbow and wrist coordination, together with any separately validated elbow deformation correction, can clear the arm gates. Retain the digit poses as the control for that comparison.

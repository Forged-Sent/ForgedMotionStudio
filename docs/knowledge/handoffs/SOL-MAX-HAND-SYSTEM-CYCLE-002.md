# MPFB wrist mapping, static dumbbell contacts and elbow blend

2026-12-09–10 · `codex/sol-max-hands-20261209-223144` · cycle base `7c2789f1bdf4c422b57cb552b193b5b5155565b3` · overnight start `1879393b8d8c0e8933f53ab0da9d4377744301f3`.

| Capability | Result |
| --- | --- |
| Anatomical wrist, forearm and digit mapping | **PASS** for both sides at the tested static targets. MPFB local rotations reproduce the Handhold forward kinematics within (8.04 × 10⁻⁷) per matrix component. The exported palm roll misses its projected target by at most 0.000014°. |
| Static neutral and supinated one-hand holds | **BLOCKED** in all four cases. Each candidate keeps the measured palm patch and gains four little-finger contact faces. The thumb crosses the shaft and one head. The other three finger pads miss the shaft profile. |
| Relaxed four-second athlete with revised elbow weights | **PASS** for the sampled regional geometry and consumer readback. Peak forearm stretch drops from 2.073× to 1.986× with zero collapsed faces and zero proper crossings in the changed region. |
| Appearance and exercise motion | **PENDING** for human appearance and movement review. Curl and carry motion, bilateral holding, and a new variation ZIP are **NOT VERIFIED**. |

[Rotatable grip studies](http://127.0.0.1:8765/studio/hand-capabilities.html?run=named-grip-cycle002-final) · [320 px browser review](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/review-320.png) · [Four-second elbow and wrist comparison MP4](../../../outputs/realistic-athlete/wrist-elbow-cycle002/comparison/elbow-wrist-loop.mp4)

| Matching views | 320 px per model | 960 px per model |
| --- | --- | --- |
| Right supinated palm | [Open](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/r-supinated-open-palm-320.png) · [Guarded closure](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/r-supinated-candidate-palm-320.png) | [Open](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/r-supinated-open-palm-960.png) · [Guarded closure](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/r-supinated-candidate-palm-960.png) |
| Right supinated oblique | [Open](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/r-supinated-open-three-320.png) · [Guarded closure](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/r-supinated-candidate-three-320.png) | [Open](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/r-supinated-open-three-960.png) · [Guarded closure](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/r-supinated-candidate-three-960.png) |
| Left neutral wrist | [Open](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/l-neutral-open-wrist-320.png) · [Guarded closure](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/l-neutral-candidate-wrist-320.png) | [Open](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/l-neutral-open-wrist-960.png) · [Guarded closure](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/l-neutral-candidate-wrist-960.png) |
| Worst elbow phase at 0.356 s | [Right elbow](../../../outputs/realistic-athlete/wrist-elbow-cycle002/comparison/worst-edge-right-elbow-close-320.png) | [Right elbow](../../../outputs/realistic-athlete/wrist-elbow-cycle002/comparison/worst-edge-right-elbow-close-960.png) |
| Unloaded bottom wrist and descent palm | [Wrist](../../../outputs/realistic-athlete/wrist-elbow-cycle002/comparison/bottom-right-wrist-close-320.png) · [Palm](../../../outputs/realistic-athlete/wrist-elbow-cycle002/comparison/descent-right-palm-close-320.png) | [Wrist](../../../outputs/realistic-athlete/wrist-elbow-cycle002/comparison/bottom-right-wrist-close-960.png) · [Palm](../../../outputs/realistic-athlete/wrist-elbow-cycle002/comparison/descent-right-palm-close-960.png) |

The supinated views show the index, middle and ring fingers still open above the handle. The head occludes most of the thumb in the palm view. On the unloaded comparison the forearm change is subtle at 960 px and the wrist silhouettes coincide. The [original rejected athlete comparison](SOL-MAX-HAND-SYSTEM-CYCLE-001.md) shows the preceding wrist correction.

## Named rig and object-aware solve

[HandRig](../../../studio/hand_grip_rig.py) validates the exact glTF hierarchy against the inverse binds. Its wrist root is `wrist.L` or `wrist.R`, under the matching `lowerarm02`. It records the elbow, proximal/distal forearm, metacarpals, thumb CMC/MCP/IP and the four MCP/PIP/DIP chains. The index metacarpal sits 35.584 mm away and its frame differs by 109.204° from the wrist. The solver holds the metacarpals fixed and uses the measured segment pivots and palmar axes to transfer bounded candidate rotations into the original MPFB local frames. The two-link reach solves a target point and elbow pole, splits roll between the forearm bones and retains the neutral local wrist rotation. Out-of-range targets return an explicit unreachable result. [Calibration maps](../../../outputs/hand-capabilities/named-grip-cycle002-final/rig-calibration.json) · [Targets and rotations](../../../outputs/hand-capabilities/named-grip-cycle002-final/poses.json)

For each side the standing sample uses a common static station 45 mm outward and 23 mm upward from the inherited wrist. This off-thigh arrangement and the inward/forward palm directions are engineering inputs. The [exact curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) supplies descriptive text. The [carry packet](../../../reference-library/packets/farmers-carry-two-dumbbells.md) has no matching visual take, and the [high-bar packet](../../../reference-library/packets/high-bar-barbell-back-squat.md) describes a separate support arrangement. The inspected catalog view supplies the implement geometry. Grip closeups and source motion for the named exercise variations are missing. [Catalog dumbbell](../../../outputs/equipment-library/catalog-dumbbell.png)

The [offline adapter](../../../studio/handhold_grip.mjs) verifies the local MIT Handhold checkout at `270b74ee4d5c64f8e7d7ac19aea760115d3aba59` before importing the solver. It uses the unchanged procedural dumbbell at 1.0 scale with the exact catalog digest `eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d`. The exports inherit CC0 MPFB geometry and the original athlete skin weights, materials and inverse binds. The upstream MIT notice, equipment MIT notice and five athlete notices accompany the eight static files. The archived six-contact left hold matches its original GLB and validation hashes. [Manifest and source hashes](../../../outputs/hand-capabilities/named-grip-cycle002-final/manifest.json) · [Attribution](../../../outputs/hand-capabilities/named-grip-cycle002-final/ATTRIBUTION.md) · [Exact Handhold notice](../../../outputs/hand-capabilities/named-grip-cycle002-final/licenses/HANDHOLD-MIT.txt)

## Real shaft and head surfaces

The solver reports stable proxy contacts for all four requested placements. On the decoded meshes, the shaft sits 39.585 mm from the selected station along the palmar direction. An unobstructed shaft-only move in that direction requires 78.484 mm with the relaxed thumb. The open palm-seated poses have no feasible whole-implement axial shift in the tested ±15 mm window. The candidate changes only finger rotations from the identical open control. The export guard traces the threatened palm triangle through the original weights to the index and middle MCP controls and holds those controls at their open values.

| Exported candidate measurement | Observation across four cases |
| --- | --- |
| Palm patch | All 171 right or 172 left control faces retained. The closest shaft gap is 0.564 mm. |
| Little-finger pad | Four connected faces qualify at each pose. Closest shaft gap improves from 2.663 mm to 1.364–1.365 mm. |
| Index, middle and ring pad | Closest gaps are 38.395, 46.598 and 29.599 mm. None forms an accepted patch. |
| Thumb and implement | Shaft maximum depth 10.011 mm with 130 proper crossings. Thumb-side head maximum depth 17.663 mm with 103 proper crossings. The other head clears the body by at least 18.913 mm. |
| Skin | The quarter-step candidates retain a minimum hand edge ratio of 0.551× with zero collapsed faces or proper hand crossings. The next half-step reaches 0.457× against the unchanged 0.5× floor. |

These twenty-four pad measurements use the actual exported shaft triangles and the real skin in the two static orientations on each side. The source and solver provenance, named rig, case model, pose and exact notices are bound before the viewer shows a technical result. Altering the receipt, rig calibration, pose, MIT notice, source rig GLB or case GLB displayed NOT VERIFIED. [Surface measurements](../../../outputs/hand-capabilities/named-grip-cycle002-final/validation.json) · [Browser and fault controls](../../../outputs/hand-capabilities/named-grip-cycle002-final/capture/final/report.json)

A separate right-hand trial transferred only the archived hold's mirrored CMC rotation onto the guarded supinated candidate. Half of the rotation reduced shaft penetration from 10.011 to 7.988 mm and increased head penetration from 17.663 to 21.237 mm. The palm and little-finger patches survived. The full 25.6° CMC rotation increased head penetration to 24.882 mm and lost two palm faces despite passing the thumb-web strain check. This bounds the value of reusing the archived thumb pose at the new wrist station. [Exported CMC transfer diagnostics](../../../work/overnight/sol-max-hands-20261209/cycle-002/thumb-cmc-transfer/report.json)

## Independent unloaded elbow improvement

[One welded-neighborhood smoothing step](../../../studio/athlete_elbow_blend.py) adjusts 1,015 vertices with only the existing `upperarm02` and `lowerarm01` weights. The step uses 60% of the neighboring lower-arm weight average. Maximum weight changes are 0.063 on the left and 0.067 on the right. The export changes one weight buffer and preserves the skeletal tracks, source topology and materials byte for byte. At the original 0.356 s witness, the retired longest edges were `55865–66529` and `35898–59988`. Across 181 keys and midpoints, the new lower edge ratio is 0.678× and the upper ratio is 1.986×. The maximum local displacement is 2.251 mm. All vertices outside the two-bone edits and the return seam agree exactly. Proper crossings in the 1,930 changing faces and their nearby body faces are zero. The independent distal-arm/body clearance check retains lower bounds of 4.361 and 4.378 mm. [Geometry audit](../../../outputs/realistic-athlete/wrist-elbow-cycle002-repeat/geometry-review.json) · [Arm clearance](../../../outputs/realistic-athlete/wrist-elbow-cycle002/arm-clearance.json)

Both builds reproduce GLB `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`. At nine keyed and between-key poses, the control and revised models each agree with Blender within 1.916 µm and Chromium within 0.237 µm. The comparison MP4 decodes to 96 matching frames at 24 fps with 48.082 dB PSNR. The same blend applied to all four separately exported diagnostic arm orientations preserves the hand, wrist and equipment surfaces exactly, creates zero new arm crossings and stays at or below 1.917× arm stretch in those poses. The dumbbell interference persists. [Consumer and video checks](../../../outputs/realistic-athlete/wrist-elbow-cycle002/consumer-readback.json) · [Held-out arm cases](../../../outputs/realistic-athlete/wrist-elbow-cycle002/held-out-arms/report.json)

## Reproduce and verify

The prepared toolchain used Node 22.19.0, Blender 4.5.11 LTS `4db51e9d1e1e`, Chromium 145.0.7632.6, Three r170 and the existing local FFmpeg. Use new run names. The eight grip GLBs and solver output reproduced byte for byte. Each GLB passed the Khronos validator with one inherited warning. Static Blender readback reached 1.225 µm for skin and 0.069 µm for equipment, and Chromium matched 70,325 exported skin vertices within 0.248 µm. The prior held-viewer regression passed 40 deletion and substitution cases. [Static Blender report](../../../outputs/hand-capabilities/named-grip-cycle002-final/blender-parity.json) · [Prior hold smoke](../../../work/held-evidence-smoke/after-3hFDpD/report.json)

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$gripRun = 'named-grip-review-copy'
$elbowRun = 'wrist-elbow-review-copy'
$blender = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
python studio/hand_grip_study.py $gripRun
python studio/hand_grip_study.py $gripRun --verify
foreach ($model in (Get-ChildItem "outputs/hand-capabilities/$gripRun" -Filter '*.glb')) {
    node studio/validate_gltf.mjs $model.FullName
}
& $blender --background --factory-startup -t 2 --python-exit-code 1 -P studio/hand_contact_blender.py -- $gripRun
node studio/hand_capabilities_capture.mjs --run $gripRun --capture-label review --surface-parity
python studio/athlete_elbow_blend.py $elbowRun
node studio/validate_gltf.mjs "outputs/realistic-athlete/$elbowRun/elbow-blend.glb"
python pipeline/qa_glb.py "outputs/realistic-athlete/$elbowRun/elbow-blend.glb" studio/squat.json
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
~~~

The grip build and integrity check exit **2 / PARTIAL**. Elbow capture uses the [paired camera job](../../../work/pelvis-consumer-sol-max-cycle-002-elbow/job.json), [native sampler](../../../work/overnight/sol-max-hands-20261209/cycle-001/native_wrist.py), [Chromium sampler](../../../work/athlete-wrist-capture-cycle001.mjs) and [decoded MP4 audit](../../../work/overnight/sol-max-hands-20261209/cycle-002/check_elbow_consumers.py). The prepared suites passed 383 Python and 11 Node tests. The saved athlete browser smoke passed. The saved fixture and all six owner-edited files are preserved. [Suite logs and input custody](../../../work/overnight/sol-max-hands-20261209/cycle-002/) · [Saved athlete smoke](../../../output/playwright/studio-review/athlete-aqeaOL/report.json)

The recorded elbow verification used these commands with the prepared job and fresh output paths.

~~~powershell
& $blender --background --factory-startup -t 2 --python-exit-code 1 -P work/overnight/sol-max-hands-20261209/cycle-001/native_wrist.py -- work/pelvis-consumer-sol-max-cycle-002-elbow
node work/athlete-wrist-capture-cycle001.mjs work/pelvis-consumer-sol-max-cycle-002-elbow
python work/overnight/sol-max-hands-20261209/cycle-002/check_elbow_consumers.py
python studio/squat_arm_clearance.py outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb outputs/realistic-athlete/wrist-elbow-cycle002/arm-clearance.json
~~~

## Next engineering work

1. Qualify a thumb approach and pad orientation on the default athlete against the actual positive head and shaft. Preserve the measured palm patch and reject thumb-web collapse. Then test independent digit reach with the existing corrective basis at held-out asymmetric angles.
2. Use the smoothed unloaded elbow as a control for a bounded right-arm flexion target. Require a full contact and geometry pass at approach, turn and return before extending to the synthetic curl recipe or packaging a new motion.

# MPFB wrist and hand review for the four-second air squat

2026-12-09 · `codex/sol-max-hands-20261209-223144` · base `1879393b8d8c0e8933f53ab0da9d4377744301f3`.

**PARTIAL.** Both wrists now follow the calibrated MPFB neutral rotation relative to their distal forearms throughout the four-second clip. The relaxed candidate adds a light flexion and reduces finger spread. The wrist and hand screens pass. The inherited proximal forearm strain fails, and appearance and movement await human review. The existing athlete viewer retains its saved benchmark. [Local comparison](http://127.0.0.1:8765/outputs/realistic-athlete/wrist-cycle001/) · [Geometry report](../../../outputs/realistic-athlete/wrist-cycle001/geometry-review.json)

| Matched review | 960 px per model | 320 px per model |
| --- | --- | --- |
| Bottom, front | [Front](../../../outputs/realistic-athlete/wrist-cycle001/comparison/bottom-front-context-960.png) | [Front](../../../outputs/realistic-athlete/wrist-cycle001/comparison/bottom-front-context-320.png) |
| Bottom, side | [Side](../../../outputs/realistic-athlete/wrist-cycle001/comparison/bottom-side-context-960.png) | [Side](../../../outputs/realistic-athlete/wrist-cycle001/comparison/bottom-side-context-320.png) |
| Descent, oblique | [Oblique](../../../outputs/realistic-athlete/wrist-cycle001/comparison/descent-three-context-960.png) | [Oblique](../../../outputs/realistic-athlete/wrist-cycle001/comparison/descent-three-context-320.png) |
| Right wrist at bottom | [Wrist](../../../outputs/realistic-athlete/wrist-cycle001/comparison/bottom-R-wrist-close-960.png) | [Wrist](../../../outputs/realistic-athlete/wrist-cycle001/comparison/bottom-R-wrist-close-320.png) |
| Right palm at bottom, isolated | [Palm](../../../outputs/realistic-athlete/wrist-cycle001/palms/bottom-R-palm-close-960.png) | [Palm](../../../outputs/realistic-athlete/wrist-cycle001/palms/bottom-R-palm-close-320.png) |
| Left palm at bottom, wrist-only control | [Open](../../../outputs/realistic-athlete/wrist-cycle001/open-palms/bottom-L-palm-close-960.png) | [Open](../../../outputs/realistic-athlete/wrist-cycle001/open-palms/bottom-L-palm-close-320.png) |

The [side loop](../../../outputs/realistic-athlete/wrist-cycle001/comparison/athlete-side-loop.mp4) and [right wrist loop](../../../outputs/realistic-athlete/wrist-cycle001/comparison/athlete-wrist-loop.mp4) show the saved export on the left and the relaxed candidate on the right. Both decode to 96 frames at 24 fps. The local comparison has the standing, descent, bottom and return poses for both hands. Palm insets hide the body triangles that would occlude the hand from its palmar side. They retain the same skinned hand triangles and material. The prior [open and closed MPFB review](../../HAND_THUMB_OPPOSITION_REVIEW.md) remains a separate bare-hand study.

## Cause and change

The normalized Counterbalance motion gives the hand and forearm the same world direction. The Blender retargeter independently aims both bones from their own rest directions. The exported wrists consequently sit as much as **13.308°** from their neutral local rotations even though the directions coincide in the source. The saved athlete and its muscle-overlay parent reproduce the identical transforms and geometry. The prior neutral fixture's left wrist had the neutral local rotation and a coherent open shape. The right-side calibration comes directly from the original mirrored MPFB rest and inverse bind. The cached ACE side stills showed changing unloaded arm positions. The StrengthLog sequence showed clasped hands. The references establish no calibrated wrist angle for the authored take. [Source and reference](../../../reference-library/exercises/squat/air-squat.md) · [Paired motion and static controls](../../../work/overnight/sol-max-hands-20261209/cycle-001/diagnosis.json)

The same bent appearance is visible on the muscle-overlay control. The wrist-only trial keeps the skin and material data and reduces the measured wrist compression. On the selected wrist-band faces, the largest shader-corner to posed-face normal angle at bottom is 26.16–26.68° in the saved athlete and 26.70–27.22° in the wrist-only trial. The geometry improvement persists while this normal discrepancy remains. [Matched material control](../../../work/overnight/sol-max-hands-20261209/cycle-001/bottom-R-close-960.png) · [Wrist-only diagnostic](../../../work/overnight/sol-max-hands-20261209/cycle-001/trial-wrist.json)

[The unloaded hand preset](../../../studio/hand_relaxed.py) checks each `wrist.*` joint under its `lowerarm02.*` parent and validates the neutral local frame against the exported inverse bind. The optional finger preset derives mirrored flexion axes from the palm and the digit rest frames, then adds a small increase in flexion toward the little finger. It retains the thumb pose and rejects an input with existing finger articulation. The wrist-only and relaxed GLBs replace two and 26 local rotation tracks respectively. All input timestamps, skin weights, inverse binds, positions, normals, materials and other tracks are byte-preserved. The full geometry audit measured zero displacement outside the vertices influenced by the two wrist subtrees, zero wrist travel difference against the saved athlete, and an exact return to the first surface. The stronger finger trial failed the existing 0.5× ordinary-edge limit on both hands at 0.447×. [Rejected trial](../../../work/overnight/sol-max-hands-20261209/cycle-001/trial-relaxed.json)

| Gate | Observed result |
| --- | --- |
| Neutral wrists | **PASS** at 181 keys and midpoints. Residual rotation was 0.0000018° or less. The worst wrist-boundary edge rose from 0.642× to 0.828× rest length. |
| Hand and thumb-web deformation | **PASS** for both presets through all 181 samples. The relaxed hand's shortest qualifying edge was 0.607×. There were zero collapsed faces and zero proper nonadjacent hand crossings at the seven named phases. |
| Proximal forearm | **BLOCKED.** The inherited edge exceeded 2× in 58 samples per side. At key 8, 0.356 s, edge `55865–66529` on the left and `35898–59988` on the right reached 2.073×. The endpoints are blended between `lowerarm01` and `upperarm02`. The unchanged witnesses locate the next correction at the elbow transition. |
| Body clearance and original motion | **PASS** for the sampled distal surfaces. The left and right arm-to-body separation lower bounds were 4.361 and 4.378 mm across 181 samples, and both arm travel paths were preserved. OpenGym QA passed 61 samples for each export. |
| glTF and consumers | **PASS** for the measured scope. Khronos reported zero errors and one inherited warning per export. Blender 4.5.11 LTS `4db51e9d1e1e` and Chromium 145.0.7632.6 with Three r170 matched the raw export over nine keyed and interpolated poses, with 2.016 µm maximum surface error and 0.000043° maximum arm-joint rotation error. |
| Preview integrity | **PASS** at 320 px. The local comparison played the recording and returned **NOT VERIFIED** for each of seven injected missing or changed files, with recovery on exact restoration. It binds the build, input and candidate GLBs, license files, reports, stills and MP4s. |
| Appearance, movement, equipment | **PARTIAL** visual candidate. The close-ups show the lighter wrist deviation and softer digit silhouette. Knuckle and fingertip detail remain coarse. Human appearance and movement review are **PENDING**. Loaded hand and bilateral grip capability are **NOT VERIFIED** by these clips. |

[Build inputs and notices](../../../outputs/realistic-athlete/wrist-cycle001/build.json) · [Blender and Chromium readback](../../../outputs/realistic-athlete/wrist-cycle001/consumer-readback.json) · [320 px integrity test](../../../outputs/realistic-athlete/wrist-cycle001/local-review-browser.json) · [Preservation check](../../../work/overnight/sol-max-hands-20261209/cycle-001/preservation.json)

## Reproduction on the prepared checkout

```powershell
python studio/athlete_wrist_build.py wrist-repeat
python studio/athlete_wrist_validate.py wrist-repeat
node studio/validate_gltf.mjs outputs/realistic-athlete/wrist-repeat/open-neutral.glb
node studio/validate_gltf.mjs outputs/realistic-athlete/wrist-repeat/open-relaxed.glb
python pipeline/qa_glb.py outputs/realistic-athlete/wrist-repeat/open-neutral.glb outputs/realistic-athlete/wrist-repeat/open-relaxed.glb studio/squat.json
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
```

The geometry command returns **2 / PARTIAL** for the inherited forearm failure. The two generated GLBs reproduced byte for byte. The neutral digest is `f7bccfb7b8425c3da7975ffba90c32b8fce675beacb92fd4d9ab053d0156f036` and the relaxed digest is `57304739e08b0af931eb1a13f3cf25d2654965ebcd394a4d8af8ef4bee79814e`. The saved athlete digest is `41119644afd267958c8fbc11375ff7a40626b846a3f1440a70e0aebc4b118f99`. Local capture inputs and scripts are under [cycle-001 evidence](../../../work/overnight/sol-max-hands-20261209/cycle-001/). The five existing athlete notices accompany both candidates. Handhold was inspected at `270b74ee4d5c64f8e7d7ac19aea760115d3aba59` with its MIT notice. These exports use the CC0 MPFB asset and inherited synthetic clip. They contain no Handhold source or outside motion.

Python 3.13 ran **377 tests PASS** and Node 22 ran **11 tests PASS**. The existing athlete browser smoke passed with the saved fixture and its digest. The six owner files, selected saved GLBs and original held-hand reports matched their pre-cycle SHA-256 values. [Python result](../../../work/overnight/sol-max-hands-20261209/cycle-001/python-unittest-final.log) · [Node result](../../../work/overnight/sol-max-hands-20261209/cycle-001/node-tests.log)

## Next review

1. Review the standing, descent and return wrist and palm views. Use the exact wrist attachment for the Handhold adapter. On the calibrated export, both `metacarpal1` origins sit 35.584 mm from their corresponding wrists and differ by 109.204° in local orientation. Qualify any neutral or supinated dumbbell hold for each working hand using measured skin and shaft contact. [Attachment transforms](../../../work/overnight/sol-max-hands-20261209/cycle-001/wrist-attachment.json)
2. Isolate the two proximal forearm witnesses and their adjacent blend. Keep the measured wrist baseline fixed while comparing a supported elbow transition against the full-cycle strain and crossing gates.

# Sol Max cycle 006 | Relaxed hands on the full MPFB air squat

**PASS for the sampled wrist and hand geometry. Appearance PARTIAL.** The existing athlete viewer now offers **Relaxed hands** as a selectable revision. Both wrists follow their calibrated neutral rotations and the thumbs sit closer to the finger row. Human appearance and movement decisions are pending. The hip and knee intersections at depth remain visible in the full-body comparison.

[Open Relaxed hands in Studio](http://127.0.0.1:8765/studio/?fixture=athlete-appearance&appearance=relaxed) · [Matched stills and loops](http://127.0.0.1:8765/outputs/realistic-athlete/wrist-relaxed-cycle006/review.html) · [Relaxed GLB](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/relaxed.glb) · [Portable review ZIP](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/review.zip)

The local viewer and gallery use `python studio/serve.py --port 8765` from the checkout.

## Cause and correction

The normalized Counterbalance frames give each hand the same direction as its forearm. The saved Blender retarget aims the wrist independently, producing up to 13.308° of relative rotation from the MPFB neutral. The retained Cycle 002 control already removes this offset and smooths the proximal elbow blend. Its thumb CMC, MCP and IP stay at bind as the four fingers relax. The current [geometry receipt](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/geometry.json) pairs both forearm and wrist matrices with the normalized directions at source keys 0, 29, 45, 75 and 90.

The [unloaded preset](../../../studio/hand_thumb_relaxation.py) turns the left and right CMC joints (`finger1-1.L/R`) 14° toward the fingers about the palm normal. The mirrored direction comes from the CMC-to-MCP segment and calibrated palm axis. Thumb MCP and IP, all wrist and arm tracks, the four other digits and the mesh bind are preserved relative to the neutral control. Smoothing is confined to 796 mixed web rows and uses the existing welded support with the palm and terminal pads pinned. There are no additional skin joints or morph targets. [Build and axis records](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/build.json)

The local air-squat media supplies movement context. The ACE side stills show the hands changing position through the rep. The StrengthLog example uses a clasped pose. This is a synthetic unloaded hand preset with no measured anatomical angles from those sources. [Exact packet and visual limits](../../../reference-library/exercises/squat/air-squat.md)

| Exported measurement | Saved athlete | Fixed neutral wrist | Same CMC angle, original web | Relaxed with web support |
| --- | ---: | ---: | ---: | ---: |
| Maximum wrist rotation from neutral | 13.308° | <0.000001° | <0.000001° | <0.000001° |
| Minimum wrist-band edge / rest length | 0.642× | 0.828× | 0.828× | 0.828× |
| Minimum thumb-web edge / rest length | 0.892× | 0.969× | 0.355× | 0.643× |
| Maximum proximal forearm edge / rest length | 2.073× | 1.986× | 1.986× | 1.986× |
| Left/right thumb-to-index tip gap at bottom | 93.386 / 93.170 mm | 83.959 / 83.867 mm | 66.938 / 66.676 mm | 66.938 / 66.676 mm |
| Right thumb-web shading corner, maximum at bottom | 23.819° | 23.819° | 115.818° | 64.130° |

The palm-plane change reduces the tip gap from the neutral control by 17.021 mm left and 17.191 mm right across the rep. Palmar tip depth changes by at most 0.013 µm. The silhouette change is visible on both hands. Fine knuckle shading and the wrist join still show in the largest close-ups. The bare-hand reference shows the open fingers and the distinct closed fist, including its side pocket. It remains a separate articulation fixture. [Earlier open palm](../../../outputs/hand-opposition/final-comparison/candidate-open-palm.png) · [Earlier closed side view](../../../outputs/hand-opposition/final-comparison/candidate-closed-side.png)

## Matched visual checks

Each still uses a shared camera and lighting for its pair. Palm views isolate the exported wrist and hand triangles to expose the normally occluded surfaces. The [gallery](http://127.0.0.1:8765/outputs/realistic-athlete/wrist-relaxed-cycle006/review.html) includes all four phases, both hands and the neutral-wrist control. Both comparison loops decode to 96 frames at 24 fps. [Side loop](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/side-loop.mp4) · [Right wrist loop](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/wrist-loop.mp4)

| Shared camera | 960 px per model | 320 px per model |
| --- | --- | --- |
| Front, standing 0.000 s | [Front](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/standing-front-context-960.png) | [Front](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/standing-front-context-320.png) |
| Side, descent 1.289 s | [Side](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/descent-side-context-960.png) | [Side](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/descent-side-context-320.png) |
| Oblique, bottom 2.000 s | [Oblique](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/bottom-three-context-960.png) | [Oblique](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/bottom-three-context-320.png) |
| Right wrist, bottom 2.000 s | [Wrist](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/bottom-R-wrist-close-960.png) | [Wrist](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/bottom-R-wrist-close-320.png) |
| Left wrist, descent 1.289 s | [Wrist](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/descent-L-wrist-close-960.png) | [Wrist](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/descent-L-wrist-close-320.png) |
| Right palm, return 3.333 s | [Palm](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/return-R-palm-close-960.png) | [Palm](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/return-R-palm-close-320.png) |
| Left palm, bottom 2.000 s | [Palm](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/bottom-L-palm-close-960.png) | [Palm](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/saved/bottom-L-palm-close-320.png) |
| Neutral wrist versus relaxed thumb, bottom 2.000 s | [Palm](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/neutral/bottom-R-palm-close-960.png) | [Palm](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/comparison/neutral/bottom-R-palm-close-320.png) |

## Verified scope

| Gate | Result |
| --- | --- |
| Sampled geometry | **PASS** over 91 keys and 90 midpoints. Zero proper crossings incident to the changed thumb surfaces against the entire skin and zero qualifying collapsed faces. The minimum bilateral distal-arm-to-body clearance lower bounds are 9.773/9.790 mm. This screen excludes weld-adjacent pairs, coplanar overlap and containment. [Clearance report](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/arm-clearance.json) |
| Motion and body isolation | **PASS.** Wrist trajectories against the saved export, both neutral-control wrist matrices, outside-hand-and-elbow body skin, other body joint matrices and the loop seam match exactly at all samples. The original sole-contact receipt remains applicable to the unchanged lower body. |
| Consumers and glTF | **PASS.** Khronos `2.0.0-dev.3.10` reports zero errors and one inherited warning per GLB. OpenGym checks pass 61 samples. Blender 4.5.11 LTS `4db51e9d1e1e` and Chromium 145.0.7632.6 with Three r170 read nine matching poses. The candidate's maximum indexed skin differences are 1.915 µm and 0.237 µm respectively. Arm and digit joint angles agree within 0.000068° on the candidate. [Readback and recordings](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/consumer-readback.json) |
| Studio and portable review | **PASS** for the measured workflow. The 320 px selector preserved camera and pose, downloaded the verified GLB, suppressed the verdict for eight missing or changed inputs, and recovered on exact restoration. The gallery verified both still sizes and decoded both camera files. The 29-member ZIP verifies its exact bytes, rejects 18 altered or missing members, decodes both videos and retains **PARTIAL** in its review recipe. [Local receipt](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/review.json) · [320 px gallery check](../../../work/overnight/sol-max-hands-20261209/cycle-006/gallery-browser.json) · [ZIP and custody audit](../../../work/overnight/sol-max-hands-20261209/cycle-006/audit.json) |
| Appearance, movement and equipment | **PARTIAL** appearance candidate, human decisions **PENDING**, loaded grips **NOT VERIFIED** by this study. The local source remains the 163-joint MPFB 2.0.16 CC0 asset and MIT synthetic motion. The applicable notices accompany the candidate. |

## Held-out thumb and index articulation

**BLOCKED** on the right web area gate. A separate 181-sample clip offsets thumb CMC, MCP, IP and index MCP/PIP on different schedules at fixed neutral wrists. The revised minimum on the right is 0.512× versus 0.157× on the original web. The original web has one proper crossing at 1.578 s and the supported case has zero. The left region passes. Right face `25592` (`5692, 22714, 60302`) falls below the 0.1× area limit in 35 samples and reaches a minimum of 0.0682×. The smoother changes only vertex `22714` on that face. At the 2.044 s witness, the thumb CMC and MCP increments are 17.733° and 5.022°. The shared wrist matrices and loop stay exact. [Geometry and angles](../../../outputs/realistic-athlete/wrist-thumb-holdout-cycle006/geometry.json) · [Area across the rep](../../../outputs/realistic-athlete/wrist-thumb-holdout-cycle006/area-series.json) · [Face and weights](../../../outputs/realistic-athlete/wrist-thumb-holdout-cycle006/witness.json) · [Matched 960 px web](../../../outputs/realistic-athlete/wrist-thumb-holdout-cycle006/comparison/held-out-right-web-close-960.png) · [Blender and Chromium](../../../outputs/realistic-athlete/wrist-thumb-holdout-cycle006/consumer-readback.json)

## Reproduction and custody

Base `fd403d9fc735ca57417066f56a9582618a0d76e1` on `codex/sol-max-hands-20261209-223144`, continuing from `1879393`. The [build record](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/build.json) fingerprints every named input and the changed authoring sources. The normalized Counterbalance file is `9a765bff2ceccef48b7f616ba58b560fa27f11c09482f4f42f2b09a444ec9ca7`. The neutral control is `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`. Handhold is still pinned at `270b74ee4d5c64f8e7d7ac19aea760115d3aba59` with the original MIT notice. The emitted squat comes from the MPFB rig, local synthetic motion and local skin-weight code.

```powershell
python studio/athlete_relaxed_build.py wrist-relaxed-repeat
python studio/athlete_relaxed_validate.py wrist-relaxed-repeat
node studio/validate_gltf.mjs outputs/realistic-athlete/wrist-relaxed-repeat/relaxed.glb
node studio/validate_gltf.mjs outputs/realistic-athlete/wrist-relaxed-repeat/rotation-only.glb
python pipeline/qa_glb.py outputs/realistic-athlete/wrist-relaxed-repeat/relaxed.glb outputs/realistic-athlete/wrist-relaxed-repeat/rotation-only.glb studio/squat.json
python studio/squat_arm_clearance.py outputs/realistic-athlete/wrist-relaxed-repeat/relaxed.glb outputs/realistic-athlete/wrist-relaxed-repeat/arm-clearance.json
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
node studio/athlete_relaxed_smoke.mjs
python studio/animation_recipe_archive.py verify outputs/realistic-athlete/wrist-relaxed-cycle006/review.zip --variation air-squat --sha256 7f8c31072b96ab76d261481779e22e45c281344e112c81ff5fc1121a82836695
```

Python **397** and Node **11** passed. The saved athlete, 40-case held-hand viewer and prior squat ZIP smokes passed. The clean source overlay reproduced both GLBs, both MP4s, build and geometry receipts, and rechecked Chromium and Blender. The repeat preserves the canonical Windows notice bytes. The relaxed GLB SHA-256 is `2557b8c531969d8155e1ab33469a8bf738bfc38580c18b81afc806b9c72792c9`. The six owner files, 45 protected prior identities and an empty Git staging area were verified. The runner owns the source checkpoint. [Clean reproduction and commands](../../../work/overnight/sol-max-hands-20261209/cycle-006/clean-rebuild.json) · [Logs and capture scripts](../../../work/overnight/sol-max-hands-20261209/cycle-006/) · [Exact recipe](../../../outputs/realistic-athlete/wrist-relaxed-cycle006/animation-recipe.json)

The browser and Blender commands used the same [saved-control job](../../../work/pelvis-consumer-0036-wrist-relaxed-cycle006-saved/job.json) and [neutral-control job](../../../work/pelvis-consumer-0036-wrist-relaxed-cycle006-neutral/job.json). The portable review fits the existing 32 MiB limit. A second source overlay reproduced the final ZIP and refused a seal with a removed reference. [Consumer command log](../../../work/overnight/sol-max-hands-20261209/cycle-006/clean-rebuild-v2.log) · [Clean portable verification](../../../work/overnight/sol-max-hands-20261209/cycle-006/clean-portable-final.json)

## Next work

1. Review the in-context side and oblique squat and both hands at bottom and return. Use the saved and neutral controls to judge wrist alignment, thumb silhouette, remaining shading and lower-body movement independently.
2. Reuse the neutral wrist in the one-hand dumbbell target. Preserve the measured palm patch and evaluate the thumb and head approach on the actual solids. For articulated skin, add a coupled area constraint around face `25592` and qualify it at new thumb/index angles before full closure.

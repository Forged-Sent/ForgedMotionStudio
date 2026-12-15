# Sol Max handoff | Athlete appearance and held-hand evidence

Branch `codex/sol-max-20261209-171528` started at `d7491df806af20fec0318416e86efc46b33abf6e`. The runner selected GPT-6.2-Sol with max reasoning. The [custody check](../../../work/sol-max-athlete/custody.json) matched all six owner files, the saved athlete GLB and provenance, the three local timed GLBs and both held readback receipts.

## Open the air-squat benchmark

Start `python studio/serve.py --port 8765` from the checkout. [Open the athlete viewer](http://127.0.0.1:8765/studio/?fixture=athlete-appearance). Chromium loaded the pinned skin export at this address in a 320 px viewport. **Muscle overlay** and **Athlete skin** share the neutral floor, lights and camera presets. Switching preserves the inspected time and camera. [Local URL check](../../../work/sol-max-athlete/local-url.json)

- [Exported athlete GLB](../../../outputs/realistic-athlete/v1/athlete.glb) · [Provenance](../../../outputs/realistic-athlete/v1/provenance.json) · [Attribution and licenses](../../../outputs/realistic-athlete/v1/ATTRIBUTION.md)
- [Matched desktop captures](../../../output/playwright/studio-review/athlete-qTss7L/desktop-comparison.png) · [Matched 320 px captures](../../../output/playwright/studio-review/athlete-qTss7L/320px-comparison.png) · [320 px controls](../../../output/playwright/studio-review/athlete-qTss7L/320-viewer.png)
- [Actual four-second loop](../../../output/playwright/studio-review/athlete-qTss7L/air-squat-athlete.mp4) · [Chromium evidence](../../../output/playwright/studio-review/athlete-qTss7L/report.json) · [Media readback](../../../output/playwright/studio-review/athlete-qTss7L/media-readback.json)

The measured athlete digest is `41119644afd267958c8fbc11375ff7a40626b846a3f1440a70e0aebc4b118f99`. It differs from the digest in the continuation brief and matches the saved provenance, local rebuild and browser download. The four-second Counterbalance parent is `1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf`. The clip digest is `7a123ab521f1b631b348302f9633c810b518c374b9e7206a34f8a524d45bf1f8`.

**Appearance PARTIAL.** Eight bundled CC0 MPFB masks and procedural albedo and roughness give the skin localized color and different reflectance under the same lights. The face is still stylized and hair, fitted cloth and skin translucency remain future work. The inherited hip and medial knee intersections remain at depth. Movement and anatomical appearance await human review. The exact air-squat packet and inspected local ACE side stills and StrengthLog frame sheet supply qualitative comparisons with distinct arm positions. [Air-squat references](../../../reference-library/exercises/squat/air-squat.md) · [Known squat defects](ASTRA-RECORDED-SHAPE.md)

## Held-hand verdicts

The viewer now follows the held and collar receipts through geometry, glTF reports, native and browser parity reports and sampled surfaces. Each selection rechecks the required bytes and shows **NOT VERIFIED** while evidence is missing, changed, mismatched or still loading. The measured 10 µm parity limit, genuine measured failures, pending human approval and bilateral **BLOCKED** remain visible in their respective cases.

`node studio/hand_evidence_smoke.mjs --baseline` reproduced 28 false passes on `d7491df`. `node studio/hand_evidence_smoke.mjs` rejected 40 deletion and substitution cases and recovered each genuine PASS with exact restoration. A separate Chromium harness passed 20 checks with zero page errors. Its controls included a foreign native report, a rehashed 20 µm result, rapid case switching and the real partial fixture with held FAIL and neutral bind PASS. [Baseline](../../../work/held-evidence-smoke/before-R5zJGU/report.json) · [Regression](../../../work/held-evidence-smoke/after-r5LDsF/report.json) · [Independent harness](../../../work/sol-independent-hand-audit/audit.mjs) · [Independent results](../../../work/sol-independent-hand-audit/patched-BMIL9r/report.json)

## Verification and recipe

| Command or check | Observed result |
| --- | --- |
| `python studio/athlete_material.py` | **PASS.** Byte-identical v1 rebuild. Independent audit matched all 5,831,336 parent BIN bytes, 70,325 vertices, 163 joints and 489 tracks, plus the `_MUSCLE_HEAT` accessor, textures and five notices. [Independent asset audit](../../../work/sol-independent-athlete/report.json) |
| `node studio/validate_gltf.mjs work/sol-max-athlete/validated-athlete.glb` | **PASS.** Khronos `2.0.0-dev.3.10` reported zero errors and the inherited `NODE_SKINNED_MESH_NON_ROOT` warning. [Validator report](../../../work/sol-max-athlete/validated-athlete.glb.gltf.json) |
| Blender `--background --factory-startup --python-exit-code 1 --python studio/squat_contact_native.py -- outputs/realistic-athlete/v1/athlete.glb work/sol-max-athlete/athlete-native-parity.json` | **PASS.** Blender 4.5.11 LTS `4db51e9d1e1e` measured 1.970 µm maximum over eight poses. Independent paired imports found zero difference across all 70,325 world vertices and 163 joint matrices at eight times. [Native parity](../../../work/sol-max-athlete/athlete-native-parity.json) · [Paired imports](../../../work/sol-independent-athlete/blender.json) |
| `node studio/athlete_appearance_smoke.mjs` | **PASS.** Chromium 145.0.7632.6 matched 978 joint positions with zero difference, rejected a one-byte model change, recovered on the same page and crossed the loop seam. FFmpeg decoded 96 frames at 24 fps, with the character visible in every frame. [Browser report](../../../output/playwright/studio-review/athlete-qTss7L/report.json) |
| `python -m unittest discover -s tests -v` | **PASS.** 375 tests on Python 3.13.7. [Python log](../../../work/sol-max-athlete/python-unittest-final.log) |
| `node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs` | **PASS.** 11 tests on Node 22.19.0. [Node log](../../../work/sol-max-athlete/node-tests-final.log) |
| `node studio/review_smoke.mjs --demo-server` | **PASS.** Library navigation and evidence UI. [Browser report](../../../output/playwright/studio-review/run-LiSegS/smoke.json) |
| `node studio/squat_archive_smoke.mjs` | **PASS** after updating its stale wrong-model assertion. The initial run timed out waiting for a download control. Both `d7491df` and the current viewer reject the foreign GLB earlier with `The contact model differs from the qualified Low Arm export.` The revised check requires the early refusal, zero downloads and recovery to the original squat. [Baseline comparison](../../../work/sol-max-athlete/archive-model-control.json) · [Passing archive smoke](../../../work/bodyweight-contact/review-browser/run-jvKaGE/report.json) |

`python studio/animation_recipe.py athlete BROWSER_REPORT NATIVE_REPORT GLTF_REPORT` emits the benchmark’s [review recipe](../../../output/playwright/studio-review/athlete-qTss7L/animation-recipe.json). `python studio/animation_recipe.py verify RECIPE --variation air-squat` checks the file bindings. Recipe SHA-256 `91ac57b1c70a5be182da3f73928c7dddac8c5243f98c970483e166522509f00b`. It binds the exact variation, rig, normalized motion, sole-contact evidence, source rights, output hashes and scoped engineering verdict. The curl and high-bar squat remain **PENDING** on their own rights and contact evidence. [Movement order](../../plans/ROADMAP.md#realistic-athlete-movement-sequence)

## Next engineering task

Fit and skin one rights-cleared pair of athletic shorts on this 163-joint rig. Measure cloth-to-body clearance through the same squat and inspect the bottom pose in the matched cameras before reusing the garment for the standing single-arm supinated curl.

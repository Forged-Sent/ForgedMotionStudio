# Stage 2 · Save a squat review setup

**PASS for the internal review workflow.** In the [local Studio](http://127.0.0.1:8765/studio/review/), choose **Dumbbell goblet squat → Set up review → Side → Slow · ½×**. Press Play to inspect the recorded shaft hold, then **Save review manifest**. For the unloaded proof, select **Bodyweight squat** under **Recorded variation**. Both views use the existing synthetic MPFB exports. Equipment, grip and painted highlights are fixed in the recordings.

Open the downloaded JSON and follow its `reopen` path on the same local server. The [saved goblet example](../../../output/playwright/studio-authoring/run-7IHlPv/goblet-squat-experimental-side.json) reopens [Side at half speed](http://127.0.0.1:8765/studio/review/setup.html?item=goblet-squat-experimental&camera=side&speed=0.5). It records the current review limits, including the unresolved thumb web and unapproved movement. [Desktop](../../../output/playwright/studio-authoring/run-7IHlPv/desktop.png) · [320px bodyweight review](../../../output/playwright/studio-authoring/run-7IHlPv/mobile-320.png)

## What the download identifies

| Proof | Camera evidence | Cross-source mapping |
| --- | --- | --- |
| `goblet-squat-experimental` | 320 × 320 front/side Quick Peek recordings, 3 seconds. The variation names the demonstration and dumbbell. The catalog, build record and milestone agree on the implement and model. | `vertical-dumbbell-shaft` identifies grip-only research. The shaft hold has no catalogued research variation. The upper-head and kettlebell grips have separate evidence. [Grip record](../../../reference-library/grips/vertical-dumbbell-shaft.md) |
| `squat-technical` | 512 × 512 front/side recordings, 3.033 seconds. The local bundle records each camera file hash. The capture and provenance records identify the final GLB. | `studio/squat.json` is the authored recipe. `air-squat` is a related unloaded research variation with differing arm positions. [Recipe](../../../studio/squat.json) · [Reference](../../../reference-library/exercises/squat/air-squat.md) |

The schema is `fms-review-setup/1`. Its `revision` is the SHA-256 of the compact UTF-8 JSON object before the revision field is appended. Saving identical settings and evidence yields the same revision. The nested stage 1 packet carries the synthetic source path, model, report, exact hashes and separate technical, visual, movement and human statuses. Additional files cover camera evidence, source notes, attribution and license texts. The component list distinguishes the MIT synthetic motion and procedural dumbbell, CC0-1.0 core character and GPL-3.0-or-later MPFB build add-on. Public-use rights remain unreviewed. [Manifest code](../../../studio/review/setup-manifest.js) · [Additional fingerprints](../../../studio/review/setup-files.json) · [Original packet workflow](STUDIO-NEXT-PRODUCT.md)

Preview and save both check the local bytes. Save also checks them against the previewed evidence. A mismatch clears the player, lists the affected path and blocks the download. Restore the reviewed bytes and choose **Recheck files**. A new build needs its own review. Text fingerprints include line endings. The JSON contains metadata only. [Missing model at 320px](../../../output/playwright/studio-authoring/run-7IHlPv/missing-320.png) · [Model changed after preview](../../../output/playwright/studio-authoring/run-7IHlPv/changed-at-save.png)

## Reproduce on Windows

Use the prepared checkout at base `8bff0ab9ddd720d3d12f018c1030c874c0763d2f` with the Stage 2 changes and existing local outputs. From the repository root, start the server if needed. Keep it open for the walkthrough.

```powershell
python -m http.server 8765 --bind 127.0.0.1
```

Run the checks in a second PowerShell window. Both smoke runners start their own loopback servers and write to fresh capture directories. The authoring smoke simulates a missing GLB and a changed GLB at the HTTP boundary.

```powershell
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
node studio/authoring_smoke.mjs
node studio/review_smoke.mjs
```

| Check | Observed result |
| --- | --- |
| Tests | **PASS** · 333 Python and 10 JavaScript tests. In-memory fixtures exercise absent notices, missing pins, incompatible camera/recipe/model records, approval mismatches and deterministic revisions. [Python log](../../../output/playwright/studio-review/authoring-checks-237f9400/python.log) · [JavaScript log](../../../output/playwright/studio-review/authoring-checks-237f9400/node.log) |
| Browser | **PASS** · Chromium 145.0.7632.6, Playwright 1.58.2, Node 22.19.0. Three downloads matched the selected video bytes and all 22 goblet or 20 bodyweight file hashes. Restoring each simulated failure recovered the preview. Desktop and 320px emulation had no horizontal overflow or unexpected browser errors. Reports include tested source hashes. [Authoring smoke](../../../output/playwright/studio-authoring/run-7IHlPv/smoke.json) · [Stage 1 regression](../../../output/playwright/studio-review/run-zJ5wsR/smoke.json) |
| Stored models | **PASS** · glTF validator 2.0.0-dev.3.10 checked byte copies of both GLBs. Each had zero errors and the existing `NODE_SKINNED_MESH_NON_ROOT` warning. The recorded Blender 4.5.11 / MPFB 2.0.16 exports were reused. [Goblet report](../../../output/playwright/studio-review/authoring-checks-237f9400/goblet.glb.gltf.json) · [Bodyweight report](../../../output/playwright/studio-review/authoring-checks-237f9400/squat-technical.glb.gltf.json) |

Before/after SHA-256 checks matched all 27,259 existing files under `outputs/` and all six pre-existing owner files. The output tree had no additions or removals. The model, motion and experiment sources have no stage 2 edits. [Preservation report](../../../output/playwright/studio-review/authoring-checks-237f9400/preservation.json)

## Next decision

Observe a first-time reviewer on a physical phone reopening the saved side view and explaining the human approval state. Use that observation to decide whether the review setup is ready for internal handoff. Physical-device usability and human acceptance are **NOT VERIFIED**. Bodyweight appearance and movement remain unapproved. Goblet visual review remains **PARTIAL**. Changes to technique or equipment require a separately built proof.

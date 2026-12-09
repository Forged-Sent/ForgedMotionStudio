# Timed air squat · shape review from generation to ZIP

**Cycle 5 · internal Studio workflow PASS.** Base `ec19d769ee9a667ea7ca7a0ec99377fa11982024`. Select **Bodyweight squat** in the library, build **Counterbalance / 4 seconds**, choose **Descent** or **Bottom**, then switch cameras. Download the ZIP and use its **Reopen** link to select that file at the same pose. The filmed build was a verified cache hit. [18.88-second walkthrough](../../../work/astra-dec9-cycle5-probe/demo/run-lI2Xkl/squat-pose-review.mp4) · [Full-body reopened frame](../../../work/astra-dec9-cycle5-probe/demo/run-lI2Xkl/full-body-side-bottom.png)

## Generated shape

| Observation from the delivered GLBs | Significance for review |
| --- | --- |
| The two left wrists are 141.70 mm apart in 3D at one third of the rep and 19.97 mm apart at bottom. Their forward reaches from the shoulder during descent are 204 and 296 mm. | The side view at **Descent** distinguishes the arm paths. **Ascent** shows their return at two thirds of the rep. [Both full repetitions](../../../work/astra-dec9-cycle5-shape/timed-squat-side-by-side.mp4) · [Front phases](../../../work/astra-dec9-cycle5-shape/front-matched-phases.jpg) |
| At bottom the left hip joint head is 88.99 mm above the knee. The hip-to-shoulder line tilts 20.21° forward of vertical. | The deepest ACE photograph shows a lower-looking seat and more inclined torso. The photographs lack calibrated angles and frontal alignment. StrengthLog shows clasped hands. [Reference packet](../../../reference-library/exercises/squat/air-squat.md) · [Side images and measurement definitions](../../../work/astra-dec9-cycle5-shape/README.md) |
| All four exports reproduce the same 244 known bottom intersections when checked against 1,417 historical face pairs. Across 840 recorded frames, the visible crown tracked the projected GLB within 0.965 px. | The recipes still use the Low Arm `f24d278c…b23e97` and Counterbalance `c7db900a…de4974c` parents. The separate pelvis control clears 237 hip pairs and moves tissue by up to 54.038 mm. [Pair identities](../../../work/astra-dec9-cycle5-shape/archive-witness-readback.json) · [Contour check](../../../work/astra-dec9-cycle5-shape/shape-readback.json) · [Pelvis control](ASTRA-PELVIS-SUPPORT.md) |

## Source and behavior changes

- Switching from side to front previously reset the recording from 2.000 s to standing. [Pose selection](../../../studio/squat_pose_review.js) now parks the recording and model at the same frame across cameras. Native scrubs wait for the presented frame. Eight stale enabled states in nine seeks fell to zero. [Before](../../../work/astra-dec9-cycle5-probe/native-seek-race.json) · [After](../../../work/astra-dec9-cycle5-probe/native-seek-after.json)
- A verified Counterbalance review could download a substituted Low Arm file. The [download](../../../studio/squat_archive.js) now uses the displayed GLB bytes. The [timed generator](../../../studio/squat_timing.py) records left hip height, trunk inclination and wrist reach at four poses. The validation hash binds this evidence to the export. [Original failure](../../../work/astra-dec9-cycle5-probe/report.json)
- The [file picker](../../../studio/open_review.js) binds a saved frame to the full camera ZIP digest. A second bookmark in the same tab requires its own matching file. Missing recordings disable export and can be retried at the held frame. First, last, out-of-range and malformed frame links were exercised. [Boundary and recovery results](../../../work/astra-dec9-cycle5-review/bounds-3bGh3h/report.json)

## Verification

Four final-source cache misses reproduced four distinct GLBs and eight MP4s byte for byte against Cycle 4. Chromium downloaded and reopened all eight new ZIPs at 320 px. glTF validation found zero errors and one inherited warning per model. Maximum sampled native surface/joint error was 2.011 µm against 10 µm. A separate Blender 4.5.11 import agreed with the 16 pose measurements within 0.000280 mm and 0.000031°. [Builds and versions](../../../work/astra-dec9-cycle5-delivery/generation-comparison.json) · [Blender readback](../../../work/astra-dec9-cycle5-delivery/native-poses.json) · [All ZIP members and 29 source hashes](../../../work/astra-dec9-cycle5-review/final-delivery.json)

Arbitrary side frame 37 (zero-based, 1.233 s) reopened pixel-identically with and without WebGL. Ten displayed frames differed from independent FFmpeg decoding by at most 1.363 RGB levels RMS on the 0–255 scale. A standard-Python receiver with no Three.js rejected a different evidence revision containing the identical model and video, then reopened the correct file. The four-second side ZIP SHA-256 is `fecc73070298800e16d3afb042143f8f8b9bb832f025f496dfaddcaabc091e92`. [ZIP](../../../work/astra-dec9-cycle5-delivery/checkout/outputs/squat-builds/c144fd8167214b13ec6319e0d15f6daf37b777a20a6de88a01efd94448be0675/air-squat-side-fecc73070298800e.zip) · [Catalog-to-ZIP test](../../../work/astra-dec9-cycle5-probe/catalog-selected/run-XTzfmb/report.json) · [Revision controls](../../../work/astra-dec9-cycle5-review/revision-zI1z9P/report.json)

~~~powershell
python studio/serve.py
# In a second terminal on the prepared checkout
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
node studio/squat_pose_review_smoke.mjs --checkout work/astra-dec9-cycle5-delivery/checkout
~~~

A second checkout started with zero outputs and regenerated the original, contact and Counterbalance parents. Its four-second build and receiver check took 687.81 s. The side MP4, GLB, timing recipe and measured timeline matched the prepared build exactly. Its distinct ZIP revision records different parent evidence, media paths and validator metadata. Cold discovery reported 76 missing-fixture skips out of 356 tests. A second catalog client joined the active build and reopened the bottom frame. The final browser regression also passed on this delivery after test-only revisions. [Cold walkthrough and source snapshots](../../../work/astra-dec9-cycle5-cold/README.md) · [Cold run and source inventory](../../../work/astra-dec9-cycle5-cold/acceptance.json) · [Selected exercise](../../../work/astra-dec9-cycle5-cold/catalog-job.json) · [Exact member differences](../../../work/astra-dec9-cycle5-review/cold-revisions.json) · [Warm CLI and picker regression](../../../work/astra-dec9-cycle5-delivery/checkout/work/squat-build-smoke/run-JAMU6q/report.json)

The prepared suites passed 356 Python and 11 Node tests. All six owner files, 49 reviewer fingerprints, retained geometry controls and 689 historical GLBs matched. Source is unstaged for the runner. [Python](../../../work/astra-dec9-cycle5-review/python-final.log) · [Node](../../../work/astra-dec9-cycle5-review/node.log) · [Protected files](../../../work/astra-dec9-cycle5-review/preservation.json) · [Historical GLBs](../../../work/astra-dec9-cycle5-review/glb-custody.json)

## Next work

Named movement, anatomy and rights decisions remain open. Record reviewer observations against the ZIP, camera and frame. Test independent posterior thigh and calf support on the abdominal derivative against all incident faces while retaining the 237 cleared hip pairs. For the arm, address the distal forearm collar and chest hinge before another fixed-wrist movement trial. [Knee witnesses](ASTRA-SQUAT-RESIDUALS.md) · [Qualified static hold](ASTRA-AXILLARY-SUPPORT.md)

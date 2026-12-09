# Fixed-wrist swivel with a separate forearm collar

Cycle 8 used continuation base `1eb14bda5c3c006f664fc37455329aa1bfe622a4`. The [Cycle 3 hold](ASTRA-AXILLARY-SUPPORT.md) had already cleared the 14 axillary folds. This study preserves that hold and evaluates the same two-second, 3° swivel that previously failed at the chest and distal forearm. The seated [reference packet](../../../reference-library/exercises/wrist-curl/dumbbell-wrist-curl.md) shows one underhand dumbbell view. Its six sampled frames supply no calibrated axillary contour or swivel trajectory. The diagnostic has no exercise-instruction or redistribution approval.

**Held Gate A and the sampled 3° swivel PASS. Native appearance remains PARTIAL.** All 129 decoded poses, including the return, kept all six patch lists (99/7/4/5/11/11 faces) with zero proper or shared-corner crossings, opposed corners or wider strain failures. The minimum shaft/head clearances were 0.07384/0.50014/1.01896 mm. Wrist travel stayed below 0.0121 µm and the equipment stayed fixed. At nine poses Blender and Chromium reached maximum surface errors of 1.337 and 0.278 µm respectively. The arc reproduced SHA-256 `d3f74bc557e70a7f85b703dec9a15e84d7ee9559f59f96442cbbf089cfa72cd7` three times, including from independently rebuilt and qualified bind and held files. The five inherited glTF warnings remained, with zero errors. [Decision](../../../outputs/hand-capabilities/cycle8-material-arc/decision.json) · [Readback, tool and source revisions](../../../work/astra-cycle8-arm/readback.json) · [60-frame Chromium preview](../../../outputs/hand-capabilities/cycle8-material-arc/quick-peek.mp4)

## Skin and driver changes

The [collar builder](../../../studio/hand_forearm_collar.py) gives 1,016 mixed forearm vertices an independent copy of the proximal forearm skin operator. It duplicates the inverse bind and local transform under the same parent. All original skin weights, the 290 lattice joints, four grip morphs, points, triangles and equipment survive. The resulting rig has 454 skin joints. Moving the same weight onto the existing distal forearm joint would have displaced the held skin by 42.61 mm. The separate driver reproduced all 70,959 positions exactly at bind and hold. Across both imports, 20 matched Chromium screenshots were pixel-identical. Building from an unqualified collar stopped before creating a motion directory. [Structural comparison](../../../work/astra-cycle8-arm-audit/collar-structure.json) · [Held qualification](../../../outputs/hand-capabilities/cycle8-collar/collar-readback.json) · [Matched views](../../../work/astra-cycle8-visual/static-screens.json)

The [swivel builder](../../../studio/hand_collar_swivel.py) holds the new driver stationary while the original elbow follows the shoulder-to-distal chord. On the proximal forearm, swivel increases over six welded-edge rings from the fixed collar to the nearest elbow-surface witness. At the chest it follows the original moving-bone weight. The fit samples 2,904 welded points and adjusts 31 of 290 helper responses to satisfy the two fold limits and the wider edge limits. Two linearized steps reduced the endpoint's worst added fold from 12.726° to 9.651°. The exported peak matched the fitted positions within 0.009 µm. [Driver fractions and solve](../../../outputs/hand-capabilities/cycle8-material-arc/drivers.json) · [Animated GLB](../../../outputs/hand-capabilities/cycle8-material-arc/swivel.glb)

| Same 3° endpoint | Original swivel | Cycle 3 material fit | Separate collar and constrained helpers |
| --- | ---: | ---: | ---: |
| Largest added fold versus the sealed joint | 52.860° | 12.315° | 9.651° |
| Largest incident edge / rest length | 2.122 | 1.947 | 1.833 |
| Largest displacement of the fixed distal skin | 3.834 mm | 3.834 mm | <0.000009 mm |
| Proper or shared-corner piercings | 0 | 0 | 0 |

The complete return matters. Maximum collar travel occurred between keys at 0.53125 s. An independent 128 Hz readback covered 257 timestamps, 7,989 incident faces, 12,096 hinges, 13,259 edges and all 9,083 original distal pins. The largest collar displacement was 0.449 µm. Edge ratios spanned 0.509685–1.832991, signed turn from the lattice stayed within 9.501°, and no incident face collapsed or had an opposed shader corner. Seven independent full collision and grip checks included three times between the primary 64 Hz samples. [Dense readback and controls](../../../work/astra-cycle8-arm-audit/controls-and-motion.json)

At peak the elbow joint moved 6.255 mm. A preselected patch of 142 welded surface points had a median displacement of 6.424 mm in the elbow's direction. A separately selected 86-point closed section through the original elbow moved 5.074 mm at its perimeter-weighted center and returned within 0.000003 mm. [Section measurements](../../../work/astra-cycle8-visual/collar_trial-tissue.json) · [Three-camera loop](../../../work/astra-cycle8-visual/collar-swivel-views.mp4) · [Matched 320 px arm](../../../work/astra-cycle8-visual/matched-peak-context.png) · [Matched 960 px elbow](../../../work/astra-cycle8-visual/matched-peak-elbow.png)

## Appearance remains partial

Blender's reimport shows angular shading bands inside the axilla on the historical hold and the new swivel. Changing only the corner normals on the same posed triangles reproduces the bands in the native-normal render. Across 714 matched corners the maximum angular disagreement was 0.0284° at bind, 45.0382° held and 44.2923° at peak. At faces 62839/62703 the held native normal jumps 26.900°, where the glTF shader turns 0.00573°. Merging vertices on import reduced the native step to 21.181°. All 105,776 faces still matched and the default native readback remains the acceptance path. [Normals-only comparison](../../../work/astra-cycle8-visual/shading-control/oblique-normals.png) · [Per-corner measurements](../../../work/astra-cycle8-visual/native-underarm-normals.json) · [Merge control](../../../work/astra-cycle8-visual/merge-import/README.md)

The [seam diagnostic](../../../studio/hand_collar_normals.py) reconstructs both shader normals, reimports the actual GLB and matches the six native corners by position. It reports angles independently of the position gate. The command below reproduces the peak witness. Add `--merge-vertices` with a second report name to reproduce the import alternative. [Default import](../../../work/astra-cycle8-arm/normal-peak.json) · [Merged import](../../../work/astra-cycle8-arm/normal-peak-merged.json)

## Reproduce on the prepared checkout

Use a fresh output name for each build. These commands require the pinned sealed MPFB joint, the Cycle 3 lattice and qualified hold, Blender 4.5.11 LTS, local Chromium, Node, FFmpeg and the Studio Python dependencies. The original asset and toolchain revisions are in the [held handoff](ASTRA-AXILLARY-SUPPORT.md#verification-and-reproduction).

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
$original='dec9-axilla-final'
$collar='review-collar'
$arc='review-collar-swivel'
$blender='work/toolchain/blender-4.5.11-windows-x64/blender.exe'
function Test-Consumers($run,$models) {
    foreach ($model in $models) {
        node studio/validate_gltf.mjs "outputs/hand-capabilities/$run/$model.glb"
        if ($LASTEXITCODE) { throw "glTF validation failed for $model" }
    }
    & $blender --background --factory-startup -t 2 --python-exit-code 1 --python studio/hand_grip_motion_native.py -- $run
    if ($LASTEXITCODE) { throw 'Native parity failed' }
    node studio/hand_grip_motion_capture.mjs $run
    if ($LASTEXITCODE) { throw 'Chromium parity failed' }
}
python studio/hand_forearm_collar.py build $original $collar
Test-Consumers $collar @('held','bind','source-bind')
python studio/hand_forearm_collar.py qualify $original $collar
python studio/hand_collar_swivel.py build $original $collar $arc
python studio/hand_collar_swivel.py audit $original $collar $arc
Test-Consumers $arc @('held','swivel')
python studio/hand_collar_swivel.py decision $original $collar $arc
python studio/hand_collar_normals.py "outputs/hand-capabilities/$arc/swivel.glb" 1 "work/$arc-normal.json"
~~~

The portal now exposes its existing front camera for whole-arm cases. A 320 px browser previously showed technical PASS after the referenced collar report was removed or replaced. The viewer now reads the listed JSON reports and verifies their hashes before displaying the verdict. [Before](../../../work/astra-cycle8-arm/before-viewer.json) · [After](../../../work/astra-cycle8-arm/after-viewer.json)

## Studio camera recordings and portable evidence

A fresh four-second Counterbalance front recording showed an empty canvas for the first 16 frames. Both the old screenshot-to-video comparison and the ZIP verification passed. The [new check](../../../studio/squat_recorded_body.py) projects seven segment midpoints from each timed GLB pose into the three recording cameras. It compares the decoded pixels there with the backdrop on the same scanline. The damaged interval, 120 wrong-camera frames and 41 frozen-pose frames failed. This measures body visibility at the expected locations. [Before and after playback](../../../work/astra-cycle8-portable/front-capture-comparison.mp4) · [Failure controls](../../../work/astra-cycle8-portable/body-negatives.json)

Four fresh catalog builds reproduced four distinct models and eight front/side MP4s byte for byte. Including the third preview camera, all 1,260 recorded frames passed 8,820 landmark checks. The lowest contrast was 43 against the required 20. The builder also verifies the original validator and FFprobe input locations, keeps those raw reports in the local build folder and substitutes delivery-relative names in the copies in the local delivery. Eight new ZIPs reopened at 320 px. Eight historical packages retained their original digests. The standard-library-only reader reopened all 16 and rejected four inconsistent reports. [Four-build readback](../../../work/astra-cycle8-portable/acceptance.json) · [Independent ZIP reader](../../../work/astra-cycle8-portable/stdlib.json) · [Staging and ZIP repair controls](../../../work/astra-cycle8-portable/final-negative.json)

A separate checkout started with zero generated outputs and the installed toolchain. Its first four-second Counterbalance catalog request regenerated all three parents in the build path and completed in 697.85 s. Both 320 px ZIPs reopened. All three recordings and the timed GLB matched Cycle 7. Replaying the damaged real capture through the regular builder stopped installation and preserved the previous delivery's 35 hashes and timestamps. The original cause of the missing Chromium canvas remains undiagnosed. [Cold catalog build and provenance](../../../work/astra-cycle8-cold/acceptance.json) · [Failed installation](../../../work/astra-cycle8-portable/negative-delivery.json) · [Eight matched receiver views](../../../work/astra-cycle8-portable/final-views/portable-receiver-poses.png)

## Checks and next work

The prepared checkout passed `python -m unittest discover -s tests -v` (362 tests, zero skips) and `node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs` (11 tests). Cold discovery in the isolated checkout skipped 79 optional historical-fixture tests. All six owner hashes, 49 reviewer fingerprints and 745 earlier GLBs matched. The pelvis and abdominal controls, Heatsy assets and attribution matched. The Git index is empty. [Python](../../../work/astra-cycle8-arm/python-final.log) · [Node](../../../work/astra-cycle8-arm/node-final.log) · [Custody](../../../work/astra-cycle8-arm/custody.json) · [320 px motion verdict](../../../work/astra-cycle8-arm/final-arc-320.png)

1. Resolve native corner-normal transport at the two measured axillary faces. Compare the full 714-corner patch at bind, hold and peak with matched oblique views before extending this fixed-wrist motion.
2. Retry a failed camera during initial timed generation using the already qualified model. Verify the new recording on every decoded frame and retain the other cameras and prior delivery.

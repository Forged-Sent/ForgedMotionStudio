# Shared pelvic attachment clearance and Studio camera recovery

Cycle 9 used continuation base `6c342ad858d4`. **Heatsy deformation remains PARTIAL.** Moving eight vertices cleared four proper tendon crossings throughout the sampled squat. A separate crossing between sartorius and tensor fasciae latae (TFL) requires more travel than the source attachment allows. **Studio now recovers a failed initial recording** for each of its three cameras.

## What changed in the GLB

The builder appends one float32 position accessor to the [Cycle 4 shared attachment](ASTRA-SHARED-PELVIC-ORIGIN.md), `77909449…6d69`, on thigh basis `80c5e7fe…45893` and motion `8707ffd2…13ad9`. Two exports reproduced `93c2175af9dc0efc3efee20288ce9a0a0706bb6548f8f6788e10c093444d294c`. Skin weights, rig, motion, topology, anatomical attributes and all four notices match, including the Heatsy, Z-Anatomy and BodyParts3D CC BY-SA 4.0 attribution. [Builder](../../../studio/heatsy_interface_clearance.py) · [Provenance](../../../outputs/heatsy-sartorius/cycle9-interface/provenance.json)

Six corners moved oppositely along the normal of the nearest separating plane of faces 115446 and 140089. Two sartorius vertices moved along the bisector of the intersected tendon sheets. The 9.9 µm target is an engineering assumption. The eight rows touch 34 faces. The other 79,666 vertices matched throughout 187 poses. Maximum departure from the posed source pelvis was 9.9165 µm. The bind displacement was 9.9232 µm. The historical exact rigid-cap position gate failed. [Structural readback](../../../work/astra-cycle9-readback/surface-differences.json) · [Packed measurements](../../../work/astra-cycle9-witness/packed-witnesses.json)

## Collision and strain decision

All 1,700 faces of the two muscles were checked against all 149,030 faces at 181 cycle samples and six named challenges. Each row below counts pair observations over the 181 samples. A pair is incoming when it is absent on the thigh control at that time. The four screens overlap and should be read separately. [Full decision](../../../outputs/heatsy-sartorius/cycle9-interface-repeat/interface-result.json) · [Independent face-by-face verification](../../../work/astra-cycle9-readback/verified-geometry.json)

| Screen | Incoming on Cycle 4 | Incoming on Cycle 9 | Removed from Cycle 4 | Added to Cycle 4 |
| --- | ---: | ---: | ---: | ---: |
| Proper crossing | 15,777 | 15,777 | 724 | 0 |
| Proper with 0.1 mm plane margin | 14,828 | 14,722 | 362 | 0 |
| Opposite-edge piercing at a shared corner | 1,515 | 1,197 | 362 | 0 |
| Shared corner with 0.1 mm margin | 871 | 871 | 0 | 0 |

Four proper pairs inherited from the thigh control cleared on every sample. Two shared-corner pairs also cleared. At bottom, the adjusted fixture still has 189 incoming proper pairs, 162 compressed sartorius edges, 132 compressed TFL edges and 13 collapsed TFL faces. Of the short edges, 23 sartorius and 37 TFL edges have both endpoints in the 498 vertices protected by the earlier external-contact and distal constraints. [Cleared tendon edges at bottom](../../../work/astra-cycle9-readback/tendon-corner-bottom.png) · [Protected edge identities](../../../work/astra-cycle9-witness/finite-radius.json)

**Stop condition.** TFL edge 75129–75132 still pierces face 115446. At bottom its shallower endpoint moved from 35.332 to 15.499 µm inside. In the five-corner separation calculation, the nearest boundary is 35.332 µm away. Independent 10 µm corner motions can close at most 20 µm of that distance. At least one vertex therefore needs **17.666 µm** to reach the boundary, even with all surrounding tissue free. The crossing remains incoming at 117 samples. Internal pair 115441/115461 still exceeds the 0.1 mm margin at 53 incoming samples. The proof covers the given topology and source-centered limit at the sampled poses. [Matched cross-muscle witness](../../../work/astra-cycle9-readback/interface-witness-bottom.png) · [Exact calculation and detector tolerances](../../../work/astra-cycle9-witness/finite-radius.json)

Blender 4.5.11 LTS matched all eight historical native extrema across 79,674 vertices, maximum 0.673134 µm. Chromium 145.0.7632.6 differed by at most 0.124712 µm on sartorius and 0.082173 µm on TFL. glTF Validator 2.0.0-dev.3.10 reported zero errors and one inherited warning. The decision also rejected empty and falsely passing summaries against the actual pair files. [Consumer comparison](../../../outputs/heatsy-sartorius/cycle9-interface/consumer-d30459d3f17c47329cd54f725a6ada75/comparison.json) · [Rejected summaries](../../../work/astra-cycle9-readback/gate-summary-after.json)

## Studio camera recovery

Replaying the original 16 empty front frames through the four-second Counterbalance builder stopped delivery after 61 s, although its side and three-quarter recordings passed all 120 frames. The [timed builder](../../../studio/squat_timed_build.py) now saves the original failed recording, frames and measured report in its private build directory. It requests one new Chromium capture per affected camera from the same GLB. It encodes those cameras, takes their bottom stills from the halfway frame, and checks all three decoded recordings before installation. [Original failure](../../../work/astra-cycle9-camera/before.json) · [Four-second before/after recording](../../../work/astra-cycle9-camera/front-before-after.mp4)

Three independent first builds recovered the original MP4 and preserved the other recordings. Front replayed the real capture. Side and three-quarter used the same 16 blank frames inserted into that view. Persistent failure stopped installation and preserved all 35 prior files. At 320 CSS px the receiver recovered side frame 37 with and without WebGL. The 20.32-second walkthrough follows a catalog retry through download and reopening at side frame 40. The original empty canvas remains unexplained. [Front](../../../work/astra-cycle9-camera/fresh.json) · [Side](../../../work/astra-cycle9-camera/fresh-side.json) · [Three-quarter](../../../work/astra-cycle9-camera/fresh-three.json) · [Persistent failure](../../../work/astra-cycle9-camera/persistent.json) · [Watch the walkthrough](../../../work/astra-cycle9-camera/walkthrough/run-QiwmFV/initial-camera-recovery.mp4)

All four timed recipes reproduced their distinct GLBs and all 12 historical MP4s. All 1,260 camera frames passed the visibility check and eight downloaded ZIPs reopened at 320 px. [Four-recipe results](../../../work/astra-cycle9-camera/decision.json) · [Studio reproduction commands](../../../work/astra-cycle9-camera/README.md)

## Reproduction and next work

On a prepared checkout with the pinned [shared input](../../../outputs/heatsy-sartorius/dec9-shared-complete/heatsy-squat.glb), use a fresh run name. The geometry and final decision commands each return **2**. Consumer validation returns **0**.

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
$run='review-interface-clearance'
python studio/heatsy_interface_clearance.py --run $run
python studio/heatsy_interface_readback.py --run $run
python studio/heatsy_sartorius_verify.py --run $run --shared
$consumer=(Get-ChildItem "outputs/heatsy-sartorius/$run" -Directory -Filter 'consumer-*').Name
python studio/heatsy_interface_readback.py --run $run --consumer $consumer
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
~~~

Prepared suites passed 364 Python and 11 Node tests with zero skips. All 757 historical GLBs, six owner files and 49 reviewer fingerprints matched. The runner owns the checkpoint. Movement, anatomy and redistribution await named review. [Python](../../../work/astra-cycle9-interface/python-final.log) · [Node](../../../work/astra-cycle9-interface/node.log) · [Custody](../../../work/astra-cycle9-readback/custody-after.json)

1. Resolve the native shading step at axillary faces 62839/62703. Compare all 714 measured corners at bind, hold and peak before extending the qualified arm swivel. [Arm handoff](ASTRA-FOREARM-COLLAR.md)
2. Trace the first empty frames in Chromium from the rendered canvas through screenshot capture. Keep the proven one-camera retry and the existing per-frame visibility gate. Retain the unapproved Heatsy derivative for anatomy review.

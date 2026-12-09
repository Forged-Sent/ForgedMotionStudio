# Shared pelvic attachment and recording-only Studio review

Cycle 4 started at `781458c8da031255d628eb54c95b214b7bb6d5ca` on the runner’s continuation branch. **Heatsy deformation is PARTIAL. The shared rigid attachment is rejected.** The Studio ZIP receiver and four timed deliveries passed their engineering checks.

## What the shared attachment changed

The [builder](../../../studio/heatsy_shared_origin.py) changes 189 left sartorius and 146 left tensor fasciae latae (TFL) skin rows. Both muscles use the same pelvic transform at their origins. It restores all 62 original pure-pelvis sartorius rows and all 29 original pure-pelvis TFL rows. One additional TFL vertex, 75120, completes the opposing patch. The source assigned it approximately 98% pelvis weight. Connecting the two muscles across 24 bind-surface links interpolates the remaining support. The fit holds 498 distal or external-contact vertices at the thigh control. Vertex 75120 also belongs to an external-contact face. Its movement remains in the audit.

Two builds with the final collision search reproduced GLB `7790944920b6fc54d5dc289c9c55b0efc6c5d056a158d9b0669facfe474d6d69`. The input was the thigh-basis GLB `80c5e7fe…45893` with the original three-second synthetic squat `8707ffd2…13ad9`. The derivative adds joint and weight accessors. It preserves the original binary prefix, joint tree, inverse binds, animation, anatomical attributes and materials. The CC BY-SA 4.0 Heatsy, Z-Anatomy and BodyParts3D notices and separate motion notice accompany the derivative. The [provenance](../../../outputs/heatsy-sartorius/dec9-shared-complete/provenance.json) identifies the source, roundtrip, tool revisions and affected rows.

## What the exported geometry shows

The [collision audit](../../../studio/heatsy_shared_collision.py) checks all 1,700 faces of both muscles against all 149,030 body faces. It compares face identities for 181 squat samples at 60 Hz and six named challenges. “Incoming” means present on the derivative and absent on the thigh control at the same time. The three-model comparison used the same neighborhood and thresholds for each column. [Three-model readback](../../../work/astra-dec9-shared-origin/matched-three-models.json)

| Incoming proper pairs | Previous one-sided cap | Shared attachment |
| --- | ---: | ---: |
| Standing | 221 | 4 |
| Mid-descent | 351 | 80 |
| Bottom | 304 | 189 |

All ten historical standing witnesses cleared, as did the eleven historical standing margin pairs. The four new standing pairs comprise three with unlabelled part 0 and one between the two muscles. At bottom, incoming pairs against rectus femoris, vastus medialis and adductor longus fell from 124, 31 and 102 respectively to zero. The shared candidate still introduced 78 pairs with part 0, 63 between the two muscles and 48 inside them. It removed 22 inherited proper pairs at bottom. Over the full clip it introduced 4–191 proper pairs per sample.

The original sartorius witness measures 2.207 mm at bottom on the thigh control and 2.256 mm on the shared candidate, against 10.708 mm at rest. Compressed ordinary sartorius edges went from 165 to 162. TFL compressed edges increased from 115 to 132 and collapsed TFL faces from 1 to 13. The registered oblique view shows a change in the proximal outline. Peak bottom travel was 26.422 mm on sartorius and 29.064 mm on TFL. [320 px standing interface](../../../outputs/heatsy-sartorius/dec9-shared-complete/consumer-d3d4a044cb064f2481608d018307eb60/interface-standing-cap-320.png) · [960 px bottom oblique](../../../outputs/heatsy-sartorius/dec9-shared-complete/consumer-d3d4a044cb064f2481608d018307eb60/interface-bottom-oblique-960.png)

**The rigid tendon itself sets a lower bound.** Three pairs wholly within the 62 original rigid sartorius tendon vertices exceed the 0.1 mm plane margin at 53 samples where the thigh control does not. Faces 115436, 115441 and 115442 each cross face 115461. The rigid margin is 0.137931 mm. Moving the TFL or any free bridge vertex cannot change these triangle coordinates. With both source caps rigid, the sartorius/TFL pair 115446/140089 also returns at 117 samples. The opposite edge 62978–62986 also pierces each of two faces sharing a corner at 159 samples. The source rest mesh already contains these intersections. The [decision and exact rest certificates](../../../outputs/heatsy-sartorius/dec9-shared-complete/shared-result.json) distinguish restoration of an inherited intersection from a new pair relative to the posed control.

A preliminary Blender overlap query missed shallow shared-corner piercings. The final search partitions the target faces and discards only disjoint bounding boxes before applying the existing strict edge and 0.1 mm tests. At bottom the corrected readback found 19 incoming shared-corner pairs, versus 13 in the preliminary query. The revised search reproduced the same GLB. An independent box enumeration and signed-plane calculation matched every face identity in all four screens at standing, descent and bottom. An exhaustive comparison within the two source caps matched all four screens through all 181 phases. Coplanar contact, containment and between-sample behavior are outside these measurements. [Independent body comparison](../../../work/astra-dec9-shared-origin/independent-complete.json) · [Independent cap census](../../../work/astra-dec9-shared-proof/cap-internal-delivered.json)

**Native and browser parity PASS.** All eight per-pose native extrema, including the worst vertex and axis, match the thigh control. The largest component error over 79,674 vertices is 0.673134 µm against the original 10 µm limit. Chromium error peaked at 0.124712 µm on all 569 sartorius vertices and 0.082173 µm on all 281 TFL vertices. Blender was 4.5.11 LTS, build `4db51e9d1e1e`. Chromium was 145.0.7632.6. glTF Validator 2.0.0-dev.3.10 reported zero errors and one inherited warning. The historical one-sided builder also reproduced `3ba169be…4fceb` and its original 10/11 standing proof. [Consumer measurements](../../../outputs/heatsy-sartorius/dec9-shared-complete/consumer-d3d4a044cb064f2481608d018307eb60/comparison.json)

## Studio receiver

On a source-only Python receiver without the local Three.js files, both the browser picker and command-line ZIP view stalled at “Loading final GLB…”. The [viewer](../../../studio/viewer.js) now opens the verified recording and evidence when its optional 3D imports fail. The Python reader still checks the model, stored animation clock, recording and provenance. The browser checks the selected model bytes and identifies recording-only playback. With Three.js and WebGL available, interactive frame inspection also passed.

A Python `-S` receiver with zero outputs reopened all eight historical camera packages through both entry points at 320 or 960 CSS px. A wrong sender fingerprint was rejected, followed by a successful retry. An isolated checkout with three prepared parents and zero timed outputs then regenerated the four recipes through the browser. Four model hashes and eight recording hashes reproduced byte for byte. Chromium downloaded and reopened all eight fresh ZIPs at 320 px. The 11.72-second walkthrough shows the receiver opening the four-second Counterbalance side package, seeking to 2.000 s, playing and inspecting validation. All 293 video frames decoded. [Before](../../../work/astra-dec9-cycle4-product/before.json) · [Source-only readback](../../../work/astra-dec9-cycle4-product/after.json) · [Four builds and eight recordings](../../../work/astra-dec9-cycle4-product/generation-comparison.json) · [Watch the walkthrough](../../../work/astra-dec9-cycle4-product/walkthrough/run-g6Robo/source-only-zip-review.mp4)

## Reproduction and next work

Use a fresh run name on a prepared checkout. The collision audit and combined decision each return **2** for the delivered rejection. The consumer command returns **0**.

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
$run='local-shared-origin'
python studio/heatsy_shared_origin.py --run $run
python studio/heatsy_shared_collision.py --run $run
python studio/heatsy_sartorius_verify.py --run $run --shared
$consumer=(Get-ChildItem "outputs/heatsy-sartorius/$run" -Directory -Filter 'consumer-*').Name
python studio/heatsy_shared_result.py --run $run --consumer $consumer
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
node studio/squat_recording_smoke.mjs
~~~

The prepared suites passed 356 Python and 11 Node tests. Six owner files, 49 historical reviewer fingerprints, the squat derivatives, qualified arm hold and Heatsy controls matched. The runner owns the checkpoint. Human anatomy, movement and redistribution review remain open. [Python](../../../work/astra-dec9-shared-origin/python-verified.log) · [Node](../../../work/astra-dec9-shared-origin/node.log) · [Preservation](../../../work/astra-dec9-shared-origin/custody.json)

1. Test independent posterior thigh and calf support on the abdominal squat derivative against the full incident surfaces. Preserve all 237 cleared hip pairs and inspect the 54 mm pelvic tissue change in the lateral views. [Squat witnesses](ASTRA-SQUAT-RESIDUALS.md)
2. Preserve the qualified static arm hold. Establish feasible movement at the mixed forearm collar and the spine-weighted chest hinge before another fixed-wrist motion trial. [Arm evidence](ASTRA-AXILLARY-SUPPORT.md)

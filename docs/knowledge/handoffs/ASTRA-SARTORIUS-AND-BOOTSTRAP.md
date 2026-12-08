# Cycle 4 · Sartorius attachment and local squat generation

**Heatsy deformation PARTIAL. The rigid pelvic attachment is rejected.** The named witness is at the hip end of the left sartorius. Its two vertices have no shin influence. The independent MPFB authoring change lets Studio generate the timed air squat when the prepared checkout lacks the contact study.

Incoming HEAD was `22e703c73f8a729d32c4762549cd4fee778090d4` on `codex/astra-continuous-20261208-014109`. The runner owns the commit.

## Isolating the attachment

The original source is `ce9859de013c2ee9713dbe3158275208b57be1b4ff31957eca87195b991c0ab1`. Its verified static roundtrip is `fb093c017518b139ec8ee77c9e912977499d6466e75367c11f82bb999c125933`. The control is the [Cycle 3 precision derivative](ASTRA-ARM-LATTICE.md#heatsy-native-parity), SHA-256 `80c5e7fe05594e542033c906b8cf0bde8fa1a057e31668245b6539d289845893`. The motion is the existing three-second synthetic squat `8707ffd2547de40629f193c9667136485ba51a59b99b9212a44bcefb47c13ad9`.

At bind, vertices 62895 and 63075 lie at heights 0.868 and 0.858 m. The left hip and knee joint origins are at 0.860 and 0.463 m. Part 95 has 569 vertices. The source assigns 62 tendon vertices exclusively to the pelvis. The 35 mm repair mixed other joint influences into this tip. At squat bottom these vertices travel up to 26.422 mm from their source-defined pelvic attachment.

The [builder](../../../studio/heatsy_sartorius.py) restores the 62 original pelvic pins and blends the repaired weights toward the pelvis across the proximal half of the muscle. I chose a smoothstep in the upright source's height coordinate, between the midpoint of the tendon-free height range (0.649 m) and the lowest source cap vertex (0.920 m). That transition is an engineering assumption. It uses no posed samples. The two appended skin accessors use unsigned-short joint indices and float weights. Only 289 rows change their effective influences. The rig, inverse binds, animations, topology, muscle IDs, fibers and tendon attributes retain their parent data. Two separate exports reproduced SHA-256 `3ba169be4da9a969914b3098ac3ccb263334c510dfca26184004c6924954fceb`. The notices credit Heatsy / DDDEV LTD, Z-Anatomy and BodyParts3D under CC BY-SA 4.0, with separate motion and code terms. [GLB](../../../outputs/heatsy-sartorius/reproduce-cap/heatsy-squat.glb) · [Provenance](../../../outputs/heatsy-sartorius/reproduce-cap/provenance.json)

| Exported left sartorius | Control | Rigid-cap derivative |
| --- | ---: | ---: |
| Edge 62895/63075, isolated knees | 10.708 mm | 10.708 mm |
| Same edge, isolated hips | 2.304 mm | 8.889 mm |
| Same edge, squat bottom | 2.207 mm | 8.879 mm |
| Edges below 0.5× rest length at bottom, of 1,657 ordinary edges | 165 | 20 |
| Largest pelvic cap slip at bottom | 26.422 mm | <0.000001 mm |
| Largest bottom displacement from the control | 0 | 55.079 mm |

Each isolated challenge keys only the bilateral thigh or shin rotations from the bottom pose. Bind differs by at most 0.0002 mm on the part. In the matched 90 mm view the longer witness is also displaced toward the edge of the frame. [Measured poses and 60 Hz cycle](../../../outputs/heatsy-sartorius/reproduce-cap/attachment-measurements.json) · [960 px bottom comparison](../../../outputs/heatsy-sartorius/reproduce-cap/consumer-fd823f7f5a104fd7ace463e21d91963d/bottom-960.png) · [320 px bottom comparison](../../../outputs/heatsy-sartorius/reproduce-cap/consumer-fd823f7f5a104fd7ace463e21d91963d/bottom-320.png) · [Knee control](../../../outputs/heatsy-sartorius/reproduce-cap/consumer-fd823f7f5a104fd7ace463e21d91963d/isolated-knee-320.png)

## Why the pin fails

The [collision check](../../../studio/heatsy_sartorius_crossings.py) tests all 1,142 faces of part 95 against the 149,030-face surface, including nonadjacent faces of the same muscle. It preserves the historical strict interior and 0.1 mm plane-margin tests. At bottom, total proper pairs fell from 768 to 737 while **304 new pairs appeared and 335 disappeared**. At descent, 351 new pairs appeared, including an unlabelled surface crossing the witness edge. All 181 cycle samples introduced proper crossings, ranging from 221 to 359 per sample. These are discrete samples. [Pair identities](../../../outputs/heatsy-sartorius/reproduce-cap/crossings-60hz/report.json) · [Partners and distances to the witness](../../../outputs/heatsy-sartorius/proximal-cap/crossings/localization.json)

At standing, 111 triangles consist entirely of the hard-pinned vertices. Independently transforming their rest coordinates by the pelvis and holding the other 147,888 external faces in their control positions reproduces **10 forced new proper pairs** against tensor fasciae latae (part 103). Eleven pairs newly exceed the margin, nine of which also belong to the ten new proper pairs. The external and cap coordinates match the derivative to 1.11e-16 m. Every vertex of each forced pair is already fixed. Changing the intervening sartorius weights cannot separate those pairs. At bottom the incoming partners also include rectus femoris and adductor longus. [Fixed-cap counterfactual, face IDs and vertices](../../../outputs/heatsy-sartorius/reproduce-cap/fixed-cap-proof.json)

A separate feasibility check retained the control cap and froze faces already involved in crossings. A pose-specific weight solve reached its 700-iteration cap and raised the bottom witness to 0.377× rest length. It still introduced 160 proper pairs at bottom. The diagnostic export stays in [local scratch](../../../work/astra4-sartorius/strain-collision.log).

Native and browser readback **PASS**. Across eight poses and 79,674 vertices the maximum native position component error was 0.6732 µm against the 10 µm limit. The 1,107 historical landmarks agreed between Blender and Chromium within 0.5632 µm. All 569 left sartorius vertices agreed between Chromium and the decoded GLB within 0.0720 µm. glTF validation reported zero errors and one inherited warning. Tools were Blender 4.5.11 LTS build `4db51e9d1e1e`, importer 4.5.51, Chromium 145.0.7632.6, Three.js 0.170.0 and glTF validator 2.0.0-dev.3.10. The original repair remains PARTIAL. Movement, anatomy and release remain unapproved. [Consumer report](../../../outputs/heatsy-sartorius/reproduce-cap/consumer-fd823f7f5a104fd7ace463e21d91963d/comparison.json)

Reproduce from the prepared checkout using a fresh run name. The last command returns **2** for this rejected derivative.

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
$run='local-cap'
python studio/heatsy_sartorius.py --run $run
$blender='work/toolchain/blender-4.5.11-windows-x64/blender.exe'
& $blender --background --factory-startup -t 2 --python-exit-code 1 --python studio/heatsy_sartorius_crossings.py -- --run $run --dense
& $blender --background --factory-startup -t 2 --python-exit-code 1 --python studio/heatsy_sartorius_crossings.py -- --run $run --fixed-cap-proof
python studio/heatsy_sartorius_verify.py --run $run
$consumer=(Get-ChildItem "outputs/heatsy-sartorius/$run" -Directory -Filter 'consumer-*').Name
python studio/heatsy_sartorius_measure.py --run $run --consumer $consumer
~~~

## Local Studio authoring

Previously, an HTTP 404 for the contact GLB hid the duration selector and build button. The viewer now keeps the build action available. If an indexed ZIP contains the pinned GLB, the [timed builder](../../../studio/squat_timed_build.py) validates that archive, checks the surviving local parent evidence, then atomically restores the missing file. A corrupt front ZIP can fall back to a verified side ZIP. Two damaged ZIPs, failed geometry evidence or a pre-existing mismatched model produce a visible error with a retry action. [Browser refusals](../../../work/astra4-contact-recovery/browser-refusals.json) · [Side recovery, downloads and portable playback](../../../work/astra4-contact-recovery/side-fallback/work/squat-build-smoke/run-ZHIdxb/report.json)

With the whole contact directory absent, the same request runs the [contact generator](../../../studio/squat_contact_build.py) against the prepared original MPFB proof. A shared lock covers both duration requests. A fresh staging directory holds the complete export. The normal Chromium reviewer reads the staged model, and the same original control, native checks, foot and arm measurements, videos, attribution, packages and content checks run before promotion. An interrupted or rejected stage leaves the canonical parent absent. The timed asset then follows the usual qualification and download path. [Start the Studio](../../../studio/README.md#generate-a-timed-air-squat)

For the source-bootstrap smoke, start in a prepared disposable checkout with the original bodyweight proof, toolchain and viewer dependencies, and with both the contact study and timed deliveries absent. Run `node studio/squat_build_smoke.mjs --expect-bootstrap`. For ZIP recovery, retain the verified contact bundle in a disposable checkout and omit its GLB, then run `node studio/squat_build_smoke.mjs --expect-recovery`. Both tests start at the ordinary project root and inspect the downloaded archives.

The first full source-bootstrap run took 580 s from the first click through a new contact study and a qualified three-second export on this host. The next three-second retrieval took 4.1 s. The four-second build took 372 s. Chromium checked 1,793 phase-matched joint positions per duration, downloaded six ZIPs and opened the four-second side package in a clean portable receiver with a 280 × 280 canvas at 320 CSS px. Its SHA-256 was `d5b4c48b706bec00ce29f5f7636072e7661307dff4e5088f3ac9e403abaa0ec3`. The missing-original error then received an explicit preflight check. [First complete smoke](../../../work/astra4-bootstrap/site/work/squat-build-smoke/run-eDZskb/report.json) · [Missing original control, actual retry state](../../../work/astra4-bootstrap/missing-control.json)

On the final source revision, Chromium first exercised the missing-original refusal. After restoring the pinned original in that disposable checkout, the first request built the entire contact study and three-second delivery in 285.2 s. The four-second delivery took 142.0 s. Cache requests took 2.7 and 2.6 s. Both timed GLBs reproduced their established hashes across the two fresh source-bootstrap runs. Both had zero glTF errors, one inherited warning and maximum native error 2.011 µm. The final receiver opened the four-second side ZIP with SHA-256 `fc90560fec2020906b8b2c6fd95e7b7f3b1dc4aa45d8d4ec1fea1e554d343555`. [Final Chromium run](../../../work/astra4-bootstrap/final/work/squat-build-smoke/run-Ow5PMS/report.json) · [Downloaded review ZIP](../../../work/astra4-bootstrap/final/work/squat-build-smoke/run-Ow5PMS/air-squat-side-fc90560fec202090.zip) · [320 px receiver](../../../work/astra4-bootstrap/final/work/squat-build-smoke/run-Ow5PMS/received-320.png) · [Reproduction audit](../../../work/astra4-bootstrap/reproduction.json)

## Clean checkout boundary

A separate checkout started with the 879 tracked source files, including all 63 incoming tracked test files, the installed toolchain and zero generated outputs. The normal `python studio/build.py` exited 1 at regression discovery and execution. It ran 303 tests with 38 skips and ten errors in test-class setup. The missing prerequisites were `combined-bare/thumb-plane-m20.glb`, `deform-palm-02/full-original.glb`, `deform-knuckle-crease-01/manifest.json` and `deform-pad-seating-01/manifest.json` in the generated hand-capabilities tree. [Original build log](../../../work/astra4-bootstrap/original-control/site/outputs/bodyweight/tests.log)

Running the original source generator, Blender export, validation, browser capture, encoding and pose QA independently reproduced **both** reviewed inputs. The original MPFB GLB hashes to `d5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7` and the original side MP4 to `d50d3e97ea4fa7db3885ad030d2921309d9496582980b6c901239a8da88da803`. All 91 decoded side frames matched. The normal clean-checkout command remains **BLOCKED**. [Exact commands and hashes](../../../work/astra4-bootstrap/original-control/cold-control-result.json) · [Original fixture stages](../../../work/astra4-bootstrap/original-control/isolated-build.log)

## Verification and next work

The prepared repository passed `python -m unittest discover -s tests -v` (344 tests) and `node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs` (10 tests). The original contact archive browser smoke also passed. All 187 named and dense collision records reproduced across both exported derivatives. The 49 historical reviewer files and six owner files matched their recorded hashes, and the index was empty. The static six-region dumbbell grip retains its previous engineering status. Held-arm Gate A remains blocked by the 14 axillary hinges from Cycle 3. [Python](../../../work/astra4-sartorius/final-python-tests.log) · [JavaScript](../../../work/astra4-sartorius/node-tests.log) · [Original archive browser](../../../work/bodyweight-contact/review-browser/run-T5AKq4/report.json) · [Custody](../../../work/astra4-sartorius/custody-final.json)

1. Establish a shared proximal attachment target for the left sartorius and tensor fasciae latae. Check the ten identified standing pairs first, then require clearance from the rectus femoris and adductor longus at depth with the same body-wide pair and native gates.
2. Make original MPFB proof preparation reproducible on a dependency-prepared checkout with zero generated outputs. Resolve the four hand-fixture prerequisites while preserving the full prepared regression suite, the original GLB and recording fingerprints, and the source-to-download authoring smoke.

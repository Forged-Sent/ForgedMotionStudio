# Cycle 6 · Air-squat counterbalance

8 December 2026, incoming `4c20b23c4914db58de1cdaafd8e307c8aa8e7c2d` on `codex/astra-continuous-20261208-014109`.

**Engineering PASS for the exported arm path and planted feet. Movement and appearance await human review.** Open the local Studio, choose the bodyweight squat, open its contact experiment and select **Compare counterbalance study**. The side recording puts the low-arm control on the left. The interactive view can orbit and scrub the candidate independently. [Side-by-side loop](../../../outputs/bodyweight-counterbalance/comparison/side-before-after.mp4) · [Two matched phases at 960 px per view](../../../work/astra6-squat/side-comparison-960.png) · [320 px per view](../../../work/astra6-squat/side-comparison-320.png)

## Changed motion

The pinned contact GLB is `f24d278caaa1268293a0612c88de342e3a83fa436e3574c02e3797eb00b23e97`. Its verified normalized pose file was the input. Reinspection of the four ACE side stills showed a trailing upper arm at shallow depth, a forward forearm before bottom, then a lower reach. The cached StrengthLog oblique sequence shows clasped hands. The study follows the ACE arm sequence. The thigh-relative phase keys, lateral clearance and return timing are authored. The packet lacks calibrated frontal alignment and a matched timed return. [Air-squat packet](../../../reference-library/exercises/squat/air-squat.md)

The generator changes the upper arm only during the first 60% of thigh excursion and shapes forearm pitch with a shape-preserving cubic. A small outward forearm component clears the thumb from the thigh. The torso, leg and foot directions come from the parent. The 3.033333 s Blender GLB is `c7db900a67c026ce1574c9a6824d7282da7da3e77f3e9f616f8e1860cde4974c`. Independent builds reproduced the GLB, motion and recipe. [Generator](../../../studio/squat_counterbalance.py) · [Delivered provenance, source hashes and component notices](../../../outputs/bodyweight-counterbalance/provenance.json) · [Reproduction audit](../../../work/astra6-squat/delivery.json)

| Exported measure | Low-arm control | Counterbalance |
| --- | ---: | ---: |
| Wrist forward of shoulder at 0.533 s | 86.7 mm | −27.8 mm |
| Wrist forward of knee at 1.000 s | −48.7 mm | 48.0 mm |
| Forearm pitch from downward vertical at 1.000 s / bottom | 32.2° / 44.0° | 63.8° / 44.0° |
| Sampled left / right distal-arm clearance lower bound | 3.074 / 3.076 mm | 14.728 / 14.746 mm |
| Peak wrist speed | 0.462 m/s | 1.092 m/s |
| Velocity change across standing, each wrist | 0.0007 m/s | 0.0066 m/s |

At 183 samples, the maximum position difference across 12 named supporting joint heads was zero. The largest heel and forefoot gaps were 0.002 and 0.019 mm. Maximum planar travel of fixed sole witnesses was 0.181 mm, deepest penetration was 0.234 mm and the skinned surface closed exactly at the loop seam. Wrist speed increased through the forward swing. The recordings make that change available for review at normal and half speed in 3D. [Arm trajectory](../../../outputs/bodyweight-counterbalance/arm-path.json) · [Sole, knee and closure measurements](../../../outputs/bodyweight-counterbalance/sole-motion.json) · [Arm-to-body and inter-arm screen](../../../outputs/bodyweight-counterbalance/arm-clearance.json)

## Skin intersections and rejected trials

The comparator tracks individual face pairs on 28,162 trunk, thigh, upper-arm and forearm triangles at every key and midpoint. At bottom the control has 237 nonadjacent hip-region crossings and seven near the knees, 244 in total. The delivered candidate retains the same pairs at every sampled time and adds zero. An independent broad phase and plane-interval test agreed on all sampled pairs. A separate shared-corner screen found 16 additional inherited pairs at bottom and no additions. These tests cover proper intersections at sampled times. Coplanar overlap, containment, intervening poses and other regions require separate evidence. [Pair-level report](../../../outputs/bodyweight-counterbalance/crossings/report.json) · [Independent comparison](../../../work/astra6-crossings/shoulder-limited/independent-broadphase.json) · [Shared-corner check](../../../work/astra6-crossings/shoulder-limited/adjacent.json) · [960 px witness detail](../../../work/astra6-crossings/groin-control-960.png)

| Isolated Blender trial | Decision |
| --- | --- |
| Additional pitch around the bilateral hip axis | Bottom torso inclination approached the reference silhouette, but 244 crossings became 406. At that pose 396 pairs arrived and 234 disappeared. The thumb also crossed the thigh. [Full-hinge evidence](../../../work/astra6-crossings/full-hinge/report.json) |
| Unrestricted shoulder backswing on the original pelvis | The thumb crossed the thigh. Extra forearm spread cleared the thumb, but both exports still introduced up to eight proximal crossings at 34 sampled times. Six sparse poses missed them. [Arm-only](../../../work/astra6-crossings/arms-only/report.json) · [Thumb-clear trial](../../../work/astra6-crossings/free-thumb/report.json) |
| Wider planted stance and outward knee path | An actual two-link export set ankle spacing to 309 mm and authored 15° turnout. Bottom crossings fell to 152, including 125 new pairs. Standing knee reversal reached 0.0924 m/s against 0.05. The deepest sampled crossing-free pose dropped the hip 225.7 mm. All 67 samples meeting the existing knee and 250 mm drop requirements still intersected. [Export and solver](../../../work/astra6-squat/stance.py) · [Depth envelope](../../../work/astra6-squat/stance/depth-envelope.json) |

The first control crossing appears at 0.733 s. Faces 84795/85341 meet at the medial proximal thigh. At bottom, lower-abdomen/thigh faces 84439/85287 lie ten bind-surface edges apart and have a 3.493 mm edge-plane margin. A follow-on should evaluate both locations and retain the independent knee witnesses. [Exact witnesses](../../../work/astra6-crossings/local-witness.json)

A separate Blender reimport compared linear skinning with the armature's **Preserve Volume** setting on the same rig, weights and animation. Across 183 poses the native linear surface matched the exported surface within 2.054 µm and reproduced every proper pair. Switching to dual-quaternion skinning changed the rest surface by at most 0.248 µm. It cleared the three first medial crossings at 0.733 s and the named abdominal pair at bottom. The first crossings then occurred at 0.750 s. At bottom, 210 pairs disappeared and 237 arrived, raising the total from 244 to 271. New pairs occurred at 89 sampled poses. The native study excludes a global skinning switch as a repair and supplies incoming faces for evaluating local support. [Native experiment](../../../work/astra6-crossings/native-volume.py) · [Measured surfaces and pairs](../../../work/astra6-crossings/native-volume.json)

## Verification and reproduction

On the prepared Windows toolchain, Blender 4.5.11 LTS `4db51e9d1e1e` used MPFB 2.0.16. Blender reimport compared 70,325 vertices and 17 joint heads at each of eight poses, with 1.970 µm maximum error at the 10 µm limit. Chromium 145.0.7632.6 and Three.js 0.170.0 agreed on 119 landmarks within 0.120 µm. The glTF validator reported zero errors and one inherited warning. OpenGym QA reported zero failures. The front and side recordings each passed a 91-frame pixel comparison, at 50.03 and 50.38 dB. All 48 matched 320/960 px stills have verified model, frame and image hashes. [Verdict](../../../outputs/bodyweight-counterbalance/validation.json) · [Frame identities and times](../../../outputs/bodyweight-counterbalance/comparison/frames.json) · [Native readback](../../../outputs/bodyweight-counterbalance/blender-parity.json)

~~~powershell
python reference-library/tools/lookup.py --variation air-squat
python studio/squat_counterbalance_build.py
python studio/squat_counterbalance_build.py --repeat-export
python studio/serve.py --port 8006
~~~

The builder stages each run privately. A successful qualification retains the previous local revision before switching the review directory. The viewer checked the GLB and comparison recording and played the actual recording. It refused a changed recording, wrong model fingerprint and altered movement approval. The 320 px page kept a 280 × 280 canvas with visible feet. [Ordinary viewer checks](../../../work/astra6-squat/viewer-report.json) · [Mobile page](../../../work/astra6-squat/review-320.png)

The final independent Blender export reproduced the GLB, normalized motion and recipe byte for byte. The exact-variation lookup also now labels the unloaded air squat correctly when its equipment list is empty. [Repeated export fingerprints](../../../work/squat-builds/0308808b74db4383882c5bc7088ef2ad/reproduction.json) · [Packet regression](../../../tests/test_reference_lookup.py)

The historical timed build passed an isolated `node studio/squat_build_smoke.mjs --expect-bootstrap` run starting with only the original MPFB proof. The Studio recovered from a real contact-model 404, rebuilt the pinned parent, delivered the 3 s and 4 s GLBs, and verified 1,793 joint samples per duration. The first build including contact took 321.4 s, the second duration took 235.1 s, and two cache hits took 3.9 and 5.4 s. Chromium downloaded six ZIPs and reopened the 4 s side package on a 320 px receiver with zero page errors. The library, saved-setup and original contact archive browser checks also passed. [Build and portable readback](../../../work/astra6-squat/authoring-checkout/work/squat-build-smoke/run-cF3L6f/report.json) · [Historical UI commands](../../../work/astra6-squat/existing-ui.json)

## Independent Studio and validator changes

**Standalone dumbbell inspection passed from zero generated outputs.** Choose **Dumbbell → Prepare and inspect dumbbell** on the loopback Studio. The fixed-item builder reuses the procedural catalog exporter. Chromium rendered 276 triangles from the pinned 17,688-byte GLB `eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d`. Measured dimensions were 251 × 110 × 110 mm within 0.013 µm. The cold path took 6.56 s and verified retrieval took 2.66 s on the recorded checkout. Model download, MIT notice, provenance, marker control, both camera views, disposal and corrupt-GLB refusal passed. A missing Blender installation surfaced a retry action that worked after local provisioning. This fixture supplies no held pose. [Builder](../../../studio/dumbbell_inspection.py) · [Source-only run and screenshots](../../../work/astra6-equipment/checkout-2hr15z4b/work/dumbbell-inspection-smoke/run-k7SJMe/report.json) · [Retry](../../../work/astra6-equipment/retry/report.json) · [Concurrent requests and integrity checks](../../../work/astra6-equipment/negative.json)

The first full regression run hit two allocation errors under concurrent host load. The hand collision validator now filters box and welded-corner candidates in batches before narrow-phase intersection. On the failing 12,716-face fixture its process peak working set fell from 503.7 to 132.5 MiB. The measured call took 0.73 s before and 0.82 s after. Proper counts, 0.1 mm counts and the ordered ten witnesses also matched on a separate 9,482-crossing input. The final prepared Python suite passed all 349 tests with zero skips. The two Studio Node suites passed all ten. All six owner file hashes and 49 historical reviewer fingerprints matched. The Git index was empty. [Validator](../../../studio/hand_lab_validate.py) · [Before](../../../work/astra6-squat/collision-memory/baseline.json) · [After](../../../work/astra6-squat/collision-memory/bounded.json) · [Regression transcript](../../../work/astra6-squat/all-final.log)

~~~powershell
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
node studio/dumbbell_inspection_smoke.mjs
~~~

**Next two engineering tasks.** First, test one pelvis/thigh support change on the exact medial and abdominal witnesses while preserving foot, arm, bind and consumer gates. Second, offer the two verified internal arm paths as distinct build recipes, with different parent identities, matching recordings and portable ZIP readback. The current timed recipe uses only the low-arm parent.

A named reviewer can inspect the counterbalance GLB at 0.533, 1.000 and 1.533 s and through the complete loop. The earlier held-arm Gate A remains BLOCKED and the overall Heatsy deformation decision remains PARTIAL. Movement, appearance and public use remain unapproved.

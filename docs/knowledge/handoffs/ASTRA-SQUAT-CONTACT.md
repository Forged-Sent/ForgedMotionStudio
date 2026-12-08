# MPFB bodyweight squat · contact and standing reversal

**Cycle 1, 8 December 2026.** Internal synthetic exercise study on `codex/astra-continuous-20261208-014109`, based on `565233872c1c9af15cad58ac10123abc01398ea9`. The original bodyweight proof remains the control.

## Open the result

Serve the checkout with `python -m http.server 8774 --bind 127.0.0.1`. Open the evidence library, choose **Bodyweight squat**, choose **Open 3D view** and choose **Open contact experiment**. The recording selector chooses which camera to include in the ZIP. Both downloads contain the same animated GLB. [Local viewer](http://127.0.0.1:8774/studio/?fixture=bodyweight-contact) · [Side-by-side playback, original on the left](../../../outputs/bodyweight-contact/comparison/side-before-after.mp4)

The ZIP includes the selected MP4, GLB, normalized motion, build recipe, hashes, geometry and consumer reports, attribution and license texts. Its manifest identifies the asset by the model, motion and variation. The filename fingerprints the complete archive. The viewer checks the displayed GLB and recording, current verdict and archive bytes before download. Movement, anatomy and redistribution await human review. [Current archive index](../../../outputs/bodyweight-contact/review-archives.json)

## Source and change

The control GLB is `d5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7`. Its normalized motion on the review machine is `8707ffd2547de40629f193c9667136485ba51a59b99b9212a44bcefb47c13ad9`. The derivative is `f24d278caaa1268293a0612c88de342e3a83fa436e3574c02e3797eb00b23e97`. Both use MPFB 2.0.16, the MakeHuman core character, and the existing OpenGym3D Blender exporter. Both use the 91-key synthetic source with a 3.033333 s exported clip. [Control report](../../MILESTONE_REVIEW.md) · [Derivative source and tool hashes](../../../outputs/bodyweight-contact/provenance.json)

The exact `air-squat` lookup found two distinct arm paths. The four cached ACE side photographs show the arms beside the body at standing and low and forward in flexion. StrengthLog shows clasped hands. The study follows the ACE sequence qualitatively. The lateral clearance, angles and clock are authored. The packet lacks matched frontal alignment, timed continuous return evidence and qualified review. The archive carries source IDs and research limits. [Variation](../../../reference-library/exercises/squat/air-squat.md)

The generator fits a supporting foot pitch to the control heel and forefoot, then removes the common bilateral ankle displacement from normalized root translation. This preserves the original leg aim at each source pose. The lowest point alone missed a standing forefoot gap. The shoulder, elbow and wrist now follow a low reach as the pelvis descends. A half-cosine speed ramp over the first and last tenth of the cycle eases the knees through standing. The curve reaches the original bottom pose at the same keyed time. [Generator](../../../studio/squat_contact.py) · [Mesh and timing measurements](../../../studio/squat_contact_measure.py)

## Measured gates

The raw GLB comparison used 183 samples per clip, including half frames. Heel means the rear 30% of the standing foot. Forefoot means the 55–85% band. The reported gap is the lowest skin vertex in each fixed band. Travel follows the same near-floor vertex IDs throughout the rep.

| Exported measurement | Original | Contact study |
| --- | ---: | ---: |
| Largest heel gap | 7.206 mm | 0.002 mm |
| Largest forefoot gap | 24.270 mm | 0.019 mm |
| Largest planar travel of standing contact witnesses | 9.434 mm | 0.180 mm |
| Deepest sampled skin penetration | 0.115 mm | 0.234 mm |
| Wrist forward of shoulder, standing → bottom | 514 → 514 mm | 51 → 263 mm |
| Pelvis drop | 388.0 mm | 395.2 mm |
| Bottom knee interior angle | 71.36° | 71.36° |
| Bottom torso inclination, root to neck | 21.30° | 21.30° |
| Knee velocity reversal across the standing keys | 0.845 m/s | 0.010 m/s |
| Peak knee speed over the rep | 0.423 m/s | 0.449 m/s |
| Conservative left / right distal-arm clearance from body | 122.216 / 122.231 mm | 3.074 / 3.076 mm |

Both exported positions close exactly at the mesh seam. The maximum sampled floor penetration increased by 0.119 mm and stayed within the study's 1 mm tolerance. The sole solve applies 8.121° of pitch. The Blender standing-floor adjustment shifts bind space by −3.122 mm. After accounting for this translation the maximum rest-position residual is 0.103 µm. Topology, normals, colors, UVs, joint indices and weights match exactly. Blender's independent reimport checked 70,325 vertices and 17 joint heads at each of eight keyed and intermediate poses. Its largest error was 2.01 µm against 10 µm. [Sole, posture and timing report](../../../outputs/bodyweight-contact/sole-motion.json) · [Native consumer report](../../../outputs/bodyweight-contact/blender-parity.json)

The arm clearance screen uses triangles selected by mean skin influence. It includes the forearms and hands against the torso, legs and head, and the two distal arms against each other. A positive group-box lower bound certifies surface separation at that sample. Upper-arm interiors, shoulder folds and intervals between samples still need inspection. The fixture retains its narrow stance and generic finger posture. The side image can show the hand over the thigh in projection even when their surfaces have measured clearance. [Arm screen](../../../outputs/bodyweight-contact/arm-clearance.json)

The [before](../../../outputs/bodyweight-contact/comparison/before/side-standing-960.png) and [after](../../../outputs/bodyweight-contact/comparison/after/side-standing-960.png) standing views show the largest arm change. The [320 px bottom before](../../../outputs/bodyweight-contact/comparison/before/side-bottom-320.png) and [after](../../../outputs/bodyweight-contact/comparison/after/side-bottom-320.png) show the low reach. The capture record includes front and side at standing, descent, bottom and ascent, each rendered at both native image sizes. [Frame hashes and keyed times](../../../outputs/bodyweight-contact/comparison/frames.json)

## Reproduce and inspect

Run from the repository root on the prepared Windows toolchain. The original reviewed GLB and normalized motion are calibration inputs. The build also reads the original provenance and pinned side recording.

~~~powershell
python reference-library/tools/lookup.py --variation air-squat
python studio/squat_contact_build.py
node studio/squat_archive_smoke.mjs
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
~~~

The complete builder exited 0. Khronos reported zero errors and one inherited skinned-node warning. OpenGym QA reported zero failures. The original whole-interval foot-joint check fell from 11.380 mm to 0.111 mm on each foot. Three.js agreed with Python FK within 0.145 µm over 119 landmarks. Chromium played through the seam in both views. All 91 decoded frames per recording passed pixel comparison, with front and side PSNR of 50.13 and 50.64 dB. [Build transcript](../../../work/bodyweight-contact/verified-build.log) · [Technical verdict](../../../outputs/bodyweight-contact/validation.json) · [Media report](../../../outputs/bodyweight-contact/media.json)

Two independent Blender processes produced identical GLB, normalized motion and recipe bytes. The underlying asset ID for both cameras is `b0092a710bce4240ecd6bfbfd32cb3fd8d095c75babaeec7d724e6dd735300b0`. Each ZIP has 21 members. An independent read checked every manifest size and digest, the two camera mappings, and byte-identical ZIP serialization from those same members. A new evidence timestamp can change the archive revision while the asset ID stays fixed. The audit also checked all 32 PNGs, all 49 original reviewed paths, the six owner hashes and an empty Git index. [Reproduction](../../../outputs/bodyweight-contact/repeat-export.json) · [Delivery audit](../../../work/bodyweight-contact/delivery-audit.json) · [Front ZIP](../../../outputs/bodyweight-contact/air-squat-front-09a2d69e168b595b.zip) · [Side ZIP](../../../outputs/bodyweight-contact/air-squat-side-314158389c858d9f.zip)

The browser smoke entered through the repository root and selected the bodyweight study. It verified 6 downloads including recovery, exercised 7 blocked cases and checked the 320 px layout. Guard cases included a replaced model, swapped recording, changed ZIP bytes and a changed validation record. Browser errors were empty. Python passed 336 tests and Node passed 10. [Final browser run](../../../work/bodyweight-contact/review-browser/run-nXDnai/report.json) · [Python](../../../work/bodyweight-contact/final-python-tests.log) · [Node](../../../work/bodyweight-contact/final-node-tests.log)

The source changes are the isolated generator, build, geometry and native readback scripts, archive producer, and the existing viewer, capture and media paths. The browser download implementation and smoke are `studio/squat_archive.js` and `studio/squat_archive_smoke.mjs`. Generated assets and private research media stay in the ignored directories. The launcher owns the commit.

The first contact-only export `2402963da8fa557790eb7bc0be29476d19d56494b3a76b4c422f073b3485d872` is retained locally. Its position loop closed, but the knee reversed at 0.885 m/s across the two keyed end intervals. That observation led to the timing change. [First pass](../../../work/bodyweight-contact/first-pass/sole-motion.json) · [Final measurements](../../../outputs/bodyweight-contact/sole-motion.json)

## Next two engineering tasks

1. Connect a supported rep-duration setting to the local generation path. Generate two distinct timed GLBs from the same variation, expose build progress and failures, and check clip timing, contact and downloaded asset identity on both. Camera and player speed remain presentation settings.
2. Resume the independent held-arm work at bind equivalence. Test a new shoulder-to-elbow support rig against the six-region hand control, wrist target, wider strain and exact fold crossings. Require a passing held reference before articulation. [Prior rejection](STUDIO-NEXT-UPPER-LIMB.md)

A movement reviewer can now assess one identified export through a complete rep. Anatomy and release reviewers have separate decisions. The separate Heatsy repair remains PARTIAL on its recorded exit 2. Held upper-limb Gate A remains BLOCKED on its recorded 23 crossings and one collapsed face.

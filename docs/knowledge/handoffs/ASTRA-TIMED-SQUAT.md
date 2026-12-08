# Build and reopen a timed air squat

Cycle 2 started on `codex/astra-continuous-20261208-014109` at `ddc963a2a3009dd308cfb6244fd4f1b60f235ac3`. The starting Studio could package either camera recording for one 3.033333-second contact study. With the local builder running, **Bodyweight squat → Build a timed squat** now accepts a 3- or 4-second duration, reports the active check, opens the generated GLB and exports a verified review ZIP. The camera and player speed affect presentation. [Operating instructions](../../../studio/README.md#generate-a-timed-air-squat)

## Source and output

The sole geometry source for timing is the [Cycle 1 Blender export](ASTRA-SQUAT-CONTACT.md), SHA-256 `f24d278caaa1268293a0612c88de342e3a83fa436e3574c02e3797eb00b23e97`. Its 91 sampled poses start at Blender frame 1 and end at 91, at 30 fps. The [transform](../../../studio/squat_timing.py) moves the first standing key to zero and the final one to the requested duration. It rewrites the two shared timestamp accessors used by 489 channels. All 406 other accessor payloads compare equal. Linear and stepped bindings, skin weights, geometry and normalized parent pose data are preserved. This parameter expresses an authored duration. The [air-squat reference](../../../reference-library/exercises/squat/air-squat.md) supplies qualitative phase and arm evidence without a measured tempo.

| Export | Recipe ID | GLB SHA-256 | Asset ID in either camera ZIP |
| --- | --- | --- | --- |
| 3 seconds | `27a8ee6df9a2bde451fdce2074e1bcefdc21368b553124d5de51c0509037b9c0` | `38d4a2a728173515d359d2a0f1232cfbc98fed95b2bf11abb6aceca49623ef2f` | `fa2e65bda1e8c8b245c905d210c62771920018eae7e68e97f1bb4d4239f02e70` |
| 4 seconds | `10adfd1928a9b9ef89c42aa2428f80fc396a9c45a8c03cae4b74acba69364961` | `d0ca2db42a084b0fd20c9a018f5def2c662f03784e48a986a6b0b7df9d83e496` | `db16a1d032f7137b9ed424d4280a7cc3b55a22220583b2eeaffdc453ad4dac32` |

The [server](../../../studio/serve.py) joins concurrent requests for the same recipe and serializes local generation. The [builder](../../../studio/squat_timed_build.py) verifies the parent and attribution, builds in an isolated run directory, qualifies the new model and delivers the indexed ZIPs after validation. A cache hit checks the receipt and delivered files. Camera ZIP revisions include the timestamped glTF report and can change on a new qualification. Earlier revisioned ZIPs remain accessible. Each ZIP contains 23 members, including the parent poses, the timing recipe, licenses, model, actual recording and recorded evidence. No reference images are bundled. [3-second archive index](../../../outputs/squat-builds/27a8ee6df9a2bde451fdce2074e1bcefdc21368b553124d5de51c0509037b9c0/review-archives.json) · [4-second archive index](../../../outputs/squat-builds/10adfd1928a9b9ef89c42aa2428f80fc396a9c45a8c03cae4b74acba69364961/review-archives.json)

The [build controls](../../../studio/squat_build_controls.js) suspend the old recording and export when a new duration is selected. The [viewer](../../../studio/viewer.js) checks the loaded model and duration, the [capture path](../../../studio/capture.mjs) renders that specific staged GLB, and the [shared packager](../../../studio/squat_review_archive.py) binds each timed ZIP to its evidence. The download reports the full digest for the recipient. [Browser download checks](../../../studio/squat_archive.js)

## Measured engineering gates

The checks use the original MPFB control `d5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7`. The parent pose JSON on this checkout hashes to `433e0650e9355fe7ab90edab7c3edc72d778275987def4b41144f9bdab885c84`. The character uses MPFB 2.0.16 core assets and the original OpenGym3D pipeline at `ea3a60130fdcfb3c4771e44d09f84ebab4ee9bae`. The recorded toolchain includes Blender 4.5.11 LTS build `4db51e9d1e1e`, Python 3.13.7, Khronos glTF Validator 2.0.0-dev.3.10, Chromium 145.0.7632.6 and FFmpeg `2025-10-01-git-1a02412170`. [Per-input hashes, component notices and tool versions](../../../outputs/squat-builds/10adfd1928a9b9ef89c42aa2428f80fc396a9c45a8c03cae4b74acba69364961/provenance.json)

| Check | 3 seconds | 4 seconds |
| --- | ---: | ---: |
| Stored time range | 0–3 s | 0–4 s |
| Sole samples / decoded frames per camera | 181 / 90 | 241 / 120 |
| Maximum heel / forefoot gap | 0.002 / 0.019 mm | 0.002 / 0.019 mm |
| Maximum planar travel of a sole witness | 0.181 mm | 0.181 mm |
| Maximum sampled floor penetration | 0.234 mm | 0.232 mm |
| Knee standing reversal / peak speed | 0.0099 / 0.449 m/s | 0.0074 / 0.337 m/s |
| Native Blender maximum error, 10 µm limit | 2.011 µm or less | 2.011 µm or less |
| Browser / Python FK comparisons and maximum error | 102 / 0.118 µm | 136 / 0.228 µm |
| Front / side decoded recording PSNR | 50.11 / 50.60 dB | 50.28 / 50.69 dB |

The recorded OpenGym failures and Khronos glTF errors were zero for each GLB. Each retained the inherited skinned-node warning. Both distal arms cleared the body at every tested key and midpoint, with a minimum certified gap above 3.073 mm. Blender 4.5.11 LTS read back eight poses including intermediate samples. Chromium 145 with Three.js 0.170.0 crossed the loop in both required views. A second browser comparison measured all 163 bones against the original contact export at 11 normalized phases. Maximum differences were 0.055 and 0.067 µm for the two durations. [First complete UI build and six download checks](../../../work/squat-build-smoke/run-jL2h0t/report.json) · [3-second side view](../../../work/squat-build-smoke/run-jL2h0t/3s-side.png) · [4-second side view](../../../work/squat-build-smoke/run-jL2h0t/4s-side.png)

An earlier browser run reached native readback and exceeded its 15-minute wait during host memory pressure. Its work stayed in scratch. The viewer now stops rendering when paused or awaiting a build, and each build runs in a fresh process. [Timed-out run](../../../work/squat-build-smoke/run-Um35aS/report.json)

On the first successful browser run, requesting and opening fresh 3- and 4-second assets took 149 and 158 seconds respectively. Reopening the verified 3-second cache took 3.6 seconds on the same machine. These timings include polling and opening the model.

The [12-second side comparison](../../../outputs/squat-builds/3s-4s-side.mp4) shows four complete 3-second reps on the left and three 4-second reps on the right, starting together at normal playback speed. At three seconds the left model has returned to standing while the right is ascending. Every one of the 360 decoded frames in each panel was compared to the corresponding source recording. [Frame at three seconds](../../../work/squat-build-smoke/at-three-seconds.png) · [Source fingerprints, FFmpeg arguments and pixel comparisons](../../../outputs/squat-builds/3s-4s-comparison.json)

A separate receiver directory contained only the viewer files, Three.js modules and the standard-library reader. It reopened an actual downloaded side ZIP under `python -S`, checked its full sender digest and played through the 4-second seam. A missing-parent build in an isolated checkout reported the restore command and produced no delivery. Restoring the inputs and verified cache allowed the same job ID to succeed. Mutating ZIP bytes or the validation record invalidated a separate cache copy. [Receiver and failed-download checks](../../../work/squat-build-smoke/run-e3v1Oi/report.json) · [Actual source recovery](../../../work/squat-build-smoke/source-recovery.json) · [Reproduction and preservation audit](../../../outputs/squat-builds/cycle2-reproduction.json)

## Reproduction

~~~powershell
python reference-library/tools/lookup.py --variation air-squat
python studio/serve.py
# Command-line access to the same builder, from a second shell
python studio/squat_timed_build.py --seconds 3
python studio/squat_timed_build.py --seconds 4
node studio/squat_build_smoke.mjs
node studio/squat_archive_smoke.mjs
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
~~~

Use `python studio/serve.py --review-zip PATH --sha256 DIGEST` to inspect an exported ZIP with a separately supplied full digest. The [portable reader](../../../studio/squat_portable.py) identifies the supported GLB, checks the stored key times and member hashes, and serves only the packaged model, recording and evidence alongside the viewer runtime. It requires the local Three.js files. It does not need Blender, NumPy, the parent model or a build cache.

The full [Python suite](../../../work/squat-build-smoke/final-python.log) passed 339 tests and the [Node suite](../../../work/squat-build-smoke/final-node.log) passed 10. Existing [library navigation and equipment inspection](../../../output/playwright/studio-review/run-VP3Cs2/smoke.json) passed against the loopback build server on port 8000. The original [contact archive](../../../work/bodyweight-contact/review-browser/run-M8vEfx/report.json) and [saved setup](../../../output/playwright/studio-authoring/run-CE5LvK/smoke.json) checks also passed.

Four independent build runs per duration reproduced the same model bytes and asset IDs. The audit re-read 16 downloaded camera ZIP revisions and matched their members to the final models. The last full UI run opened the 3- and 4-second builds in 124 and 143 seconds, followed by a 3.4-second verified cache retrieval. The final transferred [4-second side ZIP](../../../outputs/squat-builds/10adfd1928a9b9ef89c42aa2428f80fc396a9c45a8c03cae4b74acba69364961/air-squat-side-fd64aa7a72c99b63.zip) hashes to `fd64aa7a72c99b63ab2effb33858d3f68c286571a662f50dae3dd9e789c058b4`. Resizing the interactive viewer from 800 to 320 CSS pixels now gives the canvas a square 280 × 280 buffer. Previously its height remained 456 px. The review status appears above the mobile scene, leaving the feet visible. [Final browser report](../../../work/squat-build-smoke/run-RXWX7p/report.json) · [Final mobile view](../../../work/squat-build-smoke/run-RXWX7p/received-320.png)

## Remaining decisions

Movement and anatomical appearance remain unapproved. Redistribution remains unreviewed and public readiness is false. A reviewer can now identify the exact duration, GLB and camera ZIP for feedback. The wrist reach, narrow stance and surface limitations documented for the parent still apply. The existing Heatsy repair remains PARTIAL. Held-arm Gate A remains BLOCKED.

1. Test bind-equivalent shoulder-to-elbow support against the six-region static grip control, wrist target, crease crossings, collapsed faces and whole-arm strain. Require a passing held shape before trying articulated motion. [Prior held-arm decision](STUDIO-NEXT-UPPER-LIMB.md)
2. Isolate the Heatsy thigh rest-matrix reconstruction discrepancy in native Blender, using the existing 10 µm gate and one derivative. [Recorded native investigation](../../HEATSY_ATTACHMENT_REVIEW.md#native-blender-precision-investigation)

A named movement reviewer can independently play a complete timed rep in front and side views and identify changes by GLB hash and timestamp. Anatomical appearance and rights require their own decisions.

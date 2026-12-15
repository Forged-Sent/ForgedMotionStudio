# Sol Max cycle 004 | Right-arm dumbbell transport

**The limited motion and equipment transport passed. The full standing single-arm supinated dumbbell curl is BLOCKED.** The two-second test takes the MPFB right elbow from 31.248° to 47.248° and back. One catalog dumbbell travels 101.145 mm with the wrist. The held geometry still penetrates the shaft and one head, and three finger pads miss the handle. [Synchronized 3D and MP4](http://127.0.0.1:8765/outputs/hand-capabilities/curl-cycle004/review.html)

[Review ZIP](../../../outputs/hand-capabilities/curl-cycle004/review.zip) · [GLB](../../../outputs/hand-capabilities/curl-cycle004/wrist-mounted.glb) · [Recorded loop](../../../outputs/hand-capabilities/curl-cycle004/quick-peek.mp4) · [Geometry](../../../outputs/hand-capabilities/curl-cycle004/geometry.json) · [Recipe](../../../outputs/hand-capabilities/curl-cycle004/recipe.json)

## Observed results

| Capability | Result |
| --- | --- |
| Wrist and equipment | **PASS** across 33 keys and 32 midpoints. The wrist stays at its calibrated local rotation. The equipment's largest translation error against the palm attachment is 0.0345 µm. Interpolating independent world-space translations at the same keys would produce 61.826 µm of midpoint drift. The shoulders, unloaded left hand and lower body stay fixed. The loop endpoints match exactly. |
| Sampled deformation | **PASS** on the bounded arc. Minimum elbow, hand and wrist-boundary edge ratios are 0.546×, 0.551× and 0.867×. The elbow maximum is 1.504×. Zero proper nonadjacent crossings incident to the moving arm were found. The nearest dumbbell surface stays 52.883 mm from the skin outside the gripping hand and its blended boundary. |
| Actual grip | **BLOCKED** at all 65 samples. The same 171 palm faces and four little-finger faces satisfy their patch tests. The index, middle and ring shaft gaps are 38.395, 46.598 and 29.599 mm. Thumb vertex 4379 penetrates the shaft by 10.011 mm. Thumb vertex 59475 penetrates one head by 17.663 mm. There are up to 130 shaft and 103 head triangle crossings. |
| Full elbow range | **BLOCKED on the tested continuation.** The prior unloaded path crossed the 0.5× edge floor at 57.045° with a 0.410× edge and accumulated 55 proper crossings at 96.970°. The current clip stays within the independently measured bounded arc. [Unloaded elbow evidence](../../../work/overnight/sol-max-hands-20261209/cycle-003/right-elbow-envelope/report.json) |
| Appearance, technique and source rights | **PENDING.** The front and palm frames show extension of the index, middle and ring beyond the handle. The wrist silhouette tracks the forearm through the lift. These observations leave the grasp and movement unapproved. |

[Independent measurement summary](../../../work/overnight/sol-max-hands-20261209/cycle-004/audit.json) · [Open palm, 960 px](../../../outputs/hand-capabilities/curl-cycle004/review-captures/control-0ms-palm-960.png) · [Peak palm, 960 px](../../../outputs/hand-capabilities/curl-cycle004/review-captures/wrist-mounted-1000ms-palm-960.png) · [Peak palm, 320 px](../../../outputs/hand-capabilities/curl-cycle004/review-captures/wrist-mounted-1000ms-palm-320.png) · [Peak wrist, 960 px](../../../outputs/hand-capabilities/curl-cycle004/review-captures/wrist-mounted-1000ms-wrist-960.png) · [Peak wrist, 320 px](../../../outputs/hand-capabilities/curl-cycle004/review-captures/wrist-mounted-1000ms-wrist-320.png)

## Source and exact outputs

Cycle base `2fa911df2afdb10c4033c7c5dde5eb6c041b3f81` on `codex/sol-max-hands-20261209-223144`. The runner selected GPT-6.2 Sol with max reasoning and owns the checkpoint. The generator replays the named right-wrist IK target on the pinned smoothed-elbow athlete, retains the archived Handhold finger angles and synthesizes a single parent-local elbow rotation with a symmetric ease and short loop holds. The original MPFB mesh attributes, skin weights, inverse binds and catalog implement triangles match byte-for-byte or after decoding. One rigid glTF child under `wrist.R` transports the implement in both consumers. [Generator](../../../studio/athlete_curl_diagnostic.py) · [Exact pose and inputs](../../../outputs/hand-capabilities/curl-cycle004/motion.json)

The variation packet establishes the standing, single-dumbbell, palm-forward family. Its provider text and parallel sheet describe the start and finish, with intermediate motion, contact detail and reuse rights still missing. The exact sheet's visual pages were unavailable through the PDF screenshot tool. The two-second engineering trajectory was authored from the pinned local geometry, without using a captured take, reference images or measured exercise angles. The archive carries the original MPFB CC0 and equipment MIT notices, and the Handhold MIT notice at checked revision `270b74ee4d5c64f8e7d7ac19aea760115d3aba59`. [Exact packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) · [Provider sheet](https://upswinghealth.com/wp-content/uploads/2020/09/Elbow-Strain.pdf) · [Attribution](../../../outputs/hand-capabilities/curl-cycle004/ATTRIBUTION.md)

| File | SHA-256 |
| --- | --- |
| Animated GLB | `d21989c54b5e4d355c7b393c49592e605c0f0d0f5d8761ac385739bc7acafb7d` |
| Synthetic motion | `2c69369949fcb77635485766530ed113c7ef162bf5f5a0efefdb9335a092137c` |
| MP4 | `66e4cc6728fdca6ff6dfbb69cb53ded19eac73034f22e33eb605cb8baad2713c` |
| Review ZIP | `57749af06d17fd11c89db22b88bfae7abf44deaa4963f6533702b4f29cbd7fc7` |

## Reproduction and review

The builder and seal use exit **2** for the bounded result with an unresolved grip. For a fresh run, choose a new `curl-*` name in all commands. The seal checks the native, browser and glTF reports before writing the viewer verdict and recipe.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
python studio/athlete_curl_diagnostic.py curl-cycle004 --degrees 16
node studio/validate_gltf.mjs outputs/hand-capabilities/curl-cycle004/control.glb
node studio/validate_gltf.mjs outputs/hand-capabilities/curl-cycle004/wrist-mounted.glb
& work/toolchain/blender-4.5.11-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 -P studio/hand_grip_motion_native.py -- curl-cycle004
node studio/hand_grip_motion_capture.mjs curl-cycle004
python studio/athlete_curl_diagnostic.py curl-cycle004 --seal
$variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
$result = 'outputs/hand-capabilities/curl-cycle004'
python studio/animation_recipe.py verify "$result/recipe.json" --variation $variation
python studio/animation_recipe_archive.py pack "$result/recipe.json" "$result/review.zip" --variation $variation
python studio/animation_recipe_archive.py verify "$result/review.zip" --variation $variation --sha256 57749af06d17fd11c89db22b88bfae7abf44deaa4963f6533702b4f29cbd7fc7
```

- **PASS** in Khronos for both GLBs with zero errors and one inherited warning per file. Blender 4.5.11 LTS and Chromium 145.0.7632.6 matched nine moving samples. Maximum skin errors were 1.221 and 0.248 µm. Maximum implement vertex errors were 0.918 and 0.061 µm. FFmpeg decoded 48 frames at 24 fps with identical endpoint frames. [Khronos](../../../outputs/hand-capabilities/curl-cycle004/wrist-mounted.glb.gltf.json) · [Blender](../../../outputs/hand-capabilities/curl-cycle004/blender-parity.json) · [Chromium](../../../outputs/hand-capabilities/curl-cycle004/capture/browser.json)
- **PASS** for local review integrity. Chromium reopened the verified ZIP model and video bytes in the Studio inspection path and matched the dumbbell at 0.5, 1.0 and 1.5 s within 0.017 µm. It upheld the measured BLOCKED verdict at 320 px and recovered after six fault substitutions. The local gallery synchronized the decoded recording with the existing viewer at 960 and 320 px and rejected a substituted recording. The portable CLI verified the package in a separate folder containing only the reader and the ZIP. It rejected all 16 missing or altered member probes and reproduced the same ZIP from the same receipts. [ZIP tests and custody](../../../work/overnight/sol-max-hands-20261209/cycle-004/audit.json) · [Standalone receipt](../../../work/overnight/sol-max-hands-20261209/cycle-004/standalone-zip-reopen.json) · [Browser reopen](../../../work/overnight/sol-max-hands-20261209/cycle-004/browser-reopen.json) · [Gallery readback](../../../work/overnight/sol-max-hands-20261209/cycle-004/gallery.json)
- **PASS** for clean-source rebuild. The snapshot overlay reproduced the rigged GLB, motion, geometry report, parity inputs, manifest and MP4 byte-for-byte. Native and Chromium replay passed again. The clean ZIP has its own digest because the browser receipt records run timing. [Snapshot receipt](../../../work/overnight/sol-max-hands-20261209/cycle-004/clean-rebuild.json)
- **PASS** for the prepared suites. `python -m unittest discover -s tests -v` ran 391 tests. `node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs` ran 11. `node studio/athlete_appearance_smoke.mjs` passed on the saved air-squat benchmark, and `node studio/squat_archive_smoke.mjs` verified both contact-study camera downloads and seven fault cases. Custody matched the six owner files and the 45 protected identities, including the historical controls. [Python log](../../../work/overnight/sol-max-hands-20261209/cycle-004/python-unittest.log) · [Node log](../../../work/overnight/sol-max-hands-20261209/cycle-004/node-tests.log) · [Athlete smoke](../../../work/overnight/sol-max-hands-20261209/cycle-004/athlete-smoke.log) · [Squat archive smoke](../../../work/bodyweight-contact/review-browser/run-DCXuWV/report.json)

## Next two tasks

1. Qualify the thumb approach on the existing shaft and head before extending the arc. Preserve the 171 palm faces, then measure index, middle and ring contact. The current unloaded basis cannot directly represent the archived grasp rotations. All four archived poses leave a 5.611° residual at the little-finger MCP after projection onto the frozen axes, even though the projected coordinates lie in range. [Basis mapping evidence](../../../work/overnight/sol-max-hands-20261209/cycle-004/basis-mapping.json)
2. Qualify one elbow support against the compression and crossing witnesses on the right-arm path. Keep the wrist attachment and fixed body as controls. Test deeper flexion and the return before making the curl runnable. Carry and high-bar squat stay in their own pending reference lanes.

# Cycle 009 · Right ring contact and elbow flexion

**Four shaft contacts PASS in the sampled lift. Full curl BLOCKED.** The same CC0 MPFB athlete retains palm, thumb and little-finger contact and adds 18 connected ring-pad faces. The matched lift moves the original dumbbell **151.101 mm** through **23.248°–47.248°** at 65 decoded times. Index and middle pads remain **38.395 mm** and **46.598 mm** from the shaft. Appearance, movement and source rights are **PENDING**. [Local matched gallery](http://127.0.0.1:8765/outputs/hand-capabilities/curl-ring-cycle009-final/review.html) · [Review ZIP](../../../outputs/hand-capabilities/curl-ring-cycle009-final/review.zip) · [Decoded observations](../../../outputs/hand-capabilities/curl-ring-cycle009-final/geometry.json)

Base `f728a18d0e8489bbb3fbe1283308d2d959ad63d1` on `codex/sol-max-hands-20261209-223144`, descended from `1879393b8d8c0e8933f53ab0da9d4377744301f3`. The runner owns the checkpoint. The exact variation packet still has no reusable motion, measured grip or synchronized side view. The matching MedBridge exercise description was checked on pages 3 and 4. The figures could not be retrieved for review. The lift uses authored elbow keys on the archived wrist IK solution and excludes performer data and reference imagery. [Variation packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) · [MedBridge sheet](https://upswinghealth.com/wp-content/uploads/2020/09/Elbow-Strain.pdf)

## Same angles, different skin

The two new local rotations are `finger4-2.R` at 66.33° and `finger4-3.R` at 22.02° about their calibrated neutral flexion axes. The ring MCP, wrist and mount stay pinned. The [hinge skin method](../../../studio/hand_hinge_skin.py) carries rest cross-sections around a rounded bend tangent to the two bone rays. It replaces the two-bone linear blend inside the supported region and retains contributions from neighboring weights. The existing signed projection handles the residual with every retained contact vertex pinned. The matched control and candidate have identical decoded peak skeletal and implement matrices.

| Exact exported observation | Original skin | Rounded hinge and signed projection |
| --- | ---: | ---: |
| Minimum hand edge length relative to rest | 0.126579× | 0.515331× at peak |
| Hand edges below 0.5× | 27 | 0 |
| Hand faces below 0.1× rest area | 1 | 0 |
| Proper crossings in the measured incident scope | 46 | 0 |
| Ring shaft patch | 18 faces | 18 faces |

The 20 mm support half-width and 3 mm fade produce a maximum posed displacement of **8.648 mm**. The signed projection contributes at most **0.860 mm** and converges within the existing limit. The GLB adds a sparse position and normal target covering 670 position and 756 normal rows. The underlying topology, four weights, materials and inverse binds match the source. At every sampled time, all **171 palm, 14 thumb, 18 ring and four little-finger** witnesses persist. No skin triangle enters the shaft or either head. The driven elbow minimum is **0.546×**, and the outside hand skin follows the unchanged wider-arc skeletal control. [Motion and calibration](../../../outputs/hand-capabilities/curl-ring-cycle009-final/motion.json) · [Same-angle control](../../../outputs/hand-capabilities/curl-ring-cycle009-final/control-geometry.json)

### Visual inspection

The dorsal 960 px view shows the ring PIP contour rounding under the shaft while the rest of the hand lines up between the two exports. The palm view shows the extended index and middle fingers throughout the loop. The 320 px wrist views retain the same silhouette and the same implement alignment. The gallery includes matching front, right-side, oblique, wrist, palm and ring views at both sizes, and the lower, rising, peak and return poses. [960 px original ring fold](../../../outputs/hand-capabilities/curl-ring-cycle009-final/review-captures/control-0ms-ring-fold-960.png) · [960 px rounded ring fold](../../../outputs/hand-capabilities/curl-ring-cycle009-final/review-captures/wrist-mounted-1000ms-ring-fold-960.png) · [320 px wrist](../../../outputs/hand-capabilities/curl-ring-cycle009-final/review-captures/wrist-mounted-1000ms-wrist-320.png) · [Two-second recording](../../../outputs/hand-capabilities/curl-ring-cycle009-final/quick-peek.mp4)

### Measured limits

- A rest-relative transfer of the earlier left six-region grip entered **421 shaft triangles and 30 head triangles** on the right. The donor and current PIP local translations differ by up to **6.35 mm** under the frame transport. Directly transferring the mirrored surface via nearest vertices produced a degenerate contact face. [Transfer evidence](../../../work/overnight/sol-max-hands-20261209/cycle-009/reuse-probe.json)
- At **21.248°** with the original upper-arm placement, the inward head intersects non-gripping skin in 22 proper pairs and enters by **0.210 mm**. At **22.498°** that head clears by **4.068 mm**. The chosen **23.248°** lower endpoint keeps a margin. A separate 7.248° lower-pose experiment with a 12° upper-arm abduction clears the dumbbell by **39.360 mm** but leaves **35** proper proximal-arm crossings and **0.184×** edges. All tested upper-arm adjustments failed the shoulder gate. The unadjusted matched shoulder already reaches **0.237×** and has **84** proximal-scope crossings. [Lower sweep](../../../work/overnight/sol-max-hands-20261209/cycle-009/extension-probe.json) · [Ten shoulder diagnostic GLBs and readback](../../../outputs/hand-capabilities/curl-ring-cycle009-start-reach/)
- A separate fixed-MCP index screen places seven index faces within the band while retaining the four prior patches. Its best reachable original-skin minimum is **0.224×**. The rounded bend and signed projection clear the measured crossings. The smallest projection among trials that pass strain is **1.678 mm** against the existing **1 mm** bound. All six corrective trials remain **BLOCKED** at preflight. [Index reach screen](../../../work/overnight/sol-max-hands-20261209/cycle-009/index-corridor.json) · [Corrective preflight](../../../work/overnight/sol-max-hands-20261209/cycle-009/index-shape.json)

## Expanded lift with the frozen elbow field

The [elbow builder](../../../studio/athlete_curl_elbow.py) uses the same rounded bend on the upper-arm and forearm pair. It adds nine sparse elbow shapes from a fixed angle grid. Their nonnegative weights follow elbow flexion, with the ring target held at 1.0. The two-second lift now moves the dumbbell **385.123 mm** through **23.248°–87.248°**. The 129 decoded keys and midpoints retain the four contact lists. The upper arm, wrist, finger articulation and mount keep their calibrated local transforms.

At peak, the original elbow skin compresses to **0.087520×** and the corrected minimum is **0.552486×**. The static original peak has 29 proper crossings in the driven scope. The expanded export has zero throughout the sampled motion. The elbow field moves local skin up to **22.764 mm**, preserves the surface outside its support, adds no measured split-vertex seams and leaves at least **8.150 mm** between non-gripping skin and the dumbbell. Full grip and full curl stay **BLOCKED**. [Expanded decoded geometry](../../../outputs/hand-capabilities/curl-elbow-cycle009-review/geometry.json) · [Static elbow comparisons](../../../outputs/hand-capabilities/curl-ring-cycle009-elbow-hinge/probes.json) · [Expanded motion and angle grid](../../../outputs/hand-capabilities/curl-elbow-cycle009-review/motion.json)

The matched 960 px elbow close-up shows a rounder outside contour and a raised inside-crease ridge. The side and front views show the outward curl plane and the two extended fingers. The 320 px preview synchronizes the decoded recording and 3D at 0.5, 1.0 and 1.5 seconds. Human appearance and technique remain pending. [Original peak at 960 px](../../../outputs/hand-capabilities/curl-elbow-cycle009-review/review-captures/control-0ms-elbow-fold-960.png) · [Corrected peak at 960 px](../../../outputs/hand-capabilities/curl-elbow-cycle009-review/review-captures/wrist-mounted-1000ms-elbow-fold-960.png) · [Corrected right side at 320 px](../../../outputs/hand-capabilities/curl-elbow-cycle009-review/review-captures/wrist-mounted-1000ms-right-profile-320.png)

An independent read of the same GLB at 31 times between the original probes finds a **0.552655×** minimum elbow edge, four retained patches, zero proper crossings and no entry into either head or the shaft. [Off-grid geometry](../../../work/overnight/sol-max-hands-20261209/cycle-009/independent-probes.json)

[Expanded local preview](http://127.0.0.1:8765/outputs/hand-capabilities/curl-elbow-cycle009-review/review.html) · [GLB](../../../outputs/hand-capabilities/curl-elbow-cycle009-review/wrist-mounted.glb) · [Recording](../../../outputs/hand-capabilities/curl-elbow-cycle009-review/quick-peek.mp4) · [Checked ZIP](../../../outputs/hand-capabilities/curl-elbow-cycle009-review/review.zip)

## Verification and reproduction

- Khronos finds zero errors and one inherited warning in each principal GLB. Blender **4.5.11 LTS** and Chromium **145.0.7632.6** independently match the full skin to **1.221 µm** and **0.248 µm** at nine moving poses. Chromium and FFmpeg decode 48 video frames at 24 fps with identical loop endpoints. [Blender readback](../../../outputs/hand-capabilities/curl-ring-cycle009-final/blender-parity.json) · [Chromium readback](../../../outputs/hand-capabilities/curl-ring-cycle009-final/capture/browser.json)
- A clean source overlay of the base with 115 checked references reproduces both GLBs, both geometry reports, motion, manifest, parity expectations and the MP4. The ZIP reopens with full curl and contact still **BLOCKED**. Chromium reopens the packaged GLB and recording at 320 px and matches three poses. The gallery gates eight changed or missing inputs, including the license notices, and recovers after the original bytes return. [Clean rebuild](../../../work/overnight/sol-max-hands-20261209/cycle-009/clean-rebuild.json) · [ZIP replay](../../../work/overnight/sol-max-hands-20261209/cycle-009/browser-reopen.json) · [Gallery faults](../../../work/overnight/sol-max-hands-20261209/cycle-009/curl-ring-cycle009-final-gallery.json)
- The expanded lift repeats the schema, Blender, Chromium, two-second recording and exact clean-source checks. Each archive rejects 20 package mutations involving removed or altered members. The clean archives verify separately and their browser timing reports give them different ZIP fingerprints. Python **406** and Node **11** passed, along with the saved and relaxed athlete and squat ZIP smoke tests and the existing carry reopen. All six owner files and 45 protected files match. [Expanded clean rebuild](../../../work/overnight/sol-max-hands-20261209/cycle-009/clean-expanded.json) · [Expanded ZIP replay](../../../work/overnight/sol-max-hands-20261209/cycle-009/deep-browser-reopen.json) · [Synchronized gallery](../../../work/overnight/sol-max-hands-20261209/cycle-009/curl-elbow-cycle009-review-gallery.json) · [Custody and archive audit](../../../work/overnight/sol-max-hands-20261209/cycle-009/audit.json)
- The pinned Handhold MIT checkout is `270b74ee4d5c64f8e7d7ac19aea760115d3aba59`. Its local license matches the retained notice byte for byte. The recipe carries the MPFB CC0, upstream and implement notices. The archive is an internal review package.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$run = 'curl-ring-cycle009-final'
$out = "outputs/hand-capabilities/$run"
$variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
$blender = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
python studio/athlete_curl_ring.py $run
node studio/validate_gltf.mjs "$out/control.glb"
node studio/validate_gltf.mjs "$out/wrist-mounted.glb"
& $blender -b --factory-startup -t 2 --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
python studio/athlete_curl_ring.py $run --seal
python studio/animation_recipe.py verify "$out/recipe.json" --variation $variation
python studio/animation_recipe_archive.py pack "$out/recipe.json" "$out/review.zip" --variation $variation
python studio/animation_recipe_archive.py verify "$out/review.zip" --variation $variation
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
```

Use a fresh run name to reproduce in the working checkout. The build and seal return **2 / BLOCKED** for full curl. The archive integrity checks return zero. [Commands and logs](../../../work/overnight/sol-max-hands-20261209/cycle-009/)

Repeat the same schema, consumer and ZIP commands with `$run = 'curl-elbow-cycle009-review'` and use `python studio/athlete_curl_elbow.py` for the build and seal. The elbow builder reads the sealed `curl-ring-cycle009-final` source. The [consumer logs and exact source overlays](../../../work/overnight/sol-max-hands-20261209/cycle-009/) record the executed commands.

## Next work

1. Calibrate index and middle reach on the fixed shaft in isolation. Pin the current four exact patches and both heads when testing a new digit, and measure any web clearance loss before combining them.
2. Qualify proximal shoulder and axillary skin for a lowered start. The measured clearance gain from right-arm abduction gives a precise alternate setup to compare. Preserve the now-qualified wrist mount and elbow field during that comparison.

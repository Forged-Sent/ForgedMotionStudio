# Cycle 011 · Seated curl grip and elbow fold

December 11, 2026 · Runner checkpoint `68cf19456c4aee4ca9a76be04fc4605fa1ac9ad4` over recovered `41f736a` · The runner owns the next checkpoint.

The right-hand curl passes its six-pad contact and equipment-clearance checks at 157 poses. Elbow fold and strain also pass at 384 additional times, including 320 held-out poses. The largest added fold drops from **104.386° to 9.142°** against the existing **10°** limit. A deep inner elbow pocket and bulky outer contour remain visible. Full exercise appearance is **REJECTED** and generation is **BLOCKED**. Human anatomy and movement are **NOT VERIFIED**. Public release and redistribution review are pending. [Read-only Studio review](http://127.0.0.1:8822/studio/curl_review.html?sha256=f7b17548e9d475396b3ad4205946ea6a44e4f6bffedff2794d49cb2445f5ef68) · [Measured geometry](../../../outputs/hand-capabilities/curl-fold-evening-011-repro/geometry.json)

## Index and middle before changes

Both historical gaps reproduced across standing, mid-lift, peak, descent and loop end. The index misses by **38.395 mm** at hand face `13311` against shaft face `0`. The middle misses by **46.598 mm** at `14187/69`. Both have zero qualifying faces. The five-phase audit stores the transformed skin, equipment frame, zero-based face witnesses, wrist calibration and hashes. Chromium 145 captured 116 fresh 960/320 images before the elbow change. The front, profile and oblique cameras match in world space. Close views follow the same calibrated anatomical frame on each clip. [Before geometry](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/before.json) · [Before capture receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-material-final-evening-008/browser.json)

| Source | Index and middle evidence |
| --- | --- |
| Rejected loaded curl, `67e81fd8eba54bdeb6b2b06da9512cf60ea6a683af62873e8a3ce6daf4e9dc26` | The original pose has index MCP/PIP/DIP flexion of **6.0/12.0/5.625°** and middle **7.0/14.25/6.75°**. It lacks six corresponding animated channels. |
| Held left transverse donor, `8840193fb0a0e6f7cfb07029d136f64c332154145ef82f4633a4a8dd859aac70` | The actual six-region static export has index/middle closest gaps of **0.200/0.277 mm**, including four connected index faces. It uses the same catalog shaft triangles. |
| Right seated curl seed, `62ff1590d8d98ab083afc1df11a4adc6f9188b98c36e50c7d5571e79c3ffd110` | The registered grip, wrist-local shaft seat and held skin field retain all six regions. At peak the flexion components are **6.838/53.889/40.665°** for index and **15.789/69.327/40.820°** for middle. Standing finite-wall witnesses are `13294/27` and `14754/30`. |

The [held right-supinated reference](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/right-supinated.glb) reproduces **0.074/0.277 mm** for index and middle. Its calibrated wrist and the left donor give independent static controls for the dynamic readback.

Handhold's historical auto-detection chose `metacarpal1.L` as its attachment. On MPFB, `wrist.R` is the hand and tool parent, `metacarpal1.R` starts the index ray and `metacarpal2.R` starts the middle ray. `finger1-1.R` starts the thumb directly under the wrist. Bind-derived signed MCP, PIP and DIP axes on the two sides mirror within `1.762e-6`. The wrist-local quaternion matches in the two moving clips at all five phases. The forearm carries the roll. The registered seat differs by **23.999 mm** in wrist coordinates and **15.934°** between undirected shaft axes. [Rig and pad evidence](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/before.json) · [Static donor review](../../MPFB_LOCALIZED_INDEX_PAD_REVIEW.md) · [Handhold experiment and MIT pin](../../HAND_INTERACTION_RESEARCH.md)

At peak, substituting the old digit rotations into the current wrist and shaft frame without the held morph opens the gaps to **27.119/44.844 mm**. Restoring seated articulation alone brings them to **0.563/1.099 mm**, with **105** hand faces entering the shaft and a minimum hand edge near **0.07×**. Using the old seat with the corrected skin leaves the index **7.175 mm** away and introduces **1,172** shaft entries and **1,030** at one head. The original pad masks find the seated patches with zero solid entry when the registered seat, rotations and skin field travel together. The old flexion sign is palmar. The ablations were in-memory controls. [Finite shaft ablations](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/grip-ablation.json)

The [standing curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) has text and lacks matched full-rep footage. The inspected StrengthLog frames 26 and 39 show a transverse wrist-curl grip with the forearm supported. The head obscures the distal pad. The motion in the package is project-authored and synthetic. [Inspected grip reference](../../../work/reference-media/previews/70bd75b920dffdfa5b83ef1d9aa9a74344838d893b8d40dbd8ebfd526a6685ef.png)

## Elbow implementation and decoded result

The first edge-integration probe reduced the peak fold to **57.868°** and failed the same 10° gate. The whole-weld solver limits added dihedral and penalizes edge and area strain across the full affected elbow neighborhood. It holds the outer collar and minimizes displacement from the separated material reference. Fitting each anchor independently left eight sampled failures at midpoints, with a maximum of **12.626°**. Solving the rest-space blend at the midpoints passed the 157-pose grid. Two independent quarter-key poses still reached **11.087°** at `28488/28491`. The final fit includes quarter keys in its objective and grades the decoded output on a finer grid with independent held-out times. The trajectory solver reached its 160-iteration budget. The verdict comes from the exported geometry. [Edge-integration probe](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/elbow-differential.json) · [Half-key holdouts](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/dense-curl-fold-evening-011-temporal.json) · [Welded solver](../../../studio/hand_elbow_fold.py)

The [exporter](../../../studio/athlete_curl_fold.py) appends 16 sparse POSITION and NORMAL targets over **847 welded vertices** on the original 65-key clock. The seeded 36 morphs, animated joints, skin attributes, inverse binds, materials, textures and literal tool mesh match the archived values. The solver carries decoded normals by the change in welded surface orientation. The grip, corrected shoulder, wrist, planted feet and unrelated skin match the pinned surfaces. The result reproduces all 36 build files and both loop endpoints.

| Gate | Exported result |
| --- | --- |
| Contact and equipment | **PASS at 157 poses.** Persistent palm/thumb/index/middle/ring/little face counts **100/41/16/9/14/11**. Index and middle closest gaps **0.074–0.177/0.093–0.277 mm**. Their worst qualifying corner samples stay below **2 mm** with opposing facet normals. Head clearances **1.019/0.500 mm**, positive shaft clearance and zero solid entry. |
| Arm deformation | **PASS at measured poses.** The largest added fold is **9.142°** at faces `11068/10959` around **0.969/1.031 s**. The highest additional sample is **9.135°**. The prior quarter-key witness adds **6.069°**. Elbow support edges stay at **0.558–1.751×**, with zero collapsed faces, proper incident crossings or newly opposed shader corners on the 157-pose audit. Added welded seam separation is **0 µm**. |
| Consumer parity | **PASS.** Blender **4.5.11** and Chromium **145.0.7632.6** match within **1.633/0.293 µm** at nine moving poses and the held control. Two Khronos checks report zero errors and one inherited skin warning per GLB. |
| Visual and release | **REJECTED** for the full curl. The sharp proximal elbow ledge softens. The large inner pocket, round outer elbow and faint wrist shading remain visible. The index and middle wrap persists at both widths. The head partly occludes the thumb in profile. Anatomy, movement and public release require independent human review. |

| Matched view | Historical or sealed control | Candidate |
| --- | --- | --- |
| Peak palm | [Rejected grip at 960](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-material-final-evening-008/before-1000ms-palm-960.png) · [320](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-material-final-evening-008/before-1000ms-palm-320.png) | [Seated grip at 960](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-fold-evening-011-final/after-1000ms-palm-960.png) · [320](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-fold-evening-011-final/after-1000ms-palm-320.png) |
| Peak elbow | [Sealed curl at 960](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-fold-evening-011-final/before-1000ms-elbow-960.png) · [320](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-fold-evening-011-final/before-1000ms-elbow-320.png) | [Fold study at 960](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-fold-evening-011-final/after-1000ms-elbow-960.png) · [320](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-fold-evening-011-final/after-1000ms-elbow-320.png) |
| Peak wrist | [Sealed curl at 960](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-fold-evening-011-final/before-1000ms-wrist-960.png) · [320](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-fold-evening-011-final/before-1000ms-wrist-320.png) | [Fold study at 960](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-fold-evening-011-final/after-1000ms-wrist-960.png) · [320](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-fold-evening-011-final/after-1000ms-wrist-320.png) |

Independent readback checked nine poses on the final GLB, including the previously failing quarter-key times. It verified the six pad lists, fixed joint matrices, pinned vertices, zero new welded separation and the representative close-ups. All 116 final comparison images match their receipt and GLB pins. [All five phases and camera receipts](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/matched-curl-fold-evening-011-final/browser.json)

## Studio, provenance and reproduction

| Artifact | SHA-256 |
| --- | --- |
| [GLB](../../../outputs/hand-capabilities/curl-fold-evening-011-repro/wrist-mounted.glb) | `0957918b4fd85ba8f24e7d64619b195cdbfd5c2a7b108652c45e9d62f0ac8869` |
| [MP4](../../../outputs/hand-capabilities/curl-fold-evening-011-repro/quick-peek.mp4) | `c66f94f4a25d8e0da847b00a390e811bb359f0607ebc63fd45bc7f0fa1916778` |
| [Viewer manifest](../../../outputs/hand-capabilities/curl-fold-evening-011-repro/manifest.json) | `eb4e5929d0aea4df8db3a456ff3756f0441c1c7d3e956b81a1ee62cdfa9263cf` |
| [27-member review ZIP](../../../outputs/hand-capabilities/curl-fold-evening-011-repro/review.zip) | `f7b17548e9d475396b3ad4205946ea6a44e4f6bffedff2794d49cb2445f5ef68` |

The [sealer](../../../studio/athlete_curl_rep_review.py) binds the fresh capture to the manifest, geometry, GLB, recorder and MP4. Independent review found that a preflight reader accepted an older genuine MP4 after rehashing the archive. The verified ZIP rejects the same substitution at the browser receipt binding. The [reader](../../../studio/curl_review.py) displays the sampled deformation result alongside the blocked exercise verdict. The two Studio open paths each synchronize ten frames across 960/320. The picker refuses six bad requests and the isolated reader refuses seven. The MP4 has 48 frames at 24 fps with equal decoded endpoints. The archive repacks byte for byte. The original Cycle 008 archive remains readable. [Capture binding](../../../outputs/hand-capabilities/curl-fold-evening-011-repro/capture/fold-recording.json) · [Rehashed substitution probe](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/mixed-recording.json) · [File picker](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/bound-picker/journey.json) · [Isolated reader](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/bound-portable/journey.json) · [Live review at both widths](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/live-proof.json)

Reproduce with a new local run name. The builder and the sealer return **2** for the diagnostic exercise scope. The capture, parity, ZIP verification and reopen commands return **0** on success.

```powershell
$run = 'curl-fold-evening-011-fresh'
$out = "outputs/hand-capabilities/$run"
$variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
$env:OPENBLAS_NUM_THREADS = '1'
python -B studio/athlete_curl_fold.py $run
node studio/validate_gltf.mjs "$out/wrist-mounted.glb"
node studio/validate_gltf.mjs "$out/control.glb"
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -t 2 --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $run
python -B studio/athlete_curl_rep_review.py $run --capture-fold
python -B studio/athlete_curl_rep_review.py $run
python -B studio/animation_recipe_archive.py pack "$out/recipe.json" "$out/review.zip" --variation $variation
$sha = (Get-FileHash "$out/review.zip").Hash.ToLowerInvariant()
python -B studio/animation_recipe_archive.py verify "$out/review.zip" --variation $variation --sha256 $sha
node studio/curl_review_smoke.mjs "$out/review.zip" $sha "work/overnight/sol-max-hands-evening-20261210/cycle-011/$run-reopen" --portable
python -B -m unittest discover -s tests -v
node --test tests/studio_setup.test.mjs tests/studio_review.test.mjs
```

Python **445/445**, Node **11/11**, and the ten receiver tests against the final ZIP pass in the prepared checkout. The build used Python **3.13.7**, SciPy **1.17.0**, Node **22.19.0** and FFmpeg revision `1a02412170`. The archived wrist selector passes at 960/320 with five refused evidence faults. The two off-grid bilateral neutral grip receipts verify and the historical carry ZIP reopens at 320. Loaded gait remains **BLOCKED**. All six owner files, 45 historical paths and both pinned copies match. Both original-path files read and hash-match here. Cross-session original-path custody remains **BLOCKED**. Root `debug.log` is absent and the Git index is empty. [Python](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/python-verified.log) · [Node](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/node-final.log) · [Final ZIP tests](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/bound-zip-tests.log) · [Wrist selector](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/wrist-selector-after.json) · [Carry reopen](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/carry-reopen/journey.json) · [Reproduced build hashes](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/reproduced.json) · [Final custody](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/custody-final.json)

Next, qualify a material reference with a smaller outer elbow profile and a shallower inner pocket while holding the seated hand and both clearance margins. At peak the decoded tool is **181.457 mm** closer to the midline than at the lowered pose. The wrist path accounts for **145.224 mm** and the rotating wrist-local tool offset for **36.233 mm**. The elbow pivot moves less than **0.001 mm** laterally. Compare the wrist and tool trajectories to the standing curl reference when matched footage is available. [Decoded lateral path](../../../work/overnight/sol-max-hands-evening-20261210/cycle-011/lateral-path.json)

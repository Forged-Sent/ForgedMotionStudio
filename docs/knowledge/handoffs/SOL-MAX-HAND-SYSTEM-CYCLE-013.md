# Cycle 013 · Narrower standing curl with the seated grip

December 11, 2026 · Continued at runner checkpoint
`5a4ff3dee3595cd9267bf2a6c431d7ab523b647c` over recovered `41f736a`.
The runner owns the source checkpoint.

The 8° shoulder adjustment reduces the tool's measured lateral span from
**176.997 to 94.453 mm** along the athlete's shoulder-to-shoulder axis.
The world X standing-to-peak displacement falls from **181.457 to
99.062 mm**. The seated grip, 15°–126° elbow range and full return
remain available for internal review. Both reductions describe the synthetic
fixture. The reference packet supplies no measured target for either span.
[Input path decomposition](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/lateral-decomposition.json) ·
[Exact variation packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md)

## Source and implementation

The source is the sealed Cycle 012 profile GLB
`87fe5f6c1a6d6fe4d3ab4adc8b9473dd5dc756f7586e0c84ea32499f365f93dd`,
bound to ZIP `2c050f54a2b875be6edd1390e2a43eb33aedb32645a0653d172f1c536b66815b`.
The curl builder checks loose source bytes against the pinned archive.
It premultiplies the existing right
shoulder track in the fixed parent frame. The other 17 joint tracks
retain their bytes, including the 15 MCP/PIP/DIP/thumb channels.
All 63 prior position and normal targets and their coefficients are
unchanged. The mounted dumbbell uses the same wrist frame and catalog
mesh as the parent. The CC0 MPFB mesh, rest attributes, inverse binds,
joint slots, textures and component notices are retained.
[Builder](../../../studio/athlete_curl_path.py) ·
[Sealed profile evidence](SOL-MAX-HAND-SYSTEM-CYCLE-012.md#full-curl-elbow-profile-diagnostic)

The raw 4° trial added 16.03° of shoulder fold at standing. The raw
8° trial added 32.46° and reached a 2.198× edge at peak. Relaxing the
previous collar reduced the fold while leaving that edge at 2.198×.
The rest vertices `2541/22092` straddle a 10.089% right upper-arm
influence outside the old collar. The welded transport uses the actual
moved/fixed boundary and its geodesic neighborhood, and
protects distal welds, the torso midplane and skin above the neck base.
The final export writes eight new sparse position and normal targets.
Their unanimated weights are zero. Forty-two mixed skin rows use
counter-displacements to pin them to the source during the rep.
[Welded transport](../../../studio/hand_shoulder_transport.py) ·
[Rigid control](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/plane-probe.json) ·
[Old collar probe](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/collar-probe.json) ·
[Stretch witness](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/shoulder-witness.json)

The first complete geometry readback exposed two scope defects in
independent review. The first new target had a nonzero default weight,
which moved 2,651 unanimated vertices by up to 4.742 mm. Broad support
also carried some skin across the midline. The final file has eight zero
defaults, exact unanimated skin equality, and a separate pinned-body
comparison at the animation samples. A separate decoding of five phases
found a maximum opposite-half drift of **0.000136 µm** and exact equality
for all skin above the neck bind anchor. Four inherited cross-weighted
right-index rows outside the pad faces still deviate by up to **0.038 mm**
from perfectly rigid transport. Those rows receive zero new correction.
Nine inherited mixed upper-arm rows combine proximal shoulder and
forearm drivers outside the correction support. Their maximum observed
departure from rigid transport in the five-pose comparison was **0.102 mm**.

## Grip and reference scope

The earlier moving curl `67e81fd8eba54bdeb6b2b06da9512cf60ea6a683af62873e8a3ce6daf4e9dc26`
reproduces **38.395 mm index / 46.598 mm middle** gaps with zero qualifying
faces on those two pads. Independently decoding five phases from the new
GLB gives **0.074–0.177 / 0.093–0.277 mm** and the exact six face lists of
the sealed Cycle 012 grip. At standing the connected face counts are
**100/41/19/9/14/11** in palm, thumb, index, middle, ring and little order.
At peak they are **100/41/16/13/14/12**. Both heads clear by at least
**1.019/0.500 mm** and the wrist remains at its calibrated local rotation.
The exported motion includes the same small, coupled digit corridor
as the seated source.
[Rejected grip close-up](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/curl-captures/wrist-mounted-1000ms-palm-960.png) ·
[Final decoded measurements](../../../outputs/hand-capabilities/curl-path-evening-013-review/geometry.json)

All **157** full readbacks retain the six connected finite-shaft patches
with opposing normals. The shared patch counts are **100/41/16/9/14/11**.
The distance bands remain **2 mm** for the digits and **5 mm** for palm
and thumb. The readback finds zero shaft or head entry and zero proper
incident body crossings. The nearest measured head-to-fixed-body gap is
**61.353 mm**. Both feet and the loop endpoints stay fixed.

| Pad | Closest gap across the rep | Worst qualifying face sample | Shared connected faces |
| --- | --- | ---: | ---: |
| Palm | 0.8000–0.8001 mm | 4.968 mm | 100 |
| Thumb | 0.243–0.274 mm | 4.776 mm | 41 |
| Index | 0.074–0.177 mm | 1.9995 mm | 16 |
| Middle | 0.093–0.277 mm | 1.9995 mm | 9 |
| Ring | 0.492–0.496 mm | 1.932 mm | 14 |
| Little | 0.626–0.735 mm | 1.9993 mm | 11 |

Across the main poses and **384** extra shoulder and elbow checks,
the shoulder edges span **0.579–1.881×**. The largest added shoulder
fold is **6.198°** versus the sealed profile and **8.214°** versus
the original shoulder reference. The elbow-support minimum edge is
**0.533×** and the maximum added elbow fold is **8.274°**.
The full readback records no new opposed shoulder corners or added
weld separation. The mixed body pins hold within **0.140 µm** across
the dense checks. These are sampled geometry gates.

The exact standing exercise packet is a manually maintained text
reference. The local lookup has no registered entry for this variation.
The inspected local StrengthLog frame sheet shows a supported seated
wrist curl with an obscured shaft-pad boundary. The torso, elbow contour
and tool trajectory still lack matched standing front and side footage.
The synthetic motion and local CC0/MIT provenance support internal review.
Human movement, anatomical appearance and redistribution remain pending.
[Inspected local frame sheet](../../../work/reference-media/previews/70bd75b920dffdfa5b83ef1d9aa9a74344838d893b8d40dbd8ebfd526a6685ef.png) ·
[Component rights ledger](../../HAND_INTERACTION_LICENSES.md)

## Full-rep framing and loop

The inherited 1.25 m context camera cuts off part of the tool at peak.
The recorder also refused the earlier export after detecting a difference
between its first and last presented PNGs. The two independently fitted
standing targets produced a maximum decoded vertex displacement of
**3.664 µm** within the hold. At 320 px the captured boundary differed at 20 pixels
by up to one channel level. The new morph track holds a single corrective
coefficient through both standing intervals. The camera fits an envelope
measured from the sampled athlete and equipment. The existing recorder
keeps its exact frame and decoded MP4 endpoint gates.
[Cropped capture](../../../outputs/hand-capabilities/curl-path-evening-013-final/capture/wrist-mounted-1000ms-front-960.png) ·
[Failed recording evidence](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/close-frame-comparison.json)

At the first and last presented frame times the decoded skin now stays
within **0.012 µm** of the first pose. The full model at 2.000 s
matches the model at 0.000 s exactly. Independent decoding at eight
odd-numbered video frames matched every pad face list and both head
gaps from the technical export and found zero equipment entry.

## Matched visual review

Chromium 145 recorded **174** canvas captures and six viewer screenshots
across the historical rejected curl, the sealed Cycle 012 profile and the
new export. The five phases are standing, midcurl, peak, descent and
the loop boundary. Body views have the same world cameras. Palm and wrist
close-ups use the same camera relative to the anatomical wrist. Elbow
views follow the working elbow. [Capture index and hashes](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/matched-curl-path-evening-013-review/browser.json)

The lowered arm sits closer to the torso in the final front view. The
historical open index and middle visibly project above the handle. In the
final views the fingers wrap the shaft as in the preceding seated grip.
A dumbbell head partly obscures the thumb from the wrist profile and the
wrist retains a fine shading line. The peak elbow still shows a deep
inner pocket and rounded outer bulge at both widths. Full appearance
stays **REJECTED** and exercise generation **BLOCKED**. The historical
curl has a shallower peak angle. Cycle 012 supplies the matched angle
for the elbow comparison. The 320 px recording footer overlaps the
lowest part of the foot view.

| Matched view | Earlier | Cycle 013 |
| --- | --- | --- |
| Standing front, 320 | [Cycle 012](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/matched-curl-path-evening-013-review/before-0ms-front-320.png) | [Retarget](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/matched-curl-path-evening-013-review/after-0ms-front-320.png) |
| Peak palm, 960 | [Rejected grip](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/matched-curl-path-evening-013-review/rejected-1000ms-palm-960.png) | [Seated grip](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/matched-curl-path-evening-013-review/after-1000ms-palm-960.png) |
| Peak palm, 320 | [Rejected grip](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/matched-curl-path-evening-013-review/rejected-1000ms-palm-320.png) | [Seated grip](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/matched-curl-path-evening-013-review/after-1000ms-palm-320.png) |
| Descent wrist, 320 | [Cycle 012](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/matched-curl-path-evening-013-review/before-1500ms-wrist-320.png) | [Retarget](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/matched-curl-path-evening-013-review/after-1500ms-wrist-320.png) |
| Peak elbow, 960 | [Cycle 012](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/matched-curl-path-evening-013-review/before-1000ms-elbow-960.png) | [Retarget](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/matched-curl-path-evening-013-review/after-1000ms-elbow-960.png) |

## Sealed review

The revised full-body recording has **48** frames at 24 fps and equal PNG
and decoded MP4 endpoints. The validated **27-member** ZIP repacks byte
for byte. Five rehashed shoulder faults are refused. The live read-only
review displayed the new shoulder verdict and path at **960 and 320 px**.
The Studio picker and the isolated archive reader each synchronized
**10** frames. They refused **6** and **7** altered requests respectively.
Independent review matched all 174 captures, the six viewer screenshot
hashes and every raw frame. A separate FFmpeg decode verified both
encoded endpoints and identified **47** distinct decoded frames.
The local viewer is scheduled through 07:00 Phoenix.
[Verified local Studio](http://127.0.0.1:8830/studio/curl_review.html?sha256=5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf) ·
[Live viewport checks](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/live-proof.json) ·
[File picker](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/review-picker/journey.json) ·
[Isolated reader](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/review-portable/journey.json) ·
[Archive fault evidence](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/archive-shoulder-faults.json)

| Artifact | SHA-256 |
| --- | --- |
| [Moving GLB](../../../outputs/hand-capabilities/curl-path-evening-013-review/wrist-mounted.glb) | `b74993cdfb00195348b35122c0a225789e5f5ff3e74207adf8488d786e588dd7` |
| [Diagnostic MP4](../../../outputs/hand-capabilities/curl-path-evening-013-review/quick-peek.mp4) | `b5910945f0084bb7ca753ab43a8383b47988e53ea021b98e2f25b0eb4cd395d9` |
| [Viewer manifest](../../../outputs/hand-capabilities/curl-path-evening-013-review/manifest.json) | `8d2fb0fd7b84b13e5e36b6510c797e2d531cfef36adec5f8367c4c60a783eebc` |
| [Review ZIP](../../../outputs/hand-capabilities/curl-path-evening-013-review/review.zip) | `5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf` |

## Reproduction

Use a fresh run and the installed Python 3.13.7, SciPy 1.17.0, Node
22.19.0, Blender 4.5.11 and Chromium 145 toolchain. The curl builder
and the sealer return **2** for the blocked exercise scope.

```powershell
$run = 'curl-path-evening-013-fresh'
$out = "outputs/hand-capabilities/$run"
$variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
$env:OPENBLAS_NUM_THREADS = '1'
python -B studio/athlete_curl_path.py $run
Get-ChildItem -LiteralPath $out -Filter '*.glb' | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -t 2 --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $run
python -B studio/athlete_curl_rep_review.py $run --capture-fold
python -B studio/athlete_curl_rep_review.py $run
python -B studio/animation_recipe_archive.py pack "$out/recipe.json" "$out/review.zip" --variation $variation
$digest = (Get-FileHash -LiteralPath "$out/review.zip").Hash.ToLowerInvariant()
python -B studio/animation_recipe_archive.py verify "$out/review.zip" --variation $variation --sha256 $digest
node studio/curl_review_smoke.mjs "$out/review.zip" $digest "work/overnight/sol-max-hands-evening-20261210/cycle-013/$run-reopen" --portable
```

The fresh builds match all **36** build files. Both Khronos reports
have zero errors and one inherited skin-node warning each. Blender
4.5.11 and Chromium 145 agree within **1.832 µm** and **0.271 µm**
on the parity samples. Python passed **453/453** with the new ZIP,
and Node passed **11/11**. A regression test checks the single shape
at both standing holds. Reader tests reject missing or inconsistent
shoulder readings.
[Build hashes](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/review-reproduced.json) ·
[Blender parity](../../../outputs/hand-capabilities/curl-path-evening-013-review/blender-parity.json) ·
[Chromium parity](../../../outputs/hand-capabilities/curl-path-evening-013-review/capture/browser.json) ·
[Python](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/python-review.zip.log) ·
[Node](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/node-review.log)

## Regressions and next work

The unloaded wrist selector passes at both widths using the pinned
recovery copy and refuses five missing-input conditions. The archived
bilateral neutral carry holds and four neutral/palm-forward static
grips reverify. The saved carry ZIP still opens with loaded gait
**BLOCKED**. Actual holding force remains unverified.
[Unloaded wrist](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/wrist-verified/wrist-selector-after.json) ·
[Held carry](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/carry-holdout-verify.log) ·
[Static targets](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/static-orientation.log) ·
[Carry reopen](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/carry-reopen/journey.json)

The most valuable next input is a rights-cleared standing take with a
side view of the peak inner and outer elbow and a matched front view of
the tool path. Use it to constrain the elbow profile before revisiting
the generation gate. The seated grip and the narrower arc provide
measured controls for that review.

All six owner paths and 45 historic paths retain their hashes. Both
recovery copies and both original reads match. Original-path custody
remains **BLOCKED** across sessions. The Git index is empty and root
`debug.log` is absent. [Custody receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-013/custody-final.json)

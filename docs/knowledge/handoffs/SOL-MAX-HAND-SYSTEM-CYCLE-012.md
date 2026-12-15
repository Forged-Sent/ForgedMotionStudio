# Cycle 012 · Bilateral dumbbell orientation and elbow profile

December 11, 2026 · Runner checkpoint `d1a4fe02ae38afd44d51e7c5c0871de0195e9238` over recovered `41f736a`. The runner owns the source checkpoint.

The MPFB adapter reaches both neutral and palm-forward static targets on
either hand. All four holds pass the six finite-shaft patch checks, clear
both original dumbbell heads, and retain the local wrist orientation.
Static appearance is **PARTIAL**. Movement, anatomy, real contact forces
and redistribution are **NOT VERIFIED**. [Static review at the left palm-forward hold](http://127.0.0.1:8826/studio/hand-capabilities.html?run=grip-adapter-orientation-evening-012-verified&case=left-supinated) · [Decoded geometry](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/geometry.json)

## The retained grip and the new target

The exact standing curl packet contains text and lacks matched full-rep
footage. The inspected StrengthLog example is a seated wrist curl with a
supported forearm and a partly obscured transverse grip. The neutral left
seed comes from the held carry frame at 0.400 s. The right seed comes from
the registered held curl station. The new comparison removes the inactive
right dumbbell from the cloned left seed. Its only implement is the
original catalog dumbbell. [Standing curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) · [Carry packet](../../../reference-library/packets/farmers-carry-two-dumbbells.md) · [Inspected wrist-curl reference](../../../work/reference-media/previews/70bd75b920dffdfa5b83ef1d9aa9a74344838d893b8d40dbd8ebfd526a6685ef.png)

The [palm target](../../../studio/hand_grip_orientation.py) projects the
requested world direction onto the calibrated forearm plane. The original
rigid target solver reaches that wrist with split forearm roll and the
original anatomical wrist quaternion. For each side the two postures
share 19 exact digit and metacarpal rotations, one full-strength position
and normal field, and the same wrist-local shaft seat. The exported local
shaft and head triangles, skin attributes, inverse binds, textures and
unrelated body stay identical to their controls. The prior open hand
library uses a separate corrective reference state. This study uses the
closed field at its registered digit pose. [Target poses](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/poses.json) · [Joint and pad calibration](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/rig-calibration.json)

| Hold | Forearm roll from seed | Connected palm/thumb/index/middle/ring/little faces | Nearest index/middle gaps | Near/far head clearance |
| --- | --- | --- | --- | --- |
| Right neutral | −85.973° | 100/41/19/9/14/11 | 0.074/0.277 mm | 0.500/1.019 mm |
| Right palm forward | +1.264° | 100/41/19/9/14/11 | 0.074/0.277 mm | 0.500/1.019 mm |
| Left neutral | +0.008° | 100/40/19/9/14/11 | 0.074/0.277 mm | 0.500/1.019 mm |
| Left palm forward | −86.991° | 100/40/19/9/14/11 | 0.074/0.277 mm | 0.500/1.019 mm |

The worst qualifying index/middle samples are **1.997/1.539 mm** against
the existing **2 mm** digit band. Each qualifying face uses its three corners
and centroid against the original opposed shaft facet normals. The palm and thumb
pass their **5 mm** band. The tool target error stays below **0.187 µm**,
with zero added weld separation, zero mesh entry and zero proper incident
crossings in the held contact scope. The left palm-forward normal is
`[-0.03694, 0.13688, 0.98990]` in the GLB world frame. Independent readback
verified **3,096** triangle projections and the exact donor field on
each side. [Held case measurements](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/geometry.json)

The offline Handhold check uses pinned MIT revision
`270b74ee4d5c64f8e7d7ac19aea760115d3aba59`. All four holds support unit
gravity at the assumed 1 mm closure and friction 0.3 or 0.6. Zero
friction, zero closure and 0.25 mm closure fail. The reported gaps are
geometric proximity and the wrench result assumes compliance. Physical
holding force remains unverified. [Pinned MIT notice](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/licenses/HANDHOLD-MIT.txt) · [Wrench results](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/handhold-quality.json)

The matched 960/320 images show the left control's straight index and
middle projecting above the shaft. Both wrap around the shaft on the
held export. The near head hides most of the thumb in the profile and
the left wrist retains a bright diagonal shading line. [Open control at 960](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/capture/left-supinated-control-0ms-fingers-960.png) · [Held grip at 960](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/capture/left-supinated-0ms-fingers-960.png) · [Open control at 320](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/capture/left-supinated-control-0ms-three-320.png) · [Held grip at 320](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/capture/left-supinated-0ms-three-320.png)

The left-neutral medial palm camera falls behind the thigh at both
widths. An independent ray check found intervening skin 29.34 mm from
the camera and the hand hit about 351.26 mm away. The side and wrist
cameras render the grip. [Left neutral side at 960](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/static-review-final/left-neutral-side-960.png) · [Left neutral wrist at 320](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/static-review-final/left-neutral-wrist-320.png) · [16 live opens, 32 matched images and 14 refusals](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/static-review-final/browser.json)

## Roll-and-return limits

The same adapter wrote three local rotation channels for a two-second
neutral-to-palm-forward turn and return. All six patches persist at nine
decoded poses on each side. On the right at 0.500 and 1.500 s, the positive
head intersects the body on 12 faces with 1.345 mm maximum vertex entry.
The left equipment clearance passes at the nine poses. Both wider arm
deformation screens fail at the shoulder before and during the turn.
The inherited minimum shoulder edge is about 0.237× on the right and
0.271× on the left. [Right roll](../../../outputs/hand-capabilities/grip-roll-evening-012-right-preflight/geometry.json) · [Left roll](../../../outputs/hand-capabilities/grip-roll-evening-012-left-preflight/geometry.json)

A controlled 4° outward upper-arm swing clears the sampled right head
contacts, with 0.500 mm remaining head clearance. The existing bind-graph
shoulder field raises the minimum shoulder edge to 0.453× on the right
and 0.446× on the left. Added folds of 27.15° and 26.98° still exceed
the 10° screen. The isolated roll remains **BLOCKED**. [Shoulder and clearance probe](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/roll-shoulder-probe.json)

## Verification and reproduction

The [static manifest](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/manifest.json)
seals at `c10d12e3b3ec3aefa46b7d812ce1def4f34bc047658cbd009c7716ceb29ff864`.
The guard checks eight GLBs, the 56 captured image bytes, the twelve
wrench probes per hand posture, current rig/motion/source evidence and
the complete source notices. Blender 4.5.11 and Chromium 145 agree
within 5.690 and 0.262 µm at the sampled skin vertices. Eight Khronos
checks have zero errors. Right files retain the non-root skin warning.
Left files also retain four zero-weight slot warnings from the evidenced
cross-hand correction. [Blender](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/blender-parity.json) · [Chromium](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/capture/browser.json) · [Sealed validation](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/validation.json)

All **49** static build files reproduce byte for byte. The verifier rejects
**12** changed-evidence controls, including a fresh seal with no screenshots,
a fresh seal with no Handhold scores, changed PNG bytes and a rehashed
missing MPFB notice. [Reproduction hashes](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/static-verified-reproduced.json) · [Rejected evidence](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/orientation-faults.json)

Use fresh run names and the prepared local toolchain.

```powershell
$run = 'grip-adapter-orientation-evening-012-fresh'
$out = "outputs/hand-capabilities/$run"
$env:OPENBLAS_NUM_THREADS = '1'
python -B studio/athlete_grip_orientation.py $run
Get-ChildItem -LiteralPath $out -Filter '*.glb' | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
node studio/handhold_grip_quality.mjs $run
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -t 2 --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
python -B studio/athlete_grip_orientation.py $run --seal
$digest = (Get-FileHash "$out/manifest.json").Hash.ToLowerInvariant()
python -B studio/athlete_grip_orientation.py $run --verify-sha256 $digest
python -B -m unittest discover -s tests -v
node --test tests/studio_setup.test.mjs tests/studio_review.test.mjs
```

## Full curl elbow profile diagnostic

The historical open grip still measures **38.395 mm** at index face
`13311` against shaft face `0` and **46.598 mm** at middle face
`14187` against face `69`. Those gaps reproduce across five phases.
The exact latest Cycle 011 model and the new derivative both retain all
six pads across the **157** sampled poses. Their closest index/middle
gaps are **0.074–0.177 / 0.093–0.277 mm**. Both heads clear by
**1.019/0.500 mm**. The six patch lists and welded skin outside the
elbow field match the seated source. [Independent finite-shaft curl readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/curl-readback.json)

The [profile objective](../../../studio/hand_elbow_profile.py) moves part
of the separated elbow section back toward the bend while preserving
the clearance gained by the material reference. It
uses the whole welded profile, the pre-existing fold and strain
constraints, and a gradual activation above 95° of elbow flexion. The
raw section translation failed at **0.413×** minimum edge and **14.007°**
added fold. The constrained profile trial reduced both errors. At
peak on the moving export, the central section moves inward by about
10 mm. Its outward boundary moves from **−14.211 to −4.281 mm**
relative to the calibrated elbow pivot. The pocket boundary moves
from **52.781 to 62.730 mm** along the same axis. Section thickness
stays about **67 mm**. [Peak controls](../../../outputs/hand-capabilities/curl-peak-profile-evening-012/geometry.json) · [Readback against the exact preceding curl](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/profile-readback.json)

The [profile bake](../../../studio/athlete_curl_profile.py) appends **11**
sparse position and normal morphs. The 18 joint rotation channels,
65-key clock, original 52 morphs and their weights, both feet, wrist
mount, tool geometry, hand skin and source textures are preserved.
The trajectory solve reached the 160-iteration budget. The exported
geometry passes every sampled deformation and contact check. [Motion and construction data](../../../outputs/hand-capabilities/curl-profile-evening-012-first/motion.json) · [Decoded checks](../../../outputs/hand-capabilities/curl-profile-evening-012-first/geometry.json)

| Gate | Result |
| --- | --- |
| Main poses | **PASS** at 157. The maximum added fold is **8.274°** at faces `11036/10927` around 0.969 and 1.031 s. Elbow-support edges span **0.533–1.751×**. Zero collapsed faces, proper incident crossings, newly opposed corners or added seam separation in the sampled scope. |
| Between keys | **PASS** at 384 additional poses, including 320 held out from both fits. The worst additional fold is **8.273°** at 0.973 s. |
| Consumer parity | Blender 4.5.11 and Chromium 145 read the evaluated skin within **1.633/0.293 µm**. Both Khronos checks have zero errors and one inherited warning. The 48-frame, 24 fps MP4 has equal decoded endpoints. |
| Appearance and exercise | The profile overhang and pocket look smaller at both widths. The rounded U-shape remains conspicuously synthetic. The peak palm images are byte-identical to Cycle 011. The wrist shading and partial thumb occlusion remain visible. Full curl appearance **REJECTED**, generation **BLOCKED**, movement and anatomy **NOT VERIFIED**, redistribution pending. |

| Matched capture | Sealed Cycle 011 | Profile derivative |
| --- | --- | --- |
| Peak elbow at 960 | [Before](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/matched-curl-profile-evening-012-first/before-1000ms-elbow-960.png) | [After](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/matched-curl-profile-evening-012-first/after-1000ms-elbow-960.png) |
| Peak elbow at 320 | [Before](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/matched-curl-profile-evening-012-first/before-1000ms-elbow-320.png) | [After](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/matched-curl-profile-evening-012-first/after-1000ms-elbow-320.png) |
| Peak palm at 320 | [Before](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/matched-curl-profile-evening-012-first/before-1000ms-palm-320.png) | [After](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/matched-curl-profile-evening-012-first/after-1000ms-palm-320.png) |
| Descent wrist at 320 | [Before](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/matched-curl-profile-evening-012-first/before-1500ms-wrist-320.png) | [After](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/matched-curl-profile-evening-012-first/after-1500ms-wrist-320.png) |

Independent review confirmed the original tracks and morph weights, the
decoded peak section, all **116** matched image hashes and **58** camera
pairs. The 27-member ZIP repacks byte for byte and both Studio receivers
match ten synchronized frames at 960/320. The file picker and isolated
reader refuse six and seven altered requests respectively.
[Read-only Studio](http://127.0.0.1:8828/studio/curl_review.html?sha256=2c050f54a2b875be6edd1390e2a43eb33aedb32645a0653d172f1c536b66815b) · [File picker](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/profile-picker/journey.json) · [Isolated reader](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/profile-portable/journey.json)

| Artifact | SHA-256 |
| --- | --- |
| [Moving GLB](../../../outputs/hand-capabilities/curl-profile-evening-012-first/wrist-mounted.glb) | `87fe5f6c1a6d6fe4d3ab4adc8b9473dd5dc756f7586e0c84ea32499f365f93dd` |
| [Diagnostic MP4](../../../outputs/hand-capabilities/curl-profile-evening-012-first/quick-peek.mp4) | `56fec14112e94ff6d4b0f9d7bfcc3f02b7b5dbd89e0139846ac12cdb7a6cf37a` |
| [Manifest](../../../outputs/hand-capabilities/curl-profile-evening-012-first/manifest.json) | `17c859601fdd57f29d85b67af96c55fbc8bfba9cf512ce6b9e6803ab8a97426f` |
| [Review ZIP](../../../outputs/hand-capabilities/curl-profile-evening-012-first/review.zip) | `2c050f54a2b875be6edd1390e2a43eb33aedb32645a0653d172f1c536b66815b` |

The profile builder and sealer return **2** for the blocked exercise
scope. The builder reproduces **36** files. Proof runs used Python 3.13.7,
SciPy 1.17.0, Node 22.19.0, Blender 4.5.11 and Chromium 145.0.7632.6.
[Reproduction](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/profile-reproduced.json) · [Archive verify](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/profile-archive-verify.log)

```powershell
$run = 'curl-profile-evening-012-fresh'
$out = "outputs/hand-capabilities/$run"
$variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
$env:OPENBLAS_NUM_THREADS = '1'
python -B studio/athlete_curl_profile.py $run
Get-ChildItem -LiteralPath $out -Filter '*.glb' | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -t 2 --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $run
python -B studio/athlete_curl_rep_review.py $run --capture-fold
python -B studio/athlete_curl_rep_review.py $run
python -B studio/animation_recipe_archive.py pack "$out/recipe.json" "$out/review.zip" --variation $variation
$digest = (Get-FileHash "$out/review.zip").Hash.ToLowerInvariant()
python -B studio/animation_recipe_archive.py verify "$out/review.zip" --variation $variation --sha256 $digest
node studio/curl_review_smoke.mjs "$out/review.zip" $digest "work/overnight/sol-max-hands-evening-20261210/cycle-012/$run-reopen" --portable
```

## Regressions and next work

Python passed **451/451**, including the new sealed curl ZIP, and Node
passed **11/11**. The archived wrist selector passed at 960/320 and
refused five missing-evidence probes. The sealed neutral carry holdouts
verified and the older carry ZIP reopened at 320 as **BLOCKED** for the
loaded gait. [Python](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/profile-tests.log) · [Node](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/node-all.log) · [Wrist replay](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/wrist-selector-after.json) · [Carry reopen](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/carry-reopen/journey.json)

The source pose still moves the tool **181.457 mm** toward the midline from
standing to peak. The profile bake preserves this motion. The changing
forearm projection along the tilted upper arm accounts for **138.752 mm**.
The perpendicular projection accounts for **6.473 mm** and the rotating
tool seat accounts for **36.233 mm**. The elbow pivot stays fixed laterally.
[Decoded trajectory decomposition](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/lateral-decomposition.json)

The next
highest-impact input is a rights-cleared standing reference with a side
view of the peak elbow and a matched front view of the wrist and dumbbell
path. That evidence can constrain the outer and inner elbow surfaces
without another unguided fold fit. The rolled grip still needs a
qualified proximal arm seed and proof of swept right-head clearance.

All six pre-existing owner edits, 45 historical pins and both pinned
recovery copies match. Both original-path files read and hash-match in
this session. Original-path custody across sessions remains **BLOCKED**.
The Git index is empty and root `debug.log` is absent. [Final custody](../../../work/overnight/sol-max-hands-evening-20261210/cycle-012/custody-final.json)

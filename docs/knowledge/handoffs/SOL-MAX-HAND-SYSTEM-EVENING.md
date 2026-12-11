# Sol Max evening hand-system handoff

## Cycle 001 · Seated right index through the sampled curl

Started from `41f736a3cf05409146698ea065fb948cf4fd194d` on
`codex/sol-max-grip-20261210-214844`. The runner owns the source checkpoint.
The expanded synthetic lift and return now holds five measured shaft patches.
The complete grip, exercise and public review remain **BLOCKED**.

| Gate | Result |
| --- | --- |
| Technical contact | **PARTIAL.** The right index now retains faces **13290, 13291, 13292** in all **157** samples. Its closest gap is **1.483 mm**, with **1.797 mm** at the worst sample on the patch and **10.531 mm²** minimum patch area. Palm, thumb, ring and little-finger face lists persist. The middle remains **46.598 mm** from the shaft in the five-patch export. |
| Visual realism | **PARTIAL** for index appearance and **REJECTED** as a complete weighted curl demonstration. The index curls toward the handle at both sizes. The middle projects away from the grip, the handle occludes tissue in profile, the lift swings outward and the peak inner-elbow ridge is visible. |
| Movement and anatomy | **NOT VERIFIED.** The measured synthetic arc is **23.248°–87.248°** with **385.123 mm** implement excursion and constant wrist-relative grip. Human anatomical and movement reviews are pending. |
| Rights and public use | **PENDING.** The internal archive carries the existing MPFB CC0, project, implement, Three.js and pinned Handhold MIT notices. The procedural clip uses no performer take. The packet establishes the variation name and general motion, with source-media rights and public review still pending. |

[GLB](../../../outputs/hand-capabilities/curl-pad-evening-001-final/wrist-mounted.glb) · [MP4](../../../outputs/hand-capabilities/curl-pad-evening-001-final/quick-peek.mp4) · [Manifest](../../../outputs/hand-capabilities/curl-pad-evening-001-final/manifest.json) · [Recipe](../../../outputs/hand-capabilities/curl-pad-evening-001-final/recipe.json) · [Verified ZIP](../../../outputs/hand-capabilities/curl-pad-evening-001-final/review.zip) · [Decoded geometry](../../../outputs/hand-capabilities/curl-pad-evening-001-final/geometry.json)

The seated-index GLB has SHA-256
`f8bfabff5b30f832200a0b756f5579700b319a4e88152dba936f4f695c1da440`.
The archived solver pin is Handhold `270b74ee4d5c64f8e7d7ac19aea760115d3aba59`.
[Rights ledger](../../HAND_INTERACTION_LICENSES.md) · [Installed tool versions](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/tool-versions.txt)

The [Studio review route](http://127.0.0.1:8796/studio/hand-capabilities.html?run=curl-pad-evening-001-final&case=wrist-mounted)
passed at both sizes on the read-only local review service. The service is
scheduled to stop at 07:00 Arizona time. The route also opens through
`python studio/serve.py --port 8796`. Chromium observed **BLOCKED** on the
sealed bytes.
The current curl path is CLI generation followed by Studio review and ZIP replay.
The timed squat and traveling carry retain their separate authoring entries.
[Live path check](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/live-review-8796.json) · [Chromium replay receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/curl-after/deep-browser-reopen.json)

## Before the index change

The pinned rejected curl GLB has SHA-256
`67e81fd8eba54bdeb6b2b06da9512cf60ea6a683af62873e8a3ce6daf4e9dc26`.
Its 129 decoded poses reproduce the same two missing contacts.
The gaps and witness faces below match at 0.000, 0.500, 1.000, 1.500 and
2.000 s to the precision shown. Face IDs are zero-based exported triangle
indices. Equipment face IDs use the embedded dumbbell mesh's triangle order.

| Rejected curl pad | Exact gap | Hand face and split vertex IDs | Shaft face |
| --- | ---: | --- | ---: |
| Right index | 38.395 mm | `13311 = [31040, 44402, 3397]` | 0 |
| Right middle | 46.598 mm | `14187 = [40025, 26656, 58876]` | 69 |

The historical Handhold auto-detection chose `metacarpal1.L`. The named solver
path uses `wrist.R` under `lowerarm02.R`. Its largest matrix-entry difference
from the MPFB forward kinematics is **6.902 × 10⁻⁷** on the archived target.
`finger1-1.R` is the thumb root under the wrist. Metacarpals 1 and 2 carry
the index and middle MCP joints. Positive flexion moves the phalanges toward
the palmar side. All six local axes agree with the reflected left calibration
within **0.000002** per unit-vector norm. The accepted seed used 25% of the
short Handhold proposal. Its screen locked both MCPs to protect the palm patch.
The index held **6°/12°/5.625°** and the middle held **7°/14.25°/6.75°**.
The only driven skeletal track is the elbow. The wrist-local quaternion and
distal forearm rotation persist through the arc.
[Axes, pad masks, exact witnesses and pose trace](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/geometry-before.json)

The recovered source keeps the curl clock and wrist attachment in
`studio/athlete_curl_diagnostic.py` and the expanded arc in
`studio/athlete_curl_elbow.py`. The requested `studio/athlete_curl_motion.py`
path is absent at the recovery commit. [Source diagnostic](../../../studio/athlete_curl_diagnostic.py) · [Expanded arc](../../../studio/athlete_curl_elbow.py)

The earlier six-patch left hold uses the same embedded dumbbell triangles
with a **17 mm** shaft radius and **141 mm** exposed length. It uses a
different exported body layout, bind transforms, weights and wrist placement.
Its accepted index faces are **65556, 65557, 65598, 65599** and its middle faces
are **67044, 67084, 67085, 67086, 67087**. The right rig needs its own pad fit.
The standing curl packet has no local video. The inspected supported wrist-curl
frames show transverse orientation with the contact partly hidden.
[Reviewed static grip](../../MPFB_LOCALIZED_INDEX_PAD_REVIEW.md) · [Standing curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md)

## Matched visual evidence

Chromium **145.0.7632.6** captured 64 before and 64 after images across the
lowered, mid-lift, peak, descent and loop-boundary poses. The front, right
profile, oblique, palm and wrist cameras share the matched transforms. A
read-only visual reviewer confirmed the index change at both widths and the
extended middle and peak elbow crease. The 320 px view makes the silhouette
clear. The exact pad depth and normals come from triangle readback.

| Capture | Before | After |
| --- | --- | --- |
| Peak palm, 960 px | [PNG](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/curl-captures/wrist-mounted-1000ms-palm-960.png) | [PNG](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/curl-after/curl-captures/wrist-mounted-1000ms-palm-960.png) |
| Lowered palm, 320 px | [PNG](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/curl-captures/wrist-mounted-0ms-palm-320.png) | [PNG](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/curl-after/curl-captures/wrist-mounted-0ms-palm-320.png) |
| Peak oblique, 960 px | [PNG](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/curl-captures/wrist-mounted-1000ms-context-960.png) | [PNG](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/curl-after/curl-captures/wrist-mounted-1000ms-context-960.png) |
| Full camera sets | [Before index support](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/curl-captures/) | [After index support](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/curl-after/curl-captures/) |

## Implementation and limits

The [held pad adapter](../../../studio/hand_loaded_pad.py) uses the named
calibrated axis at each joint and fixes the palm patch with a welded taper.
The index pose uses **27.088°/44.530°/32.045°**. A dual-quaternion reference
supports the bend and a **0.380 mm** signed projection stays under the existing
**1 mm** residual limit. The distal field moves pad tissue up to **2.084 mm**
within a **7 mm** rest-surface band. The [curl builder](../../../studio/athlete_curl_pad.py)
adds a fixed sparse position and normal target with the held angles. Anatomy
at other finger angles requires separate validation.

Five patches persist across the 129 inherited probes and 28 additional
off-grid times. Across the sampled export both heads clear by at least
**8.150 mm** and **4.677 mm**. The minimum hand edge ratio is **0.502974×**.
Equipment entry, proper crossings and added weld seams are zero in the
measured scopes. The loop endpoints match. Decoded body attributes, binds,
unrelated surface positions, arm transforms and embedded materials and textures
match the parent. A five-phase normal readback found no shading-row angles
over 90° against the welded surface normals. At peak the maximum drops from
**75.660° to 46.888°** against the same-angle linear control.
[Motion and source receipts](../../../outputs/hand-capabilities/curl-pad-evening-001-final/motion.json) · [Normal readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/normal-readback.json)

## Middle finger and neutral carry station

The fixed-MCP volume-preserving fits reached **19.924 mm** at best for the index
and **31.978 mm** for the middle. The three-joint anchored fit reduced those
gaps to **2.920 mm** and **8.611 mm**. Its middle projection needed **1.551 mm**
and exceeded the limit. A later isolated middle reach on the seated-index
fixture found seven opposed faces within **1.887 mm** with clear dumbbell heads.
The hand reached **0.166×** minimum edge length at that pose. The subsequent
two-hinge surface retained all six patches but needed **4.626 mm** of
projection and introduced six proper crossings. The exact face pairs are
`21626/21770`, `21626/25293`, `25280/25292`, `25280/25293`,
`25283/25293` and `25286/25290`. All eight involved faces blend the index
and middle metacarpals and MCPs. Faces **21770, 25292 and 25293** belong to
the retained palm patch. The trial stays out of the reviewed curl.
[Fixed-MCP trials](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/digit-dqs-probe.json) · [Anchored preflight](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/digit-anchored-probe.json) · [Middle reach and strain](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/middle-two-hinge.json) · [Crossing faces and weights](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/middle-crossing-witnesses.json)

At the right neutral carry station the rigid wrist-relative mount agrees with
the curl station within **5.55 × 10⁻⁸** in the matrix entries. Reconstructing the
field on the neutral pose retains the same three index faces at **1.483 mm**
at both the 0.000 and 0.400 s held stations. At the start, the minimum hand
edge is **0.515012×**. The right four source patches and both
wrist transforms match the control. Exact triangle tests find no entry into
either dumbbell. Use the original carry bind as the strain reference because
the loaded carry GLB already stores its ring support in sparse base attributes.
The carried middle pad, the opposite index and the walking skin still need
their respective gates. The carry stride retains its earlier **BLOCKED**
status. [Static neutral GLB](../../../outputs/hand-capabilities/carry-neutral-pad-evening-001/index.glb) · [Station provenance](../../../outputs/hand-capabilities/carry-neutral-pad-evening-001/station-provenance.json) · [Start geometry](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/neutral-right-station-0ms-original-bind.json) · [Held 0.400 s geometry](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/neutral-right-station-400ms-original-bind.json) · [Matched neutral images](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/neutral-outer-stills/)

## Verification and custody

| Check | Result |
| --- | --- |
| Python and Node | **PASS** in the prepared working tree. Python 3.13.7 ran **413** tests. Node 22.19.0 ran **11**. |
| Khronos | **PASS.** Zero errors and one inherited non-root skin warning on each curl and neutral station GLB. |
| Fresh build | **PASS** for byte repeatability. Both GLBs, motion and geometry reports, viewer manifest and parity expectations match the first sealed build. [Hash comparison](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/index-repeat-check.json) |
| Independent consumers | **PASS.** Blender **4.5.11 LTS** and Chromium **145.0.7632.6** agree within **1.221 µm** and **0.248 µm** across one matched control and nine animated samples. Blender reads back both neutral stations within **6.210 µm** for the skin and dumbbells. MP4 presents **48** frames at **24 fps**, with matching rendered and decoded endpoints. |
| Portable curl review | **PASS** for integrity. SHA-256 `510f77bde56fe99378b74734ea3dd498eaf92e78d66731f9782f49ceace2ee28`. Three GLB/MP4 times match on reopen. Chromium rejected six missing or changed artifacts. The ZIP reader rejected 16 faults spanning model, rig, motion, geometry, review, rights, variation and checksum. |
| Unloaded wrist | **PASS** for the pinned archived selector at 960/320. It reproduced the supported derivative, original default, recovery after evidence faults and exact GLB download. Engineering remains **PARTIAL** overall. The air-squat benchmark keeps its existing hip and knee review needs. |
| High-bar squat | **PENDING.** Playback **NOT VERIFIED**. |

[Python](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/python-final.log) · [Node](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/node.log) · [Curl Blender](../../../outputs/hand-capabilities/curl-pad-evening-001-final/blender-parity.json) · [Neutral Blender](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/neutral-native.json) · [Browser and recording](../../../outputs/hand-capabilities/curl-pad-evening-001-final/capture/browser.json) · [ZIP faults](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/archive-faults.json) · [Wrist selector](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/wrist-selector-after.json)

The six owner files and all 45 historical paths match the stored hashes in
this session. Both previously denied original athlete paths were readable
through Python and PowerShell and returned the expected SHA-256. Original-path
custody remains **BLOCKED** for cross-session acceptance until independently
confirmed. The wrist selector used the hash-matched archive copies. The
working-tree suite is a prepared-tree result. [Final custody hashes](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/custody-final.json) · [Original file reads](../../../work/overnight/sol-max-hands-evening-20261210/cycle-001/original-paths-python.jsonl)

```powershell
$run = 'curl-pad-evening-repro'
$out = "outputs/hand-capabilities/$run"
$variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
$lane = 'work/overnight/sol-max-hands-evening-20261210'
$env:CHROME_LOG_FILE = Join-Path (Resolve-Path -LiteralPath $lane) 'chromium-repro.log'
$env:PYTHONPATH = (Resolve-Path -LiteralPath 'work/overnight/sol-max-hands-20261209/recovery/mime').Path
$env:OPENBLAS_NUM_THREADS = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
python studio/athlete_curl_pad.py $run
node studio/validate_gltf.mjs "$out/control.glb"
node studio/validate_gltf.mjs "$out/wrist-mounted.glb"
& 'work/toolchain/blender-4.5.11-windows-x64/blender.exe' -b --factory-startup -t 2 --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
python studio/athlete_curl_pad.py $run --seal
python studio/animation_recipe.py verify "$out/recipe.json" --variation $variation
python studio/animation_recipe_archive.py pack "$out/recipe.json" "$out/review.zip" --variation $variation
python studio/animation_recipe_archive.py verify "$out/review.zip" --variation $variation
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
```

Build and seal return **2** for the blocked full grip. Integrity checks return
zero for the reviewed artifacts.

## Next engineering decision

Work from the measured seven-face middle pose and its shared index-middle
MCP transition. Qualify the palm interface against the three pinned patch
faces and check the PIP strain with the wrist, shaft, heads and five patches
fixed. Use the existing strain, signed projection and crossing limits.
Recheck a held-out bend or roll before any reuse claim. After all six
contacts and the arm path qualify, exercise the Studio authoring flow for the
right curl. Keep the static neutral proof available for a subsequent stride
test with separate hip and knee gates.

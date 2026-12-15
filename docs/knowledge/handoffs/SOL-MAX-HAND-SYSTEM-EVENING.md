# Sol Max evening hand-system handoff

[Independent final review](#independent-final-review--december-11-2026) · [Cycle 007 grip adapter](#cycle-007--rigid-dumbbell-tool-targets) · [Studio curl ZIP review](#cycle-004--studio-curl-zip-review)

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

## Cycle 002 · Registered neutral and supinated grips

Cycle 002 started from the runner's `f0adea711328410a3019f193ebada7a16f244443`
checkpoint above recovered `41f736a`. New source is in the working tree for
the runner's next checkpoint. The right MPFB hand wraps the catalog dumbbell
at both measured wrist stations. Its six patches persist across the existing
two-second lift and return.

| Gate | Observed verdict |
| --- | --- |
| Technical contact | **PASS** at the right neutral and supinated static stations and at **157** times through the bounded right-arm arc. The readback found no proper crossings, solid entries or added seams in the measured scopes. |
| Appearance | **PARTIAL.** The index and middle now visibly wrap around the shaft. Close views retain dark knuckle hollows and a faint wrist band. The head occludes the thumb in profile. The outward sweep and sharp inner-elbow fold still prevent a convincing full exercise demo. |
| Human movement, anatomy and actual load | **NOT VERIFIED.** The inherited elbow arc is **23.248°–87.248°**. The wrist travels **115.1 mm** laterally and **141.4 mm** forward from its lowered pose to the peak. The force-model result assumes closed gaps and friction. Human review remains pending. |
| Source rights and public review | The inputs are the CC0 MPFB athlete, the MIT procedural dumbbell, the retained procedural curl and the CC0-derived carry station. The archive preserves the project and pinned Handhold MIT notices. External reference visuals establish context only. The portable review keeps rights and public use pending. |

### Fixed wrist, newly calibrated shaft seat

The [source adapter](../../../studio/hand_equipment_grip.py) matched **6,734**
left-to-right rest welds and **13,423** oriented triangles with reflection
and a measured floor offset. Maximum rest error was **2.89 µm**. The paused
left source is the pinned [six-region hold](../../MPFB_LOCALIZED_INDEX_PAD_REVIEW.md)
with GLB SHA-256
`8840193fb0a0e6f7cfb07029d136f64c332154145ef82f4633a4a8dd859aac70`.
The [fixed-seat transfer counterexample](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/reference-compatibility.json)
lost pads and entered the equipment. The new rigid seat moves the shaft center
**24.0 mm** and turns its axis **15.93°** from the cycle 1 seat. The wrist, arm,
binds, bone lengths, original vertex attributes, textures and catalog equipment
geometry were preserved in the derivatives.

The fit uses `wrist.R` under `lowerarm02.R`. The joint `lowerarm01.R` supplies
the elbow frame. The thumb root attaches at the wrist. The index and middle roots
attach under `metacarpal1.R` and `metacarpal2.R`. The builder records both
wrist axes, the elbow and forearm axes and the signed MCP/PIP/DIP axes. The
skin reference is constrained to the fitted closed pose. The sparse support
changes **8,331** position rows and **8,386** normal rows, with **7.983 mm**
maximum posed displacement from the original skin at the fitted articulation.
The first fit used the reflected operators to seed the original hierarchy.
Fitting the metacarpal and phalanx orientations cut its largest positional
residual from about **13.78 mm**. The [calibration](../../../outputs/hand-capabilities/registered-grip-evening-002/rig-calibration.json)
and [hold geometry](../../../outputs/hand-capabilities/registered-grip-evening-002/geometry.json)
record the local quaternions, actual facet normals and input identities.

| Connected patch | Faces retained through the arc | Closest witness, mm | Worst patch sample, mm | Least opposed normal dot |
| --- | ---: | ---: | ---: | ---: |
| Palm | 99 | 1.626 | 4.968 | −0.830 |
| Thumb | 41 | 0.279 | 4.776 | −0.676 |
| Index | 19 | 0.074 | 1.997 | −0.758 |
| Middle | 9 | 0.277 | 1.539 | −0.914 |
| Ring | 14 | 0.496 | 1.915 | −0.864 |
| Little | 11 | 0.735 | 1.934 | −0.888 |

The cycle 1 curl index and middle were **1.483 mm** and **46.598 mm** from
the shaft. The registered arc has **1.019 mm** and **0.500 mm** minimum head
clearances, with a **0.578211×** minimum hand edge. At the measured static
poses the index retains four connected faces at a tighter **1 mm** band.
The outer face of the 19-face patch has only **3.1 µm** of margin at the
standard **2 mm** band. The static neutral gallery includes the four-patch
archived carry frame and the separately reconstructed five-patch cycle 1
hold. The new neutral proof covers the right hand at the carry start station.
The left implement is unchanged and checked separately for body entry.
[Animated triangle readback](../../../outputs/hand-capabilities/curl-registered-evening-002/geometry.json)

### Palm seating and force-model check

The [palm field](../../../studio/hand_palm_seat.py) uses the exact shaft
normal at the qualified palm witness. It moves a welded **15 mm** geodesic
neighborhood by up to **0.826 mm**, with a smooth boundary and digit patches
pinned. Both on-disk static holds have **0.800 mm** closest palm gaps and keep
all original qualifying faces. Head clearance and skin checks pass.
[Seated palm geometry](../../../outputs/hand-capabilities/registered-grip-palm-evening-002/geometry.json)

The same palm shape passes the complete **157-sample** bounded arc with
**100** palm faces and the same five digit regions. Symmetric poses yield
**80** distinct geometry evaluations. At carry frames **0.400 s**
and **1.200 s**, the frozen neutral skin and mount also pass on decoded static
GLBs, with zero right or left equipment entry. Those are two held-out
stations within the existing gait source. Loaded gait has its own unresolved
body and bilateral gates. [Seated arc](../../../outputs/hand-capabilities/curl-palm-registered-evening-002/geometry.json) ·
[Held-out neutral readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/neutral-heldout.json)

The offline [Handhold MIT source](https://github.com/Ozbrett/handhold/blob/270b74ee4d5c64f8e7d7ac19aea760115d3aba59/LICENSE)
was checked at `270b74ee4d5c64f8e7d7ac19aea760115d3aba59`. Its wrench
solver used one real shaft witness per qualified region. At assumed
friction **0.6** and **1 mm** of allowed gap closure, both holds became
feasible for unit gravity after palm seating. The unseated cases lacked
the palm witness at that gap. All four holds retain positive surface separation.
Actual forces and material friction remain unmeasured.
[Original wrench check](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/handhold-wrench.json) ·
[Seated palm check](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/handhold-palm-wrench.json)

### View and replay

- [Supinated static hold](http://127.0.0.1:8796/studio/hand-capabilities.html?run=registered-grip-evening-002&case=supinated) ·
  [Neutral static hold](http://127.0.0.1:8796/studio/hand-capabilities.html?run=registered-grip-evening-002&case=neutral) ·
  [Seated neutral](http://127.0.0.1:8796/studio/hand-capabilities.html?run=registered-grip-palm-evening-002&case=neutral)
- [Bounded arc in Studio](http://127.0.0.1:8796/studio/hand-capabilities.html?run=curl-registered-evening-002&case=wrist-mounted) ·
  [GLB](../../../outputs/hand-capabilities/curl-registered-evening-002/wrist-mounted.glb) ·
  [48-frame MP4](../../../outputs/hand-capabilities/curl-registered-evening-002/quick-peek.mp4) ·
  [Manifest](../../../outputs/hand-capabilities/curl-registered-evening-002/manifest.json) ·
  [Recipe](../../../outputs/hand-capabilities/curl-registered-evening-002/recipe.json) ·
  [25-member ZIP](../../../outputs/hand-capabilities/curl-registered-evening-002/review.zip)
- [Seated palm arc in Studio](http://127.0.0.1:8796/studio/hand-capabilities.html?run=curl-palm-registered-evening-002&case=wrist-mounted) ·
  [GLB](../../../outputs/hand-capabilities/curl-palm-registered-evening-002/wrist-mounted.glb) ·
  [48-frame MP4](../../../outputs/hand-capabilities/curl-palm-registered-evening-002/quick-peek.mp4) ·
  [Manifest](../../../outputs/hand-capabilities/curl-palm-registered-evening-002/manifest.json) ·
  [ZIP](../../../outputs/hand-capabilities/curl-palm-registered-evening-002/review.zip) ·
  [Peak palm view](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/palm-moving-matched/after-1000ms-palm-960.png)
- [Peak profile before](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/moving-matched/before-1000ms-right-profile-960.png) ·
  [Peak profile after](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/moving-matched/after-1000ms-right-profile-960.png) ·
  [Descent oblique at 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/moving-matched/after-1500ms-outer-three-320.png)
- [Right neutral before](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/static-matched/neutral-before-0ms-outer-three-960.png) ·
  [Right neutral after](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/static-matched/neutral-after-0ms-outer-three-960.png) ·
  [Supinated palm at 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/static-matched/supinated-after-0ms-palm-320.png)

The first registered arc GLB is
`8867766963ac28c235184af480f1d842a1a607565c678a6888b97dcc03bd6c42`.
The ZIP is `5ef079781b011614411bb1a622543907e408222e214a3508e91354837f6195e5`.
The seated palm arc GLB is
`6f6dea6840de1d81795fcbce0c90514fb16ef35a2a3181944e9b5cca0050c3f7`.
Its ZIP is `e061877672637184b957f5d0861685f63b02bbd43f049e827a8adf811890a3e5`.
Portable integrity is **PASS**, with **PARTIAL** engineering and contact
for the exercise. The existing viewer shows **BLOCKED** for the full
exercise. The builder and archive verifier are available from the CLI, and
Studio plays the result. The exercise selector still serves the tested
squat and carry variants. Both local browser replays loaded their archive
members and matched the equipment transform at three decoded MP4 times.
[Original ZIP readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/deep-browser-reopen.json) ·
[Seated ZIP readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/latest-zip/deep-browser-reopen.json) ·
[Live Studio check](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/live-review.json)

### Checks and custody

- Python `python -m unittest discover -s tests -v` ran **418 PASS**. Node
  `node --test tests/studio_setup.test.mjs tests/studio_review.test.mjs` ran
  **11 PASS**. The fresh static rebuild matched four GLBs and six reports
  byte for byte. [Logs](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/)
- Khronos `node studio/validate_gltf.mjs` reported zero errors and one
  inherited non-root skin warning per checked GLB. Blender **4.5.11 LTS**
  and Chromium **145.0.7632.6** compared evaluated skin, joints and tool
  geometry. Maximum position errors were **1.221 µm** and **0.248 µm**.
  The static and moving browser runs captured **80** and **160** matched
  960/320 images. The independent read-only review inspected both settings,
  confirmed the wrapped fingers and reported the remaining elbow and wrist
  appearance limitations.
  [Static browser](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/static-matched/browser.json) ·
  [Moving browser](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/moving-matched/browser.json) ·
  [Seated arc comparisons](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/palm-moving-matched/browser.json)
- Decoded corrected normals stayed within **39.29°** of welded geometric
  normals across five phases of each arc and **48.65°** in the neutral
  holds. No sampled corrected row reversed. Texture, material and original
  binary bytes match the paired input assets.
  [Normal and material readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/normal-and-material-readback.json)
- Seven static and six moving Chromium fault probes rejected changed or
  missing model, motion, rig, rights and validation evidence. The offline
  static verifier also reads the complete source and rights list. The
  existing wrist selector passed again at 960/320 using hash-matched
  recovery files. All **six** owner files and **45** historical hashes
  matched. Both original-path files were readable and hash-matched in
  this session. Cross-session original-path custody remains **BLOCKED**.
  The Git index was empty. [Wrist regression](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/wrist-selector-after.json) ·
  [Custody audit](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/custody.json)

### Reproduce from the pinned fixture

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:PLAYWRIGHT_BROWSERS_PATH = 'C:/Users/Cornw/AppData/Local/ms-playwright'
$blender = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
$static = 'registered-grip-repro'
$curl = 'curl-registered-repro'
$variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
python -B studio/athlete_grip_reference.py $static
foreach ($case in 'control','supinated','neutral-control','neutral') {
    node studio/validate_gltf.mjs "outputs/hand-capabilities/$static/$case.glb"
}
& $blender -b --factory-startup --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $static
node studio/hand_grip_motion_capture.mjs $static
python -B studio/athlete_grip_reference.py $static --seal
python -B studio/athlete_grip_reference.py $static --verify
python -B studio/athlete_curl_grip.py $curl --station $static
foreach ($case in 'control','wrist-mounted') {
    node studio/validate_gltf.mjs "outputs/hand-capabilities/$curl/$case.glb"
}
& $blender -b --factory-startup --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $curl
node studio/hand_grip_motion_capture.mjs $curl
python -B studio/athlete_curl_grip.py $curl --seal
python -B studio/animation_recipe_archive.py pack "outputs/hand-capabilities/$curl/recipe.json" "outputs/hand-capabilities/$curl/review.zip" --variation $variation
python -B studio/animation_recipe_archive.py verify "outputs/hand-capabilities/$curl/review.zip" --variation $variation
python -B studio/hand_palm_seat.py $static registered-grip-palm-repro
```

The static build and seal return zero when both holds pass. The curl builder
and seal return **2** for the partial exercise. The palm derivative uses the
same static validation commands in its fresh run directory.

### Arm-path limit and next decision

With the new shaft seat and a freshly evaluated elbow field, a held
**21.248°** bend clears the head that intersected the former grip at that
angle. At **15.248°** the positive head enters **47** faces by up to **1.798 mm**
and yields **44** proper crossings. An axis turned **42.59°** toward the torso
plane keeps six patches but drops minimum elbow edge ratio to **0.345×**
at **81.860°**, and **0.080×** at **104.973°** with **32** collapsed transition
triangles. These are held preflights. The next candidate needs a joint
trajectory and deformation reference that qualify together through range,
then a separate right neutral stride check. [Arm-range evidence](../../../work/overnight/sol-max-hands-evening-20261210/cycle-002/arm-range-probe.json)

## Cycle 003 · full-range curl and seated digit tracks

Continued at runner checkpoint **ecda61e** over recovered **41f736a**. The exact
[standing single-arm curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md)
provides phase names and records the missing synchronized views and rights-cleared
take. The new motion is synthetic. The hold comes from the sealed right
supinated MPFB station. The CC0 body, catalog equipment and pinned MIT Handhold
notices accompany the diagnostic. Movement and human anatomy remain
**NOT VERIFIED**. Redistribution review remains pending.

**Sampled grip and equipment PASS. Full exercise BLOCKED.** The GLB travels
from **15.000°** to **126.000°** of right elbow flexion and returns to the same
decoded starting surface. Both planted-foot samples drift **0 m**. The named
wrist stays at its neutral local quaternion. The seated dumbbell rises
**579.3 mm**, compared with **325.9 mm** in the cycle 2 arc. The right wrist
moves **145.2 mm inward** from start to peak. Cycle 2 moved **115.1 mm outward**.
[Decoded geometry](../../../outputs/hand-capabilities/curl-full-arc-evening-003/geometry.json) ·
[Matched joint and implement paths](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/arm-path-deltas.json)

| Region | Opposing welded faces common to all 157 samples | Closest gap across the rep, mm | Worst sampled gap on a qualifying patch, mm |
| --- | ---: | ---: | ---: |
| Palm | 99 | 0.800–0.800 | 4.968 |
| Thumb | 41 | 0.243–0.274 | 4.776 |
| Index | 16 | 0.074–0.177 | 1.9995 |
| Middle | 9 | 0.093–0.277 | 1.9995 |
| Ring | 14 | 0.492–0.496 | 1.932 |
| Little | 11 | 0.626–0.735 | 1.9993 |

The archived rejected curl's index and middle gaps were **38.395 mm** and
**46.598 mm**. The new export keeps six connected patches within the existing
2 mm digit and 5 mm palm and thumb bands. The shortest exact shaft gap is
**0.0738 mm**. The heads clear by at least **1.019 mm** and **0.500 mm**. No body
triangle enters the equipment in the samples. Whole-hand edge ratios span
**0.5773–1.6098×** and wrist-boundary ratios span **0.6790–1.5292×**. The grip
retains small positive gaps. Load, friction and force distribution remain
unmeasured. [Triangle and normal witnesses](../../../outputs/hand-capabilities/curl-full-arc-evening-003/geometry.json)

### Export and residual deformation

- The [seated trajectory](../../../studio/hand_grip_trajectory.py) adds **15**
  rotation channels to the original hierarchy. Each moves **0.035°–0.119°**
  along its calibrated thumb or finger axis around the closed reference.
  One sampled driver couples those offsets. The frozen hand shape travels
  with the original wrist. Signed extensions of the trial produce index or
  middle shaft entry even when every patch count passes. The seal checks the
  decoded angle signal against the authoring clock. Wider angles and other
  seats need qualification. [Static sensitivity](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/digit-probe.json)
- The [exporter](../../../studio/athlete_curl_rep.py) restores the unloaded
  upper-arm rotation, adds shoulder motion and splits axial roll across the
  forearm joints. It freezes **13** welded DQS residual shapes as sparse
  position and normal targets. Body attributes, indices, inverse binds,
  weights, textures, materials and equipment geometry match their inputs.
  Maximum construction displacement is **13.08 mm**. Five held-out comparisons
  differ from direct DQS by up to **61.1 µm**. The acceptance checks use the
  exported interpolation. The output GLB reproduced byte for byte.
  [Construction](../../../outputs/hand-capabilities/curl-full-arc-evening-003/motion.json) ·
  [Rebuild and edge witnesses](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/export-witnesses.json)
- The first forward-plane probe retained the humeral twist and widened the
  rounded hinge field. The lowered positive head entered **181** faces.
  The peak elbow minimum was **0.234×**. The rebased DQS approach clears the
  head throughout the exported range. Elbow strain first fails at **66.80°**.
  Proper body crossings start at **88.65°**. The lowest elbow edge ratio is
  **0.0604×** at **101.04°**. At peak, edge **5301–53682** shrinks from
  **7.095 mm** to **0.469 mm**. Peak shows **108** proper pairs and **7**
  collapsed elbow faces. [Forward-plane probe](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/kinematics-probe.json) ·
  [DQS held comparison](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/rebased-probe.json)
- Shoulder strain exceeds the upper **2.0×** limit at all **157** samples.
  Edge **39765–58159** borders faces **8453** and **8454** across the clavicle
  and breast-to-arm transition. Its rest length is **11.022 mm** and reaches
  **45.760 mm** at the candidate's peak (**4.152×**). The same corners measure
  **48.384 mm** at standing in the unloaded source and the accepted wrist
  export. The defect predates the grip and lies outside the unloaded wrist
  gate. Qualify the shoulder surface and deep-flexion elbow independently
  with the new grip seat held fixed. [Source shoulder witness](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/shoulder-source-witness.json)

### Local review and verification

- [Live Studio diagnostic](http://127.0.0.1:8796/studio/hand-capabilities.html?run=curl-full-arc-evening-003&case=wrist-mounted) ·
  [GLB](../../../outputs/hand-capabilities/curl-full-arc-evening-003/wrist-mounted.glb) ·
  [Watermarked MP4](../../../outputs/hand-capabilities/curl-full-arc-evening-003/quick-peek.mp4) ·
  [Manifest](../../../outputs/hand-capabilities/curl-full-arc-evening-003/manifest.json) ·
  [Recipe](../../../outputs/hand-capabilities/curl-full-arc-evening-003/recipe.json) ·
  [Review ZIP](../../../outputs/hand-capabilities/curl-full-arc-evening-003/review.zip)
- Palm views show the index and middle wrapping where the earlier curl left
  them extended. The head obscures part of the thumb and wrist junction in
  profile. Independent still-image review observed a localized inner-elbow
  pinch at peak. Engineering appearance is **REJECTED** for the full rep.
  **300** hash-checked stills cover both review sizes, two historical curl
  stages and the candidate at standing, mid-lift, peak, descent and return.
  [Previous peak palm](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/rejected-1000ms-palm-960.png) ·
  [Candidate peak palm](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/candidate-1000ms-palm-960.png) ·
  [Wrist at 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/candidate-1000ms-wrist-320.png) ·
  [Peak elbow](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/candidate-1000ms-elbow-960.png) ·
  [Matched capture receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/browser.json) ·
  [Full-body views](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-body-matched/browser.json) ·
  [Live viewer evidence](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/studio-live.json)
- Both Khronos checks passed with **zero errors** and one inherited non-root
  skin warning each. Blender **4.5.11** and Chromium **145.0.7632.6** agree
  with the skin, joints and implement within **1.633 µm** and **0.293 µm**,
  respectively, across a static control and nine moving times. The first
  Chromium capture rejected the loop when one channel in one 960 px pixel
  differed by one level. A fresh run of the same command passed the endpoint
  hashes. The watermarked MP4 has **48** frames and equal decoded endpoints.
  [Blender](../../../outputs/hand-capabilities/curl-full-arc-evening-003/blender-parity.json) ·
  [Passing Chromium](../../../outputs/hand-capabilities/curl-full-arc-evening-003/capture/browser.json) ·
  [First capture](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/capture-single-pixel-failure/browser.json)
- The [diagnostic seal](../../../studio/athlete_curl_rep_review.py) binds the
  blocked geometry, watermarked recording, clock and source notices. The
  **26-member** ZIP reports equipment contact **PASS** and engineering
  **BLOCKED**. Eight changed archive members, including the MIT notice,
  failed verification. The local viewer replayed the archived GLB and MP4
  against the checkout's evidence at three points each at 960 and 320 px
  and rejected six changed evidence inputs.
  The Studio exercise chooser stays blocked. [Portable faults](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/zip-checks.json) ·
  [Browser reopen](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/browser-zip-reopen.json)
- Python **423/423** and Node **11/11** passed. The pinned-copy unloaded wrist
  selector passed at both widths. All six owner files and 45 historical pins
  match. Both previously denied original paths were readable and hash-matched
  here. Original-path custody stays **BLOCKED** across sessions.
  [Python](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/python-final.log) ·
  [Node](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/node-suite.log) ·
  [Wrist baseline](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/wrist-selector-after.json) ·
  [Custody receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/custody-final.json)

GLB SHA-256 `247ee09efa703802525a29e0a8e60270fbac29982967523f78ec933282746819`.
MP4 SHA-256 `dd8cfa281fe001e7719c126b58a5c4314a376ff34a72c4f493ca9ce92838d6dc`.
Review ZIP SHA-256 `0eb1345b04126e4b2416ab6d9106ec4ca0fbac36114a5ef94ebed95acb7ccc4d`.

```powershell
$run = 'curl-full-arc-repro'
$variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
$out = "outputs/hand-capabilities/$run"
$env:OPENBLAS_NUM_THREADS = '1'
python -B studio/athlete_curl_rep.py $run
foreach ($case in 'control','wrist-mounted') {
    node studio/validate_gltf.mjs "$out/$case.glb"
}
& 'work/toolchain/blender-4.5.11-windows-x64/blender.exe' -b --factory-startup -t 2 --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
node studio/hand_grip_diagnostic_video.mjs $run
python -B studio/athlete_curl_rep_review.py $run
python -B studio/animation_recipe_archive.py pack "$out/recipe.json" "$out/review.zip" --variation $variation
python -B studio/animation_recipe_archive.py verify "$out/review.zip" --variation $variation
python -B -m unittest discover -s tests -v
node --test tests/studio_setup.test.mjs tests/studio_review.test.mjs
```

The build and seal return **2** for this blocked diagnostic. Inspect each
consumer exit and receipt before proceeding to the portable pack.

## Cycle 004 · Studio curl ZIP review

Continued from runner checkpoint `b793a7d8520d4b870e49d56d0fed6f0fa506d896`
over recovered `41f736a` on `codex/sol-max-grip-20261210-214844`.
Open the [local Studio curl review](http://127.0.0.1:8804/studio/curl_review.html),
select the [original diagnostic ZIP](../../../outputs/hand-capabilities/curl-full-arc-evening-003/review.zip)
and enter its SHA-256 from the table below. The loopback service stops at
07:00 Phoenix. Run `python -B studio/serve.py --port 8804` to reopen the page
in a later session.

| Gate | Observed result |
| --- | --- |
| Portable Studio review | **PASS.** Chromium 145.0.7632.6 opened, scrubbed, downloaded and reopened the ZIP at 960 and 320 px. The preview and MP4 agreed at **10** checked frames, including the final recorded hold. The largest dumbbell position difference was **0.024 µm**. Review made zero requests for checkout outputs. |
| Sampled contact | **PASS** on **157** poses. Shared palm, thumb, index, middle, ring and little patches contain **99/41/16/9/14/11** faces. Index and middle closest gaps range from **0.074–0.177 mm** and **0.093–0.277 mm**. Both heads remain at least **1.019/0.500 mm** clear. |
| Curl generation | **BLOCKED.** Studio rejects the exact curl build request. Shoulder stretch reaches **4.152×** rest edge length. Elbow compression reaches **0.0604×**. At the **126°** peak, **108** proper crossing pairs and **7** low-area faces remain. |
| Visual review | **REJECTED** for the complete rep. The palm comparison shows the index and middle closing around the shaft. The near head obscures part of the thumb and wrist in profile. The peak inner elbow is visibly pinched. |
| Movement and rights | Movement and anatomy **NOT VERIFIED**. Human approval and redistribution review are pending. The ZIP carries the pinned MPFB CC0, project and equipment MIT, Handhold MIT and other source notices. The exact variation packet contains text evidence and has no local matching movement footage. |
| Reuse and custody | The earlier static right neutral holds retain their bounded six-patch result. Loaded carry remains **BLOCKED**. The unloaded wrist selector retains its sampled geometry **PASS** and engineering **PARTIAL**. Both original athlete paths hash-match where readable here. Cross-session original-path custody remains **BLOCKED**. |

| Artifact | SHA-256 |
| --- | --- |
| [GLB](../../../outputs/hand-capabilities/curl-full-arc-evening-003/wrist-mounted.glb) | `247ee09efa703802525a29e0a8e60270fbac29982967523f78ec933282746819` |
| [Watermarked MP4](../../../outputs/hand-capabilities/curl-full-arc-evening-003/quick-peek.mp4) | `dd8cfa281fe001e7719c126b58a5c4314a376ff34a72c4f493ca9ce92838d6dc` |
| [Review ZIP](../../../outputs/hand-capabilities/curl-full-arc-evening-003/review.zip) | `0eb1345b04126e4b2416ab6d9106ec4ca0fbac36114a5ef94ebed95acb7ccc4d` |

[Viewer manifest](../../../outputs/hand-capabilities/curl-full-arc-evening-003/manifest.json) ·
[Recipe](../../../outputs/hand-capabilities/curl-full-arc-evening-003/recipe.json) ·
[Sampled geometry](../../../outputs/hand-capabilities/curl-full-arc-evening-003/geometry.json) ·
[ZIP reproduction](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/portable-reproduce.log)

### Source changes and compatibility

The [loopback route](../../../studio/serve.py) uses the existing archive verifier
and the [curl receipt reader](../../../studio/curl_review.py). The reader checks
the externally supplied ZIP digest, pinned MPFB and implement sources, component
notices, the wrist joint, arm veto, paired consumer receipts and the recording
clock. The [page](../../../studio/curl_review.html) and
[browser controller](../../../studio/curl_review.js) hash media spans in the
selected file and replay those bytes. The interactive cameras use the sealed
right palm transform. Tempo and side are fixed by the recorded clip.

The first integration changed sources pinned by eight saved carry recipes.
The saved carry refused to open on that fingerprint mismatch. The dedicated
curl view preserves the prior authoring HTML, animation preview JS and ZIP
packer byte for byte. An independent read-only review confirmed those pins
and the restored carry download and reopen. The Studio server now supplies
the JavaScript MIME type for `.mjs` on Windows.

| Comparison | Evidence |
| --- | --- |
| Peak palm, original rejected curl and current curl | [Original open index and middle, 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/rejected-1000ms-palm-960.png) · [Current fingers around the shaft, 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/candidate-1000ms-palm-960.png) |
| Wrist and fold | [Current wrist, 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/candidate-1000ms-wrist-320.png) · [Rejected peak elbow, 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/candidate-1000ms-elbow-960.png) |
| Sealed ZIP opened in Studio | [960 px viewport](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/curl-live-final/reopened-960.png) · [320 px viewport](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/curl-live-final/reopened-320.png) |

### Arm readback and next work

The [operator audit](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/arm-operator-audit.json)
matched vertex positions and topology across the unloaded wrist, bounded curl
and full-range curl exports. On shoulder edge `39765–58159`, unequal vertex
influences under the archived joint transforms contribute **37.780 mm** along
the **48.384 mm** unloaded edge. The common skin operator contributes
**10.603 mm** and the morph contributes zero. At full-range peak, **8 of 57**
welded edges in this two-ring shoulder neighborhood still exceed **2.0×**.

The peak elbow edge `5301–53682` measures **7.095 mm** at rest, **1.926 mm**
with the same authored joint transforms and zero morph weights, and
**0.469 mm** in the actual export. **11 of 55** neighboring welded edges
remain under **0.5×** in both evaluations. Test the shoulder influence
transition first against unloaded and loaded poses. Qualify a separate elbow
field at deep flexion with the seated hand, shaft and original binds fixed.
[Read-only measurement command](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/arm_operator_audit.py)

### Verification

- Python **429/429** with the exact fixture configured and Node **11/11**.
  Seven substituted members fail with both the original and recomputed ZIP
  digests. A recomputed recipe that promotes engineering also fails.
  [Python](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/python-final.log) ·
  [Receiver tests](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/curl-receiver-tests-final.log) ·
  [Node](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/node-suite.log)
- Khronos reports zero errors and one inherited skin warning on both copied
  GLBs. Blender **4.5.11** matches the pinned surface, joints and equipment
  within **1.633 µm** over the control and nine moving poses. FFmpeg decodes
  **48** frames with equal endpoints at 24 fps. GLB, MP4 and original ZIP
  fingerprints match the previous checkpoint.
  [Blender](../../../outputs/hand-capabilities/curl-review-cycle004-parity/blender-parity.json) ·
  [Khronos](../../../outputs/hand-capabilities/curl-review-cycle004-parity/wrist-mounted.glb.gltf.json) ·
  [MP4 probe](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/video-probe.json)
- The live viewer refused six requests, including missing and wrong SHA-256,
  a failed reopen after success and a curl build POST. The carry control passed
  its saved-run and upload path at 320 px. The pinned-copy wrist baseline
  passed at both widths and refused five missing-evidence probes.
  [Curl browser journey](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/curl-live-final/journey.json) ·
  [Carry control](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/carry-restored/journey.json) ·
  [Wrist selector](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/wrist-selector-after.json)

```powershell
$cycle = 'work/overnight/sol-max-hands-evening-20261210/cycle-004'
$run = 'outputs/hand-capabilities/curl-full-arc-evening-003'
$variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
$env:FMS_CURL_REVIEW_ZIP = "$run/review.zip"
$env:FMS_CURL_REVIEW_SHA256 = '0eb1345b04126e4b2416ab6d9106ec4ca0fbac36114a5ef94ebed95acb7ccc4d'
python -B -m unittest discover -s tests -v
node --test tests/studio_setup.test.mjs tests/studio_review.test.mjs
node studio/curl_review_smoke.mjs "$run/review.zip" $env:FMS_CURL_REVIEW_SHA256 "$cycle/recheck"
node studio/carry_review_smoke.mjs --existing carry-morning-verify "$cycle/carry-recheck"
python -B studio/animation_recipe_archive.py pack "$run/recipe.json" "$cycle/recheck.zip" --variation $variation
python -B studio/animation_recipe_archive.py verify "$cycle/recheck.zip" --variation $variation --sha256 $env:FMS_CURL_REVIEW_SHA256
```

The six owner files, 45 historical pins and both archived recovery files match.
Root `debug.log` is absent. The runner owns the source checkpoint and Git
index. [Custody receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-004/custody-final.json)

The first Python suite used system temporary storage through the existing test
harness. The final suite and browser reruns used the ignored cycle directory.

## Cycle 005 · Bilateral neutral grip diagnostic

Cycle 005 starts at runner checkpoint `9bb5bd8944d82abd18cf8ce76980dbb2a274f149`
on `codex/sol-max-grip-20261210-214844`, descended from recovered `41f736a`.
The two neutral dumbbells pass the scoped contact and deformation checks in
held poses at 0.000 s and 0.400 s of the pinned carry. The full carry and curl
remain **BLOCKED**. Human movement and anatomy review and the public release
decision remain pending. [Live static viewer](http://127.0.0.1:8804/studio/hand-capabilities.html?run=carry-neutral-bilateral-evening-005-final&case=paired-0000ms-l) · [Measured report](../../../outputs/hand-capabilities/carry-neutral-bilateral-evening-005-final/geometry.json)

### Exact geometry and sources

| Gate | Observation |
| --- | --- |
| Bilateral neutral contact | **PASS** for both held times. Palm, thumb, index, middle, ring and little patches hold **100/40/19/9/14/11** faces on the left and **100/41/19/9/14/11** on the right. The former **38.395/46.598 mm** index/middle gaps close to **0.074/0.277 mm**. Worst qualified index and middle face samples reach **1.997/1.539 mm** within the **2 mm** band. All retained faces survive. |
| Clearance and wrist | Both catalog heads clear skin by at least **0.500 mm**. Conservative dumbbell-to-leg and tool-to-tool bounds are at least **54.827 mm** and **470.910 mm**. The measured surfaces have zero solid entry and zero proper crossings in the tested scope. Wrist angles stay neutral and the wrist parents and body poses match the control. |
| Static hand shape | **PASS** against the original MPFB bind. Hand edges range **0.578–1.610×** with zero collapsed faces and zero added positional seam displacement. The earlier carry stores a bent ring in base `POSITION`. Using that posed surface as the rest denominator gives **0.164×** on both hands. The final report carries both measurements and identifies the bind used to qualify the grip. |
| Visual appearance | **PARTIAL.** The outer views show the previously extended index and middle bending around both shafts. Shadows accentuate hollows at the knuckles, the head hides part of the thumb and a subtle shading band is visible at the wrist. The pure inward palm camera can hit the torso. The close palm camera shows part of the finger-to-shaft interface. |

The [paired exporter](../../../studio/athlete_carry_grip_station.py) freezes
two matched poses from `carry-morning-verify` (`477b8ad4…982a2`) and keeps the
sealed right neutral grip (`76d6963f…0fbe7`). The same adapter registers the
reviewed left donor without reflection at `wrist.L`. It matches **6,734** rest
welds and **13,423** oriented faces within **2.612 µm**, and bakes a separately
seated palm. Both tools keep their original catalog meshes and receive separate
rigid wrist mounts. The original-pose controls are exported with their archived
skin. The paired GLBs append two sparse grip targets and one weight accessor.

The first left fit moved four right index vertices by up to **0.145 mm**.
The [four cross-hand witnesses](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/left-preflight-scope.json)
have the same float32 weight fingerprints as the earlier cross-hand repair.
The derivative transfers the stray `finger3-1.L` share to the dominant
`finger2-1.R` slot at `3204`, `26598`, `26619` and `58765`. The isolated left
preflight then measured zero displaced vertices outside its hand scope.
The original GLBs, weight slots, topology, inverse binds and material payloads
retain their pinned bytes. The bundle retains the MPFB CC0 asset notice,
the Mesh2Motion Walk CC0 grant and the pinned Handhold MIT notice. The
exact carry packet has no matched dumbbell hand footage. The inspected
StrengthLog frame sheet shows long carry handles with insufficient finger
detail. [Isolated left readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/left-preflight.json) · [Carry reference packet](../../../reference-library/packets/farmers-carry-two-dumbbells.md) · [Attribution](../../../outputs/hand-capabilities/carry-neutral-bilateral-evening-005-final/ATTRIBUTION.md)

| Local artifact | SHA-256 |
| --- | --- |
| [Paired hold at 0.000 s](../../../outputs/hand-capabilities/carry-neutral-bilateral-evening-005-final/paired-0000ms.glb) | `cd0c01a1d496ca2521932f53eb53cfeabe40a5b5544df04779a57155be652a21` |
| [Paired hold at 0.400 s](../../../outputs/hand-capabilities/carry-neutral-bilateral-evening-005-final/paired-0400ms.glb) | `7ea88bbb24d3fe2b3d727833b0b89230585b4e3a352f1b9f47951bb7d28e4ba4` |
| [Viewer manifest](../../../outputs/hand-capabilities/carry-neutral-bilateral-evening-005-final/manifest.json) | `cd97635668fc2b4a2260b549e6a5de966735fdf67d6572ca82e0f7d949953585` |
| [Contact and clearance report](../../../outputs/hand-capabilities/carry-neutral-bilateral-evening-005-final/geometry.json) | `e911df25a249cf47f78ced7dbf1e6f8638f6a9a2b54eb8e67bad79ba369c8b4e` |

| Matched image | Archived grip | Paired grip |
| --- | --- | --- |
| Left hand at 960 px | [Outer view](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/paired-browser-final/control-0000ms-l-outer-three-960.png) | [Outer view](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/paired-browser-final/paired-0000ms-l-outer-three-960.png) |
| Right hand at 320 px | [Outer view](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/paired-browser-final/control-0400ms-r-outer-three-320.png) | [Outer view](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/paired-browser-final/paired-0400ms-r-outer-three-320.png) |
| Wrist and whole body | [Wrist at 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/paired-browser-final/control-0400ms-l-wrist-320.png) | [Wrist at 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/paired-browser-final/paired-0400ms-l-wrist-320.png) · [Oblique at 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/paired-browser-final/paired-0400ms-context-960.png) |

### Loaded carry and curl deformation

Readback independently reproduced all **201** lower-body rows in each of the
`carry-cycle010-ring` and `carry-morning-verify` GLBs. Hip and knee both fail
every sampled pose. At **1.384 s**, hip edge `17480–69822` reaches **0.051×**
and **0.479 mm** from **9.445 mm** at rest. At **0.400 s**, knee edge
`49685–61306` reaches **0.185×** and **2.070 mm** from **11.180 mm**. Unequal
skin operators subtract **8.768 mm** and **7.407 mm** respectively along the
common-operator direction. Peak counts are six collapsed hip faces and five
collapsed knee faces. The earlier short stride also failed. [Independent lower-body witnesses](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/carry-lower-witnesses-final.json) · [Short-stride result](SOL-MAX-HAND-SYSTEM-CYCLE-010.md#lower-swing-follow-up)

One follow-up on the curl tested transfer of existing shoulder weight between
the upper-arm subtree and torso, with fixed proportions inside both groups.
It gives each edge and pose independently favorable endpoints. Even that
optimistic bound leaves shoulder edge `39765–58159` above **3.523×** at peak
curl and **3.563×** in the unloaded pose against the **2.0×** limit. The
0.12 weight-fraction bound misses six stretched edges in each tested pose.
This rules out that redistribution alone with the current transforms and
morphs. The next work is a separate shoulder surface reference and a held-out
deep-elbow corrective, with the seated wrist and equipment fixed. The
full-range curl still has the arm deformation veto and the sealed Studio
review remains available. [Curl shoulder capacity probe](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/shoulder-weight-capacity.json) · [Full-range curl review](http://127.0.0.1:8804/studio/curl_review.html)

### Reproduction and consumers

- **430 Python** and **11 Node** tests passed. The second build reproduced
  **40** files byte for byte, including the four GLBs and manifest. The
  receipt verifier uses the recorded manifest SHA-256 to recheck the named
  sources and outputs. It refused six modified receipt inputs, including a
  changed Walk notice and a promoted release verdict.
  [Python](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/python-suite-final.log) · [Node](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/node-suite.log) · [Reproduction hashes](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/reproduced-assets.json) · [Receipt faults](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/pair-receiver-faults.json)
- All four GLBs have zero Khronos errors. Each control has one inherited
  skin-node warning. Each paired export has the inherited warning and four
  warnings for the preserved joint indices in the zero-weight slots. Blender
  **4.5.11 LTS** checked the skin, joints and both implements within **6.210 µm**
  in all four exports. Chromium **145.0.7632.6** checked the same exports at
  both widths within **0.2621 µm**. It captured **88** matched stills and
  refused eight changed asset or evidence probes. An initial raw palm capture
  was occluded. The verified rerun uses the closer matched palm camera.
  [Khronos example](../../../outputs/hand-capabilities/carry-neutral-bilateral-evening-005-final/paired-0400ms.glb.gltf.json) · [Blender](../../../outputs/animation-recipes/carry-neutral-bilateral-evening-005-final/blender-parity.json) · [Chromium](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/paired-browser-final/browser.json)
- The unloaded wrist selector passed at **960/320** with five missing-evidence
  probes refused. The existing curl ZIP reopened at both widths with **10**
  synchronized frames and **6** rejected requests. The independent reviewer
  checked both widths and confirmed the wrapped fingers, partial occlusion
  and wrist shading. [Wrist selector](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/wrist-selector-after.json) · [Curl replay](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/curl-control/journey.json)

```powershell
$cycle = 'work/overnight/sol-max-hands-evening-20261210/cycle-005'
$run = 'carry-neutral-bilateral-evening-005-final'
$fresh = 'carry-neutral-bilateral-fresh'
$manifestSha = 'cd97635668fc2b4a2260b549e6a5de966735fdf67d6572ca82e0f7d949953585'
$env:TMP = (Resolve-Path "$cycle/tmp").Path
$env:TEMP = $env:TMP
$env:OPENBLAS_NUM_THREADS = '1'
$env:FMS_CURL_REVIEW_ZIP = 'outputs/hand-capabilities/curl-full-arc-evening-003/review.zip'
$env:FMS_CURL_REVIEW_SHA256 = '0eb1345b04126e4b2416ab6d9106ec4ca0fbac36114a5ef94ebed95acb7ccc4d'
python -B studio/athlete_carry_grip_station.py $fresh
python -B studio/athlete_carry_grip_station.py $run --verify-sha256 $manifestSha
$source = "outputs/hand-capabilities/$fresh"
$native = "outputs/animation-recipes/$fresh"
New-Item -ItemType Directory -Path $native | Out-Null
foreach ($file in Get-ChildItem -LiteralPath $source -File) {
    if ($file.Extension -eq '.glb') { node studio/validate_gltf.mjs $file.FullName }
    if ($file.Extension -eq '.glb' -or $file.Name -match '-0-(surface|[lr]-equipment)\.f32$|^(capture-plan|parity-samples)\.json$') {
        Copy-Item -LiteralPath $file.FullName -Destination $native
    }
}
node "$cycle/paired-browser.mjs" $fresh "$cycle/paired-browser-recheck"
& 'work/toolchain/blender-4.5.11-windows-x64/blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python studio/carry_native.py -- $fresh
python -B -m unittest discover -s tests -v
node --test tests/studio_setup.test.mjs tests/studio_review.test.mjs
```

Blender read the separate, hash-matched copy in `outputs/animation-recipes`
using the existing carry parity entrypoint. Use fresh run and capture folder
names when repeating these commands. All six owner files, 45 historical pins
and both archived recovery copies match. Both original files were readable
here and match their pins. Original-path custody remains **BLOCKED** across
sessions. Root `debug.log` and index entries are absent. The runner owns the
source checkpoint. [Custody check](../../../work/overnight/sol-max-hands-evening-20261210/cycle-005/custody-final.json)

## Cycle 006 · Right shoulder bind transition

Continued from runner checkpoint `ec22fcb18d0816cc0218bd5d8efdfeacb0b62684`
on `codex/sol-max-grip-20261210-214844` over recovered `41f736a`. The historical
four-patch curl and the current six-patch curl are separate exports. The current
cycle carries forward the seated grip and motion and evaluates a separate
right shoulder correction. The full exercise remains **BLOCKED**.

### Index and middle before the shoulder change

The five decoded phases were lowered, mid-lift, peak, descent and loop end.
Each gap comes from the exported skin and embedded shaft triangles in the
equipment frame. Face IDs are zero-based within the named GLB.

| Fixture | Index | Middle |
| --- | --- | --- |
| Historical right curl `67e81f…dc26` | 38.395 mm at all five phases. Hand face `13311`, shaft face `0`. | 46.598 mm at all five phases. Hand face `14187`, shaft face `69`. |
| Reviewed left static donor `884019…ac70` | 0.200 mm on patch `65556/65557/65598/65599`. | 0.277 mm on patch `67044/67084/67085/67086/67087`. |
| Seated full arc `247ee0…6819` | 0.074–0.177 mm. Closest hand face `13294`. | 0.093–0.277 mm. Closest hand faces `14717` and `14754`. |

`wrist.R` owns the dumbbell. The thumb chain begins at `finger1-1.R` directly
under the wrist. `metacarpal1.R` is a palm ray. The older Handhold experiment
had selected the homologous left metacarpal as its attachment. In the original
curl the index MCP/PIP/DIP angles were 6.00°/12.00°/5.62°, and the middle angles were
7.00°/14.25°/6.75°. The named proxy suggested 16°/24°/12° for each chain.
The palmar flexion signs agree on both sides. The mirrored axis residual is
at most `1.762e-6`. The original wrist quaternion and mounted dumbbell are
constant in wrist coordinates. The original export kept the shallow digit
angles used to retain palm coverage at the earlier seat. The left donor's
patches use different export indices, inverse binds and weights. The existing
registered right grip addresses that mismatch via rest-surface registration,
the measured seat and its welded corrective.
[Exact face and transform readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/before.json) · [Registration measurements](#cycle-002--registered-neutral-and-supinated-grips)

All 300 archived comparison PNGs match their receipts. Independent review
at 960 and 320 px saw both formerly extended fingers curl over the shaft.
The palm view exposes the tips and the wrist view partly occludes the thumb
behind the dumbbell head. The original motion reference packet contains text.
The separately viewed StrengthLog wrist-curl frames have a supported forearm
and obscure the shaft-pad boundary. The full curl uses authored joint motion.
[Rejected palm at peak, 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/rejected-1000ms-palm-960.png) · [Rejected palm, 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/rejected-1000ms-palm-320.png) · [Seated palm, 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/candidate-1000ms-palm-960.png) · [Seated palm, 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/candidate-1000ms-palm-320.png) · [Exact curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md)

### Shoulder and elbow isolation

The new field diffuses proximal joint influences over the welded bind surface
using a screened cotangent solve. A fixed geodesic collar and proximal
support omit live elbow vertices. Opposite-arm influence weights remain at
their original values. Three sparse position and normal targets transport the
field through the existing motion and preserve the GLB's original four-weight
skin, articulation tracks, attributes, textures, wrist matrix, and tool mesh.
Anchor times are 0, 0.5625 and 1.000 s. The return shares the same weights.
[Field](../../../studio/athlete_shoulder_transition.py) · [Exporter](../../../studio/athlete_curl_shoulder.py)

In the independent 157-pose elbow control, zeroing the 13 arm morphs and
keeping the fitted grip and exact joint motion puts the first crossing at
87.021° of flexion. With the archived arm morphs it appears at 88.645°.
Peak pairs are 107 and 108 respectively. Edge `22622–31444` reaches a minimum
of 0.120× with the grip alone and 0.060× with the arm morphs. Those minima
occur at different times. A separate witness at 126° is distinct from the
worst edge time at 101.042°. Reconstruct a deep-elbow surface reference over
the verified onset range with the seated wrist and shoulder field pinned.
[All 157 same-joint comparisons and face pairs](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/elbow-phase-audit.json)

A second control transferred the measured axial roll between `lowerarm01.R`
and `lowerarm02.R` at three held phases. The distal forearm, wrist, and
equipment matrices remained fixed. At peak, the original 35% proximal share
had 107 collar crossings. The 0% and 100% proximal controls still had 99 and
120, with minimum edges of 0.170× and 0.216×. The measured patches and heads
passed in the held controls. Pad vertices still shifted when proximal skin
weights saw a different rotation. This rules out either endpoint of the roll
redistribution as an elbow repair with a fixed hand surface.
[Roll controls and all crossing IDs](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/elbow-roll-isolate.json)

Weakening the entire shoulder field with one coefficient cannot clear its
remaining fold. Edge `39765–58159` requires at least 78.2%–79.3% of the field
at lowered, mid-lift and peak to stay within twice its bind length. Over each
allowed coefficient interval, a conservative normal-angle bound leaves at
least 24.6° of added fold at faces `11786/11677`. The fold limit is 10°.
An independent spatial revision must preserve the repaired edge and address
the collar fold jointly.
[Quadratic edge and normal-angle bounds](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/shoulder-blend-bound.json)

### Exported result

| Gate | Observation |
| --- | --- |
| Right grip and equipment | **PASS over 157 samples.** The same persistent patches contain 99 palm, 41 thumb, 16 index, 9 middle, 14 ring and 11 little faces. Index and middle gaps are 0.074–0.177 and 0.093–0.277 mm. Head gaps are at least 1.019 and 0.500 mm. No equipment triangle entry was detected. The wrist mount agrees within 0.445 µm. |
| Right shoulder geometry | **Strain and crossing PASS within scope.** The maximum edge ratio falls from 4.152× to 1.922×. The minimum is 0.608× over 6,645 measured edges. All 3,988 triangles meet the area floor. The derivative adds zero sampled proper crossings on nonadjacent incident triangles, and zero welded seam separation. The frozen targets agree with the exact shoulder operator to 0.992 µm at 152 off-anchor samples. |
| Shoulder fold | **FAIL.** On anterior chest faces `11786/11677`, edge `3034–48778` changes from 13.233° to 44.651° at the lowered pose. Every sampled pose exceeds the 10° guard somewhere in the collar. The nine sampled shader checks find zero newly opposed corners. |
| Full curl | **BLOCKED.** The minimum elbow edge is 0.060412× at 0.700 s, with 108 proper pairs at peak. Technique, force stability, human anatomy, and redistribution remain unreviewed. |

The 10,949,548-byte GLB is `9bdb3b6defc925eeb85a1c88f61011d636b42f15c83dd5d6334e5ceed8052ef8`.
It reproduced byte for byte from the sealed parent and 107 verified input
fingerprints. The 14 parent targets retain their original bytes. The appended
targets affect 2,196 position rows across 1,756 welds and 2,421 normal rows.
Both Khronos checks had zero errors and one inherited
`NODE_SKINNED_MESH_NON_ROOT` warning each. Blender 4.5.11 LTS and Chromium
145.0.7632.6 measured maximum position differences of **1.633 µm** and
**0.293 µm** across one held control and nine moving samples. The 320 px
MP4 has 48 frames at 24 fps with equal decoded endpoints.
[GLB](../../../outputs/hand-capabilities/curl-shoulder-evening-006/wrist-mounted.glb) · [Manifest](../../../outputs/hand-capabilities/curl-shoulder-evening-006/manifest.json) · [Geometry](../../../outputs/hand-capabilities/curl-shoulder-evening-006/geometry.json) · [Blender](../../../outputs/hand-capabilities/curl-shoulder-evening-006/blender-parity.json) · [Chromium](../../../outputs/hand-capabilities/curl-shoulder-evening-006/capture/browser.json) · [Normal readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/curl-shoulder-evening-006-normals.json) · [MP4](../../../outputs/hand-capabilities/curl-shoulder-evening-006/quick-peek.mp4)

### Matched views and review archive

The 116 checked PNGs cover five phases of the original full-range curl and
the shoulder derivative. Independent inspection saw the same index and middle
wrap and partial thumb occlusion in the current grip. The outer shoulder
stays rounded and the underarm-to-chest shading band extends farther across
the chest. The anterior crease and peak elbow pinch are still visible at
both widths. Engineering appearance is **REJECTED** for the full rep.
[Image receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/image-custody.json) · [Independent visual verdict](../../../outputs/hand-capabilities/curl-shoulder-evening-006/visual-review.json)

| View | Earlier full arc | Shoulder derivative |
| --- | --- | --- |
| Lowered shoulder | [960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/before-0ms-shoulder-960.png) · [320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/before-0ms-shoulder-320.png) | [960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/after-0ms-shoulder-960.png) · [320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/after-0ms-shoulder-320.png) |
| Peak palm and wrist | [960 px palm](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/before-1000ms-palm-960.png) · [320 px wrist](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/before-1000ms-wrist-320.png) | [960 px palm](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/after-1000ms-palm-960.png) · [320 px wrist](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/after-1000ms-wrist-320.png) |
| Peak elbow | [960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/before-1000ms-elbow-960.png) · [320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/before-1000ms-elbow-320.png) | [960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/after-1000ms-elbow-960.png) · [320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/matched-curl-shoulder-evening-006/after-1000ms-elbow-320.png) |

The 26-member ZIP reproduced byte for byte with SHA-256
`6fdfe40aef7ae104aee60f0ae1b37c3be5abc778798de302909dcd3cff94d42f`.
Studio at 960 and 320 px reopened the same ZIP and synchronized GLB and MP4
at 10 frames within 0.024 µm at the dumbbell. Six invalid opens or generation
requests were refused. The archive tests also refused seven rehashed changed
members and a promoted verdict. The review archive identifies sampled contact
as **PASS** and exercise engineering as **BLOCKED**.
[Review ZIP](../../../outputs/hand-capabilities/curl-shoulder-evening-006/review.zip) · [Live GLB viewer](http://127.0.0.1:8796/studio/hand-capabilities.html?run=curl-shoulder-evening-006&case=wrist-mounted) · [Studio ZIP receiver](http://127.0.0.1:8804/studio/curl_review.html) · [Replay receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/studio-reopen/journey.json) · [Archive faults](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/archive-faults.log)

### Reproduction and regression checks

Use these commands with a fresh run name. The exporter and seal both return
**2** for the measured arm block. Integrity verification returns **0**.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:PLAYWRIGHT_BROWSERS_PATH = 'C:/Users/Cornw/AppData/Local/ms-playwright'
$run = 'curl-shoulder-evening-006-recheck'
$output = "outputs/hand-capabilities/$run"
$variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
python -B studio/athlete_curl_shoulder.py $run
node studio/validate_gltf.mjs "$output/control.glb"
node studio/validate_gltf.mjs "$output/wrist-mounted.glb"
& 'work/toolchain/blender-4.5.11-windows-x64/blender.exe' --background --factory-startup -t 2 --python-exit-code 1 --python studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
node studio/hand_grip_diagnostic_video.mjs $run
python -B studio/athlete_curl_rep_review.py $run
python -B studio/animation_recipe_archive.py pack "$output/recipe.json" "$output/review.zip" --variation $variation
$env:FMS_CURL_REVIEW_ZIP = "$output/review.zip"
$env:FMS_CURL_REVIEW_SHA256 = (Get-FileHash -LiteralPath "$output/review.zip").Hash.ToLowerInvariant()
python -B studio/animation_recipe_archive.py verify "$output/review.zip" --variation $variation --sha256 $env:FMS_CURL_REVIEW_SHA256
python -B -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
```

The pinned-copy wrist selector passed at 960 and 320 px, with five missing
evidence probes refused. The bilateral neutral carry manifest reverified at its
two static stations. Loaded gait remains **BLOCKED** and the squat's inherited
lower-body limits are still open. High-bar exercise geometry was outside this
cycle. The protected saved-athlete copy supplies only the unloaded regression.
[Wrist regression](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/wrist-selector-after.json) · [Held carry verifier](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/carry-held-recheck.log)

Python 3.13.7 passed **432** tests with the new archive configured. Node
22.19.0 passed **11** tests. Khronos glTF Validator was `2.0.0-dev.3.10`.
The initial Python harness used Windows temporary storage for its disposable
fixtures. The final run put its fixtures in the cycle's `unit-temp` directory
and cleaned them up.
The live GLB viewer restored **REJECTED** at both widths after refusing the
prior run's stale visual receipt. The six owner files, 45 historical pins and
two recovery copies match. Both original files read and hash-match in this
session. Original-path custody remains **BLOCKED** across sessions. The Git
index is empty, root `debug.log` is absent, and the runner owns the checkpoint.
[Python with new archive](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/python-release.log) · [Node](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/node.log) · [Live visual evidence replay](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/visual-viewer.json) · [Custody](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/custody-final.json)

The next reference should qualify the two interacting elbow surfaces at the
first observed crossings and around the 101° compression minimum. Preserve
the wrist, six contact patches, and working shoulder edge bounds during that
fit. Check neighboring surfaces, then test between the new anchors and at
full flexion. On the shoulder, constrain the anterior chest hinge separately
alongside edge `39765–58159`. Keep Studio generation blocked until those
measured gates clear and the resulting rep receives its own visual review.
## Cycle 007 · Rigid dumbbell tool targets

Continued at runner checkpoint `b21c5196ac57c0994c450f4f522deab291b70baa`
on `codex/sol-max-grip-20261210-214844`, descended from recovered `41f736a`.
The offline MPFB adapter reaches a specific dumbbell frame with the anatomical
wrist held at its existing local rotation. The arm solves the implied wrist
position and orientation on the calibrated forearm axis. The wrist-to-tool seat,
joint offsets, tool dimensions and original skin data are held fixed. Three
exports pass the measured contact scope. The right neutral and supinated holds
use the same 19 digit and metacarpal rotations and the same frozen corrective.
The left neutral hold uses the calibrated field from the paired carry study and
the same four fingerprinted weight repairs. Its static test uses a shifted
target at the 0.400 s carry station.
[Adapter](../../../studio/hand_grip_adapter.py) · [Study producer](../../../studio/athlete_grip_adapter_study.py) · [Target and calibration records](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/poses.json)

### Exact exported geometry

The historical curl has zero connected index and middle patch faces at five
phases. Its closest gaps at standing are **38.395/46.598 mm** and both chains
have fixed rotations. The previous Handhold-only endpoint also leaves visible
gaps. The reviewed donor and the seated curl expose the closed pad surfaces.
The original rig and both review packets were inspected. The curl packet's
phase and hand evidence remain qualitative. The related carry frame sheet
shows long carry handles in an oblique camera, with limited grip detail.
[Historical pad readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/contact-control-rejected.json) · [Previous Handhold endpoint](../../../outputs/hand-capabilities/handhold-mpfb-verified/capture/handhold-palm-960.png) · [Held donor](../../../outputs/hand-capabilities/index-pad-corrective-reviewed/index-candidate-index-pad-960.png) · [Exact curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) · [Carry packet](../../../reference-library/packets/farmers-carry-two-dumbbells.md)

The [shaft sampler](../../../studio/hand_shaft_contact.py) uses the 48 finite
wall facets of the 276-triangle catalog implement. Pads contribute three
corners and a centroid per face, and every qualifying projection stays inside
the two inner head planes. Each region requires three distinct welded faces
sharing edges, within 2 mm at the fingers and 5 mm at the palm and thumb.
The face-normal dot must be at most −0.5. The weakest measured qualified dot is
**−0.676249**. Both heads and the shaft have zero triangle entries in the
three seated holds. Minimum local edge ratio is **0.57821×**, and the maximum
decoded tool position error is **0.176 µm**. All six frozen GLBs keep their
source geometry and texture attributes. CPU readback found zero newly opposed
skinned normal corners across 13,150 affected faces per held case.
[Static geometry](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/geometry.json) · [Normal readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/static-normal-readback.json)

| Held target | Connected palm / thumb / index / middle / ring / little | Closest index / middle (mm) | Negative / positive head clearance (mm) |
| --- | --- | --- | --- |
| [Right neutral](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/right-neutral.glb) | 100 / 41 / 19 / 9 / 14 / 11 | 0.074 / 0.277 | 1.019 / 0.500 |
| [Right supinated](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/right-supinated.glb) | 100 / 41 / 19 / 9 / 14 / 11 | 0.074 / 0.277 | 1.019 / 0.500 |
| [Left carry neutral](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/left-carry-neutral.glb) | 100 / 40 / 19 / 9 / 14 / 11 | 0.074 / 0.277 | 0.500 / 1.019 |

The right targets are held engineering poses with a 4° shoulder orbit and
about −85.24° and +8.00° of relative forearm roll. The left target uses the
mirrored 4° orbit and −5.00° of roll. The right frozen field refuses the older
carry base with 3,911 differing position components. Applying it requires the
exact calibrated base skin and digit pose. Independent review reproduced a
50 mm tool error when reusing a placement after moving the shoulder. Export
now evaluates the result on the actual seed and seat against the saved world
tool frame. The regression refuses the stale solution. An orientation change
at an otherwise reachable wrist position and a far translation are also
refused within the fixed-wrist rig scope.
[Reach regressions](../../../tests/test_hand_grip_adapter.py) · [Verified targets and refused translations](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/poses.json)

The existing 15°–126° right curl passes the finite-wall readback at all **157**
times through the return. The persistent groups contain **100/41/16/9/14/11**
faces and include every previously retained face. Index and middle gaps stay
at **0.074–0.177 mm** and **0.093–0.277 mm**. The head minima are **1.019 mm**
and **0.500 mm**. The original arm, time base and review status stay in the
sealed asset. Studio reopens the existing 26-member curl review ZIP and
synchronizes 10 GLB/MP4 frames. It refuses six changed requests. The 48-frame
MP4 and the original curl ZIP remain diagnostics. The loaded carry remains
blocked on hip and knee deformation.
[157 decoded times](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/curl-shaft-readback.json) · [Curl viewer](http://127.0.0.1:8804/studio/curl_review.html) · [Sealed curl ZIP](../../../outputs/hand-capabilities/curl-shoulder-evening-006/review.zip) · [Curl MP4](../../../outputs/hand-capabilities/curl-shoulder-evening-006/quick-peek.mp4)

### Visual and rights evidence

The same-target 960 and 320 px comparisons show extended fingers in the
controls and both index and middle curling over the shaft in the seated holds. The thumb
is partly hidden by the near head. The 960 px captures show angular finger
webs and a subtle wrist shading band. Static appearance is **PARTIAL**.
The curl's peak elbow crease remains visible. Movement, anatomy and grip
forces are **NOT VERIFIED**, and human approval is **PENDING**.
[Right neutral control, 960 px](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/capture/control-0ms-fingers-960.png) · [Right neutral, 960 px](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/capture/right-neutral-0ms-fingers-960.png) · [Right supinated, 320 px](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/capture/right-supinated-0ms-fingers-320.png) · [Left neutral control, 320 px](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/capture/left-carry-neutral-control-0ms-fingers-320.png) · [Left neutral, 320 px](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/capture/left-carry-neutral-0ms-fingers-320.png)

Handhold revision `270b74ee4d5c64f8e7d7ac19aea760115d3aba59`, the MIT notice
and both upstream wrench solver files match their pins. Its offline linear
program finds static equilibrium at assumed 1 mm gap closure and friction 0.3
or 0.6 for the three holds. At zero assumed gap closure the tests find no
equilibrium. The MPFB CC0 notices, catalog MIT notice and carried CC0 motion
notice accompany the exact exports. Redistribution and release approval
remain pending.
[Wrench evidence](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/handhold-quality.json) · [Attribution](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/ATTRIBUTION.md) · [Full MIT notice](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/licenses/HANDHOLD-MIT.txt)

### Static verification and reproduction

The manifest SHA-256 is `d4996ec85beea49733d9d1ee0686479a47592d51a9b6e198f6538c16cbe8991d`.
All **41** build files reproduced byte for byte. Khronos reported zero errors
for all six GLBs. The four right cases each have the inherited non-root skin
warning. The two carry-seed cases each have that warning and four inherited
zero-weight joint-slot warnings. Blender **4.5.11 LTS** and Chromium
**145.0.7632.6** verified all six exports within **5.481 µm** and **0.263 µm**.
Independent review rechecked **2,324** pad samples with a separate projection
calculation. It verified all six final GLB digests, the current source pin,
**44** PNG digests and the stale-placement refusal. The actual 960 and 320 px
viewer accepted three held cases at each width and refused **12** missing
evidence probes. The Python receipt refused **seven** changed members.
[Live static viewer](http://127.0.0.1:8796/studio/hand-capabilities.html?run=grip-adapter-evening-007-final&case=right-neutral) · [Manifest](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/manifest.json) · [Blender](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/blender-parity.json) · [Chromium](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/capture/browser.json) · [Viewer and fault checks](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/static-final/static-viewer.json) · [Receipt faults](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/static-receipt-faults.json) · [Reproduction](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/reproduction.json)

Python **438/438** and Node **11/11** pass. The archived unloaded wrist selector
passes its sampled geometry at both widths and refuses five missing-evidence
probes per width. Its engineering appearance remains **PARTIAL**. An initial
Python run omitted the optional archive environment variables and skipped
three tests. The cited run supplied the sealed curl ZIP and executed them.
[Python log](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/python-final.log) · [Node log](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/node-final.log) · [Unloaded wrist replay](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/wrist-selector-after.json)

Use a fresh run name with the pinned inputs, existing local toolchain and
ignored MIT Handhold checkout available. `--verify-sha256` uses the expected
digest for the run it opens.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$run='grip-adapter-evening-007-reproduce'
$output="outputs/hand-capabilities/$run"
python -B studio/athlete_grip_adapter_study.py $run
node studio/handhold_grip_quality.mjs $run
Get-ChildItem $output -Filter '*.glb' | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -t 2 --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
python -B studio/athlete_grip_adapter_study.py $run --seal
python -B studio/athlete_grip_adapter_study.py $run --verify-sha256 ((Get-FileHash "$output/manifest.json").Hash.ToLowerInvariant())
python -B work/overnight/sol-max-hands-evening-20261210/cycle-007/curl-shaft-readback.py curl-shaft-readback-repro.json
$env:FMS_CURL_REVIEW_ZIP=(Resolve-Path 'outputs/hand-capabilities/curl-shoulder-evening-006/review.zip').Path
$env:FMS_CURL_REVIEW_SHA256='6fdfe40aef7ae104aee60f0ae1b37c3be5abc778798de302909dcd3cff94d42f'
python -B -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
```
### Shoulder collar and deep elbow capacity

The second trial fits welded changes inside the established right shoulder
collar. A constrained solve lowers the signed face-to-face folds while holding
the perimeter and checking the original strain limits. It accepts each step
against the actual deformed mesh. The first undamped trial left one lowered
fold above the limit at **10.933°**. The accepted-step trial freezes three
pre-skin position and normal fields at **0, 0.5625 and 1.000 s**. The archived
joint tracks and the 17 earlier targets stay byte-identical, as do the body
attributes, materials and textures. The new export stays within the existing
10° added-fold limit at every one of **157** times, including held-out times and
the return. The worst added fold falls from **31.417° to 8.920°**, while edge
ratios span **0.608–1.922×**. It adds zero sampled proper collar crossings and
zero newly opposed shader-normal corners at the nine checked times. The
equipment surface gaps are identical, and the skin outside the collar stays
bitwise equal at the measured times.
[Fit trace and anchors](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/shoulder-fold-fit.json) · [Export and 157 checks](../../../outputs/hand-capabilities/curl-collar-evening-007/geometry.json) · [Normal readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/curl-collar-evening-007-normals.json)

The new GLB SHA-256 is `cf329af4e5f573f147c9daaf5b54fb3186bfc295708b977677a79dc30254094f`.
Both Khronos checks have zero errors and one inherited warning. Blender
**4.5.11 LTS** and Chromium **145.0.7632.6** agree within **1.633 µm** and
**0.293 µm** over nine moving samples and the held control. The watermarked
48-frame MP4 has equal decoded endpoints. The 26-member review ZIP SHA-256 is
`9a8dff75356d62b00ac184397ab3abada24e5e877f388c2266db0394214be849`.
Its contact assessment is **PASS** and its engineering verdict is **BLOCKED**.
The existing Studio receiver opens this diagnostic archive. Curl generation
remains gated by the unchanged deep elbow, which still has **108** proper
peak crossing pairs and a **0.0604×** minimum edge.
[Curl viewer](http://127.0.0.1:8796/studio/hand-capabilities.html?run=curl-collar-evening-007&case=wrist-mounted) · [GLB](../../../outputs/hand-capabilities/curl-collar-evening-007/wrist-mounted.glb) · [MP4](../../../outputs/hand-capabilities/curl-collar-evening-007/quick-peek.mp4) · [Manifest](../../../outputs/hand-capabilities/curl-collar-evening-007/manifest.json) · [ZIP](../../../outputs/hand-capabilities/curl-collar-evening-007/review.zip)

The circular-hinge capacity check uses the actual bind pivots and original
83.308° relative joint turn at the 126° curl peak. For a full-strength circular
section at inward distance `r`, its longitudinal scale is at most
`1 - r/R`, where `R` is the rounded hinge radius. At **18 of 113** collision
welds, retaining half the longitudinal scale would require a symmetric
half-span beyond the nearest adjacent bind pivot. Witness vertex `60389`
needs **168.8 mm** within an available **129.8 mm**. Running the existing
rounded-hinge mapping at that available span gives **0.257×** locally,
under the analytical cap **0.350×**. This bound covers the full-strength
circular model. The next distinct elbow experiment should qualify independently
shaped proximal and distal crease surfaces near crossing onset, with the
seated hand and corrected shoulder fixed.
[Capacity measurements](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/elbow-fillet-capacity.json) · [Existing onset and peak witnesses](../../../work/overnight/sol-max-hands-evening-20261210/cycle-006/elbow-phase-audit.json)

Independent readback recomputed the collar strain and folds at all 157 times.
The original joint matrices, grip vertices, old crossing vertices and loop
endpoints match exactly. The shoulder contour is smoother in the 960 px
lowered view, with residual underarm shading. The peak elbow notch persists at
320 px and both fingers retain their wrap. All **116** image hashes and **58**
camera pairings match. The receiver measured **10** synchronized frames and
refused **six** altered requests. All **six** focused archive tests pass against
the new ZIP. The derivative reproduced **36** build artifacts byte for byte.
The full exercise appearance remains **REJECTED**.
[Lowered shoulder before](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/matched-curl-collar-evening-007/before-0ms-shoulder-960.png) · [Lowered shoulder after](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/matched-curl-collar-evening-007/after-0ms-shoulder-960.png) · [Peak elbow](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/matched-curl-collar-evening-007/after-1000ms-elbow-320.png) · [Peak palm](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/matched-curl-collar-evening-007/after-1000ms-palm-320.png) · [Matched capture receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/matched-curl-collar-evening-007/browser.json) · [Reopen log](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/collar-reopen.log) · [Archive tests](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/collar-archive-faults.log) · [Reproduction](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/collar-reproduction-final.json)

The [local export script](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/shoulder-fold-export.py)
rebuilds the diagnostic from the frozen anchors. It and the fit inputs live in
the ignored cycle directory, with their digests in the motion record. For the
recorded replay, `runpy.run_path` loaded the script, then its `main.__globals__['RUN']`
was set to `curl-collar-evening-007-replay` before calling `main`. Its exit
**2** carried the expected full-exercise block. The consumer and archive steps
used the following commands on the new derivative.

```powershell
$run='curl-collar-evening-007'
$output="outputs/hand-capabilities/$run"
$variation='standing-single-arm-dumbbell-supinated-biceps-curl'
Get-ChildItem $output -Filter '*.glb' | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -t 2 --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
node studio/hand_grip_diagnostic_video.mjs $run
python -B studio/athlete_curl_rep_review.py $run
python -B studio/animation_recipe_archive.py pack "$output/recipe.json" "$output/review.zip" --variation $variation
python -B studio/animation_recipe_archive.py verify "$output/review.zip" --variation $variation --sha256 9a8dff75356d62b00ac184397ab3abada24e5e877f388c2266db0394214be849
```

All six owner files, 45 historical pins and both recovery copies match. The two
original-path assets read and hash-match in this session. Original-path custody
remains **BLOCKED** across sessions. The root is clear of `debug.log`, the Git
index has no staged changes, and HEAD remains at the runner checkpoint. The core grip
adapter, exact shaft checker, offline Handhold wrapper, producer and six
regressions are the source changes. The runner owns the checkpoint.
[Custody receipts](../../../work/overnight/sol-max-hands-evening-20261210/cycle-007/custody-final.json)

## Cycle 008 · Deep elbow material reference

Started at runner checkpoint `99f18b517115dca3c1ddd528d85344af3bb67185`, descended
from recovered `41f736a` on `codex/sol-max-grip-20261210-214844`. The sampled
grip, shaft and heads pass. Elbow strain, proper incident crossings and
opposed shader corners recover through the lift and return. The full exercise
stays **BLOCKED** on a new proximal elbow fold. Human anatomy, movement and
redistribution decisions remain pending.

### Before and after on the exported mesh

The [baseline readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/baseline.json)
reproduces index and middle distances of 38.395 and 46.598 mm at all five
tested phases of the [historical curl](../../../outputs/hand-capabilities/curl-elbow-morning-verify/wrist-mounted.glb).
The [old Handhold comparison](../../../outputs/hand-capabilities/handhold-mpfb-verified/capture/handhold-palm-960.png)
shows the open-thumb pose and floating contacts. The [registered static MPFB grip](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/capture/right-supinated-0ms-fingers-960.png)
seats the index and middle on the actual shaft. Cycle 008 uses the exact Cycle 007
moving grip and keeps its 15 calibrated local digit rotations, including the
small MCP, PIP, DIP and thumb offsets about the closed seat.

| Region | Welded faces in one shared patch across 157 times | Range of closest gaps, mm |
| --- | ---: | ---: |
| Palm | 100 | 0.8000–0.8001 |
| Thumb | 41 | 0.2432–0.2741 |
| Index | 16 | 0.0738–0.1769 |
| Middle | 9 | 0.0927–0.2770 |
| Ring | 14 | 0.4920–0.4961 |
| Little | 11 | 0.6262–0.7353 |

Every qualified pad face meets the opposing-normal rule and the finite
shaft walls' 5 mm palm and thumb or 2 mm digit limit. The closest head gaps
are **1.019 and 0.500 mm**. The solid-entry check reports zero body faces
inside the shaft or either head at the sampled times. The right wrist's local
rotation stays at the accepted calibration and both feet have zero measured drift.
The 15°–126° arm motion and its loop endpoints are unchanged.
[Exact geometry and all sample witnesses](../../../outputs/hand-capabilities/curl-material-final-evening-008/geometry.json)

The [material reference](../../../studio/hand_elbow_material.py) measures
the **47.150°** elbow bend in the original bind. It carries whole cross-sections
between the bone rays with separate axial twist, then distributes leftover
strain on welded edges. The shoulder and wrist boundaries are pinned. The
[exporter](../../../studio/athlete_curl_material.py) appends 16 position and
normal targets to the 20 retained targets and mirrors their weights on return.
It retains the 18 animated rotation tracks, all source skin attributes,
inverse binds, textures and the original dumbbell triangles. The new field
affects 847 welds. All decoded positions outside that support are bit-identical
to the parent at the 157 measured times.

The worst elbow support edge improves from **0.0604× to 0.5314×** across the
rep. The new range is **0.5314–1.7514×** with zero collapsed faces. All **108**
proper peak crossing pairs clear, with zero sampled proper incident crossings
or newly opposed shader corners. An independent readback compared the original
elbow collar and the expanded morph neighborhood at eight times, including
off-key samples, and reproduced the peak reduction to zero. It found all six
pad records identical at the five movement phases. The two inspected GLBs
have the same binary payload and differ in their bound motion digest.
[Decoded summary and identity check](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/summary.json)

### Remaining fold and path

The fold guard fails at **67 of 157** times. Faces **22531/22530** at the proximal
join form a **110.206°** bend at peak, up **104.386°** from the Cycle 007 surface.
The unrelaxed material reference already bends these faces **176.792°**.
Welded strain relaxation reduces the fold and cannot satisfy the held
reference's **10°** added-fold guard. A second bounded profile extended the
section translation smoothly into both straight segments. At **0.78125 s**
its added fold fell from **55.201° to 33.208°**. At peak it rose to **140.090°**,
with strain and proper crossings still passing the sampled probe. This
points to a transition between the independently shaped elbow and the fixed
proximal collar. Rework that transition while preserving the separated crease
and the shoulder throughout lift and return.
[Fold witnesses](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/fold-witness.log) · [Profile counterexample](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/fold-profile-probe.json)

The dumbbell centre still travels **181.5 mm** laterally while the elbow
has effectively zero lateral travel. The [exact variation packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md)
has standing one-hand curl text and no matching source footage. The local
related wrist-curl frames show a seated supported forearm. The synthetic
path, thumb technique and actual grip force still need review from matching
evidence. The CC0 body assets and existing component notices accompany the local
build. The portable rights record stays pending.

### Matched appearance and portable review

The 960 and 320 px stills show the existing small crease opening into a deep
U-shaped pocket. A sharp upper rim and broader outer bend remain conspicuous
even in the 320 px elbow view. The full exercise appearance is **REJECTED**.
Both fingers still wrap the shaft. The near head partly occludes the thumb in
the wrist view, where a diagonal shading line is still visible. Independent
review recomputed all **116** image hashes and checked **58** equal camera
pairings covering standing, ascent, peak, descent and loop closure. The peak
hand and wrist views match byte-for-byte at both sizes.
[Before elbow, 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/matched-curl-material-final-evening-008/before-1000ms-elbow-960.png) · [After elbow, 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/matched-curl-material-final-evening-008/after-1000ms-elbow-960.png) · [After elbow, 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/matched-curl-material-final-evening-008/after-1000ms-elbow-320.png) · [Palm, 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/matched-curl-material-final-evening-008/after-1000ms-palm-320.png) · [Wrist, 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/matched-curl-material-final-evening-008/after-1000ms-wrist-960.png) · [All matched views](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/matched-curl-material-final-evening-008/browser.json)

| Local artifact | SHA-256 |
| --- | --- |
| [GLB](../../../outputs/hand-capabilities/curl-material-final-evening-008/wrist-mounted.glb) | `62ff1590d8d98ab083afc1df11a4adc6f9188b98c36e50c7d5571e79c3ffd110` |
| [Manifest](../../../outputs/hand-capabilities/curl-material-final-evening-008/manifest.json) | `2b854f9e1e7d7a69375c819929515c883668b365a44edcd63b55cdabdf6b1379` |
| [48-frame diagnostic MP4](../../../outputs/hand-capabilities/curl-material-final-evening-008/quick-peek.mp4) | `c456499831c332c3286f5258b86ded06f473debc32ac5f64b10312ef90c360d2` |
| [26-member review ZIP](../../../outputs/hand-capabilities/curl-material-final-evening-008/review.zip) | `ca033f1fa7d56a83c81898a8cbeb0cb5bd4af40218397f08c1b1e5359cadab73` |

The MP4's decoded loop endpoints match. Studio reopens the archive at 960 and
320 px, synchronizes **10** GLB and MP4 frames within **0.024 µm** at the tool and
refuses **six** changed opens or build requests. The downloaded ZIP and a new
pack match the original bytes. The archive checks also refuse seven rehashed
member substitutions and one attempt to promote the engineering verdict.
The local archive records contact **PASS**, engineering **BLOCKED** and
human appearance and movement pending. The live visual review displays
**REJECTED** at both widths and returns to **NOT VERIFIED** when its visual
receipt is missing. Generation and side and tempo selection remain gated.
[Live GLB viewer](http://127.0.0.1:8804/studio/hand-capabilities.html?run=curl-material-final-evening-008&case=wrist-mounted) · [Studio ZIP receiver](http://127.0.0.1:8804/studio/curl_review.html) · [Reopen receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/reopen/journey.json) · [Visual and reproduction receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/review-evidence.json) · [Live evidence check](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/visual-live-final.json)

### Reproduction and custody

The final and fresh replay builds match **36** files byte-for-byte. Both
Khronos checks have **zero errors** and one inherited non-root skinned mesh
warning each. Blender **4.5.11 LTS** and Chromium **145.0.7632.6** agree with the
decoded surfaces within **1.633 µm** and **0.293 µm**, respectively. Python
**440/440** includes the three checks against the final archive. Node **11/11**.
The saved-athlete wrist passes the archived 960 and 320 px browser selector
and refuses five missing inputs. The static carry grip remains the qualified reuse
diagnostic. Loaded carry and the exact curl technique are still unapproved.
[Blender readback](../../../outputs/hand-capabilities/curl-material-final-evening-008/blender-parity.json) · [Chromium readback](../../../outputs/hand-capabilities/curl-material-final-evening-008/capture/browser.json) · [Python](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/python-final.log) · [Node](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/node.log) · [Unloaded wrist](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/wrist-selector-after.json)

The build and seal exit **2** with the measured fold failure. Reproduce in a
fresh run directory with the pinned files and installed tools. Restore the
logged archive environment variables for the Python checks.

```powershell
$run='curl-material-final-evening-008'
$output="outputs/hand-capabilities/$run"
$variation='standing-single-arm-dumbbell-supinated-biceps-curl'
$evidence='work/overnight/sol-max-hands-evening-20261210/cycle-008'
python -B studio/athlete_curl_material.py $run
Get-ChildItem $output -Filter '*.glb' | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -t 2 --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
node studio/hand_grip_diagnostic_video.mjs $run
python -B studio/athlete_curl_rep_review.py $run
python -B studio/animation_recipe_archive.py pack "$output/recipe.json" "$output/review.zip" --variation $variation
$digest=(Get-FileHash "$output/review.zip").Hash.ToLowerInvariant()
python -B studio/animation_recipe_archive.py verify "$output/review.zip" --variation $variation --sha256 $digest
node studio/curl_review_smoke.mjs "$output/review.zip" $digest "$evidence/reopen" 'http://127.0.0.1:8804'
$env:FMS_CURL_REVIEW_ZIP=(Resolve-Path "$output/review.zip").Path
$env:FMS_CURL_REVIEW_SHA256=$digest
python -B -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
```

Six owner files, 45 historical paths and both pinned recovery copies match
their original digests. Both original-path athlete files were readable and
hash-matched during this cycle. Original-path custody remains **BLOCKED** across
sessions. The root has no `debug.log` and the Git index is empty. The runner
owns the source checkpoint.
[Final custody receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/custody-final.json)

## Cycle 009 · Read-only Studio curl review

Started at runner checkpoint `1e124b65575a33cc9c749270df9691c1c17120c1` on
`codex/sol-max-grip-20261210-214844`, descended from recovered `41f736a`. Studio
can open the sealed right-arm diagnostic from the evidence library or a read-only
session. Curl generation remains **BLOCKED**. This cycle adds review code and
tests. The input bundle, geometry, recording and source rig retain their sealed
bytes. The runner owns the source checkpoint.

### Review paths

The evidence library's **Open a curl diagnostic** action opens the ZIP picker.
The session launcher verifies a supplied SHA-256 and the recipe, rig, motion,
dumbbell, consumer reports and rights before binding a loopback port. It serves
one in-memory archive snapshot. It shares the picker's checks for the archive
and each displayed member, including the downloadable manifest. The smoke
test uses an isolated reader with standard Python and the viewer modules. It
replaces the staged disk input after startup and confirms the session still
serves the sealed bytes.

The elbow panel uses the geometry report tied to the material settings in the
archived motion. **Inspect nearest recorded frame** pauses and seeks the MP4
and 3D model and selects the elbow camera. The earlier packages replay without
that measurement panel. The independent reviewer identified a library link
that led outside the isolated reader. The read-only page now hides it, and
Chromium verifies both navigation states.
[Receiver](../../../studio/curl_review.py) · [Viewer](../../../studio/curl_review.html) · [Browser smoke](../../../studio/curl_review_smoke.mjs)

### Export and appearance

| Gate | Observed result |
| --- | --- |
| Sampled shaft contact | **PASS**. Exact GLB readback matches all 157 six-region rows. Shared welded face counts are 100/41/16/9/14/11 for palm, thumb, index, middle, ring and little. Index gaps are 0.074–0.177 mm and middle gaps 0.093–0.277 mm. The rejected export measures 38.395/46.598 mm across the five same phases. The verified static right seat measures 0.074/0.277 mm. |
| Equipment clearance | **PASS** in the sealed 157-sample report with minimum head gaps of 1.019/0.500 mm and zero solid entry. Recomputed shaft and head clearances at the five review phases pass. The named wrist mount and exact loop endpoints reproduce. |
| Arm engineering | **BLOCKED**. Direct readback of the reported triangle pairs confirms 67 of 157 samples exceed the 10° added-fold limit. At 1.000 s, faces 22531/22530 bend 110.206°, adding 104.386° to the 5.820° parent angle. The sampled strain and crossing results remain in the sealed report. |
| Local appearance | **REJECTED** for the full exercise. The moving index and middle visibly wrap the shaft in the comparison. The thumb is partly hidden by the near head and a faint wrist shading line remains. The elbow shows a deep U-shaped crease with a rounded outer bulge at both viewport widths. |
| Movement, anatomy and rights | Human movement and anatomy **NOT VERIFIED**. The exact packet lacks matching full-cycle standing footage. The cached related reference shows a supported seated wrist curl. This synthetic MPFB clip and its notices are available for local review. Redistribution review remains **PENDING**. |

[157 decoded poses and five-phase control](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/exact-readback.json) · [Exact variation packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md)

| View | Earlier | Current |
| --- | --- | --- |
| Palm at peak | [Extended index and middle, 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/rejected-1000ms-palm-960.png) | [Seated fingers, 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/matched-curl-material-final-evening-008/after-1000ms-palm-960.png) |
| Wrist at peak | [Rejected diagnostic, 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-003/full-matched/rejected-1000ms-wrist-320.png) | [Seated diagnostic, 320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/matched-curl-material-final-evening-008/after-1000ms-wrist-320.png) |
| Elbow at peak | [Cycle 007 parent, 960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/matched-curl-material-final-evening-008/before-1000ms-elbow-960.png) | [Studio witness, 960 viewport](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/portable/read-only-final/elbow-witness-960.png) · [320 viewport](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/portable/read-only-final/elbow-witness-320.png) |

The 116 matched stills cover standing, ascent, peak, descent and loop closure.
The independent reviewer inspected representative palm, wrist and elbow images,
checked the ZIP members and notices, and reproduced the visual rejection.
[Full phase and camera record](../../../work/overnight/sol-max-hands-evening-20261210/cycle-008/matched-curl-material-final-evening-008/browser.json) · [Earlier Handhold endpoint](../../../outputs/hand-capabilities/handhold-mpfb-verified/capture/handhold-palm-960.png) · [Static right MPFB seat](../../../outputs/hand-capabilities/grip-adapter-evening-007-final/capture/right-supinated-0ms-fingers-960.png)

### Artifacts and checks

| Local artifact | SHA-256 |
| --- | --- |
| [GLB](../../../outputs/hand-capabilities/curl-material-final-evening-008/wrist-mounted.glb) | `62ff1590d8d98ab083afc1df11a4adc6f9188b98c36e50c7d5571e79c3ffd110` |
| [48-frame MP4](../../../outputs/hand-capabilities/curl-material-final-evening-008/quick-peek.mp4) | `c456499831c332c3286f5258b86ded06f473debc32ac5f64b10312ef90c360d2` |
| [Viewer manifest](../../../outputs/hand-capabilities/curl-material-final-evening-008/manifest.json) | `2b854f9e1e7d7a69375c819929515c883668b365a44edcd63b55cdabdf6b1379` |
| [26-member ZIP](../../../outputs/hand-capabilities/curl-material-final-evening-008/review.zip) | `ca033f1fa7d56a83c81898a8cbeb0cb5bd4af40218397f08c1b1e5359cadab73` |

- Chromium **145.0.7632.6** passed at 960 and 320 px in both paths. Each matched
  10 GLB and MP4 frame times within **0.024 µm** at the dumbbell, plus the elbow
  button at both widths. Each downloaded ZIP matched its input. The file picker
  reopened the download and refused six cases. The isolated session reopened the
  sealed snapshot and refused seven cases. Cycle 003 also passed the isolated
  replay and the Cycle 007 ZIP passed verification. The timed squat session
  returned the exact archived MP4 range, and the 320 px historical carry package
  reopened with its original fingerprint. [File picker](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/portable/picker-final/journey.json) · [Isolated session and tested URL](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/portable/read-only-final/journey.json) · [Earlier curl](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/portable/legacy-session/journey.json) · [Timed squat](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/squat-portable.log) · [Carry replay](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/carry-replay.log)
- The ZIP repacked byte for byte. FFmpeg decoded 48 frames at 320 × 320, 24 fps,
  with equal first and last frame hashes. Khronos passed both GLBs with zero
  errors and one inherited warning each. Its first rerun refreshed timestamps in
  two loose reports. The original reports were restored from the hash-matched
  ZIP, and the source recipe verified. Blender **4.5.11 LTS** reran on staged
  copies with maximum readback error **1.633 µm**. [Repack](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/repack.log) · [Frame hashes](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/video/decoded.framemd5) · [Khronos](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/gltf/wrist-mounted.log) · [Blender](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/native.log)
- Python **443/443** and Node **11/11**. The saved unloaded wrist selector passed
  at 960 and 320 px using both hash-matched archived inputs and refused five
  missing-evidence probes. The bilateral static carry grip receipt passed. Loaded
  gait remains **BLOCKED** on hip and knee shape. [Python](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/python-custody-final.log) · [Node](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/node.log) · [Wrist selector](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/wrist-selector-after.json) · [Static carry verification](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/carry-neutral.log)

Run from the checkout to open the exact diagnostic or reproduce the archive.
The browser smoke writes its results to a fresh ignored evidence directory.

```powershell
$root = (Get-Location).Path
$run = "$root/outputs/hand-capabilities/curl-material-final-evening-008"
$cycle = "$root/work/overnight/sol-max-hands-evening-20261210/cycle-009"
$variation = 'standing-single-arm-dumbbell-supinated-biceps-curl'
$digest = 'ca033f1fa7d56a83c81898a8cbeb0cb5bd4af40218397f08c1b1e5359cadab73'
python -B studio/animation_recipe.py verify "$run/recipe.json" --variation $variation
python -B studio/animation_recipe_archive.py pack "$run/recipe.json" "$cycle/recheck.zip" --variation $variation
python -B studio/animation_recipe_archive.py verify "$cycle/recheck.zip" --variation $variation --sha256 $digest
python -B "$cycle/readback.py" "$cycle/readback-recheck.json"
$env:FMS_CURL_REVIEW_ZIP = "$run/review.zip"
$env:FMS_CURL_REVIEW_SHA256 = $digest
$env:TEMP = $env:TMP = "$cycle/unit-temp"
python -B -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
Push-Location "$cycle/portable"
$env:TEMP = $env:TMP = "$cycle/browser-temp"
node "$root/studio/curl_review_smoke.mjs" "$run/review.zip" $digest "$cycle/recheck-picker"
node "$root/studio/curl_review_smoke.mjs" "$run/review.zip" $digest "$cycle/recheck-session" --portable
Pop-Location
python -B studio/serve.py --curl-review-zip "$run/review.zip" --sha256 $digest
```

All six owner files, 45 historic paths and both archived recovery copies match.
Both original athlete files were readable here and matched their hashes.
Original-path custody remains **BLOCKED** across sessions. The Git index is empty
and the root has no `debug.log`. [Custody receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-009/custody-final.json)

Next qualify the proximal shoulder-to-elbow transition with the seated wrist
and grip pinned. Use the measured face pair and nearby off-key poses to screen
the transition, then measure the dumbbell's 181.5 mm lateral path before enabling
generation.

## Cycle 010 · Bilateral neutral grip holdouts

**Static grip contact PASS on both hands at 0.413 s and 1.383 s.** Loaded gait
remains **BLOCKED**. The two poses are off the saved stride's 201-point
audit grid, near its knee and hip compression respectively. Cycle 010
started at runner checkpoint `1a78467b825cdf8eb00bae1ae076c7d3fbea015e` on
`codex/sol-max-grip-20261210-214844`, descended from recovered `41f736a`.
The external runner owns the next commit. [Left-hand review](http://127.0.0.1:8804/studio/hand-capabilities.html?run=carry-neutral-holdout-evening-010-verified&case=paired-1383ms-l) · [Right-hand review](http://127.0.0.1:8804/studio/hand-capabilities.html?run=carry-neutral-holdout-evening-010-verified&case=paired-0413ms-r)

### Frozen source and decoded geometry

The [holdout exporter](../../../studio/athlete_carry_grip_holdout.py) verifies
the Cycle 005 bilateral manifest `cd97635668fc2b4a2260b549e6a5de966735fdf67d6572ca82e0f7d949953585`.
It reads both sides' digit rotations, wrist-local dumbbell mounts and
bind-space POSITION/NORMAL arrays directly from the sealed 0 s GLB. It applies
those arrays and the same four repaired weight rows `3204, 26598, 26619, 58765`
to the held carry poses. The decoded mounts, rotations and sparse fields
match the donor. Both wrist world transforms, all unrelated skin, the original
topology and inverse binds, textures and equipment triangles match the controls.
The control and candidate share their lower-body measurements exactly. The
verification command binds the complete case list, capture plan, motion,
rights and sampled geometry to the selected manifest digest.

| Measured gate | Result at both holdouts |
| --- | --- |
| Six connected patches | Left palm/thumb/index/middle/ring/little have 100/40/19/9/14/11 welded faces. Right has 100/41/19/9/14/11. Each face's three corners and centroid meet the finite shaft's opposing-normal test and the 2 mm digit or 5 mm palm/thumb band. Both earlier index and middle gaps of 38.395/46.598 mm close to 0.074/0.277 mm. |
| Skin and equipment | Minimum hand edge is **0.5782×** of bind. Both shafts and all four heads have zero measured solid entry. Near and far head clearance is at least **0.500/1.019 mm**. Conservative tool-to-leg clearance is at least **55.398 mm**. The two dumbbells clear by at least **470.910 mm**. |
| 0.413 s lower body | Hip minimum **0.12966×** and maximum **2.974×**. Knee edge `49685–61306` reaches **0.18664×** with four collapsed knee faces. |
| 1.383 s lower body | Hip edge `17480–69822` reaches **0.050509×** with four collapsed hip faces and **3.803×** maximum stretch. Minimum knee edge is **0.33574×**. |
| Review status | Static contact **PASS**. Appearance **PARTIAL**. Loaded gait **BLOCKED**. Human movement and anatomy **NOT VERIFIED**. Redistribution review **PENDING**. |

The pinned stride is `477b8ad45b1563b1ea0cb88f480c2dc4313fa769a0a8747cfe06be40a93982a2`.
It derives from the vendored CC0 Mesh2Motion Walk. The bind is
`3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da` and the
MIT catalog dumbbell is `eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d`.
The tracked Handhold MIT notice matches the checkout at
`270b74ee4d5c64f8e7d7ac19aea760115d3aba59`. The related local reference
sheet shows long farmer-carry handles, with an oblique view that hides the
finger pads. It supplied equipment and view context. Review of the exact
two-dumbbell variation still needs matched footage and clear hand views.
[Geometry and source fingerprints](../../../outputs/hand-capabilities/carry-neutral-holdout-evening-010-verified/geometry.json) · [Notices](../../../outputs/hand-capabilities/carry-neutral-holdout-evening-010-verified/ATTRIBUTION.md) · [Exact carry packet](../../../reference-library/packets/farmers-carry-two-dumbbells.md)

| Verified holdout artifact | SHA-256 |
| --- | --- |
| [Paired GLB, 0.413 s](../../../outputs/hand-capabilities/carry-neutral-holdout-evening-010-verified/paired-0413ms.glb) | `a8e61125505b4213a04ed5f3dfa4fd5d86a90c0288b77db22436d26ed9a1e29b` |
| [Paired GLB, 1.383 s](../../../outputs/hand-capabilities/carry-neutral-holdout-evening-010-verified/paired-1383ms.glb) | `34c31d283990794839c7ad771040e6199aff7158bdb14c5d8a3009869a9943f3` |
| [Manifest](../../../outputs/hand-capabilities/carry-neutral-holdout-evening-010-verified/manifest.json) | `3fc417791297e0f6bcbfec954af3b49fb69bc354f3ab6e846fc8d38b6a7c2fe3` |

### Appearance and independent readback

The index and middle fingers curl over the shaft in the matched outer views.
The palm views reveal the seated fingers where the old control had open gaps.
A head partly hides each thumb, the web is dark in the close-ups, and a faint
line remains across the left wrist at 960 px. The matched side views retain
the same rear-knee notch. The independent review compared both widths, checked
the source and image hashes, and compared the binary corrective arrays.

| View | Control | Frozen grip |
| --- | --- | --- |
| Right outer view at 0.413 s | [960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/paired-browser-verified/control-0413ms-r-outer-three-960.png) | [960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/paired-browser-verified/paired-0413ms-r-outer-three-960.png) |
| Left outer view at 1.383 s | [320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/paired-browser-verified/control-1383ms-l-outer-three-320.png) | [320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/paired-browser-verified/paired-1383ms-l-outer-three-320.png) |
| Left wrist at 1.383 s | [960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/paired-browser-verified/control-1383ms-l-wrist-960.png) | [960 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/paired-browser-verified/paired-1383ms-l-wrist-960.png) |
| Body profile at 1.383 s | [320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/paired-browser-verified/control-1383ms-profile-320.png) | [320 px](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/paired-browser-verified/paired-1383ms-profile-320.png) |

Blender **4.5.11 LTS** imported the **105,776 oriented body triangles** and
**276 triangles per implement** in each GLB. It agrees with decoded skin,
joints and equipment within **5.479 µm**. Evaluated Blender skin reproduces
every paired patch face ID and the same lower-body failure verdicts. At
1.383 s the Blender control includes one additional left little-pad face
`69491` with the same scoped contact classification. Chromium **145.0.7632.6**
matched eight consumer samples within **0.289 µm**, captured **88** stills
and refused eight changed inputs. All stills match their own receipt.
Between runs, one 320 px dorsal still changed by one channel level in one
pixel with the same GLB and parity data. Khronos found zero errors in all four
GLBs. Controls have the inherited skin-node warning. The paired candidates
also have four zero-weight joint-slot warnings on the preserved joint indices.
[Blender import](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/native-surfaces-verified/readback.json) · [Blender patch readback](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/native-measure-verified.json) · [Chromium](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/paired-browser-verified/browser.json) · [Khronos example](../../../outputs/hand-capabilities/carry-neutral-holdout-evening-010-verified/paired-1383ms.glb.gltf.json)

### Curl transition follow-up

The sealed curl retains all six pad regions in 157 decoded poses. The
independent review reproduced index and middle gaps of **0.074–0.177 /
0.093–0.277 mm** and the visible wrap at peak. The full curl stays
**BLOCKED** and its appearance **REJECTED**. On faces `22531/22530` at 1 s,
the parent dihedral is **5.820°**. The full-strength material target measures
**1.791°** at the same four corners. Applying the original gain transition
brings it to **176.792°** before relaxation and **110.206°** in the export.
The four active corners are **13.3–30.9 mm** along the bind surface from the
pinned collar and their gains range from **0.418 to 1.000**.

A defined harmonic interpolation across **229 proximal welds** with
**86 fixed neighbors** brings the original pair down to **9.989°** at peak.
The maximum added fold shifts to faces `28448/28451`, where it is
**44.072°** against the **10°** limit. The four-pose screen retains sampled
strain and zero proper crossings. It remains a rejected preflight. The next
correction needs to distribute the transition across both residual locations
and respect the fixed shoulder and wrist boundaries. First measure the
entire affected collar, then qualify between-key poses and review the
181.5 mm lateral path. [Exact fold decomposition](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/elbow-transition.json) · [Harmonic probe](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/elbow-gain.json)

The existing [curl GLB](../../../outputs/hand-capabilities/curl-material-final-evening-008/wrist-mounted.glb),
[MP4](../../../outputs/hand-capabilities/curl-material-final-evening-008/quick-peek.mp4)
and [26-member ZIP](../../../outputs/hand-capabilities/curl-material-final-evening-008/review.zip)
retain their earlier checksums. The [read-only Studio viewer](http://127.0.0.1:8820/studio/curl_review.html?sha256=ca033f1fa7d56a83c81898a8cbeb0cb5bd4af40218397f08c1b1e5359cadab73)
opens the sealed ZIP and jumps to the peak fold at both viewport widths. It
is served on loopback through the 07:00 Phoenix cutoff. The older process on
port 8804 returned stale curl member metadata, and the first fresh picker
run timed out. The fresh retry passed with ten synchronized frames and six
refused requests. The portable reader passed with ten frames and seven
refusals. [Fresh file picker](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/curl-reopen-retry/journey.json) · [Read-only regression](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/curl-portable/journey.json) · [Live viewer](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/curl-live.json)

### Reproduction and custody

A fresh holdout build reproduced **40 files byte for byte**. The CLI
refused seven altered members and three rehashed scope or membership faults.
Python **443/443** and Node **11/11** passed. The pinned unloaded wrist
selector passes at 960 and 320 px with five missing-evidence refusals.
The existing 320 px carry packet downloaded, rejected a wrong checksum and
reopened at the same pose with engineering still blocked.
[Exact files and faults](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/holdout-receipts-verified.json) · [Python](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/python-verified.log) · [Node](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/node.log) · [Wrist selector](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/wrist-selector-after.json) · [Carry reopen](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/carry-reopen/journey.json)

```powershell
$cycle = 'work/overnight/sol-max-hands-evening-20261210/cycle-010'
$run = 'carry-neutral-holdout-evening-010-verified'
$digest = '3fc417791297e0f6bcbfec954af3b49fb69bc354f3ab6e846fc8d38b6a7c2fe3'
$curlDigest = 'ca033f1fa7d56a83c81898a8cbeb0cb5bd4af40218397f08c1b1e5359cadab73'
$env:OPENBLAS_NUM_THREADS = '1'
$env:TMP = $env:TEMP = (Resolve-Path "$cycle/unit-temp").Path
$env:FMS_CURL_REVIEW_ZIP = 'outputs/hand-capabilities/curl-material-final-evening-008/review.zip'
$env:FMS_CURL_REVIEW_SHA256 = $curlDigest
python -B studio/athlete_carry_grip_holdout.py carry-neutral-holdout-evening-010-fresh
python -B studio/athlete_carry_grip_holdout.py $run --verify-sha256 $digest
python -B -m unittest discover -s tests -v
node --test tests/studio_setup.test.mjs tests/studio_review.test.mjs
node studio/curl_review_smoke.mjs $env:FMS_CURL_REVIEW_ZIP $curlDigest "$cycle/recheck-curl" --portable
```

The consumer checks used these commands. The capture and native scripts write
their evidence to ignored run directories.

```powershell
$out = "outputs/hand-capabilities/$run"
$blender = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
Get-ChildItem -LiteralPath $out -Filter '*.glb' | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
& $blender -b --factory-startup -t 2 --python-exit-code 1 -P "$cycle/native_holdout.py" -- $run $digest
python -B "$cycle/native_measure.py" $run
node "$cycle/paired-browser.mjs" $run "$cycle/recheck-pair"
python -B "$cycle/elbow_transition_probe.py"
python -B "$cycle/elbow_gain_probe.py"
```

All six owner files, 45 historic paths and both pinned recovery copies match.
Both original athlete files were readable here and matched. Original-path
custody across sessions remains **BLOCKED**. Root `debug.log` and staged
changes are absent. [Custody receipt](../../../work/overnight/sol-max-hands-evening-20261210/cycle-010/custody-final.json)

## Cycle 011 · Seated curl grip and elbow fold

The rejected dynamic curl reproduces **38.395/46.598 mm** gaps at index
face `13311` and middle face `14187`. The measured seated grip preserves
the calibrated wrist and its exact six-region contact through the lift and
return. The seated index/middle gaps are **0.074–0.177/0.093–0.277 mm**.
The five-phase capture and same-rig ablations isolate shallow digit angles,
the shaft seat and the held skin corrective.

Whole-neighborhood fold relaxation passes the existing 10° guard across
157 archived poses and 384 additional poses. The largest added fold is **9.142°**
and all six pad patches and both head clearances pass. At peak the close-ups show
a softer proximal crease, a deep inner pocket and a bulky outer elbow.
Appearance stays **REJECTED** and generation **BLOCKED**. Human movement,
anatomy and release are pending.

The 27-member bound ZIP reopens through the Studio file picker and the read-only
receiver. It refuses rehashed substitution of the earlier recording. The unloaded
wrist and held bilateral neutral grip regressions pass. Loaded gait remains
**BLOCKED**. Review the peak contour and the measured wrist and tool trajectories
with the seated hand locked. [Cycle 011 handoff](SOL-MAX-HAND-SYSTEM-CYCLE-011.md)

## Cycle 012 · Bilateral dumbbell orientation and elbow profile

The calibrated wrist adapter reaches one-dumbbell neutral and palm-forward
holds on either side. All four pass the six finite-shaft patches and both
head clearances. The original held fields and joint hierarchy carry the
different forearm rolls. Matched captures show wrapped index and middle
fingers and remaining thumb occlusion and wrist shading. The left-neutral
medial palm camera is occluded. The side and wrist views show the hold.
The isolated roll remains **BLOCKED** by proximal arm deformation and an
intervening right head collision on its original path.

The full curl profile derivative shifts the elbow section inward by about
10 mm with the tool, wrist and seated grip fixed. All 157 contact and arm
samples and 384 additional fold and strain samples pass. The peak contour
is less prominent and remains visibly synthetic. Exercise appearance is
**REJECTED** and generation **BLOCKED**. The 27-member diagnostic ZIP
reopens through both Studio paths. Original-path asset custody remains
**BLOCKED** across sessions. [Cycle 012 handoff](SOL-MAX-HAND-SYSTEM-CYCLE-012.md)

## Cycle 013 · Narrower standing curl with the seated grip

The 8° shoulder transport reduces the right dumbbell's lateral span
from 176.997 to 94.453 mm along the torso axis. The original lower-arm
and digit tracks, neutral wrist, rigid attachment, rested skin and feet
retain their source values. The full 157 decoded poses keep six shaft
patches and both head clearances. Shoulder and elbow fold and strain
pass the 384 extra probes. The final recording shows the whole rep,
and its 27-member ZIP reopens in both Studio readers.

The matched views show the lowered arm closer to the body and the
index and middle fingers still wrapped. The same peak elbow pocket
and outer bulge keep appearance **REJECTED** and generation **BLOCKED**.
The unloaded wrist and held neutral carry regressions pass their
sampled scopes. Movement, anatomy and redistribution review remain
pending. [Cycle 013 handoff](SOL-MAX-HAND-SYSTEM-CYCLE-013.md)

## Independent final review · December 11, 2026

Reviewed `codex/sol-max-grip-20261210-214844` at
`c2d761fe9e3922e5e8d793203cea32c6c491ba52`, from
`41f736a3cf05409146698ea065fb948cf4fd194d`. Independent checks began
after 06:00 America/Phoenix. The runner owns the local checkpoint.

| Scope | Independent disposition |
| --- | --- |
| Static six-region grip | **PASS** for four neutral and palm-forward holds on the two hands, and both hands at two held carry stations. Static visual suitability is **PARTIAL**. |
| Dynamic six-region grip | **PASS** on the sampled synthetic right curl, with both head clearances and the calibrated wrist preserved. The isolated forearm roll remains **BLOCKED** for clearance and proximal skin. |
| Curl exercise | **BLOCKED** for generation. Sampled final skin guards pass. Full visual appearance is **REJECTED** at peak elbow flexion. Real loaded movement, human anatomy and technique are **NOT VERIFIED**. |
| Farmer’s carry | **BLOCKED** for traveling contact and loaded gait. Saved diagnostic playback and ZIP reopen pass. Held bilateral contact qualifies within the two tested poses. |
| Air squat and unloaded wrist | **PASS** for cached Counterbalance builds and the canonical appearance selector. Unloaded wrist geometry has a sampled **PASS**, with overall review **PARTIAL**. Hip and knee appearance concerns and human review remain open. Repeated selector use retains GPU allocations. |
| High-bar squat | **PENDING** research and **NOT VERIFIED** playback. The packet identifies upper-trapezius support and bilateral grip work. A rights-cleared take and validated lower-body parent remain outstanding. |
| Public readiness | **BLOCKED**. No human anatomy, movement-instruction or redistribution approval was established. The checked artifacts are local diagnostics. |

### Checkpoint audit

All 13 runner path maps match the Git commits. Cycles 007 and 012 timed out
in the runner and kept source checkpoints. The local exports below were
decoded at the five matched phases. Review-only checkpoints reused their
existing geometry. [Commit maps and decoded exports](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/checkpoint-glb-readbacks.json)

| Cycle and commit | Distinct change and verified boundary |
| --- | --- |
| 001 `f0adea7` | Localized right index support on the older curl. Three index faces now qualify at peak. The middle has zero qualifying faces. |
| 002 `ecda61e` | Registered skin, finger-specific seating and new shaft pose give six contact patches on the held and short-arc fixtures. |
| 003 `b793a7d` | Full synthetic lift and return with coupled digit tracks. Six patches persist through peak while 108 proper elbow-incident pairs fail. |
| 004 `9bb5bd8` | Standalone Studio diagnostic ZIP picker. Kept the carry entry and its source fingerprints. |
| 005 `ec22fcb` | Bilateral neutral holds and the four-row cross-hand weight repair in the derivative. Loaded stride stays blocked. |
| 006 `b21c519` | Shoulder bind transition reduces the edge stretch. Added collar fold fails the existing guard and elbow crossings persist. |
| 007 `99f18b5` | Rigid tool targets and a second collar shape clear sampled shoulder fold. The same 108 peak elbow-incident pairs remain. |
| 008 `1e124b6` | Bent elbow material reference clears crossings and restores edge length. The peak added fold is 104.386°, above 10°. |
| 009 `1a78467` | Evidence-library link and isolated read-only archive session. No new curl skin or motion. |
| 010 `68cf194` | Frozen bilateral grip checks at 0.413 and 1.383 s. Loaded hip and knee remain outside strain limits. The elbow transition probe stays experimental. |
| 011 `d1a4fe0` | Coupled fold bake passes the sampled guard. The inner pocket and bulky outer elbow remain visible. |
| 012 `5a4ff3d` | Four bilateral palm targets and nine-sample rolls. Curl profile draws the elbow section inward while the right roll still enters the tool head. |
| 013 `c2d761f` | An 8° shoulder adjustment moves the lowered arm inward. The guarded shoulder transition, fixed standing hold and revised recording preserve the mounted grip and visible peak contour limitation. |

### Exported skin, grip and matched views

Decoded the rejected curl and final GLB at **0, 0.5, 1.0, 1.5 and 2.0 s**.
The old index and middle miss the finite shaft by **38.395 and 46.598 mm**
with zero qualifying faces. Their witnesses are body/shaft face
`13311/0` and `14187/69`. The final index is **0.074–0.177 mm** and the
middle **0.093–0.277 mm**. The six shared connected face counts are
**100/41/16/9/14/11** in palm, thumb, index, middle, ring, little order.
The measured palm gap is **0.800 mm**, thumb **0.243–0.274 mm**, ring
**0.492–0.496 mm** and little **0.626–0.735 mm**. Contact requires three
welded edge-connected faces with all four samples within **2 mm** for
digits or **5 mm** for palm/thumb, axially on the exposed shaft and
opposed to the original wall triangle normal. Every primary face list
matches the sealed report. The additional 384 deformation times also
retain all six patches, as do five more distinct video holdout times.
[Decoded face samples and transforms](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/curl-glb-readback.json)

Across the final 157 full checks, the heads clear by **1.019/0.500 mm**,
the tool stays on `wrist.R` and the 15°–126° elbow arc retains its exact
GLB loop boundary. The wrist-local rotation is unchanged. All 18,945 leg
and foot skin rows in the independent mask stay fixed. The maximum
adjacent arm joint-length change is **0.054 µm**. A separate 13-phase
and video-frame check found no proper hand or distal-arm intersections
or tool-solid entry. The thumb-web and wrist edge minimum in those
checks is **0.577×**. The full sampled shoulder spans **0.579–1.881×**
with **8.214°** maximum added fold. The minimum elbow-support edge is
**0.533×**, and the largest added elbow fold is **8.274°**. Both regions
clear the original **0.5–2.0×** edge, **0.1×** area and **10°** added-fold
guards on the designated samples. The full right-tool lateral span
along the torso axis falls from **176.997 to 94.453 mm**. The original
rig, wrist seat, rest attributes, textures and 63 preceding morph
targets are preserved. [Fresh geometry](../../../outputs/hand-capabilities/curl-path-evening-013-independent/geometry.json)

The index and middle visibly wrap in the palm and far oblique views.
There is no visible crossed digit or displaced arm. The dumbbell head
hides part of the thumb and web from the wrist and near-oblique cameras.
The far oblique shows the thumb-side opening and a thin wrist shading
line. The sampled web has no visible tear in the inspected views.
The flexed elbow still has a deep inner pocket, ridge and rounded outer
overhang at both widths. The rejected curl has a shallower peak. The
Cycle 012 export supplies a matched peak angle. The wide cameras keep
both heads in frame. At 320 px the watermark overlaps the feet in some
full-body views, so the 960 px frames and decoded leg rows are the foot
check. The unloaded wrist reference has relaxed separation and an
unobstructed web, with its own faint boundary line. It supplies a useful
unloaded skin control for the visible wrist, with grip load outside its scope.
[Accepted unloaded wrist at 960](../../../outputs/realistic-athlete/wrist-distal-cycle011/comparison/saved/standing-R-wrist-close-960.png) · [320](../../../outputs/realistic-athlete/wrist-distal-cycle011/comparison/saved/bottom-R-palm-close-320.png)

| View | 960 px | 320 px |
| --- | --- | --- |
| Rejected and final palm and wrist, all five phases | [960 captures](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/hand-phases-960.png) | [320 captures](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/hand-phases-320.png) |
| Final front, profile and oblique, all five phases | [960 captures](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/body-phases-960.png) | [320 captures](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/body-phases-320.png) |
| Peak far oblique of fingers and wrist | [960 capture](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/close-curl-path-evening-013-review/after-1000ms-far-oblique-960.png) | [320 capture](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/close-curl-path-evening-013-review/after-1000ms-far-oblique-320.png) |
| Rejected, prior and final elbow | [960 captures](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/peak-elbow-960.png) | [320 captures](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/peak-elbow-320.png) |
| Studio package reopened | [960 page](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/curl-picker/reopened-960.png) | [320 page](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/curl-picker/reopened-320.png) |

The image sets derive from 174 freshly rendered matched captures and
90 additional dorsal and near/far oblique close-ups. The montage labels
identify the source viewport. [Matched camera and image hashes](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/matched-curl-path-evening-013-review/browser.json) · [Additional angles](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/close-curl-path-evening-013-review/browser.json)

### Held angles, carry and squat

The four held right/left neutral and palm-forward tool orientations
span about **87°** per side around the forearm. The calibrated local
wrist stays neutral. All four holds and both off-grid bilateral carry
stations preserve six named patches per hand, index/middle gaps of
**0.074/0.277 mm**, minimum hand edge **0.578×**, no solid entry and a
nearest head gap of about **0.500 mm**. In the two nine-pose rolls, the
frozen pad fields retain six patches. At the right middle angles the
head enters **12** body faces at 0.5 and 1.5 s. The left roll clears the
tool on the nine samples, with proximal deformation still blocked.
The existing 4° arm-swing probe clears sampled head entry and leaves
shoulder edges of **0.453× right / 0.446× left** and folds over **26°**.
Independent loaded wrist flexion, extension, pronation, approach,
release and forces are **NOT VERIFIED**. The Handhold closure/friction
model supplies an assumed-force diagnostic only.
The static wrist keeps a faint shading line, and the left neutral side
view is largely obscured by the head. The opposite oblique gives a
usable view of the seated digits. [Held and gait GLB readback](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/static-and-carry-glb-readback.json) · [Roll face checks](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/checkpoint-glb-readbacks.json) · [Right palm-forward at 960](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/capture/right-supinated-0ms-three-960.png) · [Left neutral at 320](../../../outputs/hand-capabilities/grip-adapter-orientation-evening-012-verified/capture/left-neutral-0ms-side-320.png)

The actual saved carry strides still fail hip and knee on **201/201**
poses. Hip edge `17480–69822` falls to **0.050707×** at 1.384 s and
knee edge `49685–61306` to **0.185120×** at 0.400 s. Up to six hip and
five knee faces collapse. The ankle screen fails 23 poses. The browser
keeps both the saved archive contact and overall engineering **BLOCKED**.
[Saved carry browser](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/saved-carry/journey.json) · [Front clip](../../../outputs/animation-recipes/carry-morning-verify/front.mp4) · [Side clip](../../../outputs/animation-recipes/carry-morning-verify/side.mp4)

The canonical air-squat appearance opens **Athlete skin** at 960 and
320 px even when the wrist candidate evidence is unavailable. Selecting
wrist support preserves the pose and camera, verifies its GLB, refuses
five missing-input probes and recovers. The saved and supported GLBs
were separately decoded at six squat phases. The selector labels the
supported preview **Engineering PARTIAL** with sampled wrist geometry
**PASS**. Both 3 s and 4 s cached Counterbalance builds pass the Studio
download and reopen journey. The squat's earlier hip and knee contours
remain visible at depth. [Canonical selector](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/wrist-selector-after.json) · [Air squat at 960](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/squat-960-three-2.000.png) · [Wrist support at 320](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/wrist-supported-320.png) · [Timed build journey](../../../work/squat-build-smoke/run-7HfFKy/report.json)

### Build, replay and evidence failures

| Check | Result |
| --- | --- |
| Prepared Python and Node | **PASS**, Python 3.13.7 **453/453** with the Cycle 013 ZIP bound and zero skips. The first run lacked the ZIP variables and skipped four cases. Node 22.19.0 **11/11**. A normal cold checkout is **NOT VERIFIED**. [Bound Python](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/python-bound.log) · [Node](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/node-prepared.log) |
| Rebuild and Khronos | **PASS** for **36/36** byte-identical build artifacts and byte-identical MP4. The fresh build and sealer each return **2** for the blocked exercise. The seven distinct curl, carry and unloaded-wrist GLBs validated with zero errors and one inherited non-root skin warning each. [Build byte checks](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/rebuild-comparison.json) · [Khronos reports](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/khronos/) |
| Actual export consumer parity | **PASS** at one static and nine moving poses. Blender 4.5.11 and Chromium 145.0.7632.6 were within **1.832 and 0.271 µm**, respectively, of decoded geometry under the **10 µm** guard. [Blender](../../../outputs/hand-capabilities/curl-path-evening-013-independent/blender-parity.json) · [Chromium](../../../outputs/hand-capabilities/curl-path-evening-013-independent/capture/browser.json) |
| Full playback | **PASS**. FFmpeg decoded **48 at 24 fps**, 47 distinct frames and equal endpoints. Studio presented all **48** frames on each of two complete observed loops per width, with zero observed GLB/media clock difference. Blender evaluated the 48 presentation times plus the 2.000 s seal, with a maximum skin error of **3.627 µm**. Each of the two reopen journeys checked ten frames and kept the engineering veto. [Decoded frame hashes](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/curl-decoded.framemd5) · [Browser loops](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/studio-runtime.json) · [Native full loop](../../../outputs/hand-capabilities/curl-path-evening-013-independent-native-loop/blender-parity.json) · [Isolated reopen](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/curl-portable/journey.json) |
| Studio curl authoring | **BLOCKED**. The user journey selects a previously sealed ZIP and its SHA-256. Both widths reopen it and reject the build request. The curl producer is the offline CLI diagnostic. [Picker journey and six refused requests](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/curl-picker/journey.json) · [Build refusal](../../../studio/serve.py#L173) |

The checked 27-member curl ZIP is
`5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf`.
The downloaded and repacked original equal the supplied bytes. The new
run uses its own path-bearing recipe and seals at
`7a2fcf6e3e73c578cb16d5a010cfc4d60c0dbec8d9f8ad728c302e09e8ad5603`.
The reproduced GLB is
`b74993cdfb00195348b35122c0a225789e5f5ff3e74207adf8488d786e588dd7`
and the MP4
`b5910945f0084bb7ca753ab43a8383b47988e53ea021b98e2f25b0eb4cd395d9`.
[GLB](../../../outputs/hand-capabilities/curl-path-evening-013-review/wrist-mounted.glb) · [Full loop MP4](../../../outputs/hand-capabilities/curl-path-evening-013-review/quick-peek.mp4) · [Manifest](../../../outputs/hand-capabilities/curl-path-evening-013-review/manifest.json) · [Trusted ZIP](../../../outputs/hand-capabilities/curl-path-evening-013-review/review.zip)

1. **FAIL for semantic evidence in a newly fingerprinted archive.** An
   earlier real Cycle 012 MP4 still opens if all dependent receipts are
   rehashed and the new outer SHA is supplied. The authentic fingerprint
   refuses the edited ZIP, and an ordinary older MP4 substitution with
   unchanged nested receipts also fails. A second control removes the
   0.5 s index patch's 18 faces and sets its record to failed while the
   aggregate remains PASS. The receiver still reports six pads PASS.
   It also accepts a 156-row archive missing an off-grid pose. All three
   accepted controls retain **Engineering BLOCKED**. Rehashed promotion
   to engineering PASS was refused. The authentic ZIP retains the
   independently decoded geometry and fresh pixel evidence.
   [Synthetic tests and outcomes](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/archive-controls.json) · [Receiver gates](../../../studio/curl_review.py#L320)
2. **FAIL for evidence directory reuse.** A deliberately failed picker
   rerun in a disposable directory replaced its seeded PASS receipt
   with NOT VERIFIED. The smoke harness uses fixed screenshot filenames
   and writes `journey.json` on exit. The final review used fresh capture
   destinations. [Original scratch receipt](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/simulated-existing-receipt.json) · [Overwritten scratch receipt](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/overwrite-control/journey.json)
3. **FAIL for bounded allocation during repeated wrist selection.** Four
   wrist/skin round trips at each width added 21 buffers, nine textures
   and six vertex arrays between the first and fourth returns to skin,
   with zero corresponding explicit deletes. The inherited selector
   reloads the measured scene and the viewer detaches it. Curl invalid
   reopen released all nine object URLs, 161 buffers and ten vertex
   arrays measured on the successful open. The source also leaves a
   cleanup gap if browser close rejects before the smoke harness stops
   its server. The review-owned listeners exited in this run.
   [Runtime allocation counts](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/studio-runtime.json) · [Scene replacement](../../../studio/viewer.js#L150)

The Studio README still identifies the old numerical proximal-fold
failure as the latest blocker. The Cycle 013 veto follows the observed
peak contour and pending human gates even though the sampled fold limit
passes. [README](../../../studio/README.md#L247)

### Source rights and preservation

The exact curl, carry and unloaded-wrist ZIP member names, SHA-256s and
sizes verify. The curl embeds the pinned MPFB core skin and catalog
dumbbell and retains its component notices, including Handhold MIT at
`270b74ee4d5c64f8e7d7ac19aea760115d3aba59`. The final embedded skin image
bytes match its rig source. Carry includes the pinned CC0 Mesh2Motion
pack and uses `Walk` in a project retarget. The curl motion is authored
synthetically. The restricted/reference-only exercise media is absent
from the three inspected packages. [ZIP inventory](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/archive-inventory.json) · [MPFB core assets](https://static.makehumancommunity.org/about/license.html) · [Handhold MIT](https://github.com/Ozbrett/handhold/blob/270b74ee4d5c64f8e7d7ac19aea760115d3aba59/LICENSE) · [Mesh2Motion asset license](https://github.com/Mesh2Motion/mesh2motion-assets/blob/main/LICENSE)

The standing curl packet provides text for the intended variation. The
local supported wrist-curl frames obscure the distal shaft boundary and
supply no matched standing elbow, tool trajectory or performer grant.
The high-bar study documents participation consent and publishes its
paper under CC BY. A Studio-specific performer and motion grant remains
unestablished. [Standing curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) · [MedBridge exercise sheet](https://upswinghealth.com/wp-content/uploads/2020/09/Elbow-Strain.pdf) · [High-bar packet](../../../reference-library/packets/high-bar-barbell-back-squat.md) · [High-bar study](https://pmc.ncbi.nlm.nih.gov/articles/PMC7739732/)

The isolated archive session stays on loopback. The normal Studio server
blocks the tested Git and private `work/` reference paths. An existing
LibHand-derived output responds to a direct request on the normal
loopback server. This predates the reviewed checkpoints and is outside
the three checked archives. Public exposure was not observed. Keep this
distinction in any future change to the asset-serving boundary.
[Local HTTP checks](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/studio-runtime.json) · [Rights ledger](../../HAND_INTERACTION_LICENSES.md)

All six current owner files match their actual run backups and both
pre-run hash lists. All **45** historic paths and both pre-verified
immutable copies match. Both original `outputs/realistic-athlete/v1`
paths, `athlete.glb` and `provenance.json`, read and match in this Windows
session. The previously documented cross-session **ACCESS DENIED** remains
unresolved outside this session. The prepared checks used the canonical
paths. ACLs and original source GLBs were preserved. A transient Chromium
GPU `debug.log` was moved into the audit folder with its original SHA-256
`5e008148057b1f5322d97e632fa50059c21d9394353758dcb880b15567d807b3`.
The root log inventory is empty after preservation and the index is
empty. The local remote refs and the related app's read-only HEAD and
status digest match their review-start values. No remote branch was found
for this run. Six already-running cycle listeners remain on loopback
under the earlier timed review jobs. [Initial custody](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/custody-start.json) · [Final custody](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/custody-final.json) · [Preserved GPU log](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/root-debug-gpu-060426.log)

### Reproduce and continue

The clean prepared runs use installed dependencies, the pinned build
inputs and a dedicated scratch folder. Use a fresh output name and new
evidence directories. The [Cycle 013 commands](SOL-MAX-HAND-SYSTEM-CYCLE-013.md#reproduction)
rebuild, validate, record and seal the diagnostic. For independent
readback use [geometry_readback.py](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/geometry_readback.py)
with `curl`, `static` or `wrist`, then
[checkpoint_readback.py](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/checkpoint_readback.py).
[Archive controls](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/archive_controls.py)
operate in memory. [Studio runtime](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/studio_runtime.mjs)
replays the loops, exercises the canonical wrist selector and tracks
resource allocation. [Native loop expectations](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/native_loop_expectations.py)
prepares the full presentation grid for the same Blender validator. The bound Python suite uses `FMS_CURL_REVIEW_ZIP`
and `FMS_CURL_REVIEW_SHA256` with the trusted archive above.

Start the next run at the checked Cycle 013 bytes. Close the receiver's
false PASS paths first. Require the authored sample set and validate
individual pad and solid-clearance records against the aggregated
verdict. Bind presented pixels to the verified GLB and camera with a
trusted render or independent replay, and retain the three new negative
controls. For the motion task, obtain a rights-cleared matched standing
front/side take with a usable peak elbow view. Isolate the inner pocket
and outer contour with all six seated pads, wrist mount, foot rows and
shortened path pinned. Keep carry gated on the hip and knee before gait,
and high-bar gated on its separate support and source evidence. Continuous
intersample collision, unsupported loaded wrist bends, real forces,
human anatomy, technique and redistribution remain open.

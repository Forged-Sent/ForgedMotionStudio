# Astra 6.3 · Graphite athlete and branded apparel

**Cycle 001 · 13 Dec 2026 · FMS-07 · PARTIAL.** Local branch `codex/astra63-apparel-20261212-233500`, starting at `fda1d3ceb86b925d0ef5a56ec51143422466a039`. Source and evidence are in the working tree. Human appearance, movement, anatomy, final print artwork and public use remain pending.

## Review the actual squat

Open [Exercise Studio with the athlete preview](http://127.0.0.1:8765/studio/exercise_studio.html?athlete#air-squat) on the prepared machine. The [loopback check](../../../work/overnight/astra63-apparel-20261212/cycle-001/local-url.json) matched HTML, JS, manifest and model. The preview opens on **Clothed grayscale athlete**. Play, drag the clock or change camera. Choose **Graphite · technical skin** or **Wrist support · previous skin** for direct comparison. Without the URL flag, expand **Athlete preview** under Air squat. Missing or mismatched apparel leaves an explicit technical fallback. Generated ZIPs, recording clocks, other arm paths and exercise permissions are unchanged.

[Quick Peek](../../../work/overnight/astra63-apparel-20261212/cycle-001/Quick-Peek.mp4) shows synchronized three-quarter and rear canvas frames. [FFprobe](../../../work/overnight/astra63-apparel-20261212/cycle-001/Quick-Peek.json) decoded 96 frames at 24 fps, 1920 × 960, 4.000 s. SHA-256 `5f265da0f42a30ba17be6ffb3e8e980c9b7e9006bfcbe6a8aa3e6c8547e0d23c`. The source clock was sampled to the nearest millisecond. [Desktop panel](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/panel-960.png) · [Narrow panel](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/panel-320.png)

| View | Previous | Graphite | Dressed |
| --- | --- | --- | --- |
| Front at 0 s | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/before-front-0-960.png) | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/gray-front-0-960.png) | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/clothed-front-0-960.png) |
| Rear at 0 s | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/before-rear-0-960.png) | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/gray-rear-0-960.png) | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/clothed-rear-0-960.png) |
| Side at depth | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/before-side-2-960.png) | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/gray-side-2-960.png) | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/clothed-side-2-960.png) |
| Left wrist on descent | [320](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/before-left-1.25-320.png) | [320](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/gray-left-1.25-320.png) | [320](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/clothed-left-1.25-320.png) |
| Right wrist at depth | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/before-right-2-960.png) | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/gray-right-2-960.png) | [960](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/clothed-right-2-960.png) |

**Independent visual inspection · PARTIAL.** A separate reviewer checked the actual GLB, texture pixels, matched hands and both widths. The orange badge is on the anatomical left. The cream/orange back cross and FORGED & SENT read upright, softer at 320. Relaxed finger spread, thumb spacing and wrist contours remain recognizable. Nail contrast is subtler. The other hand can overlap in projection. The shirt hem flares at depth, the collar and cuffs are angular, the seat is tight and black fabric loses detail in shadow. Feet remain bare for support review. No gross spikes or open seams were evident in inspected frames. See the [bottom](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/clothed-three-2-960.png), [rise](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/clothed-rear-2.75-320.png) and the pixel exceptions below.

The [live page at port 8765](../../../work/overnight/astra63-apparel-20261212/cycle-001/local-app.png) also survived three close and reopen cycles. [Playback](../../../work/overnight/astra63-apparel-20261212/cycle-001/local-playback.json) recorded 242 browser animation callbacks through one full loop, wrapping from 3.9940 s to 0.0107 s with no page errors. These callbacks are separate from the fixed-rate Quick Peek frames.

## Custody and changes

- The timed Counterbalance GLB `1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf` and normalized squat `9a765bff2ceccef48b7f616ba58b560fa27f11c09482f4f42f2b09a444ec9ca7` feed athlete v1, relaxed Cycle 006 and [distal wrist Cycle 011](../../../outputs/realistic-athlete/wrist-distal-cycle011/review.json). The last is the exact parent `60d61320385ce28406a7e4e3f7f290b3607e5c263d16b93d107482d1aa69f07c`. Its engineering status remains PARTIAL.
- [Graphite v1](../../../outputs/realistic-athlete/graphite-v1/graphite.glb) · [manifest](../../../outputs/realistic-athlete/graphite-v1/provenance.json) · `f32405d1fdfcfea2a80015f0e34ba4b38667914a4bd1e1953edc792116cdd52d`. The [builder](../../../studio/athlete_graphite.py) verifies the pinned receipt and every referenced file, keeps the entire 8,414,336-byte BIN and appends a 1024² luma albedo. All RGB channels match at every texel. The original albedo, muscle colors, roughness G 97–172 and metallic B 0 remain intact. No body geometry or identity parameters changed.
- [Apparel v1](../../../outputs/realistic-athlete/apparel-v1/apparel.glb) · [manifest](../../../outputs/realistic-athlete/apparel-v1/provenance.json) · `d0c70e45703649954195cbbd124a20a69f7c371a8e90c6d612effad5bbcfa669`. All 8,894,576 graphite BIN bytes, 70,325 body vertices, 439 accessors, 166 nodes, 163 joints and 489 tracks survive. The [cut and fit](../../../studio/athlete_garments.py) welds the bind surface, clips and interpolates hem edges and transfers four normalized influences. The [export](../../../studio/athlete_apparel.py) adds two real skinned meshes, 13,930 tee triangles with four openings and 6,557 shorts triangles with three. Each has six garment-only corrective shapes and one additional weights channel. No body mask. The [fresh repeat](../../../outputs/realistic-athlete/apparel-repeat-v1/provenance.json) matched both model and manifest hashes.
- [Notices](../../../outputs/realistic-athlete/apparel-v1/ATTRIBUTION.md) preserve MPFB 2.0.16 CC0 assets, GPL authoring code and the MIT project, synthetic motion and Three.js notices. The [chest](../../../work/overnight/astra63-apparel-20261212/source-art/chest.png) and [back](../../../work/overnight/astra63-apparel-20261212/source-art/back.png) are user-contributed, owner-reserved mockup derivatives. Both input hashes are pinned. The 2048 × 1024 fabric atlas SHA-256 is `0e4501961db5bd5aac660b263be47794321a8483cb5ae3d54a8b150faa2da85f`. Independent decoding matched both composites exactly, with the 160 × 156 back resized to 384 × 374. Dark fragments and imperfect transparency remain. **ART-QUALITY PARTIAL.** No new third-party assets. No redistribution of the graphics or dressed GLBs.

## Measured gates

| Gate | Result |
| --- | --- |
| [Graphite Khronos](../../../work/overnight/astra63-apparel-20261212/cycle-001/graphite.glb.gltf.json) and [dressed Khronos](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1.glb.gltf.json) | PASS with 2.0.0-dev.3.10. Zero errors and one inherited NODE_SKINNED_MESH_NON_ROOT warning each. The unused garment joint slots flagged in fit10 were zeroed in v1. |
| [Blender graphite](../../../work/overnight/astra63-apparel-20261212/cycle-001/graphite-native.json) and [dressed](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-native.json) | PASS for positions in 4.5.11 LTS, build 4db51e9d1e1e. Graphite maximum 1.902 µm over eight poses. Dressed maximum 2.522 µm over 361 poses at 1/90 s including endpoints. All three meshes closed at zero positional error. |
| [Browser readback](../../../work/overnight/astra63-apparel-20261212/cycle-001/coverage/parity.json) | PASS for all three surfaces at 15 times. Maximum 0.284 µm on Three.js r170 in Chromium 145.0.7632.6. |
| [Studio journey](../../../work/overnight/astra63-apparel-20261212/cycle-001/v1-studio/journey.json) | PASS for 180 stills and 192 video frames, six camera presets and matching joint and camera snapshots at 0, 1.25, 2, 2.75 and 4 s. All 12 dressed start/end pairs matched exactly. One gray rear 960 pair differed by one level at two pixels. Four returns per width held 48 buffers, 11 textures and 7 VAOs. Delayed decode teardown left zero tracked objects. The one-byte change was rejected. Missing apparel required deliberate fallback. No driver memory claim. |
| [Python](../../../work/overnight/astra63-apparel-20261212/cycle-001/python-final.log) and [Node](../../../work/overnight/astra63-apparel-20261212/cycle-001/node-final.log) | PASS, 517 and 33 tests respectively on Python 3.13.7 and Node 22.19.0. |
| [Existing skin and wrist preview](../../../work/overnight/astra63-apparel-20261212/cycle-001/legacy-wrist/journey.json) | PASS, 24 resource checks at each of 960 and 320 px, including recovery and teardown. Reproduce with `node studio/appearance_resources_smoke.mjs "$d/legacy-wrist"` using a fresh evidence folder. |

**Fit PARTIAL.** The [first unmasked fit](../../../work/overnight/astra63-apparel-20261212/cycle-001/fit01b-fit.log) had 240 tee/body and 765 shorts/body triangle pairs at depth. [Fit07](../../../work/overnight/astra63-apparel-20261212/cycle-001/fit07-native.json) exposed early thigh contact, [fit09](../../../work/overnight/astra63-apparel-20261212/cycle-001/fit09-native.json) exposed chest folds. The final native sweep found zero BVH overlaps between either garment and the body, between garments, or among nonadjacent triangles within each garment. Self checks exclude faces sharing a welded vertex. This cannot certify continuous clearance, containment, adjacent folds or coplanar faces. Nearest vertex-to-body distances ranged from 0.021 to 32.11 mm for the tee and 0.786 to 36.45 mm for shorts. Maximum clearance changes from standing were 2.014 mm at the collar, 0.172 mm at the sleeves, 7.313 mm at the shirt hem, 1.210 mm at the waistband and 3.260 mm at the leg hems.

**Coverage remains open.** Of the 120 mm outward face-normal rays, 10,684 of 1,716,194 torso and 75,130 of 594,928 hip rays missed both garments. These are directional tests on a folding body. The separate [visible-pixel test](../../../work/overnight/astra63-apparel-20261212/cycle-001/coverage/journey.json) compared exposed controls with the actual cloth depth buffer across 15 poses, eight azimuths and both sizes. Bind mask `|x| < 0.162 m`, height 0.78–1.39 m, split at 1.05 m. Zero torso pixels and two lower-band pixels remained, both at 2 s and 960 px. [Ray traces](../../../work/overnight/astra63-apparel-20261212/cycle-001/pixel-rays.json) hit body faces 48631 at front (476,655) and 48525 at 45° (502,626). The oblique patch also appears at higher resolution. The original hip and knee deformations remain.

**Loaded transfer BLOCKED.** [Isolated transfer](../../../work/overnight/astra63-apparel-20261212/cycle-001/transfer.py) copied the same bind garments without squat-specific shape tracks onto the original [curl](../../../outputs/realistic-athlete/apparel-transfer-curl-v1/diagnostic.json) and [carry](../../../outputs/realistic-athlete/apparel-transfer-carry-v1/diagnostic.json). Both retained their source geometry, equipment and animation with zero validator errors. [Chromium](../../../work/overnight/astra63-apparel-20261212/cycle-001/transfer-browser/journey.json) matched joint and dumbbell positions at 17 times each at both widths. Native BVH found up to [232 tee/body pairs on curl](../../../work/overnight/astra63-apparel-20261212/cycle-001/curl-native.json) and [380 tee/body and 34 shorts/body pairs on carry](../../../work/overnight/astra63-apparel-20261212/cycle-001/carry-native.json). No sampled prop/cloth overlaps. [Curl peak](../../../work/overnight/astra63-apparel-20261212/cycle-001/transfer-browser/curl-three-0.5-960.png) still has the elbow pocket and bulge concern. [Carry stride](../../../work/overnight/astra63-apparel-20261212/cycle-001/transfer-browser/carry-three-0.25-960.png) retains the grip and loaded gait blockers. Curl rights remain pending. Neither transfer is selectable.

## Reproduce locally

The commands assume the review inputs, private artwork and local tools described above. On this checkout verify the existing graphite artifact. A prepared checkout without graphite must first run `python studio/athlete_graphite.py`. Use `apparel-v1` only on a fresh checkout without that output. Repeats require a fresh revision. Generated files remain ignored.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$d = (New-Item -ItemType Directory "work/overnight/apparel-check-$([guid]::NewGuid())").FullName
$env:FMS_EVIDENCE_ROOT = $d
$env:CHROME_LOG_FILE = "$d/chromium.log"
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path outputs/hand-capabilities/curl-path-evening-013-review/review.zip).Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python studio/athlete_graphite.py --verify
python studio/athlete_apparel.py "apparel-$([guid]::NewGuid())"
$m = 'outputs/realistic-athlete/apparel-v1/apparel.glb'
Copy-Item -LiteralPath $m -Destination "$d/review.glb"
node studio/validate_gltf.mjs "$d/review.glb"
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup --python-exit-code 1 --python studio/athlete_apparel_native.py -- $m "$d/native.json" 360
node studio/athlete_preview_smoke.mjs "$d/studio" --loop
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
python studio/serve.py --port 8765
~~~

Additional local evidence scripts are [pixel capture](../../../work/overnight/astra63-apparel-20261212/cycle-001/pixels.mjs), [position comparison](../../../work/overnight/astra63-apparel-20261212/cycle-001/compare.py), [transfer import](../../../work/overnight/astra63-apparel-20261212/cycle-001/transfer_native.py) and [transfer views](../../../work/overnight/astra63-apparel-20261212/cycle-001/transfer_browser.mjs). No original GLB or owner file was edited. No commit, push or publication.

## Next

1. Trace the two depth witnesses through the leg openings. Adjust the inside hem or add a fitted, skinned gusset and repeat the unmasked checks and the higher-resolution pixel controls.
2. Soften the flared hem and rigid collar, check fold motion and prevent tangling where the underarm gap is only tens of micrometres.
3. Test separate loaded arm and gait corrections on the isolated transfers. Keep the existing exercise gates and obtain owner review before changing defaults or sharing artwork.

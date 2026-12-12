# Exercise Studio camera, hand and package checks

12 December 2026 · Cycle 004 · **PASS** for the two local authoring journeys. **PARTIAL** for broader exercise authoring.

Start `python studio/serve.py --port 8765` from the repository. Follow **Exercise Studio** in the [local library](http://127.0.0.1:8765/studio/). Choose a variation and settings, then **Generate review**. Use the side and front recordings, inspect each hand in 3D, then download the ZIP and save its checksum. [Reopen instructions](../../../studio/README.md#exercise-studio) cover the bookmark and separate checksum options.

## What changed

The runner checkpoint was `c1746c1852f4e2ad176a38d296427637c938e6af` on `codex/astra63-multi-exercise-20261212-055646`, descended from `a46f02b`. Cycle 003 already had a [passing camera journey](../../../work/overnight/astra63-multi-exercise-20261212/cycle-003-6d6jht06/studio/journey.json) and [initial export checks](../../../work/overnight/astra63-multi-exercise-20261212/cycle-003-6d6jht06/first-checks/results.json). Its [interrupted repeat](../../../work/overnight/astra63-multi-exercise-20261212/cycle-003-6d6jht06/verified.log) remains **NOT VERIFIED**. The following results use fresh cycle 004 folders. Local evidence links require the ignored workspace files.

- [3D preview](../../../studio/exercise_preview.js) tracks the selected real MPFB knuckle through motion and loop boundaries. The orbit moves with it. Full body resets the camera. Switching recordings preserves frame, playback and the 3D view. A saved [review link](../../../studio/exercise_recording.js) can restore a hand preset, camera and frame. Free orbit adjustments are session-only.
- [Studio](../../../studio/exercise_studio.js) adds a separate SHA-256 download and single-line local file input alongside manual entry. A saved link locks its expected digest. A checksum identifies bytes. Establish the source of an unfamiliar digest independently.
- The [shared receiver](../../../studio/exercise_variations.py) now checks the exact native sample set, browser comparison counts, aggregate errors, camera clock and quality, then matches the measured geometry, parity and recordings to the four qualified squat studies. An unfamiliar renderer or encoder result stays **NOT VERIFIED** until independently qualified. The older dedicated timed archive reader retains its previous scope.
- [Journey verification](../../../studio/exercise_journey_check.py) reconstructs each isolated delivery, compares the actual browser downloads and SHA files, reads wrists and camera targets from the GLB, validates a separate copy with Khronos and decodes both MP4s. It requires the complete two-width matrix and publishes into a fresh folder without replacing evidence. No original model, motion, recording, rig, grip or generator changed.

## Browser and export evidence

[Combined browser run](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/journey.json) · [Independent readback with complete SHA-256 and frame hashes](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/readback-final/readback.json) · [Progress](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/squat-960-progress-960.png) · [Narrow entry](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/studio-320.png)

| Width | Exercise and clock | Isolated run | Recorded views | Decoded frames |
| --- | --- | --- | --- | --- |
| 960 | Counterbalance 3 s | `6ff8ffddd00b483fa3cce2faeff1fc57` | [Side](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/squat-960.mp4) · [Front](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/squat-960-front.mp4) | 180 |
| 960 | Two-dumbbell carry 1.6 s | `05e027a5774e4075b045da4652af791d` | [Side](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/carry-960.mp4) · [Front](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/carry-960-front.mp4) | 80 |
| 320 | Low arm 4 s | `cb201ea4c8554a3ba2bcb4bfd53382ea` | [Side](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/squat-320.mp4) · [Front](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/squat-320-front.mp4) | 240 |
| 320 | Two-dumbbell carry 2 s | `bc2702a661d14e7794a156eeb63b7d64` | [Side](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/carry-320.mp4) · [Front](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/carry-320-front.mp4) | 100 |
| 960 | [Low arm 3 s](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/low/journey.json) | `28abb5a396f4485fbc0dfa2d87a4fe5f` | [Additional readback](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/low-readback/single.json) | 180 |
| 320 | [Counterbalance 4 s](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/counter/journey.json) | `aeb32ae09fc74a50ab205307acc45942` | [Additional readback](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/counter-readback/single.json) | 240 |

The first four builds started from the same library entry. Each showed stage progress, blocked double submission, returned to one run after refresh, played 3D and MP4 and downloaded GLB, poster, both MP4s, ZIPs and checksums. A squat ZIP holds one camera. Both carry downloads identify the same two-camera package. The browser compared first, middle and final frames, reopened the saved files and restored the bookmarked view. See [desktop preview](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/squat-960-preview-960.png), [narrow reopen](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/carry-320-reopened-320.png) and [restored hand](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/carry-320-linked.png). These are Chromium viewports. Physical phones remain untested.

The combined run began before tightening squat verification. The final receiver rechecked those files. Both additional builds used the stricter receiver throughout. Across six builds and 12 MP4s, 1,020 decoded frames passed the length and clock checks. Blender error was at most 2.011 µm, browser error 0.330 µm and sampled hand error 0.083 µm under the existing 10 µm limit. The combined run's sampled reopen delta was zero. All six GLBs had zero errors and one existing `NODE_SKINNED_MESH_NON_ROOT` warning each. Browser frame checks sample presentation. FFmpeg hashes every decoded frame separately.

## Human-visible findings and limits

[Skin](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/wrist/skin-960.png) · [Wrist support](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/wrist/wrist-960.png) · [Narrow skin](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/wrist/skin-320.png) · [Narrow support](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/wrist/wrist-320.png) · [Squat hand](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/squat-960-linked.png) · [Carry left](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/carry-960-left.png) · [Carry right](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/carry-960-right.png)

Supported fingers sit slightly higher and closer together. I saw no clear tear at this scale. The open squat fingers remain separated, with the far hand partly overlapping at an oblique angle. At 0.800 s in the 1.6 s carry, the ring and little fingers curl while the index and middle fingers project past the handles. The [201-sample geometry report](../../../outputs/animation-recipes/carry-05e027a5774e4075b045da4652af791d/geometry.json) gives approximately 38.4 and 46.6 mm lower bounds on the respective unreached gaps. Bilateral grip, gait quality and hip/knee shape remain **BLOCKED**.

[Curl](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/curl-960.png) accepts the existing sealed diagnostic only. Peak inner elbow pocket and outer bulge still block generation. [High-bar](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/studio/pending-320.png) remains **PENDING** with no builder. Squat remains a technical preview. No movement, anatomy, redistribution or release approval follows from these tests.

## Controls and retained failures

Five reissued squat archives passed [before](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/squat-before.json) and failed [after](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/squat-after.json). The changes removed a native sample, contradicted a native maximum, emptied browser comparisons, zeroed PSNR or substituted a genuine same-duration Low arm MP4 for Counterbalance with updated hashes. The [isolated receiver](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/squat-verified/journey.json) rejected all five at both widths and reopened the untouched package. The [first isolation check](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/squat-rejections/journey.json) counted the library's normal demo requests. Starting at the receiver isolated the package traffic.

The first [readback attempt](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/readback.log) stopped on the whole-second carry. JavaScript serialized Python's `2.0` as `2`. The checker now accounts for that one browser representation while preserving strict archive comparisons. [Regression tests](../../../tests/test_exercise_journey_check.py) exercise this boundary.

[Final fault run](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/faults-final/journey.json) recorded 66 denials covering unsupported requests, stale results, camera swaps, malformed checksums and altered carry video with both old and new ZIP hashes. At each width the curl receiver denied the stale MP4, contradictory index evidence and missing pose, then accepted the genuine package. [Python](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/python-verified.log) passed 474 tests with the genuine curl fixture bound. [Node](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/node-final.log) passed 18, including failed capture and concurrent publication controls.

[Desktop downloads](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/replay-960/journey.json) and [narrow downloads](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/replay-320/journey.json) each ran at both widths in a fresh server session. Four squat/carry alternations used one canvas per viewport without page reload. Counts for buffers, textures, vertex arrays, programs and object URLs held at 11/6/3/3/6 for squat and 19/8/7/5/8 for carry. The decoder fault cleared links and all object URLs. A new import recovered. With Three.js unavailable, recorded frames still matched. [Eight wrist round trips per width](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/wrist/journey.json) held 11/8/3/3/1. These counts cover the exercised WebGL objects and URLs.

[Counterbalance front with desktop carry](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/replay-front/journey.json) and [Low arm front with narrow carry](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/replay-low-front/journey.json) also passed on the final receiver. The [cross-session comparison](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/matched-frames.json) matched all 144 sampled RGBA hashes across six builds, four package pairings, two widths, normal playback and recording-only fallback. It rejected a changed hash. Across 16 playback loops after an orbit drag, the maximum measured clock difference was 0.334 µs or less and the relative camera offset changed by less than 10⁻⁸ m. [Local comparison script](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/match_frames.py)

## Inputs and repeat commands

Python 3.13.7, Node 22.19.0, Playwright 1.58.2 with Chromium 145.0.7632.6, Three.js 0.170.0, Blender 4.5.11 LTS, glTF Validator 2.0.0-dev.3.10 and FFmpeg 2025-10-01-git-1a02412170-essentials. [Squat timing](../../../studio/squat_timing.py) pins both parent GLBs, normalized `squat-contact.json` and `squat-counterbalance.json` and the four timed exports. Carry reused the following inputs.

| Asset | SHA-256 |
| --- | --- |
| `outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb` | `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da` |
| `motions/cc0/mesh2motion/human-base-animations.glb` Walk | `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c` |
| `outputs/equipment-library/dumbbell.glb` twice | `eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d` |

Run from the repository with the prepared local fixtures. Use a new folder per run. The fault test reads the three retained curl controls in this workspace. The two extra recipe checks used [a local single-run driver](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/one_build.py) with `low low-readback` and `counter counter-readback` after the corresponding builds. The main verifier requires all four journeys.

```powershell
$b = 'work/overnight/astra63-multi-exercise-20261212'
$d = (New-Item -ItemType Directory -Path (Join-Path $b ([guid]::NewGuid().ToString('N')))).FullName
$env:FMS_EVIDENCE_ROOT = $d
$env:CHROME_LOG_FILE = "$d/chromium.log"
$env:OPENBLAS_NUM_THREADS = '1'
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip').Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
node studio/exercise_studio_smoke.mjs "$d/studio"
python studio/exercise_journey_check.py "$d/studio" "$d/readback-final"
node studio/exercise_studio_smoke.mjs "$d/low" 960 air-squat low-arm
node studio/exercise_studio_smoke.mjs "$d/counter" 320 air-squat counterbalance
node studio/exercise_faults_smoke.mjs "$d/faults-final" "$b/cycle-001-mxkf6l9i/curl-controls" "$d/studio/squat-960.zip" "$d/studio/carry-960.zip"
node studio/appearance_resources_smoke.mjs "$d/wrist"
foreach ($width in 960,320) {
    node studio/exercise_resources_smoke.mjs "$d/replay-$width" "$d/studio/squat-$width.zip" "$d/studio/carry-$width.zip" --saved-checksums
}
node studio/exercise_resources_smoke.mjs "$d/replay-front" "$d/counter/squat-320-front.zip" "$d/studio/carry-960.zip" --saved-checksums
node studio/exercise_resources_smoke.mjs "$d/replay-low-front" "$d/low/squat-960-front.zip" "$d/studio/carry-320.zip" --saved-checksums
```

## Remaining receiver gap

The [compatibility check](../../../work/overnight/astra63-multi-exercise-20261212/cycle-004-7c24210f/compatibility.json) passed all 14 distinct saved squat downloads from cycles 002 and 003 through both Python readers. The original timed reader's `squat_portable.browser_review` also accepted the five reissued controls. The shared Exercise Studio receiver denied all five. This comparison used the reader functions directly. Only the shared receiver has the new browser rejection evidence.

Use Exercise Studio for this stronger check. Next, move the common measured checks into the portable reader while testing the dedicated page, the standalone CLI and the historical packages. Preserve its standard-library-only import path. Further movement work needs the exact variation evidence and human review.

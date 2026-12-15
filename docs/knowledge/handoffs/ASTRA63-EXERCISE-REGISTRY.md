# Exercise Studio registry and browser verification

**FMS-07 · December 12, 2026 · Cycle 002.** Local authoring and review **PASS**
on the prepared Windows checkout. The three-generator roadmap is **PARTIAL**.
Human review and public use remain open. No animation or skin was edited.

The runner checkpointed Cycle 001 at `c02aa0f34956a25440fb538f49c773b5a3f5dcc9`
on `codex/astra63-multi-exercise-20261212-055646` after the reviewed
`a46f02b` baseline. Its first combined browser test ended during mobile carry
generation. This cycle kept that folder intact and produced fresh runs. All
evidence links into `work/` or `outputs/` point to ignored files on this machine.

## Try it

Run `python studio/serve.py --port 8765` at the repository root. From the
[Studio library](http://127.0.0.1:8765/studio/) open
[Exercise Studio](http://127.0.0.1:8765/studio/exercise_studio.html). Select
an arm path and rep duration or the two-dumbbell stride. Generate, play,
scrub and save the verified ZIP. Keep its SHA-256 separately. Reopen it
under the same exercise. **Return to last run** reconnects to the server
after a refresh or variation change. The tab remembers the request identity
and checksum. The worker and run IDs expire when the server stops.
[Operating instructions](../../../studio/README.md#exercise-studio)

## Code and evidence boundaries

- [Registry](../../../studio/exercise_variations.py) and [loopback routes](../../../studio/serve.py)
  expose the catalog and exact ID lookup as read-only snapshots. A request
  supplies only schema, ID, exact equipment counts, parameters and the
  capability fingerprint. The server enforces discrete settings and two
  named adapters. An edited row cannot authorize a new builder.
- [Timed build](../../../studio/squat_timed_build.py) returns the isolated run
  and receipt hash. Studio checks its index, selected camera, ZIP, preview,
  model, validation and poster. The current loaded carry must match its run,
  recorded recipe, grip and model, motion, notices, camera outputs and consumer
  probes. A carry exit of 2 requires a valid **BLOCKED** receipt.
- [Page](../../../studio/exercise_studio.html), [controller](../../../studio/exercise_studio.js)
  and [styles](../../../studio/exercise_studio.css) keep the form independent
  of 3D startup, recheck the actual ZIP and members, and clear stale views.
  The older squat, animation and curl routes remain separate.
- The [pre-change control](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/preflight.log) reproduced shared nested catalog
  state and a reissued carry whose scope claimed approval and whose derivation
  had changed. Engineering still read BLOCKED. The
  [registry tests](../../../tests/test_exercise_variations.py) now reject those
  changes, altered coverage, missing or out-of-tolerance consumer probes,
  false validator status and substituted squat equipment, skin license or notice.

## Actual browser journeys

[Combined run](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/studio/journey.json) used Chromium 145.0.7632.6. Both
widths entered through the library, checked the two restricted actions,
generated both variations, observed progress and disabled controls, played
the MP4, inspected the 3D pose, downloaded all four files, rejected an
incorrect checksum and reopened the downloaded ZIP. The following are
SHA-256 prefixes for navigation. The linked receipts contain full hashes.

| Width | Selection | ZIP | Local evidence |
| --- | --- | --- | --- |
| 960 | Counterbalance, 3 s | `327ee1f2c09f8abb` | [Reopen](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/studio/squat-960-reopened-960.png) · [MP4](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/studio/squat-960.mp4) |
| 960 | Two-dumbbell carry, 1.6 s | `e218cc9c6097f7ee` | [Reopen](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/studio/carry-960-reopened-960.png) · [MP4](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/studio/carry-960.mp4) |
| 320 | Low arm, 4 s | `e879aed2a782c025` | [Reopen](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/studio/squat-320-reopened-320.png) · [MP4](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/studio/squat-320.mp4) |
| 320 | Two-dumbbell carry, 2 s | `acae70a9aa5fba36` | [Reopen](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/studio/carry-320-reopened-320.png) · [MP4](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/studio/carry-320.mp4) |

The combined run began before the return control and additional receipt
checks were added. The following separate runs reloaded during the build,
then returned again after switching to high-bar. Each recorded **one** POST
and the same ZIP digest on return. They covered [Low arm at 3 s](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/resume-low/journey.json),
[Counterbalance at 4 s](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/resume-counter/journey.json) and
[carry at 1.6 s](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/resume-carry/journey.json). A separate
[2 s mobile carry](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/carry-mobile/journey.json) completed the interrupted
case from the preceding checkpoint. All eight deliveries were checked with
the final registry.

### Export readback

The [local verifier](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/verify_exports.py) reopened every ZIP and compared
the downloads to their isolated outputs. FFmpeg decoded **600 frames** across
the eight recordings. The three sampled frames per run showed zero change in
163 joint positions before and after reopen, including two additional tool
positions for carry. Direct GLB right-wrist evaluation differed from the
browser by at most **0.070 µm**. The largest recorded Blender and browser
errors were **2.011 µm** and **0.330 µm** under the existing **10 µm** limit.
Squat browser parity measures joints. Carry also checks skin and tool probes.
Khronos reported zero errors and one inherited `NODE_SKINNED_MESH_NON_ROOT`
warning on each file. [First two](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/readback-first.json) ·
[Combined and Counterbalance](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/readback-main.json) ·
[Carry return](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/readback-resume.json)

Both repetitions of each carry duration matched in binary GLB payload,
video and poster. Complete GLB SHA-256 values differ because the GLB binds the
run-specific motion digest. Substituting a fixed placeholder for that one digest
in memory produced identical bytes per duration. [Compared hashes](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/compared.json)

### Rejections, playback and visible limits

- [Final browser faults](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/faults-final/journey.json) recorded 38 refusals,
  plus the stale MP4, contradictory index pad and missing authored pose at
  **both** widths. Reissued checksums did not restore a verified view.
  The genuine [Cycle 013 ZIP](../../../outputs/hand-capabilities/curl-path-evening-013-review/review.zip)
  with SHA-256 `5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf`
  reopened with generation blocked. The [initial fault run](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/faults/journey.json)
  timed out before the mobile editor appeared. The fresh run after deferred
  3D loading reported no page or request failures. The original timeout's
  cause remains unconfirmed.
- The [dedicated carry player](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/legacy-carry/journey.json)
  reopened the new 1.6 s ZIP from its run URL and retained the veto.
  The [isolated squat receiver](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/legacy-squat/journey.json) loaded
  the new Counterbalance ZIP at both widths, sought to 1.5 s, returned
  the exact requested MP4 byte range and refused the authoring APIs.
  The [isolated curl session](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/isolated-curl/journey.json) passed
  ten synchronized frame checks and rejected seven invalid opens.
- [Desktop downloads](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/replay-960/journey.json) and
  [mobile downloads](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/replay-320/journey.json) each underwent four
  alternating squat/carry cycles at both widths on a single canvas per width.
  Live buffers/textures/vertex arrays/programs returned to 11/6/3/3 for
  squat and 19/8/7/5 for carry. Switching to planned released all object URLs.
  With Three.js deliberately unavailable the same first, middle and last
  presented frames matched in timestamp and decoded RGBA SHA-256. The ZIP
  still downloaded unchanged.
- [Wrist allocation test](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/wrist/journey.json) recovered from a failed
  first render and a missing source. Eight round trips at each width held
  11/8/3/3 and one live URL on return to skin. Compare
  [skin](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/wrist/skin-960.png) and [support](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/wrist/wrist-960.png),
  also [skin at 320](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/wrist/skin-320.png) and [support at 320](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/wrist/wrist-320.png).
  The supported fingertips sit slightly higher and closer together in this
  side view. No obvious wrist tear is visible at this scale.
- In the [loaded view](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/studio/carry-960-3d.png), fingers extend below
  the handles. The measured index and middle pads miss both shafts. Bilateral
  grip and hip/knee shape remain **BLOCKED**. The
  [prior peak curl close-up](../../../work/overnight/sol-max-hands-evening-20261210/final-independent/close-curl-path-evening-013-review/after-1000ms-far-oblique-320.png)
  shows the fingers wrapping the shaft. The head obscures part of the wrist.
  The [independent review](SOL-MAX-HAND-SYSTEM-EVENING.md#independent-final-review--december-11-2026)
  documents the deep inner pocket and outer elbow bulge. No new grip, elbow,
  gait or technique claim follows from these playback checks.

## Reproduce on this prepared checkout

Python 3.13.7, Node 22.19.0, Three.js 0.170.0, Playwright 1.58.2 and
Blender 4.5.11 LTS. The [Python suite](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/python-final.log) passed
466 tests with the genuine curl fixture bound. The [Node suite](../../../work/overnight/astra63-multi-exercise-20261212/cycle-002-wnultmj2/node-all.log)
passed 14 tests including rejection of existing capture folders, simultaneous
publication and shutdown failure. Each smoke command starts its own loopback
server and requires a fresh output leaf.

```powershell
$base = 'work/overnight/astra63-multi-exercise-20261212'
$out = Join-Path $base ('review-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $out
$env:FMS_EVIDENCE_ROOT = (Resolve-Path $out).Path
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip').Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
$env:OPENBLAS_NUM_THREADS = '1'
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
node studio/appearance_resources_smoke.mjs "$out/wrist"
node studio/exercise_faults_smoke.mjs "$out/faults" "$base/cycle-001-mxkf6l9i/curl-controls"
node studio/exercise_studio_smoke.mjs "$out/studio"
node studio/exercise_studio_smoke.mjs "$out/low" 960 air-squat low-arm
node studio/exercise_studio_smoke.mjs "$out/counter" 320 air-squat counterbalance
node studio/exercise_studio_smoke.mjs "$out/carry" 960 farmers-carry-two-dumbbells
node studio/exercise_resources_smoke.mjs "$out/replay" "$out/studio/squat-320.zip" "$out/studio/carry-320.zip"
node studio/carry_review_smoke.mjs --existing carry-c1da1d629d924641832698c1ac2a319f "$out/legacy-carry"
node studio/curl_review_smoke.mjs $env:FMS_CURL_REVIEW_ZIP $env:FMS_CURL_REVIEW_SHA256 "$out/isolated-curl" --portable
$receipt = Get-Content -Raw "$out/studio/journey.json" | ConvertFrom-Json
python studio/serve.py --review-zip "$out/studio/squat-960.zip" --sha256 $receipt.runs[0].reopened
```

**Next work.** The shared page defaults to the side recording. Expose the
other verified camera in this page with a frame-preserving switch and a
camera-bound ZIP or recording download. Keep curl review-only and high-bar
pending. A bare checkout without the prepared carry parents and a physical
phone were **NOT VERIFIED**. Human technique, anatomy and redistribution
review remain separate from this local workflow.

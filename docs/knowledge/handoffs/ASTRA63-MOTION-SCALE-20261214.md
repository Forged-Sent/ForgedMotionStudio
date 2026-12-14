# Motion source intake and MPFB diagnostics | 14 December 2026

## Cycle 01 · PARTIAL

Branch `codex/astra63-motion-scale-20261214-131213` from `e7097404b6c6ada7f08a87ccb5d868804f50a865`. These are private technical diagnostics. **Both exercises are BLOCKED.** The GLBs move, both recordings decode, and both packages reopen with pending human review. Neither movement is ready for instruction, commercial distribution or public release. No publishing or Git checkpoint by the agent. Local evidence links require the ignored outputs on this machine.

### Open the results

Start `python studio/serve.py --port 8765` from the repository root. The isolated viewer checks the requested model SHA-256. Play once, scrub, or switch to either wrist. The archived MP4 is one pass even though the existing recipe uses the field name `loop`.

| Motion candidate | Live local view | Single-play recording | Diagnostic model and private archive |
| --- | --- | --- | --- |
| Jumping Jacks | [960 front](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle01&variation=jumping-jack&sha256=67c50b07d9d9209583db8484dd2b70d3fe84c94e76e538c364904c9332681a1d&width=960&view=front) · [320 wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle01&variation=jumping-jack&sha256=67c50b07d9d9209583db8484dd2b70d3fe84c94e76e538c364904c9332681a1d&width=320&view=right) | [30 frames at 24 fps](../../../outputs/motion-clips/cycle01/jumping-jack/preview.mp4) | [GLB](../../../outputs/motion-clips/cycle01/jumping-jack/diagnostic.glb) · [ZIP](../../../outputs/motion-clips/cycle01/jumping-jack/diagnostic.zip) · [recipe](../../../outputs/motion-clips/cycle01/jumping-jack/recipe.json) |
| Pushup | [960 side](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle01&variation=push-up&sha256=5366e35d71477e17985744b723043671c1dfd25c79313e15b89e863bc20356bb&width=960&view=side&time=0.75) · [320 wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle01&variation=push-up&sha256=5366e35d71477e17985744b723043671c1dfd25c79313e15b89e863bc20356bb&width=320&view=left&time=0.75) | [37 frames at 24 fps](../../../outputs/motion-clips/cycle01/push-up/preview.mp4) | [GLB](../../../outputs/motion-clips/cycle01/push-up/diagnostic.glb) · [ZIP](../../../outputs/motion-clips/cycle01/push-up/diagnostic.zip) · [recipe](../../../outputs/motion-clips/cycle01/push-up/recipe.json) |

[Exercise Studio](http://127.0.0.1:8765/studio/exercise_studio.html) → **Browse exercise research**. Search `star jack`, `push-up` or a family/equipment term. Expand a result for its evidence gaps, conflicts and reference IDs. [960](../../../work/overnight/astra63-motion-scale-20261214/research/browser02/jumping-jack-960.png) · [320](../../../work/overnight/astra63-motion-scale-20261214/research/browser02/push-up-320.png) · [loopback checks](../../../work/overnight/astra63-motion-scale-20261214/research/browser02/journey.json).

### What changed

- [Intake](../../../studio/motion_clips.py) resolves the [existing asset library](../../../assets/ASSET_LIBRARY.json) against actual GLB animation indices and channels. [Inventory](../../../outputs/motion-clips/registry02/inventory.json) SHA-256 `5076003048a558866984e6786091de50452ba3741fd54745e0df6c7cd5c66498`. **161/162** normalized, 7,010 frames. The [add-on](../../../work/overnight/astra63-motion-scale-20261214/pack-qa/human-addon-animations.glb.gltf.json) has 75/75. The [base](../../../work/overnight/astra63-motion-scale-20261214/pack-qa/human-base-animations.glb.gltf.json) has 86/87. At index 78, `Sword_Regular_C_RM` has 396 channels but only 198 distinct targets. Khronos independently flags all 198 duplicates. The reader rejects this animation before the legacy sampler can overwrite a track. Walk remains intact.
- [Reference search](../../../studio/exercise_research.py) joins all 139 curated IDs, 91 represented families and 43 represented equipment IDs. Only 38 records have even limited variation-owned visual inspection. The [research UI](../../../studio/exercise_research.js) submits no builds. The four existing capabilities are unchanged. Air squat generates a technical preview. Two-dumbbell farmer’s carry generates a blocked gait and grip diagnostic. Standing single-arm dumbbell supinated curl remains review-only with a blocked peak elbow. High-bar barbell back squat remains planned. The research and Studio ID sets overlap only at `air-squat`.
- [Two exact profiles](../../../studio/motion_clips.py) select `motion/cc0/jumping-jacks` → `jumping-jack` and `motion/cc0/pushup` → `push-up`. Other names confer no exercise capability. Both use [one adapter](../../../studio/motion_clip_rig.py), [one decoded audit](../../../studio/motion_clip_geometry.py) and [one diagnostic receiver](../../../studio/motion_clip_review.py). Add a compatible clip with a registered asset, a profile and tests. A new contact pattern still needs a measured policy. No caller can supply validated-export or human-approved status.
- The adapter reuses `motion.from_m2m`, restores world pelvis travel lost by the in-place floor subtraction, projects each roll into the segment plane, and checks the 16 named directions against source joints on the correct side. The two source clocks begin with a hold from 0 to 1/24 s. It resamples the same source at 192 Hz while preserving all original poses, solves parent-local TRS with the existing MPFB pose and track writer, and uses a plain gray material. The target retains 70,325 vertices, 163 joints, all decoded attributes, topology and inverse binds. Historical motion, textures and garments are absent. No Walk, squat, curl or branded apparel builder changed.

### Provenance and limits

[Local notice](../../../motions/cc0/mesh2motion/LICENSE-CC0.md) `52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f` documents CC0-1.0 for the art and animations. The asset record cites upstream revision `2d3d1ff` for Pushup. That provenance is recorded locally. Upstream byte equivalence and commercial clearance are unverified. No external research media or restricted motion enters either ZIP. [MPFB notice](../../../studio/licenses/MPFB-ASSETS-CC0.md) `f6089cba01cb570a24712b41ab8a586ccd3cc5ef53dc266ca50b95c288956d2c`. Each ZIP binds the actual source pack, notices, body, animation, recording, 32 screenshots and reports. Raw comparison buffers and frame sequences remain local. Use the dedicated receiver with a trusted ZIP SHA-256 and the exact checkout for revalidation.

| Input | Bytes or role | SHA-256 |
| --- | --- | --- |
| Add-on GLB | 5,292,804 | `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95` |
| Base GLB | 5,656,648 | `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c` |
| Add-on skeleton | rest nodes, joint order and inverse binds | `73d4bbb7ed60006ff1964442c95d07c43569bcc77e29b038d129dc91cb91db3b` |
| Base skeleton | same digest procedure | `cacff563172d05a15d2e1c0debccade774b161cb8c7193871105bde4dae815cc` |
| [MPFB elbow-blend](../../../outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb) | 7,432,600 | `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da` |
| [Reference data](../../../reference-library/data/exercise-variations.json) | curated variations | `166ef756b6529c15e9d0f38667183ecc91abbcee5dc1b3381a27561e991d1748` |

| Artifact | Jumping Jacks SHA-256 | Pushup SHA-256 |
| --- | --- | --- |
| 24 Hz motion | [`38ac0c1c4792da1b581d965f27aefa8b395c9dae67313edfa025c656689de44c`](../../../outputs/motion-clips/cycle01/jumping-jack/motion.json) | [`a376b734a8b077a585328a418245aa83c403509a6daa00ddae082a96dd42dcca`](../../../outputs/motion-clips/cycle01/push-up/motion.json) |
| GLB | `67c50b07d9d9209583db8484dd2b70d3fe84c94e76e538c364904c9332681a1d` | `5366e35d71477e17985744b723043671c1dfd25c79313e15b89e863bc20356bb` |
| MP4 | `bce97459e75929cb852b0552bce3f305b319813a645f29c1666df5b56bd45691` | `d31186884b0561e655f11fa76c255803660b55dd1c70c71f20d70854f7043896` |
| ZIP | `d6e5902f3da88b7c2f0af72b441e685e2e777f4db718249f73e1b0751f377fac` | `c920b56c22d3aa3114e139df70fe5cc217e39741ee36381549b328d7d96d2fe6` |

### Measurements

The [source and export readback](../../../work/overnight/astra63-motion-scale-20261214/readback.json) uses Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Node 22.19.0, validator 2.0.0-dev.3.10, Blender 4.5.11 LTS, Three.js r170, Chromium 145.0.7632.6 and FFmpeg build 1a02412170. Each consumer compared 19 poses including nine quarter-interval samples. The **10 µm** limit applies separately to skin and joint positions.

| Gate | Jumping Jacks | Pushup |
| --- | --- | --- |
| Source duration and keys | [1.25 s, 31](../../../outputs/motion-clips/cycle01/jumping-jack/source.json) | [1.541667 s, 38](../../../outputs/motion-clips/cycle01/push-up/source.json) |
| Baked keys, TRS channels, keys plus midpoints | [241, 24, 481](../../../outputs/motion-clips/cycle01/jumping-jack/retarget.json) | [297, 22, 593](../../../outputs/motion-clips/cycle01/push-up/retarget.json) |
| Maximum direction vector difference and solved root error | 2.25 × 10⁻⁶, 0.0744 µm | 1.89 × 10⁻⁶, 0.0308 µm |
| Khronos errors / warnings | [0 / 1](../../../outputs/motion-clips/cycle01/jumping-jack/diagnostic.glb.gltf.json) | [0 / 1](../../../outputs/motion-clips/cycle01/push-up/diagnostic.glb.gltf.json) |
| Blender skin / joint µm | [2.908 / 2.460](../../../outputs/motion-clips/cycle01/jumping-jack/blender-parity.json) | [3.050 / 2.841](../../../outputs/motion-clips/cycle01/push-up/blender-parity.json) |
| Chromium 960 and 320 skin / joint µm | [0.468 / 0.241](../../../outputs/motion-clips/cycle01/jumping-jack/browser.json) | [0.230 / 0.115](../../../outputs/motion-clips/cycle01/push-up/browser.json) |
| Minimum decoded-frame PSNR | 54.60 dB | 55.05 dB |
| Maximum loop surface displacement | [57.86 mm](../../../outputs/motion-clips/cycle01/jumping-jack/geometry.json) | [18.93 mm](../../../outputs/motion-clips/cycle01/push-up/geometry.json) |
| Full-body edge ratio range, accepted band 0.5–2 | 0.069–9.234× | 0.033–6.378× |

Both models inherit `NODE_SKINNED_MESH_NON_ROOT`. [Original jump pilot](../../../outputs/motion-clips/pilot02/jumping-jack/blender-parity.json) failed at 153.73 µm between keys. Dense resampling retained those times and added new off-grid probes. Rehashed 10 mm perturbations failed the [native](../../../work/overnight/astra63-motion-scale-20261214/consumer/native-fail.log) and [browser](../../../work/overnight/astra63-motion-scale-20261214/consumer/capture-fail-a1.log) controls. Live play, pause, wrist switching and wrong-SHA rejection ran at both sizes for [jump](../../../work/overnight/astra63-motion-scale-20261214/live-jump.log) and [push](../../../work/overnight/astra63-motion-scale-20261214/motion-live01.log).

**Jumping jack · movement BLOCKED.** The [exact packet](../../../work/overnight/astra63-motion-scale-20261214/jumping-jack.json) has NASM text and a player link with no local visual. The source starts wide and overhead, instead of the described narrow, arms-down setup. Its ankle span ranges from 179 to 849 mm, with hands moving from below the head to 463 mm above it. At a fixed 1 mm floor band the two measured flight intervals begin near 0.258 and 0.753 s. The middle support window is only 7.8 ms. Source skin penetrates by up to 7.63 mm. MPFB reaches a 218–906 mm ankle span and retains both flights. Its vertical correction spans −47.81 to +32.16 mm. The left and right sole checks fail at 84 and 83 samples. Peak same-vertex motion between adjacent supported samples reaches 3.08 mm. The conservative 71.3 mm stance witness displacement includes foot roll. It does not measure pure shoe slip.

**Wrist comparison · PARTIAL.** [Before](../../../outputs/motion-clips/proof01/jumping-jack/capture/right-start-320.png) · [after](../../../outputs/motion-clips/cycle01/jumping-jack/capture/right-start-320.png) · [960 overhead](../../../outputs/motion-clips/cycle01/jumping-jack/capture/left-start-960.png) · [lowered](../../../outputs/motion-clips/cycle01/jumping-jack/capture/left-extreme-320.png). Sharing half of the residual axial rotation with the distal forearm visibly softens the overhead pinch. A narrow angled transition remains. Left and right wrist strain passes rose from 228/481 and 231/481 to 370/481 and 365/481. Peak collapsed wrist faces fell from one per side to zero. The lowered hand looks much the same. [Matched split trial](../../../work/overnight/astra63-motion-scale-20261214/split.json) worsened push-up strain, so that profile retains zero sharing.

**Push-up · movement BLOCKED.** The [exact packet](../../../work/overnight/astra63-motion-scale-20261214/push-up.json) and six cached oblique frames show palms and toes on the floor. There is no measured wrist preset, validated timing or approved return path. The source elbow flexes from about 3.57° to 125.49° and the reposed elbows follow, but the source skin itself reaches 9.26 mm below ground. A common vertical shift of 62.48–72.39 mm seats the thumb geometry first. [Side](../../../outputs/motion-clips/cycle01/push-up/capture/side-extreme-960.png) · [wrist](../../../outputs/motion-clips/cycle01/push-up/capture/left-extreme-320.png). The angled palms and suspended toes are visible. Palm gaps reach 36.15 mm, toe gaps 99.48 mm, and all four patches fail at every sample. Both wrist boundaries fail throughout. No independent four-point IK or continuous collision proof is claimed.

**Translation alone cannot repair these supports.** For each push-up sample,
the floor band requires a vertical shift of at least `−1 mm − body minimum`
and at most `1 mm − highest support gap`. The intervals are empty at 593/593
samples, separated by 80.76–97.47 mm. At the jump’s initial stance, translating
both feet together preserves the relative horizontal displacement of the two
starting sole witnesses. Half that displacement lower-bounds the larger drift.
It exceeds 1 mm at 79/99 samples and reaches 33.30 mm. This is specific to the
current fixed-witness test, which also detects rolling. [Calculation](../../../work/overnight/astra63-motion-scale-20261214/support-bounds.py)
and [hash-bound measurements](../../../work/overnight/astra63-motion-scale-20261214/support-bounds.json).

### Reproduce

Use the [developer workflow](../../../studio/README.md#add-a-source-clip-for-internal-review). New run folders are exclusive. The inventory and the two generated diagnostics intentionally exit 2. Each archive verification must say integrity PASS and exercise BLOCKED. The 51-member ZIP check is local and separate from permission to release.

~~~powershell
$w = 'work/overnight/astra63-motion-scale-20261214'
$env:TEMP = (Resolve-Path $w).Path
$env:TMP = $env:TEMP
$env:CHROME_LOG_FILE = "$env:TEMP/chromium.log"
$env:FMS_EVIDENCE_ROOT = $env:TEMP
$env:OPENBLAS_NUM_THREADS = '1'
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path outputs/hand-capabilities/curl-path-evening-013-review/review.zip).Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python studio/motion_clips.py fresh-registry
python studio/motion_clip_review.py generate fresh-motion jumping-jack
python studio/motion_clip_review.py generate fresh-motion push-up
python studio/motion_clip_review.py verify cycle01 jumping-jack --sha256 d6e5902f3da88b7c2f0af72b441e685e2e777f4db718249f73e1b0751f377fac
python studio/motion_clip_review.py verify cycle01 push-up --sha256 c920b56c22d3aa3114e139df70fe5cc217e39741ee36381549b328d7d96d2fe6
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
node studio/exercise_research_smoke.mjs "$w/new-research"
node studio/exercise_studio_smoke.mjs "$w/new-builders"
python studio/exercise_journey_check.py "$w/new-builders" "$w/new-check"
node studio/curl_review_smoke.mjs $env:FMS_CURL_REVIEW_ZIP $env:FMS_CURL_REVIEW_SHA256 "$w/new-curl"
node studio/athlete_fit_smoke.mjs "$w/new-fit" v16
~~~

### Independent review and regression

A separate read-only reviewer matched both ZIPs and their 51 members each, registry and rights hashes, 64 stills, 67 video frame hashes, and 38 decoded joint and surface poses. Two false acceptances during review led to additional checks for null contact witnesses and shortened parity schedules. Both controls and flipped contact, strain or loop claims now fail. [Tests](../../../tests/test_motion_clips.py) · [jump verification](../../../work/overnight/astra63-motion-scale-20261214/cycle01-jumping-jack-verify.log) · [push verification](../../../work/overnight/astra63-motion-scale-20261214/cycle01-push-up-verify.log).

Historical ZIP regression remains **PARTIAL**. [Saved media replay](../../../work/overnight/astra63-motion-scale-20261214/research/replay-presentation/journey.json) matched all 24 presented frames and wrist/knuckle samples. The two earlier squat archives contain an [older capture tool](../../../work/overnight/astra63-motion-scale-20261214/research/old-squat-inputs.json), so the [strict local match](../../../work/overnight/astra63-motion-scale-20261214/research/paired/journey.json) correctly failed. Only two of eight hand crops matched byte for byte. The carry still shows index and middle fingers below the handle. [Fault controls](../../../work/overnight/astra63-motion-scale-20261214/research/faults/journey.json) retained the blocked cases.

**PASS · source repeat and regression.** A [fresh replay](../../../work/overnight/astra63-motion-scale-20261214/byte-replay.log) reproduced both GLBs and the source, 24 Hz motion, 192 Hz bake, retarget, geometry and parity JSON byte for byte. This comparison excludes fresh PNG/MP4 encoding and ZIP bytes. [24 archive and receipt controls](../../../work/overnight/astra63-motion-scale-20261214/seal-controls.json) rejected changed identities, claimed rights, substituted clips, rehashed verdicts, missing support and reduced consumer samples. Both local archive commands returned 2 with integrity PASS and exercise BLOCKED.

[598 Python tests](../../../work/overnight/astra63-motion-scale-20261214/python01.log) and [47 Node tests](../../../work/overnight/astra63-motion-scale-20261214/node01.log) passed without skips. The [curl picker](../../../work/overnight/astra63-motion-scale-20261214/curl01/journey.json) synchronized ten frames and rejected ten opens. The [apparel v16 comparison](../../../work/overnight/astra63-motion-scale-20261214/fit01/journey.json) exercised both widths and restored the default. The separate bands03 GLB retained `437a6dd8112b5fc87f8dc45fc98ca1c5afc82373b2fb7ca248a22d70222d73f8`. The [custody check](../../../work/overnight/astra63-motion-scale-20261214/custody01.json) matched 4,527 distinct paths across 3,666 historical and 862 recent records and six owner files after removing overlap. Recorded media timestamps also matched. [Recheck script](../../../work/overnight/astra63-motion-scale-20261214/custody01.py).

**Fresh Studio builds · PASS for generation and replay.** [Squat 960, 3 s counterbalance](../../../work/overnight/astra63-motion-scale-20261214/builders01/squat-960-preview-960.png) · [squat 320, 4 s low arm](../../../work/overnight/astra63-motion-scale-20261214/builders01/squat-320-preview-320.png) · [carry 960, 1.6 s](../../../work/overnight/astra63-motion-scale-20261214/builders01/carry-960-preview-960.png) · [carry 320, 2 s](../../../work/overnight/astra63-motion-scale-20261214/builders01/carry-320-preview-320.png). [Chromium](../../../work/overnight/astra63-motion-scale-20261214/builders01/journey.json) and [independent readback](../../../work/overnight/astra63-motion-scale-20261214/receipt01/readback.json) passed 600 frames and four recent-run rechecks. Maximum hand position difference was 0.0821 µm. All four GLBs had zero schema errors and one warning each. The [lowered squat hand](../../../work/overnight/astra63-motion-scale-20261214/builders01/squat-320-left.png) has open fingers. The [carry hand](../../../work/overnight/astra63-motion-scale-20261214/builders01/carry-320-right.png) still has two fingers extending below the shaft. The [curl wrist](../../../work/overnight/astra63-motion-scale-20261214/curl01/wrist-peak-320.png) remains review-only. These checks leave all movement, anatomy and appearance limitations in force.

### Next engineering decisions

1. Resolve the short landing interval against additional exact evidence. Track load-bearing sole patches through roll and flight, and qualify a seam without hiding the source endpoints. For push-up, solve both wrist and ankle targets against the actual thumb, palm and toe surfaces before another recording.
2. **Toward 25** — qualify reusable family constraints against a second source each. Add only exact profiles with cleared inputs, negative tests, independent contacts, deformation, playback and archive receipts. The 161 normalized actions are insufficient evidence for 25 exercises.
3. **Toward 50** — batch these checks against held-out sources, rigs and equipment placements, preserving rejected inputs and bindings. **Toward 100** — expand licensed coverage where a family lacks motion, retain per-variation regression evidence and human review records, and keep sets, repetitions and rest outside the variation registry.

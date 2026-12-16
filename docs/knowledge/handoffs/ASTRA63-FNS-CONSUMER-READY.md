# FNS offline film handoff · 16 December 2026

**Private preview PASS. Product release BLOCKED.** The four-second air squat opens from a local ZIP at phone and desktop widths. The candidate key is **Goblet Squat + Bodyweight Only**. It resolves to **Bodyweight Squat**. No other squat slot selects this film. The fitness app is unchanged.

Work stays on `codex/astra63-motion-continuation-20261214-235506` for draft PR #7, stacked on #6 and #5. The supervisor owns Git checkpoints. The [previous independent review](ASTRA63-MOTION-CONTINUATION-20261215.md#independent-final-review--15-december-2026-mst) still governs Pushup and Jumping Jacks. The delivery work leaves both motion and geometry unchanged.

## Cycle 2 · Fresh Low Arm delivery

Open the [offline player](../../../outputs/fns-consumer/20261216-c2/low-arm4/preview.html) and choose the [6,201,297-byte ZIP](../../../outputs/fns-consumer/20261216-c2/low-arm4/93c5b185bb3528e1cc9a190dc82653b112cca0946d905504d52760e683c91bee.zip). The [catalog](../../../outputs/fns-consumer/20261216-c2/low-arm4/catalog.json) identifies one side view with its MP4, poster, GLB, attribution and five license notices. See the [320 px](../../../work/fns-consumer-20261216-c2/play-side/review-320.png) and [960 px](../../../work/fns-consumer-20261216-c2/play-side/review-960.png) screenshots. These links point to private, ignored files on the prepared workstation.

At `218cb7bccfed3cecf8b73c5c2aa5aab6fbf22284`, the receiver recognized four Counterbalance sources. It checked registered poster hashes but had no repeatable way to prove which capture a new still represented. The new [run audit](../../architecture/FNS-CONSUMER.md#proving-a-new-camera) checks both cameras against the live Studio inputs, the independent job receipt, the numbered encoder inputs and a fresh replay of strict motion. It never adds a registration.

The [fresh worker](../../../work/fns-consumer-20261216-c2/build.log) retimed the verified Low Arm parent and rendered all three cameras. Both the [side](../../../work/fns-consumer-20261216-c2/before-side.json) and [front](../../../work/fns-consumer-20261216-c2/before-front.json) exports were refused initially. All 54 inputs and 32 outputs matched the receipts. Compared with run `e4594302e5304eaaa0b439f31bd2f4ba`, 21 of 23 members were identical in each camera ZIP. Only the validator timestamp and its dependent manifest hash differed inside each ZIP. The loose browser report also changed at playback wrap. [Comparison and per-frame measurements](../../../work/fns-consumer-20261216-c2/source-comparison.json)

After independent reprojection, only the four-second Low Arm **side** review was registered. Its new front sibling and the older side ZIP with identical media still fail export. Compare the [initial audit](../../../work/fns-consumer-20261216-c2/audit-before.json) with the [registered audit](../../../work/fns-consumer-20261216-c2/audit-after.json). All [eight earlier deliveries](../../../work/fns-consumer-20261216-c2/held-out.json) regenerated in memory with identical ZIP, catalog and page hashes. The [crosswalk](../../../work/fns-consumer-20261216-c2/coverage.json) remains at 218 IDs, 872 pairs, 11 candidates, 861 unmapped and zero confirmed. [Reopening with every pair](../../../work/fns-consumer-20261216-c2/key-replay.json) admitted only the single private candidate specified above.

### Identities and rights

| Input or output | SHA-256 |
| --- | --- |
| Low Arm parent GLB | `f24d278caaa1268293a0612c88de342e3a83fa436e3574c02e3797eb00b23e97` |
| Normalized `squat-contact.json` | `433e0650e9355fe7ab90edab7c3edc72d778275987def4b41144f9bdab885c84` |
| Timed 163-joint GLB, 5,971,116 bytes | `d0ca2db42a084b0fd20c9a018f5def2c662f03784e48a986a6b0b7df9d83e496` |
| H.264 side film, 129,309 bytes | `022cc3de1456a72c4c7c1710950711acf7121d8e7ec1acc4a7d7bb0866af0d57` |
| Side still, 42,051 bytes | `f75dc01b07fd10e179b595d9ec07c5dfb6f759a6b6b0a5266fadda20beb50ee6` |
| Projected source | `60bb233ab13d86f2a7e0f0ec23215db9fd6f375f2ef839fce3cab6a5cc4d890d` |
| Consumer manifest | `433dea7ae6618f894afcdf3676705ba370a68c2adf6f367c716b9f598469dfe8` |
| Film ID | `830997b28b54dd2c13834b57be5172d90e3a8c40c46658241c3aecf590b43237` |

The [worker delivery](../../../outputs/squat-builds/runs/2fcf343e137548dba44e0bb698df0253/10adfd1928a9b9ef89c42aa2428f80fc396a9c45a8c03cae4b74acba69364961/) identifies OpenGym3D `ea3a60130fdcfb3c4771e44d09f84ebab4ee9bae` and synthetic motion under MIT, MPFB 2.0.16 core assets under CC0, the GPL-3.0-or-later build dependency and Three.js 0.170.0 under MIT. [Readback](../../../work/fns-consumer-20261216-c2/cli-controls.json) matched all six notices and original payload hashes. The reference describes conflicting clasped and low open arms. No research media or owner artwork was packaged. Hip and knee intersections at depth remain. Technique, safety, anatomy, appearance, artwork and redistribution require human decisions.

### Reproduce the side delivery

Run in PowerShell at the repository root. Use regular Studio Python for the audit. Packing and `--probe` use FFmpeg and FFprobe. Verify the page with the independent catalog digest before opening a copy. Choose unused paths for any new output or evidence.

~~~powershell
$run = '2fcf343e137548dba44e0bb698df0253'
$receipt = '7532df489ca1051f463d5e8e6699c3aff70a4cef02deb032058f9f3dad5489d7'
$build = "outputs/squat-builds/runs/$run/10adfd1928a9b9ef89c42aa2428f80fc396a9c45a8c03cae4b74acba69364961"
$mov = 'C:\ws_c\ForgedAndSent\ForgedAndSentFitness-main\mobile\assets\content\movements.json'
$key = @('--movement-id','Goblet Squat','--equipment','Bodyweight Only')
$reviewSha = 'a441966fa0758fbd960196c1b000ece1d64585bfc1f195f99f2f0abf7cab2346'
$catalog = '14cb33d6ddda1e7bad4ce69b7baece87f599a1be6c8514f017fa597f72508153'
$page = 'f0d74f95f2bfccfd7a934be8215d0195fcf0c7a550bb63841973a1e639a3f6fb'
$dest = 'outputs/fns-consumer/low-arm-replay-01'
$zip = "$dest/93c5b185bb3528e1cc9a190dc82653b112cca0946d905504d52760e683c91bee.zip"
python studio/consumer_bundle.py audit-run --run $run --receipt-sha256 $receipt --arm-path low-arm --seconds 4
python -S studio/consumer_bundle.py pack --movements $mov --review "$build/air-squat-side-a441966fa0758fbd.zip" --review-sha256 $reviewSha --poster "$build/side-bottom.png" @key --include-model --out $dest
python -S studio/consumer_bundle.py verify $zip --catalog "$dest/catalog.json" --catalog-sha256 $catalog @key --player "$dest/preview.html" --probe
python -S tests/test_consumer_bundle.py --real $dest $catalog -v
node studio/consumer_smoke.mjs $dest $catalog $page work/fns-low-arm-browser-01
& work/toolchain/blender-4.5.11-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 -P tests/consumer_native.py -- $dest $catalog work/fns-low-arm-native-01.json
~~~

For a fresh isolated render, use `python -u studio/squat_timed_build.py --seconds 4 --arm-path low-arm --exercise-run ([guid]::NewGuid().ToString('N')) --events`. Retain the worker's new run ID and receipt digest for `audit-run`. The old registration cannot authorize a changed review. A changed generator also invalidates live input checks. Use `verify` to check the historical delivery independently.

### What the checks establish

- **Clock and poster PASS.** The [pack](../../../work/fns-consumer-20261216-c2/pack.json) and [ZIP probe](../../../work/fns-consumer-20261216-c2/reopen-probe.json) matched. Each of 120 frames has 512 ticks at 1/15,360 s, with PTS 0 through 60,928 and endpoint 61,440. Both camera sequences matched all 120 numbered captures. The side poster equals capture 60 at 30,720 ticks or 2.000 s. Its RGB comparison against decoded frame 60 measured 39.656718 dB. Substituting adjacent PNGs 59 and 61 gave 38.968320 dB each, still above 35 dB. Both wrong posters were refused by identity. The separate FFmpeg per-frame camera comparison had a minimum of 49.30 dB on side frame 37 and 48.84 dB on front frame 119.
- **Technical geometry PASS within scope.** The worker's eight Low Arm samples peaked at 2.010277 µm. On the extracted model bytes, [Low Arm](../../../work/fns-consumer-20261216-c2/native-side.json) reached 2.181125 µm at 1.116667 s and [Counterbalance](../../../work/fns-consumer-20261216-c2/native-counter.json) reached 2.679600 µm at 1.033333 s. Each passed 241 Blender samples against strict <10 µm over 70,325 vertices and 17 joint heads. This covers the 120 displayed times, all 120 midpoints and the endpoint. Only symmetric vertex-set and watched-joint parity were tested. The fresh Khronos report has zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning. The 121-sample strict motion report reproduced exactly. All four sole patches passed at 60 Hz with gap ≤0.019154 mm and travel ≤0.180472 mm against 1 mm, floor −0.232181 mm against ≥−1 mm and mesh seam zero against ≤0.1 mm.
- **Offline Chromium PASS.** [Low Arm side](../../../work/fns-consumer-20261216-c2/play-side/journey.json), [Counterbalance front](../../../work/fns-consumer-20261216-c2/play-counter/journey.json) and [three-second control](../../../work/fns-consumer-20261216-c2/play-three/journey.json) passed 660 seeks, 18 fractional seeks and 654 continuous callbacks after frame zero. Maximum PTS error was below 0.334 µs against 10 µs. Decoded RGBA matched across widths at every frame. The MP4 and PNG blobs matched the ZIP byte ranges. All 24 changed or truncated selections cleared playback. Reopen worked and close retained zero URLs. Physical devices remain untested.
- **Refusal and isolation PASS.** All [48 CLI negative cases](../../../work/fns-consumer-20261216-c2/cli-controls.json) returned exit 1, `NOT VERIFIED` and `public_ready: false`. These include a changed review with matching media, altered and rehashed payloads, license and attribution edits, forged approvals, ZIP64 override, header conflict, duplicate JSON and ZIP names, traversal, oversize and mismatched FNS selections. [Isolated verification](../../../work/fns-consumer-20261216-c2/isolated-verification.json) reopened all three with an empty PATH, no site packages and no Studio builds or FNS files in the reader directory. Explicit media probes also passed with local FFmpeg tools available.

### Regression and next action

The full [Python suite](../../../work/fns-consumer-20261216-c2/python-suite.log) went from 802 to 811 passing tests in 539.400 s with the pinned curl fixture. [Node](../../../work/fns-consumer-20261216-c2/node-suite.log) passed 51/51. Neither suite skipped a test. The [isolated source gate](../../../work/fns-consumer-20261216-c2/isolated-gate.log) passed 37 Python and 20 Node tests. Real ZIP suites passed 21/21 for [Low Arm](../../../work/fns-consumer-20261216-c2/real-side.log) and [Counterbalance](../../../work/fns-consumer-20261216-c2/real-counter.log). Hosted CI remains blocked by the supervisor's path restrictions described below.

Six protected files and nine app inputs matched their opening digests. The [custody check](../../../work/fns-consumer-20261216-c2/after-checks.json) covers 529 earlier files with hashes and modification times. The [cycle receipt](../../../work/fns-consumer-20261216-c2/result.json) binds the code, artifacts and test results. All controls here use the same squat family. No held-out exercise, hardware phone or fitness-app integration was tested.

Next, test the small-screen player's recovery from interrupted replacements, rapid seeks and close during verification. Keep the exact setup key and both approval and rights vetoes. Preserve the unregistered Low Arm front view as a refusal control.

## Cycle 1 · Counterbalance baseline

This cycle started at `6ae05d05be1efa7b8625cb1eab254ed9a2b85a3a`.

## Open the private example

1. On the prepared workstation, open the [mobile player](../../../outputs/fns-consumer/20261216-c1/mobile4/preview.html) and choose the [matching ZIP](../../../outputs/fns-consumer/20261216-c1/mobile4/8b38da3e1f110042af931c43a9a9dd05484cdb3bb5266fccac2a2fb9937571dd.zip). **Play** runs once. The slider and frame buttons show the decoded time. **Close** releases the recording. There is no server or network request.
2. For a copy from another location, use the independent digest and `verify --player` below before opening any HTML. Use `--write-player` with an unused HTML path to recreate the player from trusted code.
3. For the optional model, use [the full review page](../../../outputs/fns-consumer/20261216-c1/front4/review.html) with its [larger ZIP](../../../outputs/fns-consumer/20261216-c1/front4/ffa2cf11541a911d8f9bb8bf0f191ba785503830e99a899994b1c53b020b6ab7.zip). The [three-second side control](../../../outputs/fns-consumer/20261216-c1/side3/review.html) has [its own ZIP](../../../outputs/fns-consumer/20261216-c1/side3/f87e6410961e2dd52072eff0158303e2c11646ea0ce90dcaf443c8a8b1d1bb4b.zip). Use `review.html` for these two folders. Their earlier `preview.html` files predate the final verification checks and are retained as negative controls.

All links under `work/` and `outputs/` refer to ignored, private evidence. The player presents a synthetic engineering model with known hip and knee intersections. The branded outfit and its owner-reserved artwork are excluded. Movement, technique, safety, anatomical appearance, artwork and legal redistribution decisions remain open. No playback here is training instruction.

## What changed

Before this cycle, Studio issued engineering review ZIPs and kept the still outside the camera archive. It had no FNS lookup or server-free consumer film. The general poster depicts a three-quarter view. The exporter instead takes the actual selected camera's midpoint PNG, hashes the original MP4 and optional model, preserves the attribution and five notices, and emits a separate catalog and offline page. The existing generators, rig and source archives are unchanged.

The [versioned contract](../../architecture/FNS-CONSUMER.md) describes `fms-fns-crosswalk/1`, `fms-consumer-catalog/1`, `fms-consumer-source/1` and `fms-consumer-bundle/1`. It also covers adding a verified source, handling a downgrade and the future Flutter lookup and cache boundary.

| Exact source ID | Setup | Studio candidate | Result |
| --- | --- | --- | --- |
| Goblet Squat | Bodyweight Only | `air-squat` | Private technical preview. No loaded, tempo or paused substitution. |
| Farmer Carry | Dumbbells Only or Home Gym (Barbell + Dumbbells) | `farmers-carry-two-dumbbells` | Diagnostic blocked by bilateral grip, gait and lower-body shape. Full Gym and backpack remain unmapped. |
| Jumping Jack | Each of the four explicit setups | `jumping-jack` | Diagnostic blocked by strain, landing and loop. |
| Push-Up | Each of the four explicit setups | `push-up` | Diagnostic blocked by entry motion and wrist shape. |

The [crosswalk](../../../work/fns-consumer-20261216-c1/crosswalk.json) lists all 218 IDs and 872 equipment pairs. Four IDs have candidates and 214 have none. Of 11 candidate pairs, 1 allows private review and 10 remain blocked. The other 861 pairs are unmapped. **Zero confirmed mappings, zero approved films and all 872 pairs blocked for release.** Curl stays review-only and high-bar squat stays planned. No research alias was used.

The [source comparison](../../../work/fns-consumer-20261216-c1/source-comparison.json) matched every display name and weight mode against the Flutter data and the bundled JSON against the seed. The 365 plan entries contain 2,191 slots across 122 IDs with zero unknown IDs. There are 20 Goblet Squat, 16 Farmer Carry, 8 Push-Up and 0 Jumping Jack slots. These are counts before applying equipment. The default Full Gym setup has no eligible film.

## Reproduce from the repository root

PowerShell, Python 3.13.7, FFprobe from FFmpeg `2025-10-01-git-1a02412170`, Node 22.19.0 and Playwright 1.58.2 were used here. Current packing needs both FFmpeg and FFprobe. Ordinary Python verification uses standard library modules and the Studio source. The exported page runs independently. Each write requires an unused path under `work/` or `outputs/`.

~~~powershell
$mov = 'C:\ws_c\ForgedAndSent\ForgedAndSentFitness-main\mobile\assets\content\movements.json'
$build = 'outputs/squat-builds/c144fd8167214b13ec6319e0d15f6daf37b777a20a6de88a01efd94448be0675'
$review = "$build/air-squat-front-e034f8692817dac1.zip"
$reviewSha = 'e034f8692817dac1744bce99db120f47a94844180491118d39e2690098cd731f'
$key = @('--movement-id','Goblet Squat','--equipment','Bodyweight Only')
$dest = 'outputs/fns-consumer/replay-01'
python -S studio/consumer_bundle.py list --movements $mov --out work/fns-crosswalk-replay-01.json
python -S studio/consumer_bundle.py pack --movements $mov --review $review --review-sha256 $reviewSha --poster "$build/front-bottom.png" @key --out $dest
$catalog = '0d8bd5fb695621391f95c1c8dbe7190fbc45c8fe1fb69621799a585fce316202'
$page = '150e3d516f5e05c3fd4fed91898ade9b1bc549649ff977ec57e044ab71253cc1'
$zip = "$dest/8b38da3e1f110042af931c43a9a9dd05484cdb3bb5266fccac2a2fb9937571dd.zip"
python -S studio/consumer_bundle.py verify $zip --catalog "$dest/catalog.json" --catalog-sha256 $catalog @key --player "$dest/preview.html"
node studio/consumer_smoke.mjs $dest $catalog $page work/fns-browser-replay-01
~~~

Omit `--out` on `list` to print all IDs and candidates. Add `--include-model` to `pack` with a fresh output directory to get the larger bundle. A new catalog digest must be supplied independently for that variant. Do not derive trust from a catalog packaged with an unknown ZIP. The [reader](../../../studio/consumer_bundle.py) returns exit 1 and `NOT VERIFIED` on refusal. The original camera review must pass its own full evidence checks before the consumer source can qualify.

### Exact identities

| Input or output | SHA-256 |
| --- | --- |
| FNS `movements.json` | `8d70c4c448e2de0a11a162c90b85e3b786f24fbc42d4d9554039763e2076a038` |
| FNS crosswalk | `b3b6ca56412692b052b71c5a51ffd976e0f7a52a0f53f6a7bb427d64c4b79d44` |
| Parent MPFB GLB | `c7db900a67c026ce1574c9a6824d7282da7da3e77f3e9f616f8e1860cde4974c` |
| Normalized Counterbalance motion | `9a765bff2ceccef48b7f616ba58b560fa27f11c09482f4f42f2b09a444ec9ca7` |
| Four-second 163-joint GLB, 5,971,400 bytes | `1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf` |
| Front MP4, 142,426 bytes | `7d62798d510ef0779ffaffb66e8a1513121d7eb517e7104b2bdc0a58025a9faf` |
| Front poster, 47,602 bytes | `521baf241d1587502b88cd0cb4f97d216be98a3ffbb174b92a7bd4626951426c` |
| Front film, shared by both deliveries | `0908c67e1aae8ea54a7e64e595a9c772f8aef58139d84adcf391d7acc0380c3f` |
| [Mobile catalog](../../../outputs/fns-consumer/20261216-c1/mobile4/catalog.json) | `0d8bd5fb695621391f95c1c8dbe7190fbc45c8fe1fb69621799a585fce316202` |
| [Full catalog](../../../outputs/fns-consumer/20261216-c1/front4/catalog.json) | `7b957419aa1910d6664f30cc94dbc46a39dc8870f559722ac999a94410735420` |
| [Side control catalog](../../../outputs/fns-consumer/20261216-c1/side3/catalog.json) | `18dfcf34542b4b8f3efabb4832b4ce0eb6b245492ed4959a3de5194181572657` |
| Mobile `preview.html` | `150e3d516f5e05c3fd4fed91898ade9b1bc549649ff977ec57e044ab71253cc1` |
| Full `review.html` | `8bcad8c97aa83c40d514c936ea0ed80b7df9ee0d99e6f75af939f051e630e590` |
| Side control `review.html` | `3770cdb5ffeb750af1566389a13f1d599958588bac1d0f0e4a415d78fdb1ab4f` |

For the side control, use [the three-second build](../../../outputs/squat-builds/3d1fdf4389b96e063e293627a2dde1c9c910784c060e7d08ed165d24787bf6ee/) with `air-squat-side-8a2b60b29a9169d9.zip`, its `side3.review` digest in the source checks and `side-bottom.png`. For either existing `review.html` page, pass the page path as the fifth argument to `consumer_smoke.mjs` after the fresh evidence directory.

The **mobile ZIP is 249,518 bytes** and the same film with GLB is 6,221,167 bytes. The three-second side control is 219,519 bytes. ZIP names above are the full digests. [Source checks](../../../work/fns-consumer-20261216-c1/source-checks.json) bind both front and side recordings at 3 s and 4 s. [Repack and refusal results](../../../work/fns-consumer-20261216-c1/replay-and-refusals.json) give the exact catalog, ZIP and player hashes for all eight camera, timing and model choices. All eight reproduced byte for byte from the same inputs with reversed asset insertion order. A new GPU render was not attempted.

## Measured checks

- **Native and input parity PASS.** Blender 4.5.11 LTS `4db51e9d1e1e`, MPFB 2.0.16. The original four-second report and [fresh import](../../../work/fns-consumer-20261216-c1/front4-blender.json) agree at 1.969661 µm maximum. The [three-second control](../../../work/fns-consumer-20261216-c1/side3-blender.json) also measured 1.969661 µm. Each checked 70,325 vertices and 17 watched joint heads at eight keyed and fractional times against the unchanged strict <10 µm threshold. This is symmetric nearest-vertex and joint parity, with no indexed or appearance claim. Khronos `2.0.0-dev.3.10` returned 0 errors and 1 `NODE_SKINNED_MESH_NON_ROOT` warning on the [four-second](../../../work/fns-consumer-20261216-c1/front4-gltf.json) and [three-second](../../../work/fns-consumer-20261216-c1/side3-gltf.json) models.
- **Contact replay PASS.** Fresh [four-second](../../../work/fns-consumer-20261216-c1/front4-sole.json) and [three-second](../../../work/fns-consumer-20261216-c1/side3-sole.json) reports matched the originals. At 60 Hz, 241 and 181 samples retained four fixed heel and forefoot patches. The worst gap was 0.019154 mm or less, travel 0.180472 mm or less, floor minima −0.232181 mm and −0.234198 mm and mesh seam 0 mm. Unchanged limits are gap and travel ≤1 mm, floor ≥−1 mm and closure ≤0.1 mm. The second timing is a held-out delivery control on the **same** motion. No new source transfer or geometry correction is claimed.
- **Film PASS.** The selected H.264 / yuv420p camera uses 512 × 512 pixels at 30 fps. All 120 or 90 frame timestamps and durations agreed exactly with the stream time base. Front poster frame 60 at 2.000 s measured 48.454978 dB against the decoded frame. All four still comparisons exceeded 35 dB. The existing camera ZIPs retain the original checks for every recorded frame.
- **Offline Chromium PASS.** Chromium 145.0.7632.6 ran with networking disabled. Across three deliveries and both widths, all 660 individual frame seeks and 18 fractional seeks matched the presented frame within 0.334 µs. The 120-frame and 90-frame films showed 119 and 89 successive presentation callbacks after frame zero, stopped at the end and matched midpoint RGBA across widths. Controls ended at 592.734 px and 758.375 px in 640 and 768 px tall viewports. Truncated and changed archives cleared the player. Reopen succeeded and close released both object URLs. Physical Android and iOS devices remain **NOT VERIFIED**.

| Delivery | Chromium receipt | 320 px | 960 px |
| --- | --- | --- | --- |
| Four seconds, mobile | [Playback](../../../work/fns-consumer-20261216-c1/play-mobile/journey.json) | [320](../../../work/fns-consumer-20261216-c1/play-mobile/review-320.png) | [960](../../../work/fns-consumer-20261216-c1/play-mobile/review-960.png) |
| Four seconds, model included | [Playback](../../../work/fns-consumer-20261216-c1/play-front/journey.json) | [320](../../../work/fns-consumer-20261216-c1/play-front/review-320.png) | [960](../../../work/fns-consumer-20261216-c1/play-front/review-960.png) |
| Three seconds, side | [Playback](../../../work/fns-consumer-20261216-c1/play-side/journey.json) | [320](../../../work/fns-consumer-20261216-c1/play-side/review-320.png) | [960](../../../work/fns-consumer-20261216-c1/play-side/review-960.png) |

The [isolated verification](../../../work/fns-consumer-20261216-c1/isolated-verification.json) reopened all three deliveries using a copy of the reader with no Studio builds, FNS data or Python site packages. The [real-archive tests](../../../work/fns-consumer-20261216-c1/real-final.log) include changed or missing video, model, poster and notices, duplicate members and keys, traversal, absolute paths, extra fields, unknown schemas, oversize, stale catalog, refingerprinted assets, changed source or license, forged readiness, stale Studio capability and changed player code. The 18 command-line refusals also include tempo, pause, backpack, earlier recording evidence and an existing output directory.

### Regression and next action

~~~powershell
python -S tests/source_gate.py
python -S tests/test_consumer_bundle.py --real outputs/fns-consumer/20261216-c1/front4 7b957419aa1910d6664f30cc94dbc46a39dc8870f559722ac999a94410735420 -v
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path outputs/hand-capabilities/curl-path-evening-013-review/review.zip).Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
~~~

- [Source-only gate](../../../work/fns-consumer-20261216-c1/isolated-gate.log) passed 28 Python and 20 Node tests in an isolated directory. [Full Node](../../../work/fns-consumer-20261216-c1/node-final.log) passed 51/51. The first Python run skipped 12 curl tests until the archive was supplied. [All 12](../../../work/fns-consumer-20261216-c1/curl-optional.log) passed separately. [Final Python](../../../work/fns-consumer-20261216-c1/python-final.log) passed 802/802 in 641.421 seconds with the pinned fixture enabled and zero skips. The previous independent baseline was 786 Python and 47 Node.
- **Hosted CI BLOCKED.** The active supervisor's `ALLOWED_PREFIXES` excludes `.github/workflows/` and its checkpoint stops on any disallowed path. The [workflow definition](fms-source-checks.yml) is inactive. A supervised configuration change is needed to install it as `.github/workflows/fms-source-checks.yml`. Its lightweight command is runnable now. It does not cover private media, Blender or device checks.
- All six protected files matched the supervisor's opening digests. Nine read-only app inputs matched the initial source comparison. Both build folders retained the four original camera ZIPs and their camera stills with matching hashes. The [cycle receipt](../../../work/fns-consumer-20261216-c1/result.json) binds the changed source, test logs, source checks, delivery paths and visual evidence.
- The initial browser test read a collapsed detail and the initial path test misclassified the upstream HTTPS URL. Both tests were corrected and rerun. Independent read-only review identified stale-capability and unverified-player risks. Current lookup and verification recheck both. No billing or savings estimate was made.
- Cycle 2 above exercised the fresh delivery. A trusted release catalog, reviewed mappings, qualified movement and appearance, safety signoff and rights clearance remain prerequisites for any fitness-app exposure.

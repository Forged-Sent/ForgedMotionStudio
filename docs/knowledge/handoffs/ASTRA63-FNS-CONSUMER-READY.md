# FNS offline film handoff · 16 December 2026

**Private workout access and paused frames PASS. Playback qualification PARTIAL. Release BLOCKED.** [Open the workout day](#cycle-24--preview-from-a-workout-day), [inspect a film](#cycle-23--decoded-frames-on-the-playback-device) or [prepare a private workout in Studio](../../../studio/README.md#export-workout-previews). Only **Goblet Squat + Bodyweight Only**, displayed as **Bodyweight Squat**, has films. No confirmed mappings, human approvals or Flutter integration.

Work stays on `codex/astra63-motion-continuation-20261214-235506` for draft PR #7, stacked on #6 and #5. The supervisor owns Git checkpoints. The [independent review](ASTRA63-MOTION-CONTINUATION-20261215.md#independent-final-review--15-december-2026-mst), [Cycle 13 leg study](ASTRA63-MPFB-LEGS-20261216.md) and [Cycle 14 carry study](ASTRA63-CARRY-LEGS-20261216.md) document the separate motion restrictions. This delivery reuses the original registered recordings and geometry.

## Cycle 24 · Preview from a workout day

Start at `ac3b2d92700f4d5f4f61b076ed4b7f459b2b8ce0`. [Contract](../../architecture/FNS-CONSUMER.md#workout-day-view) · [Prepared review](../../../work/fns-20261216-c24/prepare.json) · [Machine receipt](../../../work/fns-20261216-c24/result.json)

From the Studio root, run the following command and open the printed loopback URL. No Blender, FFmpeg, app checkout, authoring server or site packages are needed for playback. Stop this local host with Ctrl+C.

```powershell
$cache = 'outputs/fns-consumer/20261216-c15'
$day = 'work/fns-20261216-c24/open/day-145'
$trusted = '9d8c245739479346098df323bdfdbb4a71b4bfc4457fe51249628fd4d608bc8d'
python -S studio/consumer_host.py serve $day --host-sha256 $trusted --cache $cache
```

On **Day 145**, open **Set note** on exercise 2 and type a draft. Choose **Preview film** on that row. **Go to poster frame** shows the side view at 2.000 s. **Back to workout** or Escape returns to the list. Open the film again to resume paused at the last observed frame. Hiding the tab also releases the film. The notes survive within this page only. **Preview access → Withdraw preview** persists across restarts of that review. Use a disposable review for withdrawal tests.

| Private state | 320 × 640 touch | 960 × 768 desktop |
| --- | --- | --- |
| Previous one-row host, on arrival | [Already loaded](../../../work/fns-20261216-c24/before-320.png) | [Already loaded](../../../work/fns-20261216-c24/before-960.png) |
| Prepared day before any film request | [Exercise list](../../../work/fns-20261216-c24/faults-03/prepared-320.png) | [Exercise list](../../../work/fns-20261216-c24/faults-03/prepared-960.png) |
| Prepared side film, frame 61 of 120 | [Paused](../../../work/fns-20261216-c24/faults-03/poster-320.png) | [Paused](../../../work/fns-20261216-c24/faults-03/poster-960.png) |
| Changed response on a disposable review | [No attachment](../../../work/fns-20261216-c24/faults-03/corrupt-320.png) | [No attachment](../../../work/fns-20261216-c24/faults-03/corrupt-960.png) |
| Withdrawal request interrupted | [Unconfirmed](../../../work/fns-20261216-c24/faults-03/unconfirmed-320.png) | [Unconfirmed](../../../work/fns-20261216-c24/faults-03/unconfirmed-960.png) |
| Cold start after confirmed withdrawal | [Text only](../../../work/fns-20261216-c24/f1-side4-stock/cold-320.png) | [Text only](../../../work/fns-20261216-c24/f1-side4-stock/cold-960.png) |

### What changed in the workout

The [previous host](../../../work/fns-20261216-c24/before-ui.json) mounted the transport immediately. At either width it showed one of seven prescriptions and fetched 328,268 base64 bytes without a tap. The [new host](../../../studio/consumer_host.js) starts the access check separately. The [day view](../../../studio/consumer_day.js) shows seven ordered prescriptions and independent notes with zero initial film requests or media URLs. Only the chosen position launches the existing player. The actual note field moves with the selected row. A native dialog close could leave the old player attached. The close handler now cleans up even if the dialog has already closed, and a late event cannot close a new visit.

The original **Forged** row has fourth day off, zero-based position 1, movement ID `Goblet Squat` and setup `Bodyweight Only`. The verified cache supplies **Bodyweight Squat**. The [day projection](../../../studio/consumer_day.py) keeps just the exercise list and its header. Warmups, prayer text, calendar resolution, user accounts and saved workout history stay outside this demonstration. The six other positions get no media, even with a matching visible name.

The 2,159-byte `fms-consumer-day-host/1` record binds the `fms-consumer-session/1` and a separate local access marker. [Without site packages and with an empty executable path](../../../work/fns-20261216-c24/offline-final.json), the verified page was 59,860 bytes with no embedded media. An absent cache returned 12,971 bytes of workout text and controls without a player. Restoring the same eligible cache restored the single button. All five earlier standalone session pages and five text-only pages reproduced byte for byte.

| Bound item | SHA-256 |
| --- | --- |
| Day text | `0a9a178d254fb0c7b48df681b66220417b45e4d3fdf841b9d6d8f689317fb684` |
| Original session | `b58c7cb3e4a9726b200c0e9ecfb5edc79bb19c7db1f75f28ac786fba7cf97275` |
| Video-only ZIP, 246,200 bytes | `8858b379fea1ce6c8c9c2b3ce21304fcb41569c2276d016c871b67567f0c9829` |
| Video-only manifest | `906a88468f3357f68b5d02a51ec21cfac147b013d13576070c81bd5b2b40a97b` |
| Frame 61 native YUV420p | `0268ddd08af32162537db659377083750401edad8ae5ccb6a3fd136e9f8103fa` |

The [video-only registration](../../../work/fns-20261216-c23/sealed/side4-video.json) and [model-inclusive proof](#check-the-four-second-side-film) share MP4, poster, source and rights hashes. Nine video-only members include the manifest, attribution and five notices. The MPFB CC0 asset, separate GPL code and OpenGym MIT motion terms still apply. The H.264 recording plays once, 512 × 512 at 30 fps. The [independent FFmpeg decode](../../../work/fns-20261216-c24/independent.json) recovered all 540 registered frame hashes across the five films with 512 ticks of 1/15,360 s per frame. The four-second side poster scored 39.227824 dB against the >35 dB check. No GLB travels to the day player.

### Reproduce the day checks

Use the same `$cache` as above. Preparation reads the original plan. Retain the returned host pin independently for that new review. The test command creates and withdraws its own disposable reviews.

```powershell
$content = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content'
$plan = "$content/workouts_forged.json"
$pin = '0f2c7510d7333017a6d67edadb5e26e2ac8d2c4681b57a19a710de64a2abd6a3'
$row = 'work/fns-20261216-c15/row-145.json'
$film = '60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41'
$probe = 'work/fns-20261216-c23/sealed/side4-video.json'
$fresh = 'work/day-check-' + [guid]::NewGuid().ToString('N')
$created = python -S studio/consumer_host.py prepare $cache --cache-sha256 $pin --row $row --film-id $film --workouts $plan --include-day --out "$fresh/review" | ConvertFrom-Json
if ($LASTEXITCODE -or $created.decision -ne 'TECHNICAL_PREVIEW') { throw 'Check the cache and planned row' }
python -S studio/consumer_host.py status "$fresh/review" --host-sha256 $created.host_sha256 --cache $cache
node tests/consumer_cache_parity.mjs $cache $pin $content
node tests/consumer_host_browser.mjs "$fresh/stock" $cache $pin $plan $row $film $probe stock day
node tests/consumer_host_browser.mjs "$fresh/software" $cache $pin $plan $row $film $probe no-gpu day
```

The [crosswalk](../../../work/fns-20261216-c24/crosswalk.json) covers 218 movement IDs and four setups. Of 872 pairs, 861 are unmapped and 11 are candidates. Ten candidates are blocked, one has private films, zero are confirmed and zero are approved. [Plan coverage](../../../work/fns-20261216-c24/coverage.json) includes all 2,191 positions across 365 days. [Python and JavaScript](../../../work/fns-20261216-c24/parity-day.log) agreed on 17,528 contexts, with eight eligible Bodyweight Only positions when the fourth day is off and 20 when on. Across 140 exact film selections the checks covered 1,260 payloads and compared 1,040 projected prescription occurrences against the original app rows.

### Playback observations and limits

Chromium 145.0.7632.6 through Playwright 1.58.2 used 320 × 640 touch emulation and 960 × 768 desktop. The first [five-film sweep](../../../work/fns-20261216-c24/matrix.log) covered the three- and four-second side and front views plus four-second Low Arm. Each mode matched 1,080/1,080 native frame hashes, 1,080/1,080 paused observations and 40/40 fractional seeks. Maximum error was below 0.334 µs against a strict <10 µs limit. The original single-row host also passed both widths on the four-second side view, with 240 exact frames and 238 advancing callbacks.

| First workout sweep | Width and film runs passed | Advancing callbacks | Submission gaps | Browser drops | Time until withdrawal observed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stock NV12 | 10/10 | 1,070/1,070 | 0 | 0 | 239–901 ms |
| GPU disabled I420 | 8/10 | 1,070/1,070 | 0 | 2 | 244–903 ms |

The browser reported one dropped frame each on [Low Arm](../../../work/fns-20261216-c24/f1-low4-no-gpu/journey.json) and [three-second side](../../../work/fns-20261216-c24/f1-side3-no-gpu/journey.json), both at 320 px. The timing indicator showed complete timestamps. The independent test correctly failed both. The page now counts browser-reported drops separately for each play. On [eight controlled plays](../../../work/fns-20261216-c24/counters01/checks.json) with all 120 timestamps, an injected drop produced a visible warning at [320](../../../work/fns-20261216-c24/counters01/dropped-320.png) and [960](../../../work/fns-20261216-c24/counters01/dropped-960.png). Lost or reset counters showed unavailable. Both untouched controls reported zero.

The [final targeted repeat](../../../work/fns-20261216-c24/matrix-final.log) passed 12/12 plays at both widths. Stock covered the four-second side and both front views. GPU disabled covered the four-second side, Low Arm and three-second side. Each mode matched 660 native hashes, 660 paused times, 24 fractional seeks and 654/654 advancing callbacks. The visible counter and independent measurements both reported zero drops. No submission gaps. [Per-run results](../../../work/fns-20261216-c24/measured.json) include 59.9975–60.0047 Hz animation callbacks and withdrawal in 246–904 ms on repeat. These browser observations do not measure a physical display. The cause of the two earlier drops remains unknown.

Each workout film test checked drafts, back navigation, direct dialog close during delayed delivery and playback, immediate reopen, Escape and simulated hiding. All 100 initial list checks across the first two modes and 60 on repeat made zero media requests and created zero object URLs. Targets were at least 44 CSS pixels. Live, peer and unopened visits lost access on withdrawal. Reload and cold restart stayed text only. The [fault tests](../../../work/fns-20261216-c24/faults-03/journey.json) matched the prepared frame at 2,000,000 µs, rejected changed bytes before attachment, recovered on retry, reported interrupted withdrawal as unconfirmed and attached zero late URLs after confirmed withdrawal. The notes stayed in memory.

The [download controls](../../../work/fns-20261216-c24/negative.json) refused 116 invalid downloads before decoder probes and 416 malformed headers before payload reads. Three interrupted writes left no partial file. [Five model deliveries](../../../work/fns-20261216-c24/real.log) passed 28 inner and ten outer tests each. The exported media, original generators and source rigs are unchanged.

### Motion controls and regression

Blender 4.5.11 LTS `4db51e9d1e1e` replayed the MPFB 2.0.16 rig with 70,325 indexed vertices, 105,776 triangles and 163 joints. The [new measurements](../../../work/fns-20261216-c24/geometry.json) and native comparison results reproduced Cycle 23. Each full cycle includes 91 packed samples and 36 irregular times. Low Arm and the shorter duration are controls within the same variation.

| Recording | Times | Maximum error, µm | Off-grid maximum, µm |
| --- | ---: | ---: | ---: |
| [Counterbalance 4 s](../../../work/fns-20261216-c24/native-side4.json) | 365 | 2.679600 | 1.963165 |
| [Low Arm 4 s](../../../work/fns-20261216-c24/native-low4.json) | 365 | 2.200366 | 2.116755 |
| [Counterbalance 3 s](../../../work/fns-20261216-c24/native-side3.json) | 301 | 2.115313 | 2.115313 |

All peaks stayed below 10 µm. Gap ≤0.019154 mm and travel ≤0.180472 mm against ≤1 mm each. Floor ≥−0.234198 mm against ≥−1 mm. Skin seam zero against ≤0.1 mm, drift ≤0.235112 mm against ≤20 mm, root zero against ≤5 mm and joint closure ≤0.000002958° against ≤2°. Three [Khronos 2.0.0-dev.3.10 checks](../../../work/fns-20261216-c24/replayed/) had zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning each.

The first [full Python run](../../../work/fns-20261216-c24/python.log) stopped the carry test class at its exact calibration check, one setup error after 1,007 tests. With identical parent data, NumPy 2.3.5 and SciPy 1.17.0, [default threads](../../../work/fns-20261216-c24/fit-default.json) produced `60f9e0d3c3054367edb608c1229144132e9111459f8c4bc62d5f58ab2c7c697c`. [Single-thread execution](../../../work/fns-20261216-c24/fit-pinned.json) reproduced the registered `e0e95468b7b446ae0d7d48fcb13d385a1960bec5e59a3e728640be2c7f57f6c5`. Keep the original hash. Set both `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` before Python startup with the existing pinned curl review.

[Python 3.13.7](../../../work/fns-20261216-c24/python-pinned.log) passed 1,011/1,011 in 732.814 s, up from 1,006. This run started before the final browser counter change. [Node 22.19.0](../../../work/fns-20261216-c24/node-source-final.log) passed 129/129, up from 124. The [isolated final gate](../../../work/fns-20261216-c24/source-source-final.log) passed 178 Python and 98 Node checks from 746 source files with no private fixtures or skips. The [proposed workflow](fms-source-checks.yml) remains inactive because the guarded supervisor excludes `.github/workflows`. Hosted CI and the supervisor rerun are unverified.

**Next check** the three-second front and four-second side views on a physical phone against independently recorded display timing. Keep the previous stock failures and the software drops open. Retain the current withdrawal decision independently before wider use. Restoring an active backup or retaining a standalone copy can defeat local withdrawal. Hip and knee intersections at depth, human movement, anatomy, safety, appearance, owner artwork and redistribution review remain open. No mapping, film or exercise gained approval.

## Cycle 23 · Decoded frames on the playback device

Start at `0f4f37b2cd305aff3f5b9006ab0c317095bbd09d`. [Inspection contract](../../architecture/FNS-CONSUMER.md#inspect-decoded-frames-on-the-playback-device) · [Machine receipt](../../../work/fns-20261216-c23/result.json) · [Source and file identities](../../../work/fns-20261216-c23/inspect-03/side4.manifest.json) · [Full decode](../../../work/fns-20261216-c23/verified.json)

### Check the four-second side film

Verify the [companion page](../../../outputs/fns-consumer/20261216-c23/inspect.html) before opening it. Select the [original media ZIP](../../../outputs/fns-consumer/20261216-c16/48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2.zip) in that page. Press **Play** at frame 1. After playback, **Check every frame** tests paused timestamps and **Compare decoded frames** tests native images and both clocks. **Save inspection report** preserves the continuous run and the latest pixel comparison. Keep the JSON private. It cannot authorize playback, movement coaching or distribution.

Run from the Studio root. Both inspection commands reprobe the film with local FFprobe and FFmpeg. The browser needs only the checked HTML and ZIP. Use a new filename with `--write-inspection` to regenerate the companion. Ordinary `verify` without either option or `--probe` still needs no media tools.

```powershell
$base = 'outputs/fns-consumer/20261216-c16'
$media = "$base/48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2.zip"
$catalog = 'deb1aa4f41967f9ae933dc9beda2c375996e39fa8d52d0352b1497ebce2e3a7c'
$page = 'outputs/fns-consumer/20261216-c23/inspect.html'
$pagePin = '390c7575c613a29b1dc42bb4e6aa2c6fea27dec1f94ef9016fc8dfa253af19fa'
$verify = @('verify',$media,'--catalog',"$base/catalog.json",'--catalog-sha256',$catalog,'--movement-id','Goblet Squat','--equipment','Bodyweight Only')
$report = python -S studio/consumer_bundle.py @verify --inspection $page | ConvertFrom-Json
if ($LASTEXITCODE -or $report.inspection_sha256 -ne $pagePin) { throw 'Inspection failed' }
$trial = 'work/fns-20261216-c23/repeat-' + [guid]::NewGuid().ToString('N')
New-Item -ItemType Directory -Path $trial -ErrorAction Stop | Out-Null
python -S studio/consumer_bundle.py @verify --write-inspection "$trial/inspect.html"
$receipt = 'work/fns-20261216-c23/sealed/side4-model.json'
$timeline = 'cd815abffed7838b800de847ad5d460c4cf4d6edd27d21eecaab045d265b3630'
node tests/consumer_inspection_browser.mjs $page $pagePin $media $receipt $timeline "$trial/stock" stock faults
node tests/consumer_inspection_browser.mjs $page $pagePin $media $receipt $timeline "$trial/no-gpu" no-gpu faults
```

The 63,655-byte companion stores a registration-bound table and code. The unchanged 6,217,849-byte `fms-consumer-bundle/1` has ten members. Its `fms-consumer-catalog/1` uses the external catalog pin above. The [original outer download and rebuild commands](#verify-the-unopened-copy) still work. Every one of the [ten regenerated downloads](../../../work/fns-20261216-c23/sealed/deliveries.json) matched the earlier hash, including its ordinary player. Both camera views of 3 s and 4 s Counterbalance and the 4 s Low Arm side view are five films of **one** private variation.

| Four-second Counterbalance side | SHA-256 |
| --- | --- |
| Original Studio review | `7fab4865d03f6fae03ca8fb79b1d96e08e38f761680bbf2eefab1af34439e0e1` |
| Source projection | `3900264556ce14edc9a1d1eb98af55f352f2909dbc406656c9bc5cd1910d77eb` |
| Normalized motion | `9a765bff2ceccef48b7f616ba58b560fa27f11c09482f4f42f2b09a444ec9ca7` |
| Rights record | `1fff35c267f032542763d8e0029b388bb22711dc753eeaf698830cb703d0fb4e` |
| Manifest | `30db2b4cea21465c6705cea0be202424e148d5ce29671b377bd211b958d65ed1` |
| MP4 | `950174946b008e69bef9a50294fa1113e1ea32340c5b1ede2e6e9f9727789bb2` |
| PNG | `370e2880c47c89b805dec40b6390e22fb5a63db880040fe580712bb105ea8086` |
| GLB | `1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf` |

The [receipt](../../../work/fns-20261216-c23/sealed/side4-model.json) binds the five component notices and attribution, including MIT motion, MPFB CC0 assets and separate GPL code terms. The source projection records the builder, viewer, capture and parent revisions. No reference images or artwork grants travel with this proof. The film and model are synthetic technical fixtures. The source notes explicitly retain the arm-path conflict and missing human signoff.

### What the device can establish

| 320 × 640 | 960 × 768 |
| --- | --- |
| [Poster frame](../../../work/fns-20261216-c23/f03-side4-stock/poster-320.png) · [Completed checks](../../../work/fns-20261216-c23/f03-side4-stock/checked-320.png) · [Injected mismatch](../../../work/fns-20261216-c23/f03-side4-stock/mismatch-320.png) | [Poster frame](../../../work/fns-20261216-c23/f03-side4-stock/poster-960.png) · [Completed checks](../../../work/fns-20261216-c23/f03-side4-stock/checked-960.png) · [Injected mismatch](../../../work/fns-20261216-c23/f03-side4-stock/mismatch-960.png) |

In the [before control](../../../work/fns-20261216-c23/before-clock.json), a test changed one luma byte copied from the native frame at 2,000,000 µs. Both screens correctly reported 120/120 timestamps. Neither measured the image. In the [new run](../../../work/fns-20261216-c23/f03-side4-stock/journey.json), the same controlled change stopped the comparison at frame 61. A [second control](../../../work/fns-20261216-c23/f03-side4-stock/boundary-320.json) kept frame zero's bytes and moved its decoder clock to exactly 10 µs. It failed at frame 1. The presentation time remained zero. These are injected observations outside the ZIP. No media was altered.

The [independent raw decode](../../../work/fns-20261216-c23/independent.json) matched all 540 YUV420p hashes. The five H.264 films are 512 × 512, play once at 30 fps and advance 512 ticks of 1/15,360 s. For the selected film, PTS runs from 0 to 60,928 and ends at 61,440 ticks. The poster is numbered capture 0060 at 30,720 ticks. It measured 39.227824 dB against the decoded frame. **Both neighbors also exceeded 35 dB** at 38.083066 dB each. All ten neighboring stills across five films failed exact capture identity. [Numbered sequences and projection](../../../work/fns-20261216-c23/projection.json) · [35 refused capture cases](../../../work/fns-20261216-c23/projection-negative.json)

The [ZIP controls](../../../work/fns-20261216-c23/negative.json) rejected 116 cases before the decoder, including changed, missing and rehashed media, notices, motion, review flags, wrong equipment, unknown schemas, duplicate or redirected names and oversized input. Another 416 local and central header mutations failed before payload reads. Three interrupted writes left no partial delivery. [The companion tests](../../../tests/test_consumer_bundle.py) additionally cover repinned clocks, swapped pixels, missing proof and altered code under a recomputed page policy.

### Playback and regression results

Chromium 145.0.7632.6 with Playwright 1.58.2, offline at 320 × 640 touch and 960 × 768 desktop. [Final observations](../../../work/fns-20261216-c23/f03-summary.json) · [Earlier comparison](../../../work/fns-20261216-c23/f02-summary.json) · [Four-second mobile report](../../../work/fns-20261216-c23/f03-side4-stock/checked-320.json) · [Three-second front control](../../../work/fns-20261216-c23/f03-front3-stock/checked-320.json)

| Final comparison | Plays | Advancing callbacks | Paused native images | Fractional seeks | Submission gaps / reported drops |
| --- | ---: | ---: | ---: | ---: | ---: |
| Five model ZIPs, stock NV12 | 10 | 1,070/1,070 | 1,080/1,080 | 30/30 | 0 / 0 |
| Five model ZIPs, GPU disabled I420 | 10 | 1,070/1,070 | 1,080/1,080 | 30/30 | 0 / 0 |
| Video-only side 4 s, stock NV12 | 2 | 238/238 | 240/240 | 6/6 | 0 / 0 |

The separate timing sweep also matched 2,400/2,400 paused callbacks. Maximum time error across paused and fractional observations was below 0.334 µs against the exclusive 10 µs bound. The independent observer matched every native sweep submission. All 198 temporary URLs were released. The 48 browser controls include the two changed samples, stop and close during delayed copies, a changed ZIP and unavailable native API. In [eight additional plays](../../../work/fns-20261216-c23/quality/checks.json) all callbacks were present. An injected drop returned FAIL at both widths. A disappearing drop and missing counters each returned NOT VERIFIED. Restoring normal counters returned PASS. Device reports are unsigned and carry no approval.

**Earlier timing failures remain open.** Cycle 22 stock observed 968/1,070 advancing callbacks at 56.390–56.734 Hz animation callbacks. An [initial Cycle 23 trial](../../../work/fns-20261216-c23/trial.log) showed 110/120 timestamps, ten submission gaps and zero drops. The five films with models ran at 59.997–60.001 Hz across ten final stock trials. The [unchanged player](../../../work/fns-20261216-c23/v1-side4-stock/journey.json) also passed this time. The companion records the difference. The physical cause and device display timing remain unknown.

The first Blender process loaded the older Python template code before the HTML change and rejected the next download. [Fresh processes](../../../work/fns-20261216-c23/rig-fresh.log) checked the remaining models and all ten download hashes. The packaging harness initially lacked a local copy of the comparison receipt. A fresh `receive --probe` matched the earlier receipt before the [complete rerun](../../../work/fns-20261216-c23/pack.log). The first browser harness tried to fetch a blob under the page's restrictive policy. The final check uses the real download control and keeps that policy unchanged.

Using the [pinned curl settings](#regression-and-release), Python 3.13.7 passed [1,006 tests in 719.998 s](../../../work/fns-20261216-c23/python.log) and [1,006 in 714.347 s on the final code](../../../work/fns-20261216-c23/python-final.log). Node 22.19.0 passed [124 tests](../../../work/fns-20261216-c23/node-source-checked.log). The [isolated source check](../../../work/fns-20261216-c23/source-source-checked.log) passed 173 Python and 93 Node with 741 source files and no installed site packages or media. Zero skips. Each of the [five real deliveries](../../../work/fns-20261216-c23/final-real.log) passed 28 inner and ten outer tests. The [source gate](../../../tests/source_gate.py) now runs the inspection regressions. The [workflow proposal](fms-source-checks.yml) remains inactive because the supervisor excludes workflow paths. The earlier supervisor [access failure](../../../work/overnight/goal-directed-motion/runs/20261216-005041/cycle-0021-regression.json) is separate. Hosted CI and supervisor verification for this checkpoint are NOT VERIFIED.

### Model, catalog and release limits

The original MPFB 2.0.16 rig retains 70,325 indexed vertices, 105,776 triangles and 163 joints. Blender 4.5.11 LTS `4db51e9d1e1e` replayed film ticks, half ticks, 91 distinct packed times and 36 irregular times per model. Exact shared times count once. [Recomputed contact and joint reports](../../../work/fns-20261216-c23/geometry.log) matched the registered evidence. Each Khronos 2.0.0-dev.3.10 validation returned zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning.

| Model | Samples | Peak vs <10 µm | Irregular peak |
| --- | ---: | ---: | ---: |
| [Counterbalance 4 s](../../../work/fns-20261216-c23/native-side4.json) | 365 | 2.679600 µm | 1.963165 µm |
| [Low Arm 4 s](../../../work/fns-20261216-c23/native-low4.json) | 365 | 2.200366 µm | 2.116755 µm |
| [Counterbalance 3 s](../../../work/fns-20261216-c23/native-side3.json) | 301 | 2.115313 µm | 2.115313 µm |

Sole gap ≤0.019154 mm and travel ≤0.180472 mm against 1 mm, floor ≥−0.234198 mm against −1 mm, skin seam zero against 0.1 mm. Foot-joint drift ≤0.235112 mm against 20 mm, root closure zero against 5 mm and joint seam ≤0.000002958° against 2°. Full-film projected silhouette mismatches for the selected camera measured 112,015 pixels at authored time versus 190,489 and 190,509 at adjacent phases. All five camera recordings reproduced from the original PNGs. The hip and knee surfaces still intersect at depth.

[List and coverage commands](#verify-the-unopened-copy) · [218 IDs and 872 pairs](../../../work/fns-20261216-c23/crosswalk.json) · [365 days and 2,191 positions](../../../work/fns-20261216-c23/coverage.json) · [Python and JavaScript agreement](../../../work/fns-20261216-c23/parity.log). There are 11 candidate pairs, ten blocked and one eligible for private inspection, 861 unmapped pairs, zero confirmed and zero approved. Across 17,528 contexts the exact setup admits eight positions with the fourth day off and 20 with it on. The two implementations agreed on 140 film choices and 1,260 payloads. No loaded, tempo or pause substitute.

**Next** run the 3 s front and 4 s side inspections on a physical phone with independently observed display timing. Compare those observations with submission times, animation intervals and drop counters. Recheck current policy before use. Saved active backups and standalone copies remain outside reliable withdrawal. The permanent exercise blockers, human technique, safety, anatomy, appearance, artwork and redistribution reviews stay open. No Flutter change or product release.

## Cycle 22 · Persistent workout withdrawal

**Private host decisions PASS. Continuous playback PARTIAL. Product release BLOCKED.** Started at `fad3bcb85e12bf11e9bfe3a801fca06330af89df`. [Host contract](../../architecture/FNS-CONSUMER.md#persistent-local-withdrawal) · [Machine receipt](../../../work/fns-20261216-c22/result.json) · [Prepared review](../../../outputs/fns-consumer/20261216-c22/day-145/host.json) · [Measured selection](../../../work/fns-20261216-c22/status.json)

### Open the private Day 145 review

Run from the Studio root in PowerShell. Open the loopback URL printed by `serve`. **Close** lets you resume. **Preview access → Withdraw preview** closes this review across launches. Use a separate test review below to try withdrawal without ending the prepared example. The local draft survives closing the film and clears on page reload.

```powershell
$cache = 'outputs/fns-consumer/20261216-c15'
$review = 'outputs/fns-consumer/20261216-c22/day-145'
$trusted = '965caa5ba0cd95ffbcfb7f98023db2119d592c1d2f55fb9ccd3186921abe90c9'
python -S studio/consumer_host.py status $review --host-sha256 $trusted --cache $cache
python -S studio/consumer_host.py serve $review --host-sha256 $trusted --cache $cache
```

The review shows **Bodyweight Squat**, prescribed as **3 x 6-8 (RPE 7, rest 90 sec)**. It retains Forged day 145, zero-based position 1, fourth day off, exact movement ID `Goblet Squat` and `Bodyweight Only`. The private side film shows a synthetic Counterbalance squat on the technical MPFB model. Visible hip and knee intersections remain open.

| Browser state on the same exercise | 320 × 640 touch | 960 × 768 |
| --- | --- | --- |
| Side camera at 2.000 s | [Frame 61](../../../work/fns-20261216-c22/h03-side4-no-gpu/review-320.png) | [Frame 61](../../../work/fns-20261216-c22/h03-side4-no-gpu/review-960.png) |
| Access and separate timing checks | [Control](../../../work/fns-20261216-c22/h03-side4-no-gpu/access-320.png) | [Control](../../../work/fns-20261216-c22/h03-side4-no-gpu/access-960.png) |
| Withdrawal during the visit | [Draft retained](../../../work/fns-20261216-c22/h03-side4-no-gpu/withdrawn-320.png) | [Draft retained](../../../work/fns-20261216-c22/h03-side4-no-gpu/withdrawn-960.png) |
| New browser and Python process | [Text only](../../../work/fns-20261216-c22/h03-side4-no-gpu/cold-320.png) | [Text only](../../../work/fns-20261216-c22/h03-side4-no-gpu/cold-960.png) |

These captures use GPU-disabled Chromium and disposable host folders. The cold screenshots contain a new test draft entered after the restart. The application has no integration or saved workout changes.

### Reproduce the exercise selection

The [model-inclusive ZIP](../../../outputs/fns-consumer/20261216-c16/48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2.zip) and [original installation](../../../outputs/fns-consumer/20261216-c15/cache.json) remain intact. The video-only session reuses `fms-consumer-bundle/1`. The host folder holds one pinned record and one local access value. Keep its printed fingerprint independently. Each new review intentionally gets a different fingerprint.

```powershell
$content = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content'
$workouts = "$content/workouts_forged.json"
$row = 'work/fns-20261216-c15/row-145.json'
$film = '60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41'
$pin = '0f2c7510d7333017a6d67edadb5e26e2ac8d2c4681b57a19a710de64a2abd6a3'
$fresh = 'work/host-' + [guid]::NewGuid().ToString('N')
New-Item -ItemType Directory -Path $fresh -ErrorAction Stop | Out-Null
python -S studio/consumer_bundle.py list --movements "$content/movements.json" --out "$fresh/crosswalk.json"
node --experimental-default-type=module tests/consumer_cache_parity.mjs $cache $pin $content
$created = python -S studio/consumer_host.py prepare $cache --cache-sha256 $pin --row $row --film-id $film --workouts $workouts --out "$fresh/review" | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $created.decision -ne 'TECHNICAL_PREVIEW') { throw 'Check the pinned sources and row' }
$created.host_sha256
python -S studio/consumer_host.py withdraw "$fresh/review" --host-sha256 $created.host_sha256
python -S studio/consumer_host.py status "$fresh/review" --host-sha256 $created.host_sha256 --cache $cache
```

The last command deliberately returns `TEXT_ONLY`, `WITHDRAWN` and exit 1. The withdrawal command itself exits 0 after readback. The [browser check](../../../tests/consumer_host_browser.mjs) prepares its own reviews and takes separate evidence destinations. It needs the previously probed video receipt, Python, Node and Playwright.

```powershell
$probe = 'work/fns-20261216-c16/side4-video.json'
node tests/consumer_host_browser.mjs "$fresh/stock" $cache $pin $workouts $row $film $probe stock
node tests/consumer_host_browser.mjs "$fresh/software" $cache $pin $workouts $row $film $probe no-gpu
```

### What survives a restart

- [Before](../../../work/fns-20261216-c22/before-host.json), the standalone file correctly removed its 328,268-character embedded payload during a visit. Reload and fresh Chromium both opened it again at both widths. That disconnected format still works independently. Its regenerated session HTML has a new hash. Keep the matching page receipt for each revision.
- [After](../../../work/fns-20261216-c22/offline.json), the 47,001-byte host page contains no ZIP. The host provides fresh bytes only for the checked row. With no site packages and an empty executable search path, the prepared review reopened the original installation and a new one, preserved all nine member hashes and refused a missing installation. The 8,609-byte fallback contained zero media bytes. Reconnecting the unchanged cache restored playback while the review was active.
- [The first prototype](../../../work/fns-20261216-c22/renamed-before.json) only renamed the access value. Reversing the rename brought back all 246,200 bytes. [The fix](../../../work/fns-20261216-c22/renamed-after.json) consumes the random value by replacing it with a terminal marker. Renaming it now yields zero bytes. A marker from another review also fails. An attempt spanning both prototype layouts refused the earlier marker. Cold-start tests below use the final layout.
- [Real negative controls](../../../work/fns-20261216-c22/negative-host.json) refused 46 changed files, 46 missing files, ten removed source or timeline registrations, 24 wrong requests and eight host mutations. Each of five films opened and withdrew independently. A full restoration of the original saved active value can still restore the 246,200 bytes. Trust the local host storage. This is no defense against backup rollback, an independent copy or power loss.
- [Crosswalk](../../../work/fns-20261216-c22/crosswalk.json) and [coverage](../../../work/fns-20261216-c22/coverage.json) reproduced 218 IDs, 872 pairs, 11 candidates, ten blocked candidates, 861 unmapped pairs and zero confirmations or approvals. [Python and JavaScript](../../../work/fns-20261216-c22/parity-final.json) matched all 17,528 contexts across 2,191 plan positions, four setups and both fourth-day settings. Exactly eight Bodyweight Only positions among 1,723 active with day four off and 20 of 2,139 with it on. Five films per eligible position gave 140 successful selections with 1,260 checked files. No loaded, pause or tempo substitution.

### Film and rig identity

[The fresh installation](../../../work/fns-20261216-c22/install.json) reproduced the cache digest. The four-second side film uses H.264 at 512 × 512, 30 fps, 120 frames, single play. The [independent decode](../../../work/fns-20261216-c22/independent.json) and [cache probes](../../../work/fns-20261216-c22/cache-verify.json) agree across all 540 YUV420p frames at 512 ticks per frame and 1/15,360 s. Its poster at zero-based frame 60 measured 39.227824 dB against >35. Source motion is synthetic under MIT. MPFB core assets carry CC0 and the GPL tool notice stays separate. No research pixels or branded garments.

| Item | SHA-256 |
| --- | --- |
| [Video ZIP](../../../work/fns-20261216-c16/side4-video.json) | `8858b379fea1ce6c8c9c2b3ce21304fcb41569c2276d016c871b67567f0c9829` |
| [MP4](../../../outputs/fns-consumer/20261216-c15/60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41/preview.mp4) | `950174946b008e69bef9a50294fa1113e1ea32340c5b1ede2e6e9f9727789bb2` |
| [Poster](../../../outputs/fns-consumer/20261216-c15/60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41/poster.png) | `370e2880c47c89b805dec40b6390e22fb5a63db880040fe580712bb105ea8086` |
| [Source manifest with renderer and tool revisions](../../../outputs/fns-consumer/20261216-c15/60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41/manifest.json) | `906a88468f3357f68b5d02a51ec21cfac147b013d13576070c81bd5b2b40a97b` |
| Normalized motion | `9a765bff2ceccef48b7f616ba58b560fa27f11c09482f4f42f2b09a444ec9ca7` |
| Source record | `3900264556ce14edc9a1d1eb98af55f352f2909dbc406656c9bc5cd1910d77eb` |
| Rights record | `1fff35c267f032542763d8e0029b388bb22711dc753eeaf698830cb703d0fb4e` |
| Counterbalance 4 s GLB | `1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf` |

[Blender 4.5.11 LTS](../../../work/fns-20261216-c22/geometry.json) build `4db51e9d1e1e` and MPFB 2.0.16 reproduced the earlier measurements on 70,325 indexed vertices, 105,776 triangle triples and 163 joints. [Counterbalance 4 s](../../../work/fns-20261216-c22/native-side4.json), [Low Arm 4 s](../../../work/fns-20261216-c22/native-low4.json) and [Counterbalance 3 s](../../../work/fns-20261216-c22/native-side3.json) peaked at 2.679600, 2.200366 and 2.115313 µm against <10 at 365, 365 and 301 distinct times. Each includes 91 packed keys and 36 irregular probes. Irregular peaks were 1.963165, 2.116755 and 2.115313 µm. [Strict motion and sole reports](../../../work/fns-20261216-c22/replayed/) matched. Gap ≤0.019154 and travel ≤0.180472 mm against ≤1, floor ≥−0.234198 against ≥−1 mm and zero skin seam against ≤0.1 mm. Three Khronos 2.0.0-dev.3.10 validations returned zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning per model. These are held-out settings of one variation.

### Cold starts and playback measurements

The [prepared example at 320 px](../../../work/fns-20261216-c22/faults-01/prepared-320.png) and [960 px](../../../work/fns-20261216-c22/faults-01/prepared-960.png) stayed active. In [separate test folders](../../../work/fns-20261216-c22/faults-01/journey.json), both widths rejected a corrupt response, reopened the correct camera and preserved the draft on a failed withdrawal request. The browser explicitly reported that the withdrawal was unconfirmed. A confirmed CLI withdrawal with an earlier successful film response still pending left zero media URLs and no attached video. The [PowerShell replay](../../../work/fns-20261216-c22/repro.log) reproduced the command decisions.

[Matched comparisons](../../../work/fns-20261216-c22/measurements.json) use Chromium 145.0.7632.6 and Playwright 1.58.2. Each cell links to one completed lifecycle at both widths. Counts are advancing video callbacks at 320 / 960 after the separately observed initial frame. Every tested host uses the final access format in this table. Each run also tested losing the first server, a permitted restart and withdrawal observed from another process.

| Film and day | Stock Chromium | GPU disabled | Required per width |
| --- | --- | --- | --- |
| Counterbalance side 4 s · 145 | [107 / 107](../../../work/fns-20261216-c22/h02-side4-stock/journey.json) | [119 / 119](../../../work/fns-20261216-c22/h03-side4-no-gpu/journey.json) | 119 |
| Counterbalance front 4 s · 145 | [109 / 107](../../../work/fns-20261216-c22/h04-front4-stock/journey.json) | [119 / 119](../../../work/fns-20261216-c22/h03-front4-no-gpu/journey.json) | 119 |
| Low Arm side 4 s · 362 | [107 / 108](../../../work/fns-20261216-c22/h02-low4-stock/journey.json) | [119 / 119](../../../work/fns-20261216-c22/h03-low4-no-gpu/journey.json) | 119 |
| Counterbalance side 3 s · optional day 6 | [81 / 81](../../../work/fns-20261216-c22/h02-side3-stock/journey.json) | [89 / 89](../../../work/fns-20261216-c22/h04-side3-no-gpu/journey.json) | 89 |
| Counterbalance front 3 s · 145 | [81 / 80](../../../work/fns-20261216-c22/h02-front3-stock/journey.json) | [89 / 89](../../../work/fns-20261216-c22/h02-front3-no-gpu/journey.json) | 89 |

- **Host decisions PASS.** All 20 completed width checks released their media. After withdrawal both reload and a new browser and Python process requested just the document and received no film. Time from initiating the action until both pages showed withdrawal was 847–893 ms, including browser interaction. Each mode released all 100 object URLs. Controls measured at least 44 CSS px.
- **Decoded frames PASS.** Each mode matched 1,080/1,080 native frame hashes, 40 fractional seeks and 1,080 paused checks. Maximum error <0.334 µs against <10. The complete comparisons had zero reported drops.
- **Stock continuous playback FAIL.** 968/1,070 advancing observations. The presentation counters skipped 102 numbers. Animation callbacks ran at 56.390–56.734 Hz. The player reported incomplete timing on every stock play. [The first front-camera trial](../../../work/fns-20261216-c22/h02-front4-stock/journey.json) also lost its browser during a 960 px screenshot. Its replacement completed the withdrawal proof and retained the timing failure.
- **GPU-disabled continuous playback PARTIAL.** The completed comparisons above recorded 1,070/1,070 advances and 60.001–60.005 animation callbacks per second. Three further 320 px observations recorded all 90 video timestamps but one reported drop apiece. This independently failed the gate and stopped those runs. See [side](../../../work/fns-20261216-c22/h03-side3-no-gpu/journey.json), [front](../../../work/fns-20261216-c22/h03-front3-no-gpu/journey.json) and [front after full regression](../../../work/fns-20261216-c22/h04-front3-no-gpu/journey.json). The last two front trials both failed.
- The standalone page also missed callbacks in [stock](../../../work/fns-20261216-c22/session-stock/journey.json) and passed with [GPU disabled](../../../work/fns-20261216-c22/session-no-gpu/journey.json). Two independent comparisons of the previous file and current HTML showed gaps on both at roughly 56 Hz even without the host. Both reached 120/120 with GPU disabled and with Chromium headless shell at roughly 60 Hz. [First](../../../work/fns-20261216-c22/clock1.json) · [Second](../../../work/fns-20261216-c22/clock2.json). This correlation does not measure the physical display or identify a driver fault. No playback rate, source clock or gate changed.

### Regression and next check

[Final Python](../../../work/fns-20261216-c22/python-final.log) 3.13.7 with pinned curl passed 1,002 tests in 677.610 s after the [initial 1,001](../../../work/fns-20261216-c22/python.log). [Node](../../../work/fns-20261216-c22/node-source-frozen.log) 22.19.0 passed 116 tests. The [isolated gate](../../../work/fns-20261216-c22/source-source-frozen.log) passed 169 Python and 85 Node tests with 736 source files and no private fixtures. Zero skips. Three real model deliveries each passed 24 inner and ten outer checks. The initial HTTP test double omitted the request line. [Corrected host and session tests](../../../work/fns-20261216-c22/focused-sealed.log) passed 21/21. The active supervisor excludes `.github/workflows` from its allowed paths. The [proposed workflow](fms-source-checks.yml) remains inactive. Hosted CI and independent supervisor verification are **NOT VERIFIED**.

**Next** compare decoder counters and presentation timestamps against measured display timing on a physical phone, starting with the three-second front recording. Retain the callback gaps and drop vetoes. Require trusted storage that can reject restored active backups before using withdrawal in production. The one mapped private candidate has no technique, movement, safety, anatomy, appearance, artwork or redistribution approval. Carry still fails [prior grip retention and loaded gait](ASTRA63-CARRY-UPPER-20261216.md). Curl, high bar, Jump and Pushup stay blocked. No new exercise, motion, rig, apparel or Flutter change.

## Cycle 19 · Studio workout exports

**Private technical check PASS.** Started at `17c8b9973d439123bf319682c715991272449d25`. [Contract](../../architecture/FNS-CONSUMER.md#studio-workout-exports) · [Machine receipt](../../../work/fns-20261216-c19/result.json) · [Private ZIP](../../../outputs/fns-consumer/20261216-c19/private-workout-a71573e66fe0.zip) · [Selection](../../../work/fns-20261216-c19/accepted/selection-320.json)

**For the author** open **Export workout previews** in Exercise Studio. Choose the five recordings and tick **+ 3D** on **Counterbalance · 4 s · side** only. Or open **Load a saved selection** and use the linked file and its separately kept digest. Choose **Prepare ZIP**, then **Watch before downloading**. To return after a reload, save the selection and keep its checksum. **Prepare again** compares against the first download of the same choices in this visit.

| Step | 320 px touch | 960 px desktop |
| --- | --- | --- |
| Connect a missing catalog | [Reconnect](../../../work/fns-20261216-c19/live-04/disconnected-320.png) | [Reconnect](../../../work/fns-20261216-c19/live-04/disconnected-960.png) |
| Choose recordings | [First visit](../../../work/fns-20261216-c19/live-03/start-320.png) | [First visit](../../../work/fns-20261216-c19/live-03/start-960.png) |
| Restore the named camera ZIP and retry | [Missing recording](../../../work/fns-20261216-c19/live-03/missing-320.png) | [Missing recording](../../../work/fns-20261216-c19/live-03/missing-960.png) |
| Inspect the actual side film at 2.000 s | [Poster frame](../../../work/fns-20261216-c19/live-03/watch-320.png) | [Poster frame](../../../work/fns-20261216-c19/live-03/watch-960.png) |
| Check the unopened download | [Matching copy](../../../work/fns-20261216-c19/live-03/matched-320.png) | [Matching copy](../../../work/fns-20261216-c19/live-03/matched-960.png) |
| Play the unpacked copy offline | [Side film](../../../work/fns-20261216-c19/play-stock/film-1-320.png) | [Side film](../../../work/fns-20261216-c19/play-stock/film-1-960.png) |

**For offline review** use **Check an unopened copy** or compare its SHA-256 with the value below before opening it. Extract the outer ZIP once. In `part-001`, open `preview.html` and choose the ZIP next to it. Select **Bodyweight Only → Day 145 → 2 · Bodyweight Squat → Counterbalance · 4 s · side**. This is a private, unapproved MPFB technical recording. Hip and knee intersections remain visible at depth.

### Connect the original inputs

Run the first PowerShell block in [Reproduce the checked catalog](#reproduce-the-checked-catalog) from the repository root. It sets the recipe, run, diagnostic, selection and catalog variables and verifies the original snapshot. Keep the read-only app sources and the installed FFmpeg tools available. The server prints its local page address.

```powershell
$serverArgs = @(
  '--film-library', "$content/movements.json", $book[1], $book[2],
  '--film-run', $runs[1],
  '--authoring', "$content/workouts_forged.json", "$path/authoring", $pin
) + ($diag -replace '^--diagnostic$', '--authoring-diagnostic')
python studio/serve.py --port 0 @serverArgs
```

Stop the interactive server before running the independent browser check below. It starts its own loopback servers. The selection SHA-256 is `a0abcbb1e4135d68f0edd7141022d6c0970100245ee8d0864b94b8fbd2e86b39`. This example checks the exact registered batch. Different choices require their own digests.

```powershell
$download = 'outputs/fns-consumer/20261216-c19/private-workout-a71573e66fe0.zip'
$transfer = 'a71573e66fe024cf92ec4ade6f1639830b19f4310bd0741610d4e8329c502108'
if ((Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash -ne $transfer) { throw 'Download differs' }
$proof = 'work/preview-' + [guid]::NewGuid().ToString('N')
node tests/exercise_export_browser.mjs "$proof-live" $selection[1] $selection[2] $transfer @serverArgs
Expand-Archive -LiteralPath $download -DestinationPath "$proof-batch"
python -S studio/consumer_batch.py verify "$proof-batch" --batch-sha256 $batch --probe
$part = "$proof-batch/part-001"
$library = 'c40ff5ba83d62ee73e0df771884aef28fafea806261fd382a5f31cd475e2feee'
$player = '309a2f6886ed192b47cad50623fcd738ec0d54570f6008c781b6f2bb1c7378c8'
node studio/consumer_library_smoke.mjs "$part/library.json" $library "$part/preview.html" $player "$proof-stock" stock
node studio/consumer_library_smoke.mjs "$part/library.json" $library "$part/preview.html" $player "$proof-no-gpu" no-gpu
python studio/consumer_bundle.py audit-run --run b9d0a7469fe34deba8b6c37944482c95 --receipt-sha256 8d19569e1d7b57693a5af22beca7a4be36e5ad1d3738031babf44851dd16d660 --arm-path counterbalance --seconds 4
```

### Selection, delivery and source recovery

- [Before](../../../work/fns-20261216-c19/witness/journey.json), both widths lost five choices on reload. The catalog had no file input. The separate 1 KiB build settings control rejected the 1,061-byte selection. Zero job posts and no batch link. Studio now accepts the original selection in a dedicated 64 KiB control. A correct file and independent checksum restore all five choices with zero submissions.
- [The browser](../../../work/fns-20261216-c19/live-03/journey.json) kept the exact selection when Low Arm was absent, named the missing camera and offered a retry. Reconnecting the original run on the same page restored export. It rejected a wrong pin, a short copy, an altered copy and a corrupt response. Clearing or cancelling while waiting left no stale link. A failed poster URL allocation released the video URL and a second open succeeded. Choosing in reverse order reproduced the saved selection. An early test read URL totals after reload. Recording them before navigation fixed the test. A separate [failed desktop check](../../../work/fns-20261216-c19/live-02/journey.json) measured the video top at −0.046875 px. Adding scroll margin and a film label moved it to 37.875 px. The 320 px top is 38.296875 px. All measured playback targets are at least 44 px.
- [Exact transfer](../../../work/fns-20261216-c19/offline.log) of 7,471,563 bytes. All five members matched a fresh [CLI export](../../../work/fns-20261216-c19/export.log) and the previous batch. The batch digest is `279559192e3fc09a3d1895855727538eae4313b11c6a8abde2a75a27fe3c8578`. The 7,143,501-byte library ZIP `3d6e18892eb4f9f43433aa871cf02ab20507d03a4ed5e8dc5ccdaeb540c26311` contains five MP4s, five stills, one chosen model and all notices. Synthetic motion under MIT, MPFB core assets under CC0 and separate GPL tool notice. No research media or branded apparel. [Reopened probes](../../../work/fns-20261216-c19/offline-verify.log) matched.
- [Alternate deliveries](../../../work/fns-20261216-c19/alternates.json) reopened at 499,307 bytes for one short video, 1,499,737 for all videos and 31,358,578 for all five with models. Ten simulated source or decoded timeline withdrawals, missing decoders and a withdrawal after packaging all returned zero media. Restoring the inputs reproduced the original transfer. A saved copy cannot discover a later withdrawal. The browser supports a single library part up to 32 MiB and a complete transfer up to 33 MiB. Use the CLI for larger sets.
- [Crosswalk](../../../work/fns-20261216-c19/crosswalk.json) and [coverage](../../../work/fns-20261216-c19/coverage.json) reproduced 218 IDs across four setups. Eleven candidate pairs, ten blocked, 861 unmapped, zero confirmed or approved. Eight eligible positions of 1,723 active with day four off and 20 of 2,139 on. [Negative controls](../../../work/fns-20261216-c19/negative.json) admitted five of 4,360 equipment and film combinations and refused 4,355. All 242 nonempty selections validated as requests. All 56 altered inputs refused. [Catalog checks](../../../work/fns-20261216-c19/accepted/journey.json) covered all 142 records and 872 pairs at both widths. All twelve saved settings reentered Studio validation. Four selectable films without the Low Arm run and five with it. No site packages and no book gave zero checked settings and films.

### Media and movement evidence

[Chromium 145.0.7632.6 and Playwright 1.58.2](../../../work/fns-20261216-c19/playback.json) covered 320 × 640 touch and 960 × 768. [The final run](../../../work/fns-20261216-c19/live-04/journey.json) started with the catalog disconnected, then the run missing. **Reconnect** and **Try again** restored both without reloading. Each width passed 17 recovery and delivery checks. Both complete live runs made two downloads per width. All eight files matched the primary transfer. [A two-tab test](../../../work/fns-20261216-c19/shared-01/journey.json) also exercised all three alternate sizes. The short request met a [busy server](../../../work/fns-20261216-c19/shared-01/busy.png) while the five-model export ran. Retry kept the selection and returned the expected 499,307 bytes. Switching the large selection to video alone released the old preview. The three poster jumps showed frame 46 of 90 at 1.500 s and all 9 URLs were released.

Each full live run and each offline mode ([stock](../../../work/fns-20261216-c19/play-stock/journey.json) and [GPU disabled](../../../work/fns-20261216-c19/play-no-gpu/journey.json)) passed 1,080 seeks, 30 fractional probes, 1,080 paused checks and 1,070 advancing callbacks. Maximum presentation timestamp error <0.334 µs against <10. Zero reported drops. All 30 URLs per live run and 32 per offline mode released. Live and offline stock matched 1,080/1,080 RGBA samples. Stock and GPU disabled matched 0/1,080. Physical display timing and earlier intermittent drops remain open. [Independent FFmpeg decode](../../../work/fns-20261216-c19/independent.json) with `2025-10-01-git-1a02412170` matched 540/540 YUV420p frames, H.264 at 512 square, 30 fps and 512 ticks per frame at 1/15,360 s. The fresh four-second front and side posters measured 39.123774 and 39.227824 dB against >35 at zero-based frame 60.

[Fresh Generate](../../../work/fns-20261216-c19/generate-01/journey.json) loaded the four-second Counterbalance settings at 320 px and started one job. [Audit](../../../work/fns-20261216-c19/audit.json) checked 60 inputs, 121 strict samples, eight Blender and 136 viewer samples. Peak errors were 1.969661 and 0.227282 µm against <10. Both camera exports retained 9/9 media and notice hashes. Ten input digests, the validator timestamp and dependent manifests changed. Both new ZIPs were refused as unregistered. Only the registered inputs yielded the repeatable download. [Comparison](../../../work/fns-20261216-c19/witness-final.json) · [28 squat and two carry packages reopened](../../../work/fns-20261216-c19/generators.json)

[Blender and MPFB](../../../work/fns-20261216-c19/geometry.json) reproduced the prior results on 70,325 indexed vertices, 105,776 triangle triples and 163 heads. Blender 4.5.11 LTS `4db51e9d1e1e` with MPFB 2.0.16. [Counterbalance 4 s](../../../work/fns-20261216-c19/native-side4.json), [Low Arm 4 s](../../../work/fns-20261216-c19/native-low4.json) and [Counterbalance 3 s](../../../work/fns-20261216-c19/native-side3.json) covered 365, 365 and 301 distinct times, including 91 packed keys and 36 irregular probes each. Peaks 2.679600, 2.200366 and 2.115313 µm against <10. Irregular peaks 1.963165, 2.116755 and 2.115313 µm. [Strict, sole and Khronos checks](../../../work/fns-20261216-c19/replayed/) measured gap ≤0.019154 and travel ≤0.180472 mm against ≤1, floor ≥−0.234198 against ≥−1, seam zero against ≤0.1 mm, foot drift ≤0.235112 against ≤20 mm, root zero against ≤5 mm and joint loop ≤0.000002958° against ≤2°. Khronos 2.0.0-dev.3.10 returned zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning per model. These are arm, timing and camera controls within one variation.

### Regression and open decisions

Python 3.13.7 with the pinned curl fixture passed [971 tests](../../../work/fns-20261216-c19/python.log), then [972 in 596.076 s](../../../work/fns-20261216-c19/python-final.log) including preview ranges. Node 22.19.0 passed [111](../../../work/fns-20261216-c19/node-source-seal.log). The [source gate](../../../work/fns-20261216-c19/source-source-seal.log) ran 157 Python and 80 Node tests in a separate 726-file snapshot. Zero skips. Three actual model deliveries each passed 24 inner and ten outer checks. Reproduce with `python -m unittest discover -s tests -v` with the pinned curl fixture, `node --test tests/*.test.mjs` and `python -S tests/source_gate.py`. The supervisor excludes `.github/workflows` from its checkpoint paths. Hosted CI and the Cycle 19 supervisor run are **NOT VERIFIED**. The previous supervisor lacked access to private fixtures. No permissions changed.

**Next** observe a first-time author reconnecting an original and opening the correct day and camera offline. Require a second family to qualify against its own rights, contacts, movement and shape checks. Carry still lacks two pads on each hand and a qualifying loaded gait. Curl elbow shape, high bar, Jumping Jacks and Pushup retain their separate restrictions. No change to the rig or source motion. Human technique, movement, safety, anatomy, appearance, owner artwork and redistribution decisions are pending. No app integration or release.

## Cycle 18 · Exercise catalog and batch selection

**Private catalog and selected batch PASS. Two local builders exercised. One variation has consumer films. Release BLOCKED.** Started at `eafb9eab596c7dd8f0a883f090ad37fbe2553f10`. [Contract](../../architecture/FNS-CONSUMER.md#browse-variations-and-choose-a-private-batch) · [Receipt](../../../work/fns-20261216-c18/result.json) · [Authoring at 320 px](../../../work/fns-20261216-c18/accepted/selection-320.png) · [960 px](../../../work/fns-20261216-c18/accepted/selection-960.png)

Open the [private catalog](../../../outputs/fns-consumer/20261216-c18/authoring/index.html) locally after verification. **Variations** finds an exact Studio or research record. Choose **Checked Studio settings** for the four air squat or two diagnostic carry configurations. Save one file, then load it in **Save or load build settings** in Exercise Studio. Only Studio can start the review. A cold parent must first be prepared there.

**Workout lookup** requires the original movement ID and equipment. Select **Goblet Squat** and **Bodyweight Only**. Choose any recordings and the individual GLBs to include. **Review selection** shows all chosen films, including choices from earlier searches. **Clear selection** removes them. **Save selection** writes only the request. The checked example chose all five MP4s and only the four-second Counterbalance side GLB.

To watch, open the [offline player](../../../outputs/fns-consumer/20261216-c18/batch/part-001/preview.html) and choose its [sibling ZIP](../../../outputs/fns-consumer/20261216-c18/batch/part-001/3d6e18892eb4f9f43433aa871cf02ab20507d03a4ed5e8dc5ccdaeb540c26311.zip). Select **Bodyweight Only → Day 145 → 2 · Bodyweight Squat → Counterbalance · 4 s · side**. [Playback at 320 px](../../../work/fns-20261216-c18/play-stock/film-1-320.png) · [960 px](../../../work/fns-20261216-c18/play-stock/film-1-960.png). The original MPFB technical preview has visible hip and knee intersections at depth. Keep it private.

### Reproduce the checked catalog

Run from the Studio root with the installed builder dependencies. The two app inputs are read-only. The additional producer run supplies the Low Arm review. The three diagnostic ZIPs are optional for a new snapshot. This example uses them to reproduce the exact catalog. Keep every digest independently of the files it checks.

```powershell
$content = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content'
$base = @('--movements', "$content/movements.json", '--workouts', "$content/workouts_forged.json")
$book = @('--recipes', 'work/fns-consumer-20261216-c4/final/recipes.json', 'e6239356a356328842f8ba5134f6c4005a62474c09a446b738493b912eb1c05e')
$runs = @('--run', '2fcf343e137548dba44e0bb698df0253')
$diag = @(
  '--diagnostic', 'farmers-carry-two-dumbbells', 'outputs/animation-recipes/carry-152d6bfba8bc4124/review.zip', '4d22685551956ba7749949ef45a446127fa007ef2f3d01a1b75902472e4e6b44',
  '--diagnostic', 'farmers-carry-two-dumbbells', 'outputs/animation-recipes/carry-394e8aba833e4ac0/review.zip', 'dd8c3f88d89e942c823123b1ff9419e34222876ac5edbf73b7c4091d57eb2a3b',
  '--diagnostic', 'standing-single-arm-dumbbell-supinated-biceps-curl', 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip', '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
)
$path = 'outputs/fns-consumer/20261216-c18'
$pin = '05705efe33ab2f16b7d4a04c6dfa44cb6e0993e411818cdac3009f3d98c253ef'
$selection = @('--selection', 'work/fns-20261216-c18/accepted/selection-320.json', 'a0abcbb1e4135d68f0edd7141022d6c0970100245ee8d0864b94b8fbd2e86b39')
$batch = '279559192e3fc09a3d1895855727538eae4313b11c6a8abde2a75a27fe3c8578'
python studio/consumer_authoring.py verify @base @book @runs @diag --catalog "$path/authoring" $pin
python -S studio/consumer_batch.py verify "$path/batch" --batch-sha256 $batch --probe
```

Use new folders for a rebuild. The export below reuses the saved selection only if the freshly compiled catalog still matches. For a different selection, supply its own file and reviewed SHA-256. Do not replace a missing review with a similar name or newly rendered ZIP.

```powershell
$fresh = 'work/author-' + [guid]::NewGuid().ToString('N')
python studio/consumer_authoring.py build @base @book @runs @diag --out "$fresh/authoring"
python studio/consumer_authoring.py export @base @book @runs @diag --catalog "$fresh/authoring" $pin @selection --out "$fresh/batch"
python studio/consumer_bundle.py list --movements "$content/movements.json"
python studio/consumer_bundle.py coverage @base @book
python studio/consumer_bundle.py audit-run --run 28c205d9befd4b8884c9b567cf764e08 --receipt-sha256 71e5505e70797df9099680d2f021903b34bb99f6b081222309b9be5f2de9d45a --arm-path counterbalance --seconds 4
```

### What the author can select

| Check | Result |
| --- | --- |
| Research and Studio identity | 139 research IDs in 91 families with 170 references. Six profiles intersect those IDs at air squat, jumping jack and push-up. The union has 142 IDs, including 136 research-only. An inner join would lose carry, curl and high bar. An exact `air-squat` search excludes `chair-squat`, including when a filter hides the requested ID. |
| [Current equipment map](../../../work/fns-20261216-c18/crosswalk.json) | 218 IDs × four setups. Four IDs have 11 candidate pairs, ten blocked. 861 pairs unmapped. Zero confirmed or approved. Loaded Backpack Carry and a two-dumbbell carry stay distinct. |
| [Workout coverage](../../../work/fns-20261216-c18/coverage.json) | The plan uses 122 IDs in 2,191 source positions. With day four off, eight of 1,723 active positions have private film choices for Bodyweight Only. With it on, 20 of 2,139 do. Zero for other setups. A candidate for Jumping Jack has no plan positions. |
| [Installed inputs](../../../work/fns-20261216-c18/witness-final.json) | Previously all five registered entries could be listed even when the Low Arm ZIP was missing. Now four selectable and one `review-missing` without the named run, five with it. Without site packages and without a book, all 142 records remain visible, with zero checked settings and zero films. |
| [Negative controls](../../../work/fns-20261216-c18/negative.json) | 4,360 pair and film combinations. Exactly five admitted and 4,355 refused. All 242 nonempty combinations of omit, video or video plus model validated as selections. All 56 altered inputs refused, including independent withdrawal of five source pins and five decoded timelines. |
| [CLI exports](../../../work/fns-20261216-c18/cli-cases.json) | Reopened two available films without the extra run and one short film alone. Missing selection input, changed installation, wrong setup and repeated output option left no destination. The [primary batch](../../../outputs/fns-consumer/20261216-c18/batch/batch.json) has one 7,143,501-byte ZIP. The [library](../../../outputs/fns-consumer/20261216-c18/batch/part-001/library.json) pins five H.264 films at 512 × 512 and 30 fps, posters, notices and one GLB. |

The [catalog JSON](../../../outputs/fns-consumer/20261216-c18/authoring/catalog.json) is 257,540 bytes. The 363,188-byte page SHA-256 is `3670c81c55c0558209449f97e80099df69e68738481386ed21bf9fc5794d995e`. Its recorded rights describe MIT synthetic motion and MPFB 2.0.16 CC0 assets with the separate GPL add-on notice. No apparel or third-party research media is included. Carry and curl are evidence-only inputs to this catalog. The [curl review](../../../work/fns-20261216-c18/accepted/curl-320.png) has a contact pass, blocked engineering and pending rights. Neither that result nor a candidate name can grant playback.

### Builder and playback evidence

- [Chromium authoring](../../../work/fns-20261216-c18/accepted/journey.json) exercised all 142 records and 872 lookup pairs at each width. All 12 downloaded settings reentered the ordinary Studio validator. Both widths saved the same 1,061-byte selection and rejected corrupted page data. The browser test checks the live response clone because Chromium evicted its earlier inspector copy. It reads the collapsed digest as text. The initial exact-ID search test exposed the chair squat collision.
- [Four-second squat](../../../work/fns-20261216-c18/generate-01/ready.png) and [1.6-second carry](../../../work/fns-20261216-c18/carry-01/ready.png) each submitted once with 60 and 102 current inputs. The [independent squat audit](../../../work/fns-20261216-c18/audit.json) checked 121 strict samples, eight native poses at 1.969661 µm peak and 136 viewer comparisons at 0.227282 µm peak. Both cameras matched all nine original media and notice hashes. The validator time, ten provenance input digests and dependent manifests changed. Both new ZIPs remain unregistered and were refused. See the [corrected provenance comparison](../../../work/fns-20261216-c18/witness-final.json). The first comparison read the plural form of the provenance field and missed the changed input names.
- [Carry diagnostic](../../../work/fns-20261216-c18/carry-proof.json) remains **BLOCKED**. The version 3 and 4 stride GLB binary chunks matched. The [profile and motion digest](../../../work/fns-20261216-c18/carry-diff.json) changed the model hash. Both hands retained four transported pads across 201 samples. Both lacked index and middle contact at the start. Hip and knee shape failed 201/201, ankle 23/201. Hip peak 4.029216× against 2×. Blender and Chromium compared nine carry and five control poses, peaks 1.548575 and 0.329602 µm against <10. Both glTFs had zero errors and one warning. This is diagnostic playback of the original walking surrogate. No loaded gait qualification.
- [Full-cycle squat readback](../../../work/fns-20261216-c18/witness-final.json) reproduced Cycle 17 exactly for Counterbalance 4 s, Low Arm 4 s and Counterbalance 3 s. Blender 4.5.11 LTS `4db51e9d1e1e` checked 70,325 indexed vertices, 105,776 triangles and 163 heads at 365, 365 and 301 times, including 91 packed keys and 36 irregular times each. Peaks 2.679600, 2.200366 and 2.115313 µm against <10. Contact gap ≤0.019154 mm and travel ≤0.180472 mm against ≤1, floor ≥−0.234198 mm against ≥−1 and seam zero against ≤0.1 mm. Foot-joint drift ≤0.235112 mm against ≤20, root zero against ≤5 mm and joint loop ≤0.000002958° against ≤2°. Three Khronos 2.0.0-dev.3.10 validations had zero errors and one warning each. Arm path, clock and camera controls cover one squat variation.
- [Playback summary](../../../work/fns-20261216-c18/playback.json) for Chromium 145.0.7632.6 and Playwright 1.58.2. Each mode checked 1,080 seeks, 30 fractional positions, 1,080 paused frames and 1,070 advancing callbacks at 320 × 640 and 960 × 768. Errors <0.334 µs against <10, zero reported drops, 32/32 object URLs released per mode. [Stock](../../../work/fns-20261216-c18/play-stock/journey.json) and [GPU disabled](../../../work/fns-20261216-c18/play-no-gpu/journey.json) matched across widths within each mode. Cross-mode RGBA matched 0/1,080. The [independent FFmpeg decode](../../../work/fns-20261216-c18/independent.json) reproduced all five timeline hashes over 540 frames. The side poster at frame 60 reached 39.227824 dB against >35. No physical display measurement or resolution of earlier intermittent drops.

### Regression and next work

Python 3.13.7 with the sealed curl inputs passed 959 tests before the final controls and [962 afterward](../../../work/fns-20261216-c18/python-final.log). Node 22.19.0 passed [103](../../../work/fns-20261216-c18/node-source-final.log). The isolated [source gate](../../../tests/source_gate.py) passed 147 Python and 72 Node tests. Each of three model packages passed 24 inner and ten outer receiver checks. Hosted CI remains blocked by the supervisor's path allowlist. The supervisor's own regression is separate and unverified.

**Next** qualify a second family with independently measured source, equipment, contact and rights evidence. Preserve the carry grip and gait veto, curl elbow limit, planned high bar, Jump and Pushup restrictions. Keep motion, technique, anatomy, appearance, safety, owner artwork and redistribution decisions separate. No human approvals or app changes.

## Cycle 17 · Resuming a private workout

**Day 145 at 320 and 960 px PASS. Broader playback PARTIAL. Release BLOCKED.** Started at `44e5a8c079f0ba105320ec2e24da3b7ed203e31e`. [Session contract](../../architecture/FNS-CONSUMER.md#resuming-a-private-workout) · [Machine receipt](../../../work/fns-20261216-c17/result.json) · [320 px](../../../work/fns-20261216-c17/proof-side4-stock/review-320.png) · [960 px](../../../work/fns-20261216-c17/proof-side4-stock/review-960.png) · [Rotated phone](../../../work/fns-20261216-c17/proof-side4-stock/landscape-320.png) · [After withdrawal](../../../work/fns-20261216-c17/proof-side4-stock/withdrawn-320.png)

Open the [private preview](../../../outputs/fns-consumer/20261216-c17/session.html) in Chromium offline. The original **Forged day 145, slot 2** has fourth day off. It requests `Goblet Squat` with `Bodyweight Only`. Only the explicit `air-squat` Counterbalance side film is present. Try **Go to poster frame**, enter a local set note and choose **Close**. **Resume preview** pauses on frame 61 at 2.000 s after a fresh verification. Under **Preview access**, **Withdraw preview** removes the film and poster and leaves the planned sets and note available. The [text-only page](../../../outputs/fns-consumer/20261216-c17/withdrawn.html) is what the host can issue without current permission.

The note and frame position last for this visit only. Reloading starts a new visit. An offline copy cannot discover a remote withdrawal or recall another copy. A host must recheck independently held pins at every launch and abort the active grant on change. No clinical or movement recommendation is implied by the displayed plan line. There is no write to the app or a real workout log.

### Reopen or reproduce the example

The [660-byte record](../../../outputs/fns-consumer/20261216-c17/session.json) binds the two plan hashes, original setup, exercise position, day setting, prescription, film and exact cache. Keep the session SHA-256 separately. The app plan is a read-only input to `begin`. Python with the standard library can issue and verify the files offline. Playback needs only the single HTML file. All five pages reproduced with an empty `PATH`. Use a fresh directory on a volume with hard links.

```powershell
$cache = 'outputs/fns-consumer/20261216-c15'
$pin = '0f2c7510d7333017a6d67edadb5e26e2ac8d2c4681b57a19a710de64a2abd6a3'
$film = '60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41'
$row = 'work/fns-20261216-c15/row-145.json'
$content = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content'
$fresh = 'work/session-' + [guid]::NewGuid().ToString('N')
python -S studio/consumer_session.py begin $cache --cache-sha256 $pin --row $row --film-id $film --workouts "$content/workouts_forged.json" --out "$fresh/session.json"
$session = 'b58c7cb3e4a9726b200c0e9ecfb5edc79bb19c7db1f75f28ac786fba7cf97275'
python -S studio/consumer_session.py resume "$fresh/session.json" --session-sha256 $session --current $cache $pin --write-page "$fresh/session.html"
python -S studio/consumer_session.py resume "$fresh/session.json" --session-sha256 $session --current $cache $pin --page "$fresh/session.html"
# Omitting current trust deliberately returns TEXT_ONLY and exits 1.
python -S studio/consumer_session.py resume "$fresh/session.json" --session-sha256 $session --write-page "$fresh/withdrawn.html"
```

A bad session cannot supply even a fallback page. For the browser checks use the exact [saved receipt](../../../outputs/fns-consumer/20261216-c17/receipt.json) below. It uses indented JSON. The SHA-256 covers those file bytes. Compare the receipt, the page and the independently probed timeline before using a local copy.

```powershell
$folder = 'outputs/fns-consumer/20261216-c17'
$receipt = 'e5949f356b53583f0a1d802fd4c7643987fd98214b5a29485293ec5e6c023373'
$withdrawn = '554b031a9fc43ff891237fa2a00086e7bf8978ca86e2af9d3a4a0c829056fc63'
$probe = 'work/fns-20261216-c16/side4-video.json'
$timeline = 'cd815abffed7838b800de847ad5d460c4cf4d6edd27d21eecaab045d265b3630'
$proof = 'work/resume-' + [guid]::NewGuid().ToString('N')
node tests/consumer_session_browser.mjs $folder $receipt $withdrawn $probe $timeline "$proof-stock" stock
node tests/consumer_session_browser.mjs $folder $receipt $withdrawn $probe $timeline "$proof-software" no-gpu
node tests/consumer_session_recovery.mjs $folder $receipt $probe $timeline "$proof-recovery"
```

| Day 145 file | Bytes | SHA-256 |
| --- | ---: | --- |
| Session HTML | 372,200 | `3d36b7de0de9f0cee37cc149842f310282f1ed55c990d84178631ac5a90c411f` |
| Embedded `fms-consumer-bundle/1` | 246,200 | `8858b379fea1ce6c8c9c2b3ce21304fcb41569c2276d016c871b67567f0c9829` |
| H.264 MP4 | 144,621 | `950174946b008e69bef9a50294fa1113e1ea32340c5b1ede2e6e9f9727789bb2` |
| Poster PNG | 42,090 | `370e2880c47c89b805dec40b6390e22fb5a63db880040fe580712bb105ea8086` |

The ZIP contains the manifest, MP4, poster, attribution and five license files. See the [original model, motion, renderer and rights](#what-changed-on-the-real-transfer). The page excludes the GLB, alternate films, unqualified sources and other plan rows. The withdrawn page is 8,596 bytes with no embedded archive. A changed current pin also requires fresh selection even if the new installation contains the identical film.

### Session decisions and playback evidence

- [Before](../../../work/fns-20261216-c17/witness-before.json), hiding the earlier static page left two object URLs attached at both widths. The viewer could step from frame 61 to 62 on return. A previously checked cache snapshot still yielded 245,144 bytes in all ten trials after removing one of five source or five decoded timeline registrations from the process. [After](../../../work/fns-20261216-c17/negative.json), fresh opens returned zero media bytes in all ten. The 158 refusals include those ten, missing and changed bytes for all 46 installed files, three extra members, four trust changes and 49 session edits. Restoring the original files allowed retry.
- The [crosswalk](../../../work/fns-20261216-c17/crosswalk.json) still has 218 IDs × four setups, 11 candidate pairs, ten blocked candidates, 861 unmapped pairs and zero confirmed or approved. Across [17,528 plan contexts](../../../work/fns-20261216-c17/contexts.json), 17,500 were refused. Eight eligible slots with the fourth day off and 20 with it on each opened five explicitly chosen films. Withdrawing or replacing the pin withheld all 140 selections in each case. [Studio](../../../work/fns-20261216-c17/generators.json) reopened 28 squat and two diagnostic carry packages. Curl remains review-only and high bar planned. No generator changed.
- [Independent FFmpeg decode](../../../work/fns-20261216-c17/independent.json) matched all 540 registered frame hashes at 512 × 512, 30 fps. The [probe](../../../work/fns-20261216-c17/probes.json) measured 39.227824 dB for the side poster at 30,720 ticks against a threshold above 35 dB. Frames are 512 ticks at 1/15,360 s. The four-second example plays once.
- [Stock](../../../work/fns-20261216-c17/proof-side4-stock/journey.json) and [GPU disabled](../../../work/fns-20261216-c17/proof-side4-no-gpu/journey.json) in offline Chromium 145.0.7632.6 with Playwright 1.58.2 passed the four-second side example. Across both modes and both widths, 480 seeks and 480 paused checks, 16 fractional seeks, 16 explicit restores, four live interruptions and 476/476 advancing callbacks on both play and replay passed. Peak timestamp error was below 0.334 µs against the strict 10 µs limit. No reported drops. All 48 object URLs were released. The 320 × 640, 960 × 768 and 640 × 320 views fit 294.39, 476 and 268 px square movies with controls at least 44 px across. The test simulated a hidden tab because headless occlusion left the tab visible. Actual navigation exercised `pagehide`.
- [Recovery](../../../work/fns-20261216-c17/stress-01/journey.json) with [Low Arm](../../../work/fns-20261216-c17/stress-low4/journey.json) and [shorter timing](../../../work/fns-20261216-c17/stress-side3/journey.json) restored 660/660 frames with fresh timestamps and exact YUV hashes. In 54 races the old work could not restore withdrawn media. Thirty failures covered archive, image, video, a 20 µs offset and missing seek completion. Drafts survived. All 1,626 object URLs were released.
- [Across five films](../../../work/fns-20261216-c17/comparison.json), each complete set of clean runs per mode checked 1,080 seeks, 40 fractional seeks, 1,080 paused checks and 1,070 advancing callbacks each on play and replay. **Two additional GPU-disabled 320 px runs failed the zero-drop gate** on [Low Arm](../../../work/fns-20261216-c17/proof-low4-no-gpu/journey.json) and [four-second front](../../../work/fns-20261216-c17/repeat-front4-no-gpu/journey.json). The dropped counter rose from zero to one during each initial play despite all 119 advancing timestamps and contiguous submission counts 128–246. The on-page timing result covers callbacks only. Both unchanged repeats and [six instrumented initial plays](../../../work/fns-20261216-c17/observe.log) reported zero drops. The intermittent cause and physical display timing remain unverified.

### Which clock describes a paused pose

Blender 4.5.11 LTS `4db51e9d1e1e` evaluated the original MPFB 2.0.16 models. Compare 70,325 indexed vertices, 105,776 triangle triples and 163 joint heads against the CPU playback. The 30 fps scene includes film frames, midpoints, endpoints, 91 packed times and 36 irregular times per control. A separate 24 fps scene measured each restored presentation timestamp and the actual browser seek position independently. Each like-for-like comparison requires less than 10 µm. The last column deliberately compares two different times.

| Recording | 30 fps samples and peak | 24 fps peak at matched times | Using seek position as displayed time |
| --- | ---: | ---: | ---: |
| [Counterbalance 4 s](../../../work/fns-20261216-c17/native-side4.json) | 365 · 2.679600 µm | [2.580205 µm](../../../work/fns-20261216-c17/seek-side4.json) | 109/120 at least 10 µm, peak 130.581837 µm |
| [Low Arm 4 s](../../../work/fns-20261216-c17/native-low4.json) | 365 · 2.200366 µm | [2.261827 µm](../../../work/fns-20261216-c17/seek-low4.json) | 104/120, peak 44.410624 µm |
| [Counterbalance 3 s](../../../work/fns-20261216-c17/native-side3.json) | 301 · 2.115313 µm | [2.072925 µm](../../../work/fns-20261216-c17/seek-side3.json) | 84/90, peak 174.238732 µm |

The browser seeks about 100 µs inside nonzero frames. Even when decoded bytes match, that offset changes a continuously sampled pose. Use the confirmed presentation timestamp for model comparisons. [Geometry](../../../work/fns-20261216-c17/geometry.json) and registered model hashes matched Cycle 16. Worst sole gap ≤0.019154 mm and travel ≤0.180472 mm against 1 mm. Floor ≥−0.234198 mm against −1 mm, skin seam zero against 0.1 mm, foot-joint drift ≤0.235112 mm against 20 mm, root closure zero against 5 mm and joint loop ≤0.000002958° against 2°. Three Khronos 2.0.0-dev.3.10 checks gave zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning each. These controls vary arm motion, duration and view within one exercise.

[Python](../../../work/fns-20261216-c17/python-final.log) 3.13.7 passed 948/948 twice with the pinned curl fixture. [Node](../../../work/fns-20261216-c17/node-source-final.log) 22.19.0 passed 98/98. The [isolated source check](../../../work/fns-20261216-c17/source-source-final.log) passed 133 Python and 67 Node tests without private assets. All three real model examples passed 24 inner and ten outer checks each. The supervisor excludes workflow changes. Hosted CI and the supervisor regression are unverified.

**Next** trace presentation counters against physical display timing during initial play and test a host that retains withdrawals across cold starts. Hip and knee intersections at depth remain open. No change to the source, rig or separate carry, curl, high bar, Jumping Jacks and Pushup restrictions. Human movement, technique, safety, anatomy, appearance, artwork and redistribution reviews remain required.

## Cycle 16 · Unopened Studio downloads

Started at `805745db53a768dcf87e2b80148a3cd4d85d5887`. [Contract](../../architecture/FNS-CONSUMER.md#receive-a-studio-download) · [Machine receipt](../../../work/fns-20261216-c16/result.json) · [Probed receipt](../../../work/fns-20261216-c16/received.json) · [320 px](../../../work/fns-20261216-c16/planes-side4-stock/review-320.png) · [960 px](../../../work/fns-20261216-c16/planes-side4-stock/review-960.png)

For the checked local example, open the [verified player](../../../outputs/fns-consumer/20261216-c16/preview.html) and select its [sibling media ZIP](../../../outputs/fns-consumer/20261216-c16/48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2.zip). The four-second **Counterbalance · Side** starts paused. **Go to poster frame** shows frame 61 at 2.000 s. The player verifies all ten members, including the GLB, before showing video. The private [catalog](../../../outputs/fns-consumer/20261216-c16/catalog.json) and generated files stay local.

### Verify the unopened copy

Keep the full Download SHA-256 from trusted Studio separately. The short filename suffix and a checksum supplied by a sender cannot authenticate the transfer. Run from the Studio root in PowerShell. The first command after the variables needs only standard Python and the original ZIP. Use fresh output names for the remaining commands. The optional selection in the second call additionally checks the whole recipe catalog.

```powershell
$zip = 'outputs/fns-consumer/20261216-c12/private-air-squat-counterbalance-4s-side-model-619490b6eb7e.zip'
$pin = '619490b6eb7eaa04930b203a870ae82b782207bb4bcb02de2fe48c3b1643a9be'
$key = @('--movement-id','Goblet Squat','--equipment','Bodyweight Only')
$book = 'work/fns-consumer-20261216-c4/final/recipes.json'
$bookPin = 'e6239356a356328842f8ba5134f6c4005a62474c09a446b738493b912eb1c05e'
$film = '60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41'
$out = 'outputs/fns-consumer/c16-replay'
$proof = 'work/c16-replay'
python -S studio/consumer_bundle.py receive $zip --download-sha256 $pin @key
New-Item -ItemType Directory -Path $proof
python -S studio/consumer_bundle.py receive $zip --download-sha256 $pin @key --selection $book $bookPin $film --probe --out $out | Set-Content -Encoding ascii "$proof/receipt.json"
if ($LASTEXITCODE) { throw 'Delivery failed' }
$catalog = 'deb1aa4f41967f9ae933dc9beda2c375996e39fa8d52d0352b1497ebce2e3a7c'
$player = 'f41db0e644be28052bcef3445569558970da573c543814cd8618d83dad3b17d1'
$timeline = 'cd815abffed7838b800de847ad5d460c4cf4d6edd27d21eecaab045d265b3630'
python tests/test_consumer_download.py --real $zip $pin -v
python tests/test_consumer_bundle.py --real $out $catalog -v
node studio/consumer_smoke.mjs $out $catalog $player "$proof/stock" "$out/preview.html" stock "$proof/receipt.json" $timeline
node studio/consumer_smoke.mjs $out $catalog $player "$proof/no-gpu" "$out/preview.html" no-gpu "$proof/receipt.json" $timeline
python tests/consumer_projection.py $zip $pin outputs/squat-builds/runs/03255f0d50ef4711992a5da63833fa5f/frames-side "$proof/projection.json"
& work/toolchain/blender-4.5.11-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 -P tests/consumer_native.py -- $out $catalog "$proof/native.json"
$content = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content'
python -S studio/consumer_bundle.py list --movements "$content/movements.json" --out "$proof/crosswalk.json"
python -S studio/consumer_bundle.py coverage --movements "$content/movements.json" --workouts "$content/workouts_forged.json" --recipes $book $bookPin --out "$proof/coverage.json"
```

### What changed on the real transfer

Previously the command line required separately supplied media, catalog and HTML. [Before](../../../work/fns-20261216-c16/witness-before.json) and [after](../../../work/fns-20261216-c16/witness-after.json) used the same 6,260,199-byte Studio download. Seven malformed central header variants were ultimately rejected, each after reading all ten payloads. They now cause zero payload reads. Removing the decoded timeline registration previously allowed an offline reopen. It now vetoes recipe reconstruction. Interrupting the final file write left a ZIP and catalog and blocked retry. Both writers now verify the complete staged folder before rename. Every interrupted write left the requested destination absent and a clean retry succeeded.

The [ten transfers](../../../work/fns-20261216-c16/deliveries.json) reproduced earlier Studio downloads exactly, with and without the GLB. All ten reopened with empty PATH and matched fresh CLI exports. The inner `fms-consumer-bundle/1` and `fms-consumer-catalog/1` stay unchanged. The new `fms-consumer-receipt/1` reports checked identities and carries a null probe until explicitly measured.

| Four-second side view | SHA-256 |
| --- | --- |
| Original Studio camera review | `7fab4865d03f6fae03ca8fb79b1d96e08e38f761680bbf2eefab1af34439e0e1` |
| Registered source projection | `3900264556ce14edc9a1d1eb98af55f352f2909dbc406656c9bc5cd1910d77eb` |
| Normalized synthetic motion | `9a765bff2ceccef48b7f616ba58b560fa27f11c09482f4f42f2b09a444ec9ca7` |
| Rights record | `1fff35c267f032542763d8e0029b388bb22711dc753eeaf698830cb703d0fb4e` |
| Manifest | `30db2b4cea21465c6705cea0be202424e148d5ce29671b377bd211b958d65ed1` |
| Inner ZIP · 6,217,849 bytes | `48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2` |
| H.264 MP4 · 144,621 bytes | `950174946b008e69bef9a50294fa1113e1ea32340c5b1ede2e6e9f9727789bb2` |
| PNG · 42,090 bytes | `370e2880c47c89b805dec40b6390e22fb5a63db880040fe580712bb105ea8086` |
| GLB · 5,971,400 bytes | `1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf` |

The source retains the recorded renderer and tool identities, MIT synthetic motion, MPFB 2.0.16 core CC0 assets, separate GPL add-on notice, attribution and all five license files. See the [file and notice digests](../../../work/fns-20261216-c16/received.json). These records grant no technique, artwork or distribution approval.

### From numbered captures to browser frames

The [projection replay](../../../work/fns-20261216-c16/projection.json) used retained frames with the registered camera report and PNG sequence hashes. This establishes matching bytes without assigning an original run identity. FFmpeg `2025-10-01-git-1a02412170` reproduced five MP4s from 540 frames at 512 × 512, 30 fps. All five stills matched the exact midpoint PNG. The side example has PTS 0–60,928 in steps of 512 at 1/15,360 s, ending at 61,440. Poster index 60 is at 30,720 ticks and measured 39.227824 dB. Both adjacent captures scored 38.083066 dB. Across all films every adjacent still exceeded 35 dB and failed the exact identity check.

Against the delivered GLBs, 540 decoded frames had zero missing or extra silhouette patches. Minimum landmark contrast was 43 against >20. Local motion had zero failures across 2,064 compared pairs, with 96 below resolution. At the authored phase the four-second side view had 112,015 differing foreground pixels in aggregate, versus 190,489 and 190,509 at −1 and +1 frame. All five favored the authored phase. This comparison cannot establish form.

The [browser comparison](../../../work/fns-20261216-c16/comparison.json) matched the [independent raw decode](../../../work/fns-20261216-c16/independent.json) for **2,220/2,220** paused samples. Chromium 145.0.7632.6 and Playwright 1.58.2 ran offline at 320 × 640 and 960 × 768. Each mode supplied 1,080 frame seeks and 30 fractional probes. Stock NV12 and GPU-disabled I420 matched on all 1,110 sample times and planar hashes after separating U and V. Cross-mode canvas RGBA matched 0/1,080. Within each mode the separate repeat matched 1,080/1,080. The difference is downstream of the sampled YUV bytes. The exact conversion stage and physical display remain unverified.

Each mode also passed 1,080 fresh paused callbacks and 1,070/1,070 advancing callbacks. Both native and callback errors peaked below 0.334 µs against <10 µs. Zero reported drops and 290/290 object URLs released per mode. The check samples YUV while paused. It does not trace moving pixels to a physical display or resolve [earlier intermittent misses](#package-and-playback-measurements).

### Model and rejection evidence

Blender 4.5.11 LTS `4db51e9d1e1e` retained the original 70,325 vertices and all 105,776 triangle index triples. Every old grid measurement for the nearest surface and 17 heads reproduced. The expanded check adds indexed vertices, all 163 heads, actual packed times and 36 irregular witnesses including 0.413 and 1.383 s. Each model has 91 distinct transform times, some shared with the grid. Timing, camera and arm path are the holdouts within one variation. Every maximum stays under 10 µm.

| Delivered model | Grid → distinct times | Earlier grid peak µm | Indexed peak µm | All heads peak µm | Combined peak µm |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Counterbalance 4 s](../../../work/fns-20261216-c16/native-side4.json) | 241 → 365 | 2.679600 | 2.660103 | 2.426561 | 2.679600 |
| [Low Arm 4 s](../../../work/fns-20261216-c16/native-low4.json) | 241 → 365 | 2.181125 | 2.200366 | 1.879046 | 2.200366 |
| [Counterbalance 3 s](../../../work/fns-20261216-c16/native-side3.json) | 181 → 301 | 2.048137 | 2.115313 | 1.789072 | 2.115313 |

The Low Arm peak was at the packed 1.7777777910232544 s key. The three-second peak was at 1.4392555342910294 s. The [sole and strict replay](../../../work/fns-20261216-c16/geometry.json) matched archived measurements. Gap ≤0.019154 mm and travel ≤0.180472 mm vs ≤1 each, floor ≥−0.234198 mm vs ≥−1, skin seam zero vs ≤0.1 mm, foot-joint drift ≤0.235112 mm vs ≤20, root zero vs ≤5 mm and joint loop ≤0.000002958° vs ≤2°. Khronos 2.0.0-dev.3.10 found zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning on each model.

- [116 download refusals](../../../work/fns-20261216-c16/negative.json) before probing include missing or rewritten media and notices, reissued hashes, malformed catalogs, forged approvals, source withdrawal, bad setup, traversal, duplicate, unsupported and oversized inputs. All 416 local and central header mutations failed before any payload read at that ZIP level.
- [35 capture refusals](../../../work/fns-20261216-c16/projection-negative.json) include the ten wrong adjacent posters. [Observation controls](../../../work/fns-20261216-c16/plane-negative.json) shifted a single field in saved readings. All 2,160 stale pixel hashes, 2,160 stale native timestamps, 2,160 stale callback times and 45 altered timeline entries failed.
- [Crosswalk](../../../work/fns-20261216-c16/crosswalk.json) and [coverage](../../../work/fns-20261216-c16/coverage.json) show 218 IDs, four setups, 11 candidate pairs, ten blocked candidates, 861 unmapped and zero confirmed or approved. Of 2,191 rows across 365 days, only 20 have a film before optional-day filtering. All require Bodyweight Only. The app checkout remains read-only.

### Regression and next check

[Python 3.13.7](../../../work/fns-20261216-c16/python.log) with the pinned curl fixture passed 939/939. Each of three model deliveries passed 24 inner and ten outer tests. The initial synthetic motion mutation accidentally repeated the fixture's digest. The corrected test used distinct bytes and passed. [Node 22.19.0](../../../work/fns-20261216-c16/node-isolated.log) passed 93/93. [Isolated gate](../../../work/fns-20261216-c16/source-isolated.log) passed 124 Python and 62 Node tests without private fixtures. No skips. The previous supervisor run failed fixture access with eight errors and 12 skips. The supervisor excludes `.github/workflows` from its path allowlist. Hosted CI and Cycle 16 supervisor regression remain unverified.

Next, test resuming a cached session after withdrawal of its trusted pin, while retaining the original setup and text logging. A disconnected player cannot learn about withdrawals on its own. Hip and knee intersections at depth persist. Human movement, technique, anatomy, appearance, exercise safety, owner artwork and redistribution checks remain pending. No change to the rig, motion, Studio generator eligibility or Flutter.

## Cycle 15 · Installed workout files

Started at `429a4933c55eb319be5bce276841e4bb0c2180b1`. [File and row contract](../../architecture/FNS-CONSUMER.md#installed-workout-files) · [Machine receipt](../../../work/fns-20261216-c15/result.json) · [320 px](../../../work/fns-20261216-c15/play-side4-stock/review-320.png) · [960 px](../../../work/fns-20261216-c15/play-side4-stock/review-960.png)

### Try one real plan row

Use PowerShell from the Studio root. Keep the two trusted pins separately from the delivered files. A normal read uses standard Python and runs offline. The optional probe needs FFmpeg and FFprobe. The last two commands are manual cross-client and browser checks. Use fresh destinations for each write.

```powershell
$batch = 'outputs/fns-consumer/20261216-c11'
$batchPin = '4478974eb3b25e8365c2023c2633cbc33353cf79b8d1ada4f04be14271922719'
$cache = 'outputs/fns-consumer/20261216-c15'
$pin = '0f2c7510d7333017a6d67edadb5e26e2ac8d2c4681b57a19a710de64a2abd6a3'
$film = '60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41'
$row = 'work/fns-20261216-c15/row-145.json'
$page = 'outputs/fns-consumer/20261216-c15-day-145.html'
$content = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content'
python -S studio/consumer_cache.py verify $cache --cache-sha256 $pin --probe
python -S studio/consumer_cache.py resolve $cache --cache-sha256 $pin --row $row
python -S studio/consumer_cache.py resolve $cache --cache-sha256 $pin --row $row --film-id $film --preview $page
python -S studio/consumer_bundle.py list --movements "$content/movements.json" --out work/c15-new-crosswalk.json
python -S studio/consumer_cache.py install $batch --batch-sha256 $batchPin --out outputs/fns-consumer/c15-new-install
node tests/consumer_cache_parity.mjs $cache $pin $content
node tests/consumer_cache_browser.mjs $cache $pin $row work/c15-new-browser
```

Use `--write-preview` with a new HTML filename to save a single selected recording. Append `no-gpu` to the browser command in another fresh directory for the second mode. The [actual input](../../../work/fns-20261216-c15/row-145.json) for the second exercise of Day 145 is small enough to recreate.

```json
{
  "schema": "fms-fns-row/1",
  "program": "Forged",
  "day": 145,
  "position": 1,
  "fourthDay": false,
  "equipment": "Bodyweight Only",
  "movementId": "Goblet Squat",
  "movements_sha256": "8d70c4c448e2de0a11a162c90b85e3b786f24fbc42d4d9554039763e2076a038",
  "workouts_sha256": "ce0a96d33bfcd60d7295887e279375c1a2bb79480eea63168a3231c90c942863"
}
```

The app's `PlannedWorkout.day` is one-based. Its session exercise positions start at zero. Studio converts position 1 to slot 2 exactly once. Resolve from the ordered active plan with the original equipment and fourth-day setting. A historical session may carry an ID and label without that setup. Keep those sessions text-only. A caller presenting another internally valid context cannot be detected from the film. Preserve the context at session creation. No app, content or session file was written.

### What the install preserves

The original three-part [batch](../../../outputs/fns-consumer/20261216-c11/batch.json) held 11 files and 19,944,488 bytes with no standalone MP4 or poster. [Installation](../../../work/fns-20261216-c15/installed.json) produced 46 files and 1,295,492 bytes. Five movies and five posters use 874,242 bytes. Thirty attribution and license files use 246,210. The rest is five manifests and the canonical index. The source ZIPs retain the optional GLBs. The video-only library digest is `174c829b41b16134507993bf0f3c27fe47363be6031600fa039bc0e8ff181733`.

[Fresh batch exports](../../../work/fns-20261216-c15/reinstall.json) used the same [five recipes](../../../work/fns-consumer-20261216-c11/final-recipes.json) and registered reviews. One part without models, three with the side models and five with all models measured 1,499,053, 19,944,488 and 32,418,383 bytes. All 11 mixed-delivery files matched the prior run. All four installs including the original matched all 46 cache files and verified Day 145 with an empty executable search path. A changed byte in the last model-bearing part prevented installation. The installer verifies the entire source first, including omitted models and players.

| Counterbalance, 4 s, side | SHA-256 |
| --- | --- |
| [Original review](../../../outputs/squat-builds/c144fd8167214b13ec6319e0d15f6daf37b777a20a6de88a01efd94448be0675/air-squat-side-7fab4865d03f6fae.zip) | `7fab4865d03f6fae03ca8fb79b1d96e08e38f761680bbf2eefab1af34439e0e1` |
| [Model-bearing v1 ZIP](../../../outputs/fns-consumer/20261216-c5/side4/48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2.zip) | `48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2` |
| MPFB model | `1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf` |
| [Source descriptor](../../../outputs/fns-consumer/20261216-c15/60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41/manifest.json) inside the video manifest | `3900264556ce14edc9a1d1eb98af55f352f2909dbc406656c9bc5cd1910d77eb` |
| Rights record inside that descriptor | `1fff35c267f032542763d8e0029b388bb22711dc753eeaf698830cb703d0fb4e` |
| [H.264 MP4](../../../outputs/fns-consumer/20261216-c15/60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41/preview.mp4) | `950174946b008e69bef9a50294fa1113e1ea32340c5b1ede2e6e9f9727789bb2` |
| [Frame 60 PNG](../../../outputs/fns-consumer/20261216-c15/60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41/poster.png) | `370e2880c47c89b805dec40b6390e22fb5a63db880040fe580712bb105ea8086` |
| [Standalone Day 145 page](../../../outputs/fns-consumer/20261216-c15-day-145.html) | `c6c966ea89bd8ae4cee9169cf642d7a8807bfff3dcc3a706c858d56f79a78f7c` |

### Exact coverage and refusals

The [read-only crosswalk](../../../work/fns-20261216-c15/crosswalk.json) covers 218 IDs × four setups with 438 display names. Weight modes were required for 396 pairs, none for 460 and optional for 16. Four IDs have 11 candidate pairs. The other 214 IDs have none. Of 872 pairs, 861 are unmapped, ten diagnostic and one a technical preview. Zero confirmed or approved. Dumbbell carry stays diagnostic. Bodyweight Only shows Loaded Backpack Carry without a match. No tempo, pause or loaded squat was substituted.

[Both readers](../../../work/fns-20261216-c15/clients.json) checked 2,191 ordered exercises across 365 days and 122 used IDs, four setups and both fourth-day settings. The 17,528 contexts gave 2,080 inactive refusals, 15,324 unmapped and 96 diagnostic text-only decisions, and 28 choices. These are eight of 1,723 active Bodyweight Only rows with day four off and 20 of 2,139 with it on. The sets overlap. Other setups had zero. All 17,500 inappropriate opens and 168 additional changed-context requests failed. Five explicit choices at each eligible context yielded 140 opens and 1,260 checked files. Python and JavaScript agreed on the complete sorted-key UTF-8 response and payload digest stream, `9cec236d17951664c5d569578f1ab05c2a75e6e6f2f4759abe83b276361da307`.

[Python](../../../work/fns-20261216-c15/negative.json) refused 148 cases, including 46 missing files, 46 one-byte changes, 30 altered and rehashed catalogs, five reissued manifests, wrong camera, duplicate fields and stale or incomplete requests. [JavaScript](../../../work/fns-20261216-c15/direct-negative.json) independently refused every missing and damaged file under the trusted pin. During development a [mutable receipt](../../../work/fns-20261216-c15/receipt-leak-before.json) let a caller change the movement review bit seen on a later read of the same Python object. The disk snapshot and release veto remained intact. Returning a separate review dictionary [closed all six cases](../../../work/fns-20261216-c15/receipt-leak-after.json).

### Offline playback and geometry

[Decoded media](../../../work/fns-20261216-c15/verified.json) matched [all 540 original frame hashes](../../../work/fns-20261216-c15/independent.json) with FFmpeg 2025-10-01-git-1a02412170 in both runs. H.264, 512 × 512, YUV420p, 30 fps, 512 ticks per frame at 1/15,360 s, play once. Midpoint poster RGB PSNR was 38.985249–39.656718 dB against >35 dB.

[Direct stock](../../../work/fns-20261216-c15/direct-stock/journey.json) and [GPU-disabled](../../../work/fns-20261216-c15/direct-no-gpu/journey.json) Chromium 145.0.7632.6 via Playwright 1.58.2 opened the actual directory offline. [Standalone pages](../../../work/fns-20261216-c15/pages.json) covered Days 6, 145 and 362. Each client and mode at 320 × 640 and 960 × 768 across five films gave 1,080 exact seeks, 1,080 paused observations, 40 fractional seeks and 1,070/1,070 advancing callbacks with zero reported drops. Peak PTS error <0.334 µs against <10 µs. Per mode, the pages also passed 1,070/1,070 on replay, refused 90 corrupt inputs and released 60/60 URLs. The direct client released 20/20. Video widths were 294.391 and 495.594 CSS px on the pages with targets ≥44 px.

[Direct and standalone frames](../../../work/fns-20261216-c15/comparison-final.json) matched 1,080/1,080 RGBA hashes within each mode. [Across modes](../../../work/fns-20261216-c15/comparison.json) 0/1,080 matched. [Forty repeated pairs](../../../work/fns-20261216-c15/pixels.json) matched their respective earlier hashes and showed mean absolute RGB difference 0.148703 levels out of 255, peak 39, minimum PSNR 47.749299 dB and no alpha changes. Keep exact media and timestamp tests separate from cross-mode pixel comparisons. The earlier intermittent callback losses remain unexplained. Physical display timing and a phone decoder are unverified.

The [original GLBs](../../../work/fns-20261216-c15/geometry.json) used MPFB 2.0.16, the 163-joint rig and Blender 4.5.11 LTS `4db51e9d1e1e`. Each check used 70,325 vertices with symmetric nearest distances and 17 watched heads. The strict limit remained <10 µm. The first set includes every film frame, half-frame and endpoint. The extra 36 per film include 0.413 and 1.383 s, three specified fractions and 31 seeded offsets away from packed keys and half-frames.

| Preserved film | Grid count | Maximum µm | Irregular maximum µm |
| --- | ---: | ---: | ---: |
| Counterbalance 4 s side | 241 | [2.679600](../../../work/fns-20261216-c15/native-side4.json) | [2.487735](../../../work/fns-20261216-c15/extra-side4.json) |
| Low Arm 4 s side | 241 | [2.181125](../../../work/fns-20261216-c15/native-low4.json) | [2.138719](../../../work/fns-20261216-c15/extra-low4.json) |
| Counterbalance 3 s side | 181 | [2.048137](../../../work/fns-20261216-c15/native-side3.json) | [2.468561](../../../work/fns-20261216-c15/extra-side3.json) |

[Recomputed sole and strict reports](../../../work/fns-20261216-c15/replayed) matched the originals. Gap ≤0.019154 mm and travel ≤0.180472 mm against ≤1 mm. Floor ≥−0.234198 mm against ≥−1 mm. Skin seam zero against ≤0.1 mm. Foot joint drift ≤0.235112 mm against ≤20 mm. Root closure zero against ≤5 mm and joint loop ≤0.000002958° against ≤2°. Three Khronos 2.0.0-dev.3.10 validations had zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning each. Held-out conditions cover timing, arm path and camera only. No indexed vertex parity, new family validation or geometry correction is claimed.

### Regression and release

```powershell
$env:FMS_CURL_REVIEW_ZIP = 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip'
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
python -S tests/source_gate.py
```

[Python 3.13.7](../../../work/fns-20261216-c15/python-final.log) passed 928/928 in 536.144 s with both curl settings, following [928/928 during iteration](../../../work/fns-20261216-c15/python.log). The later Python change only added response hashing to the separate manual plan audit. An [additional discovery run](../../../work/fns-20261216-c15/python-proof.log) omitted the curl SHA-256 environment variable and failed sealed archive setup. With both settings restored the [entire curl module](../../../work/fns-20261216-c15/curl-corrected.log) passed 19/19. The failed invocation remains a failure.

[Node 22.19.0](../../../work/fns-20261216-c15/node-isolated-clients.log) passed 89/89. Three real bundle suites passed 23/23 each for [Side 4 s](../../../work/fns-20261216-c15/real-side4.log), [Low Arm 4 s](../../../work/fns-20261216-c15/real-low4.log) and [Side 3 s](../../../work/fns-20261216-c15/real-side3.log). A [source-only copy](../../../work/fns-20261216-c15/source-isolated-clients.log) without installed packages or generated assets passed 113 Python and 58 Node. Zero skips on the passing runs. The manual parity check runs separately using the real content and installation.

The supervisor limits source checkpoints to its allowed paths. `.github/workflows` is outside that list. The [proposed workflow](fms-source-checks.yml) remains inactive. The [earlier supervisor run](../../../work/overnight/goal-directed-motion/runs/20261216-005041/cycle-0012-python.log) recorded eight access errors on the athlete GLB and 12 skips. Local success does not resolve that account's access. Hosted CI and the supervisor's Cycle 15 result are unverified.

**Next** test session resume and revocation with the original pinned context, a changed setup and an interrupted update. Measure a real phone before making display claims. Keep the [production boundary](../../architecture/FNS-CONSUMER.md#future-flutter-boundary). Squat hip and knee intersections, carry grips and gait, curl elbow contour, high bar, Jumping Jacks and Pushup remain open. Require independent movement, technique, safety, anatomy, appearance, artwork and legal redistribution decisions. Keep owner graphics reserved and the cache private.

## Cycle 12 · Studio recovery

Started at `669f32b6fe4fe144a40a55d3ebe39248b11536fd`. [Author instructions](../../../studio/README.md#exercise-studio) · [Recovery contract](../../architecture/FNS-CONSUMER.md#returning-to-a-paused-film) · [Local receipt](../../../work/fns-consumer-20261216-c12/result.json)

### Return to a checked recording

For a private offline review, verify the [four-second Side download](../../../outputs/fns-consumer/20261216-c12/private-air-squat-counterbalance-4s-side-model-619490b6eb7e.zip) against the model download checksum below. Unzip once, open `preview.html` and choose the ZIP beside it. Keep `catalog.json` there too.

To repeat the export, start the [private library](#connect-the-private-library) on the Studio computer. Open **Air squat** and expand **Open a film for offline preview**. Use **Load a saved place** with this [409-byte place file](../../../outputs/fns-consumer/20261216-c12/place-counterbalance-4s-side-model-frame-18.json). Check **Counterbalance · 4 s · Side**, choose **Open saved frame**, then **Offline preview options** and **Prepare preview**. Frame 18 is index 17 at 0.566667 s. The GLB option should be checked. Keep the review ZIP, the place file and the offline download separate.

The place is a small local JSON file. It can select a recording and detect a different download. It cannot certify an archive. Without a place file, choose a recording, pause on a frame and use **Save my place**. Preparing the preview first adds a comparison checksum. The video-only and model options have separate downloads.

| Four-second Side example | SHA-256 |
| --- | --- |
| Recipe catalog | `e6239356a356328842f8ba5134f6c4005a62474c09a446b738493b912eb1c05e` |
| Camera review | `7fab4865d03f6fae03ca8fb79b1d96e08e38f761680bbf2eefab1af34439e0e1` |
| Model download, 6,260,199 bytes | `619490b6eb7eaa04930b203a870ae82b782207bb4bcb02de2fe48c3b1643a9be` |
| Media ZIP | `48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2` |
| Catalog inside the download | `deb1aa4f41967f9ae933dc9beda2c375996e39fa8d52d0352b1497ebce2e3a7c` |
| Offline player | `f41db0e644be28052bcef3445569558970da573c543814cd8618d83dad3b17d1` |

With the server running on port 8765, repeat in a second PowerShell window from the repository root. The capture command needs a new directory. It saves one copy of each distinct ZIP. The cycle used temporary storage for those ZIPs and retained the reports and screenshots.

~~~powershell
$book = 'work/fns-consumer-20261216-c4/final/recipes.json'
$pin = 'e6239356a356328842f8ba5134f6c4005a62474c09a446b738493b912eb1c05e'
$dir = 'work/studio-place-' + [guid]::NewGuid().ToString('N')
node studio/exercise_films_smoke.mjs http://127.0.0.1:8765 $dir $book $pin
python -S tests/source_gate.py
~~~

### Missing sources and export retries

The old menu checked the catalog alone. Selecting a recording now checks that camera's files before enabling **Open film**. It also checks installed motion, notices and decoder availability. The [server tests](../../../tests/test_consumer_studio.py) cover a stale catalog, missing tools, changed source files and an occupied worker. Checks run again on open and export.

| Actual file trials at 320 and 960 px | [Before](../../../work/fns-consumer-20261216-c12/baseline/journey.json) | [After](../../../work/fns-consumer-20261216-c12/recovery-02/journey.json) |
| --- | --- | --- |
| Advance warning for absent or replaced ZIPs and stills | 0/8 | 8/8 |
| Unusable camera ZIP blocked before Open | 0/4, all four failed on opening | 4/4 |
| Missing or changed still left recording playable | 4/4 | 4/4 |
| Return to a saved frame after switching servers | No film place file | 10/10 matched the frame and model option |

The trial used a separate server and temporary copies. In four ZIP failures, a wrong-camera copy was rejected before upload. **Watch a saved review ZIP instead** restored each exact recording through the normal receiver. In two more trials the picture changed after the initial check. All ten attempted exports with a missing or changed input were refused. Restoring the original files and retrying reproduced the ten earlier downloads without a new build. A changed ZIP between checking and opening, a delayed result for another film and an incorrect response fingerprint were also refused at both widths. The [first auxiliary test](../../../work/fns-consumer-20261216-c12/recovery/journey.json) selected both disclosure headings and stopped before measuring a case. The corrected selector targeted the outer heading.

[Missing ZIP at 320](../../../work/fns-consumer-20261216-c12/recovery-02/review-320.png) · [Original files at 960](../../../work/fns-consumer-20261216-c12/recovery-02/originals-960.png) · [Saved copy at 320](../../../work/fns-consumer-20261216-c12/recovery-02/restored-view-320.png) · [Restored export at 960](../../../work/fns-consumer-20261216-c12/recovery-02/recovered-960.png)

### Fresh builds and preserved models

| Generate run | Inputs | Strict samples | Peak Blender error over eight poses | Browser comparisons |
| --- | ---: | ---: | ---: | ---: |
| [320 Low Arm 4 s](../../../work/fns-consumer-20261216-c12/generate/journey.json) · [audit](../../../work/fns-consumer-20261216-c12/audit-low4.json) | 54/54 | 121 | 2.010277 µm | 136 |
| [960 Counterbalance 3 s](../../../work/fns-consumer-20261216-c12/generate-960/journey.json) · [audit](../../../work/fns-consumer-20261216-c12/audit-side3.json) | 60/60 | 91 | 1.969661 µm | 102 |

Each run submitted once, switched cameras, denied a wrong checksum, reopened both recordings and returned to the completed job after reload. Low Arm recovered a [WebGL interruption at the first front frame](../../../outputs/squat-builds/runs/95c6075db72444d0a41f170a16cf5989/capture.log). [Four comparisons](../../../work/fns-consumer-20261216-c12/fresh-confirmed.json) matched all nine media and notice files per camera. The validator timestamp and dependent manifest changed in both builds. Counterbalance also changed provenance input hashes. Export rejected all four unregistered review ZIPs. The four historical Counterbalance library recordings remain unavailable for a matching rebuild.

Blender 4.5.11 LTS `4db51e9d1e1e`, MPFB 2.0.16, original 163-joint rig. The reopened model digests matched the private packages. Each pass measured symmetric nearest distance across 70,325 vertices and 17 joint heads against a strict <10 µm limit. The irregular times include 0.413 and 1.383 s. The holdouts are timing, arm path and view for one variation.

| Side model | Frame, half-frame and endpoint samples | Peak µm | 36 irregular samples, peak µm |
| --- | ---: | ---: | ---: |
| Counterbalance 4 s | [241](../../../work/fns-consumer-20261216-c12/native-side4.json) | 2.679600 | [1.885807](../../../work/fns-consumer-20261216-c12/extra-side4.json) |
| Low Arm 4 s | [241](../../../work/fns-consumer-20261216-c12/native-low4.json) | 2.181125 | [2.136226](../../../work/fns-consumer-20261216-c12/extra-low4.json) |
| Counterbalance 3 s | [181](../../../work/fns-consumer-20261216-c12/native-side3.json) | 2.048137 | [2.159383](../../../work/fns-consumer-20261216-c12/extra-side3.json) |

[Sole and strict replay](../../../work/fns-consumer-20261216-c12/geometry.json) matched every archived measurement. Gap ≤0.019154 mm and travel ≤0.180472 mm against ≤1 mm each, floor ≥−0.234198 mm against ≥−1 mm and seam zero against ≤0.1 mm. Joint drift ≤0.235112 mm against ≤20 mm, root closure zero against ≤5 mm and joint loop ≤0.000002958° against ≤2°. Khronos 2.0.0-dev.3.10 returned zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning each for three preserved and two fresh models. No indexed parity, geometry correction or new family qualification.

### Reopening and checking the same download

The [complete Studio run](../../../work/fns-consumer-20261216-c12/studio-02/journey.json) covered touch 320 × 640 and desktop 960 × 768. At each width it selected all five films, checked the first, middle and last frames and sought to 17.375 frames. It verified ten downloads and rejected ten copies with a damaged HTML player. Cancellation, changed bytes, a stale selection and a missing still left no usable download. The three other variations kept both export controls hidden.

After a reload, each saved place (409–411 bytes) restored the original camera, displayed frame, pose time, right wrist position, video pixels and model choice. All 20 repeat downloads across the two widths matched the full originals byte for byte. Studio refused a different download, an out-of-range frame, another recipe catalog and a public-ready claim at each width. All 54 original and 83 subsequent object URLs per width were released. [Phone frame](../../../work/fns-consumer-20261216-c12/studio-02/resumed-320.png) · [Desktop frame](../../../work/fns-consumer-20261216-c12/studio-02/resumed-960.png) · [Phone comparison](../../../work/fns-consumer-20261216-c12/studio-02/repeated-320.png) · [Desktop comparison](../../../work/fns-consumer-20261216-c12/studio-02/repeated-960.png)

An [earlier full run](../../../work/fns-consumer-20261216-c12/studio/journey.json) timed out waiting for the second desktop reopen after ten phone and one desktop repeats. The exact failed condition within the frame check is unknown. The smoke script now records the observed source, frame time, media state and pose on that failure. The same 30-second wait and strict frame assertions passed in the complete run above. A [separate desktop trial](../../../work/fns-consumer-20261216-c12/desktop/journey.json) alternated those first two places 24 times, matched all 24 and released 144/144 URLs. Repeatability under interruption remains open.

### Package and playback measurements

The [ten CLI builds](../../../work/fns-consumer-20261216-c12/packaging.json) matched the preceding cycle and Studio, including the outer ZIP, player, catalog and inner media ZIP. Standard Python with an empty PATH verified the completed packages offline. The [raw YUV420p comparison](../../../work/fns-consumer-20261216-c12/independent.json) matched all 540 registered frames using the same FFmpeg decoder family, version 2025-10-01-git-1a02412170. H.264 at 512 × 512 and 30 fps, 512 ticks per frame at 1/15,360 s. Poster PSNR ranged from 38.985249 to 39.656718 dB against >35 dB.

Chromium 145.0.7632.6 with Playwright 1.58.2 opened the five [individual players](../../../work/fns-consumer-20261216-c12/browser.json) offline at both widths. Stock and GPU-disabled runs each passed 1,080 seeks, 1,080 paused presentations, 30 fractional probes and 1,070/1,070 advancing callbacks. Peak timestamp error <0.334 µs against <10 µs. Zero reported drops and 290/290 object URLs released per mode. Video widths were 294.391 and 495.594 CSS px with targets at least 44 px. [320 px](../../../work/fns-consumer-20261216-c12/play-side4-stock/review-320.png) · [960 px](../../../work/fns-consumer-20261216-c12/play-low4-no-gpu/review-960.png)

The [same Cycle 11 players and browser version](../../../work/fns-consumer-20261216-c12/compare.json) gave different stock results on retest. The three libraries went from 967/1,070 to 1,070/1,070 advancing callbacks. Day 145 first play and replay went from 429/476 to 476/476. Player bytes and callback criteria stayed unchanged. The earlier failures remain evidence of intermittent timing. Physical display refresh, driver behavior and the cause of the Studio timeout remain unverified.

### Scope and next checks

The [crosswalk](../../../work/fns-consumer-20261216-c12/crosswalk.json) still has 218 IDs × four exact setups, 861 unmapped pairs, 11 candidates, ten blocked candidates and zero confirmed or approved pairs. Across all [2,191 plan rows](../../../work/fns-consumer-20261216-c12/coverage.json), Bodyweight Only has 20 rows with films. All other setups have zero. No Flutter integration.

[Python 3.13.7](../../../work/fns-consumer-20261216-c12/python.log) with the pinned curl fixture increased from 894 to 898 passing tests in 643.850 s. This ran during browser iteration with the final Python sources. [Node 22.19.0](../../../work/fns-consumer-20261216-c12/node-isolated-final.log) increased from 77 to 83. The [isolated source gate](../../../work/fns-consumer-20261216-c12/source-isolated-final.log) passed 103 Python and 52 Node tests. The three real ZIP suites each passed 23 tests. No skips. The supervisor path allowlist still blocks hosted CI setup. Independent supervisor regression remains unverified. [Before](../../../work/fns-consumer-20261216-c12/before.json) and [after](../../../work/fns-consumer-20261216-c12/after.json) matched six owner and nine app hashes plus 10,320 earlier file hashes and modification times within the recorded scope.

Next, observe a first-time author restoring a missing source and repeating the download. Capture physical display timing alongside the browser callbacks and the interrupted frame state if the timeout recurs. Preserve unresolved squat hip and knee intersections, carry grip and gait, curl, high-bar, Jumping Jacks and Pushup restrictions. Movement, technique, anatomy, appearance, safety, artwork and redistribution require separate human decisions.

## Cycle 11 · Batch export

Started at `3965d8c1b805d85eb2d26811f6efe48b0dcb6758`. For a quick review, check the page digest below, then open [Day 145, slot 2](../../../outputs/fns-consumer/20261216-c11-day-145.html). This is the four-second Counterbalance Side video with the verified poster, attribution and five licenses. It starts paused. [320 px](../../../work/fns-consumer-20261216-c11/day-145-stock/review-320.png) · [960 px](../../../work/fns-consumer-20261216-c11/day-145-stock/review-960.png) · [Continuous timing](../../../work/fns-consumer-20261216-c11/day-145-stock/replay-320.png) · [Cycle receipt](../../../work/fns-consumer-20261216-c11/result.json)

### Verify or select from the complete batch

Run from the Studio root in PowerShell. Ordinary verification and selection need standard Python and the local reader code. Add `--probe` to verify the media again with FFprobe and FFmpeg. Keep the batch directory intact. Use `--write-preview` with a new path outside it to save another page.

~~~powershell
$batch = 'outputs/fns-consumer/20261216-c11'
$pin = '4478974eb3b25e8365c2023c2633cbc33353cf79b8d1ada4f04be14271922719'
$page = 'outputs/fns-consumer/20261216-c11-day-145.html'
$pageSha = '98a3e27114df1ef9b50459fe619f5323dcd0b8afc4b0859d84784a414ac7ca9c'
if ((Get-FileHash -Algorithm SHA256 $page).Hash -ne $pageSha) { throw 'Unexpected page' }
python -S studio/consumer_batch.py verify $batch --batch-sha256 $pin
if ($LASTEXITCODE) { throw 'Batch verification failed' }
$side = '60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41'
$pick = @('select',$batch,'--batch-sha256',$pin,'--day','145','--slot','2',
  '--fourth-day','off','--movement-id','Goblet Squat','--equipment','Bodyweight Only',
  '--film-id',$side)
python -S studio/consumer_batch.py @pick --preview $page
if ($LASTEXITCODE) { throw 'Selection verification failed' }
~~~

The [selection receipt](../../../work/fns-consumer-20261216-c11/day-145.json) matched the [readback](../../../work/fns-consumer-20261216-c11/check-day-145.json) byte for byte. The 372,647-byte page contains the same 246,200-byte video ZIP as Cycle 10. Its selection now records the first part's library hash. No model or other workout was embedded.

### Rebuild from the original reviews

Previously the five recipes required five packing commands followed by a library build with five ZIP paths. The [batch command](../../../studio/consumer_batch.py) now goes from a pinned recipe book to playable libraries in one invocation. To make a new book, start with the [exact source inputs](#reproduce-the-five-film-catalog). This replay uses the [recompiled book](../../../work/fns-consumer-20261216-c11/final-recipes.json), the two read-only FNS assets, the installed Counterbalance reviews and the named Low Arm run. Choose an unused output path.

~~~powershell
$content = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content'
$book = 'work/fns-consumer-20261216-c11/final-recipes.json'
$bookSha = 'e6239356a356328842f8ba5134f6c4005a62474c09a446b738493b912eb1c05e'
$models = @(
  '--model','60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41',
  '--model','830997b28b54dd2c13834b57be5172d90e3a8c40c46658241c3aecf590b43237',
  '--model','fd107e75a77db1fc22ab7ff6a1bec472de5ab589a0e044ec386eed0086c3cc93'
)
$inputs = @('--movements',"$content/movements.json",'--workouts',"$content/workouts_forged.json",
  '--recipes',$book,$bookSha,'--run','2fcf343e137548dba44e0bb698df0253')
$fresh = 'work/fns-batch-replay-01'
python -S studio/consumer_batch.py export @inputs @models --limit-bytes 7000000 --out $fresh
if ($LASTEXITCODE) { throw 'Batch export failed' }
python -S studio/consumer_batch.py verify $fresh --batch-sha256 4478974eb3b25e8365c2023c2633cbc33353cf79b8d1ada4f04be14271922719 --probe
~~~

Omit `@models` for video only. Use `--all-models` for all five. To use another installed source location, replace run lookup with one `--source REVIEW_SHA256 ZIP POSTER` per distinct review. These options require the registered bytes. See the [contract](../../architecture/FNS-CONSUMER.md#export-a-complete-recipe-catalog), [batch catalog](../../../outputs/fns-consumer/20261216-c11/batch.json) and [rebuild comparisons](../../../work/fns-consumer-20261216-c11/final-proof.json). Supplying explicit source paths in reverse order reproduced every file. The five original model-bearing ZIPs and five video-only ZIPs retained their prior digests.

| Open the verified player and choose its sibling ZIP | Private films | ZIP bytes | Stock callbacks after zero | GPU disabled |
| --- | --- | ---: | ---: | ---: |
| [Part 1](../../../outputs/fns-consumer/20261216-c11/part-001/preview.html) · [ZIP](../../../outputs/fns-consumer/20261216-c11/part-001/0718301b276ed4bc36cb2aabf4074e62cad466a170de4cfa9281db0ccd4b45b3.zip) | Counterbalance 4 s Front and Side | 6,467,813 | 428/476 | 476/476 |
| [Part 2](../../../outputs/fns-consumer/20261216-c11/part-002/preview.html) · [ZIP](../../../outputs/fns-consumer/20261216-c11/part-002/d0ef092c965bc2d3fd3268b7efbde6a7d05a7a40508d8f73d59b6336e8564182.zip) | Low Arm 4 s Side and Counterbalance 3 s Front | 6,427,344 | 376/416 | 416/416 |
| [Part 3](../../../outputs/fns-consumer/20261216-c11/part-003/preview.html) · [ZIP](../../../outputs/fns-consumer/20261216-c11/part-003/fc5ad619957dd8e03525222e493dd8227a4a7390448608767ca170cf92da22b2.zip) | Counterbalance 3 s Side | 6,191,402 | 163/178 | 178/178 |

### Capacity and refusal evidence

- **Capacity PASS within scope.** The unchanged 32 MiB limit fits 31,029,813 bytes for all five models. Six at the smallest observed size would need at least 37,148,302 bytes. The original mixed library and video-only library reproduced at 19,086,515 and 1,171,852 bytes. With a 7,000,000-byte ceiling the mixed selection took 19,086,559 bytes across three ZIPs. Only the two additional 22-byte footers increased the ZIP total. Each part also has its own player and index. A 6,221,401-byte ceiling fit the largest film exactly. One byte less failed with no destination. At a 65,000-byte cap the [25, 50 and 100 synthetic review tests](../../../work/fns-consumer-20261216-c11/limits.json) used 3, 6 and 12 parts with a mocked decoder and the real plan lookup. These test container capacity only. **One real variation.**
- **Source checks.** A simulated newly registered adapter could append [eight extra review claims](../../../work/fns-consumer-20261216-c11/baseline.json). The closed approval record now [rejects all eight](../../../work/fns-consumer-20261216-c11/after-approval.json). The original squat receiver already checked its approval fields. With five real source archives, all 80 changed joint values or limits bearing PASS reached the [old source projection](../../../work/fns-consumer-20261216-c11/strict-before.json). [Zero now pass](../../../work/fns-consumer-20261216-c11/strict-after.json). The independent registration pins refused all 80 both times. Repeating a valid part under a reissued catalog triggered [six unnecessary probe calls](../../../work/fns-consumer-20261216-c11/before-repeat.json) in the first implementation and [zero after preflight](../../../work/fns-consumer-20261216-c11/after-repeat.json). Both rejected the batch.
- **Exact keys.** The [inventory](../../../work/fns-consumer-20261216-c11/inventory.json) covers six profiles and three diagnostic reviews. Two carry clocks fail contact, curl has pending rights and a blocked elbow, high bar lacks motion, and Jump and Pushup have no export adapter. The [crosswalk](../../../work/fns-consumer-20261216-c11/crosswalk.json) covers 218 IDs × four setups. There are 11 candidates, ten blocked candidates, 861 unmapped and zero confirmed. Across [2,191 rows](../../../work/fns-consumer-20261216-c11/coverage.json), active coverage remains 8/1,723 slots in 261 training days with the optional day off and 20/2,139 in 313 with it on. All other setups have zero films. The [reopened selectors](../../../work/fns-consumer-20261216-c11/selection-audit.json) accepted 140 choices, rejected 87,500 and refused 280 additional wrong-part attempts. Export rejected 22 invalid inputs and two argument conflicts.
- **Disconnected verification.** [Empty PATH, standard Python](../../../work/fns-consumer-20261216-c11/offline-final.json) accepted 35 batch commands, refused 96 and returned three argument errors. All 15 pages matched independent single-library selections including optional Day 6 and Day 362. Changed or missing files in unselected parts prevented page creation.

### Playback and model checks

The [browser report](../../../work/fns-consumer-20261216-c11/browser.json) covers offline Chromium 145.0.7632.6 with Playwright 1.58.2 at [320 × 640 touch](../../../work/fns-consumer-20261216-c11/part-001-stock/film-0-320.png) and [960 × 768 desktop](../../../work/fns-consumer-20261216-c11/part-003-control/film-0-960.png). Each mode passed 1,080 individual seeks, 1,080 paused checks and 30 off-grid checks across all parts. Movie widths were 294.391 and 464 CSS px with targets ≥44 px. Both modes released 56/56 library URLs. Maximum timestamp error was <0.334 µs against strict <10 µs. Same-mode RGBA matched the Cycle 9 controls. **Stock continuous playback failed 967/1,070** against Cycle 9's 966/1,070 in one mixed library. GPU disabled passed 1,070/1,070. On Day 145 each mode passed another 240 seeks, 240 paused and eight fractional checks and rejected 18 mutations. First play plus replay gave 429/476 stock versus 476/476 with GPU disabled. Zero reported browser drops. Physical display, driver cause and cross-renderer agreement remain unverified.

The [raw decoder check](../../../work/fns-consumer-20261216-c11/independent.json) reproduced all 540 YUV420p hashes with the same FFmpeg 2025-10-01-git-1a02412170 decoder family. H.264, 512 × 512, 30 fps and 512 ticks per frame at 1/15,360 s. Poster RGB PSNR 38.985249–39.656718 dB against >35 dB. Day 145 uses poster index 60 at 2 s. [Full recipes](../../../outputs/fns-consumer/20261216-c11/recipes.json) retain the motion, renderer, rig, source rights and tool identities for every film. This recording uses motion SHA-256 `9a765bff2ceccef48b7f616ba58b560fa27f11c09482f4f42f2b09a444ec9ca7` and rights SHA-256 `1fff35c267f032542763d8e0029b388bb22711dc753eeaf698830cb703d0fb4e`. Original camera ZIPs, notices, posters, MP4s and models are unchanged.

Blender 4.5.11 LTS `4db51e9d1e1e` reimported the three MPFB 2.0.16 models from the original model-bearing consumer ZIPs. The batch retained those exact inner bytes. All 163 joints remained. Symmetric nearest distance across 70,325 vertices and 17 watched heads stayed below 10 µm.

| Side recording | Frame, half-frame and endpoint samples | Peak µm | 36 irregular samples, peak µm |
| --- | ---: | ---: | ---: |
| Counterbalance 4 s | [241](../../../work/fns-consumer-20261216-c11/native-side4.json) | 2.679600 | [2.003860](../../../work/fns-consumer-20261216-c11/extra-side4.json) |
| Low Arm 4 s | [241](../../../work/fns-consumer-20261216-c11/native-low4.json) | 2.181125 | [2.191839](../../../work/fns-consumer-20261216-c11/extra-low4.json) |
| Counterbalance 3 s | [181](../../../work/fns-consumer-20261216-c11/native-side3.json) | 2.048137 | [2.105023](../../../work/fns-consumer-20261216-c11/extra-side3.json) |

The [geometry replay](../../../work/fns-consumer-20261216-c11/geometry.json) reproduced every strict and sole report. Patch gap ≤0.019154 mm and travel ≤0.180472 mm against ≤1 mm, floor ≥−0.234198 mm against ≥−1 mm and seam zero against ≤0.1 mm. Joint drift ≤0.235112 mm against ≤20 mm, root closure zero against ≤5 mm and joint loop ≤0.000002958° against ≤2°. Three Khronos 2.0.0-dev.3.10 checks returned zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning each. Held-out variation concerned timing, arm path and view only. No fresh motion generation, indexed parity, shape correction or second family qualification.

### Regression and next action

The [command replay](../../../work/fns-consumer-20261216-c11/handoff-replay.json) used both PowerShell blocks above with a fresh temporary output name. All 11 files reproduced byte for byte. [Export](../../../work/fns-consumer-20261216-c11/export.json) and [final verification with probes](../../../work/fns-consumer-20261216-c11/final-readback.json) matched. The [JavaScript lookup](../../../work/fns-consumer-20261216-c11/actual.json) using the embedded data and unchanged module in each page agreed with Python on all 87,640 decisions and 280 wrong-part refusals.

The [Studio browser run](../../../work/fns-consumer-20261216-c11/studio/journey.json) checked both widths. Each covered five films, four positions per film, ten downloads, four fault cases and 54/54 released URLs. The ten distinct ZIP, catalog and player combinations matched the CLI. The other three Studio variations kept export controls hidden. Both Generate adapters are unchanged. The saved Low Arm review matched 54/54 local input records. All four Counterbalance recordings still show **Local match NOT VERIFIED** for a fresh motion rebuild. The [historical input differences](../../../work/fns-consumer-20261216-c5/inputs-baseline.json) do not change the identities of these archived reviews.

| Local regression | Result |
| --- | --- |
| [Python 3.13.7](../../../work/fns-consumer-20261216-c11/python-final.log) with the pinned curl fixture | 878 → 894/894 in 423.943 s |
| [Node 22.19.0](../../../work/fns-consumer-20261216-c11/node.log) | 77/77 |
| Real model ZIPs, [Side 4 s](../../../work/fns-consumer-20261216-c11/real-side4.log), [Low Arm](../../../work/fns-consumer-20261216-c11/real-low4.log), [Side 3 s](../../../work/fns-consumer-20261216-c11/real-side3.log) | 23/23 each |
| [Isolated source gate](../../../work/fns-consumer-20261216-c11/source-final.log) with [batch tests](../../../tests/test_consumer_batch.py) | 99 Python and 46 Node |

Zero skips. [Before](../../../work/fns-consumer-20261216-c11/before.log) and [after](../../../work/fns-consumer-20261216-c11/after.log) matched six protected owner digests, nine read-only app inputs and the hashes and modification times of 8,929 scoped earlier files. No changes to Flutter, original assets or Git history. Independent supervisor regression is **NOT VERIFIED**. Hosted CI remains **BLOCKED** because the supervisor's permitted source paths exclude `.github/workflows`.

**Next** qualify a second family against its own source, equipment, measured contacts, motion and rights. Keep the bilateral carry veto until both hands, gait and hip and knee shape pass independently. Check stock callback loss against measured display refresh on a physical device. The squat still has hip and knee intersections at depth. All films remain private. Movement, technique, anatomy, appearance, safety, artwork and redistribution each need human review.

## Cycle 10 · One offline workout

Open [Day 145, exercise 2](../../../outputs/fns-consumer/20261216-c10-final/day-145.html) after checking its SHA-256 below. **Play** runs the four-second Counterbalance Side recording once. **Go to poster frame** shows frame 61 at 2.000 s. **Save playback timing** records the actual completed run, including missing callbacks. **Check every frame** is a separate paused test. [320 px](../../../work/fns-consumer-20261216-c10-final/day-145-stock/review-320.png) · [960 px](../../../work/fns-consumer-20261216-c10-final/day-145-stock/review-960.png) · [Rotated phone](../../../work/fns-consumer-20261216-c10-final/day-145-stock/landscape-320.png) · [Missed callbacks](../../../work/fns-consumer-20261216-c10-final/day-145-stock/replay-320.png) · [Machine receipt](../../../work/fns-consumer-20261216-c10-final/result.json).

Started at `5fc88d39e46659fa31829629ded3522f138e2cae`. The [single-page reader](../../architecture/FNS-CONSUMER.md#one-offline-workout) replaces a 19,086,515-byte mixed library ZIP, separate player and manual selection **for this slot** with one 372,647-byte HTML file. It opens paused, requires no server, Blender, ZIP picker or app checkout and accepts no other selection. The private technical model has known hip and knee intersections. Keep this recording out of workouts for end users.

### Reproduce and verify

Use PowerShell from the Studio root. The library digest comes from the separately verified Cycle 8 catalog. Compare the complete page before opening it. The first check also works on a disconnected copy without the library.

~~~powershell
$page = 'outputs/fns-consumer/20261216-c10-final/day-145.html'
$sha = 'b2d7f5fa5dd197c90bfb18a8ad2ccc986da32fac8efdec7e8a543a8d9b8922b4'
if ((Get-FileHash -Algorithm SHA256 $page).Hash -ne $sha) { throw 'Unexpected page' }
$d = 'outputs/fns-consumer/20261216-c8'
$zip = "$d/4f616f8adc269d8b3fab4e2a58c18f75b52a0185f8de048b58aeadacd46cb5a7.zip"
$index = '02cd257eb40e5589e344d427267b3efa2df56cb9c722a14441c2710f1f8f97ae'
$film = '60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41'
$pick = @('select',$zip,'--catalog',"$d/workouts.json",'--catalog-sha256',$index,
  '--day','145','--slot','2','--fourth-day','off','--movement-id','Goblet Squat',
  '--equipment','Bodyweight Only','--film-id',$film)
python -S studio/consumer_library.py @pick --preview $page
$fresh = 'work/day-145-' + [guid]::NewGuid().ToString('N') + '.html'
python -S studio/consumer_library.py @pick --write-preview $fresh
$receipt = 'work/fns-consumer-20261216-c10-final/day-145.json'
$pin = 'cd742d2cff8cda8868e398550a74f886da46a64cf0fafbe49af6b6703dda76ce'
$proof = 'work/day-145-' + [guid]::NewGuid().ToString('N')
node studio/consumer_preview_smoke.mjs $receipt $pin $page $proof
~~~

Stock exits 1 here on the strict timing gate. For the control use another fresh evidence directory and append `no-gpu`. Ordinary selection and verification used standard Python with an empty PATH. Add `--probe` to repeat media checks with FFmpeg and FFprobe. For the exact crosswalk use `python -S studio/consumer_bundle.py list --movements PATH_TO_MOVEMENTS_JSON`. See [the current player digests](../../../work/fns-consumer-20261216-c10-final/checked/players.json) for the separate ZIP and library readers. Earlier HTML and page pins, including the first Cycle 10 copy outside the `-final` folder, are historical.

### Selection and source identity

The [selection receipt](../../../work/fns-consumer-20261216-c10-final/day-145.json) retains the original mixed-library member identity. Its `preview` field describes the **video-only** ZIP embedded in the page. The same v1 writer preserved the MP4, PNG, attribution and five license files. The original model digest remains in the manifest. No model bytes, other films, workout lookup or prescriptions enter the page.

| Selected identity | SHA-256 |
| --- | --- |
| Video-only catalog | `74a9d7bf91f4ecc1d6b6992cf936eb358f1ceff887fced019ce9f60f0c1b8085` |
| Embedded ZIP, 246,200 bytes | `8858b379fea1ce6c8c9c2b3ce21304fcb41569c2276d016c871b67567f0c9829` |
| Manifest | `906a88468f3357f68b5d02a51ec21cfac147b013d13576070c81bd5b2b40a97b` |
| H.264 MP4 | `950174946b008e69bef9a50294fa1113e1ea32340c5b1ede2e6e9f9727789bb2` |
| PNG | `370e2880c47c89b805dec40b6390e22fb5a63db880040fe580712bb105ea8086` |
| Source GLB | `1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf` |

- [Five verified reviews](../../../work/fns-consumer-20261216-c10-final/checked/proof.json) reproduced ten ZIP and catalog pairs, including model variants. The 512 × 512 side film has 120 frames at 30 fps, PTS 0–60,928 in 512-tick increments at 1/15,360 s. Poster PSNR was 39.227824 dB against >35 dB. [Raw frame readback](../../../work/fns-consumer-20261216-c10-final/independent.json) agreed on 540 YUV frames using the same FFmpeg `2025-10-01-git-1a02412170` family.
- [Crosswalk](../../../work/fns-consumer-20261216-c10-final/verified-workouts/crosswalk.json) and [active days](../../../work/fns-consumer-20261216-c10-final/oracle.json) reproduced 218 IDs × four setups. Of 872 pairs, 861 were unmapped, 11 candidates, ten blocked candidates and zero confirmed. Bodyweight Only covers 8/1,723 active exercise rows with the fourth day off and 20/2,139 with it on. Other setups have no film. [Library audit](../../../work/fns-consumer-20261216-c10-final/verified-workouts/audit.json) accepted 140 film selections, refused 87,500 and rejected 78 mutations.
- [Isolated single-page checks](../../../work/fns-consumer-20261216-c10-final/slot-audit.json) accepted 21 operations, rejected 39 and returned one argument error. Changing a slot, fourth-day switch, library, view, key, embedded bytes or page code failed even when the alternate slot could use the same film. Both input layouts produced the same five video-only ZIPs. The [film](../../../work/fns-consumer-20261216-c10-final/refused.json) and [library](../../../work/fns-consumer-20261216-c10-final/offline.json) controls retained 45 and 32 refusals including argument errors. No diagnostic or planned variation acquired a preview.

### Presentation and geometry

The first [event capture](../../../work/fns-consumer-20261216-c10/initial-cadence.json) found that native replay could emit `play` before the rewind settled. Even the software control reported partial with every post-zero callback. Replay now requires a new confirmed zero before starting. A second race occurred on ordinary starts. In [5/26 starts](../../../work/fns-consumer-20261216-c10/day-362-start.json) the callback for 0.033333 s arrived between the click and the queued play event. All five lost the confirmed starting timestamp. The reader now retains actual early callbacks and rejects an interrupted run. The [same 26 starts](../../../work/fns-consumer-20261216-c10-final/day-362-start.json) included five early callbacks and zero invalid starts. These short probes test admission only.

Chromium 145.0.7632.6 and Playwright 1.58.2 offline. Touch 320 × 640 and desktop 960 × 768 showed 294.391 and 495.594 CSS px video widths, at least 44 px targets, no horizontal scroll and the review warning in the viewport. The [stock page](../../../work/fns-consumer-20261216-c10-final/day-145-stock/journey.json) passed 240/240 individual seeks and 240/240 paused checks. **Stock continuous playback failed** at 107/119 and 107/119 post-zero callbacks on first play, then 108/119 and 106/119 on replay. The [GPU-disabled control](../../../work/fns-consumer-20261216-c10-final/day-145-no-gpu/journey.json) passed 476/476. The visible count includes frame zero. No callback is inferred from the playback clock.

Blender 4.5.11 LTS `4db51e9d1e1e`, MPFB 2.0.16. The [four-second control](../../../work/fns-consumer-20261216-c10/native-side4.json), [Low Arm](../../../work/fns-consumer-20261216-c10/native-low4.json) and [three-second control](../../../work/fns-consumer-20261216-c10/native-side3.json) retained the 163-joint rig. Symmetric nearest distance over 70,325 vertices and 17 watched heads peaked at 2.679600/2.181125/2.048137 µm across 241/241/181 frame, half-frame and endpoint samples. [Additional](../../../work/fns-consumer-20261216-c10/extra-side4.json) [irregular](../../../work/fns-consumer-20261216-c10/extra-low4.json) [probes](../../../work/fns-consumer-20261216-c10/extra-side3.json) used 36 times per model including 0.413 s, 1.383 s and 31 seeded times away from all 91 packed TRS times. Maxima 1.746935/2.046239/2.105023 µm against strict <10 µm. [Khronos and contact replay](../../../work/fns-consumer-20261216-c10/geometry.json) reproduced the sole and strict reports. Gap ≤0.019154 mm and travel ≤0.180472 mm against ≤1 mm, minimum floor −0.234198 mm against ≥−1 mm, seam zero against ≤0.1 mm. Validator 2.0.0-dev.3.10 gave zero errors and one skin-node warning each. No indexed vertex, anatomy correction or new movement claim.

### Held-out cases and regression

The [three-page comparison](../../../work/fns-consumer-20261216-c10-final/frames.json) included Day 6 slot 1 with the fourth day on (Low Arm Side, four seconds) and Day 362 slot 2 with it off (Counterbalance Front, three seconds). These vary the plan, arms, view and timing within one variation. Both modes passed 660 individual seeks, 660 paused presentations and 24 off-grid seeks each. Maximum measured PTS error was <0.334 µs against <10 µs. Each mode matched its own Cycle 9 RGBA frames. All 24 downloaded timing reports agreed with the independent browser observations.

| Actual post-zero callbacks across both widths, play and replay | Stock | GPU disabled |
| --- | ---: | ---: |
| Day 145 | 428/476 | 476/476 |
| Day 6 | 425/476 | 476/476 |
| Day 362 | 323/356 | 356/356 |
| Total | **1,176/1,308 FAIL** | **1,308/1,308 PASS** |

The primary first play remained at 214/238, as in Cycle 9. Both modes reported zero dropped video frames. Each refused 54 single-byte changes across all nine members before issuing any media URL and released all 36 URLs from valid sessions. The [existing readers](../../../work/fns-consumer-20261216-c10-final/legacy.json) in the GPU-disabled control passed 240 and 1,080 individual and paused checks apiece, 6 and 30 off-grid seeks and 238/238 and 1,070/1,070 continuous callbacks. The earlier [library timeout](../../../work/fns-consumer-20261216-c10/library01.log) and [failed start](../../../work/fns-consumer-20261216-c10/day-362-no-gpu/journey.json) remain available.

Full [Python](../../../work/fns-consumer-20261216-c10/python.log) with the pinned curl fixture increased from 874 to 878 passing tests in 635.414 s. That run overlapped the browser iteration. The final [Node suite](../../../work/fns-consumer-20261216-c10-final/node.log) increased from 70 to 77 passing tests. The [isolated source gate](../../../work/fns-consumer-20261216-c10-final/source.log) passed 83 Python and 46 Node tests. The [Side four-second](../../../work/fns-consumer-20261216-c10-final/real-side4.log), [Low Arm](../../../work/fns-consumer-20261216-c10-final/real-low4.log) and [Side three-second](../../../work/fns-consumer-20261216-c10-final/real-side3.log) real ZIP suites each passed 23 tests. Zero skips. Hosted CI remains blocked by the supervisor path allowlist. Its independent rerun is unverified.

The [live Studio export screen](../../../work/fns-consumer-20261216-c10-final/studio/journey.json) passed at both widths. Each checked five saved films at four positions, ten downloads, four failure or cancellation cases and 54/54 released URLs. Carry, curl and high bar hid both film controls. The [download recheck](../../../work/fns-consumer-20261216-c10-final/studio.log) matched all ten player, catalog and bundle triples to the final CLI. The [first comparison](../../../work/fns-consumer-20261216-c10/studio01.log) used obsolete player hashes. The ZIP and catalog bytes stayed identical. The [first library audit](../../../work/fns-consumer-20261216-c10-final/audit.log) lacked its comparison file. The completed audit above used the regenerated independent lookup. Both early library timeouts, including the [second attempt](../../../work/fns-consumer-20261216-c10/library02.log), remain on disk.

The [custody comparison](../../../work/fns-consumer-20261216-c10/custody.log) and [post-suite recheck](../../../work/fns-consumer-20261216-c10/post-suite.log) matched all six protected Studio hashes, nine read-only Flutter inputs and 7,307 scoped earlier hashes and modification times. No broader custody claim. Neither Generate adapter changed. This cycle reopened saved reviews without regenerating motion. The local rebuild match for those historical inputs remains unverified. No Flutter writes, source replacements, publishing or Git writes.

**Next** compare the saved timing reports with compositor timestamps and measured refresh on physical hardware. Device playback, driver cause and cross-renderer pixel parity remain unverified. Keep the strict callback gate. Human movement, technique, safety, anatomy, appearance, artwork and redistribution decisions remain open. Carry, curl, high bar, Jumping Jacks and Pushup remain outside this reader.

## Cycle 9 · Decoded frames and playback

**Integrity PASS. Paused presentation PASS. Continuous playback PARTIAL. Release BLOCKED.** Started at `00aa92f5739f623f5dee4b76a972d963b63f3240`. The only film key is still **Goblet Squat + Bodyweight Only**. The four-second side view uses the counterbalance air squat, the original technical MPFB mesh and no apparel. The model has known hip and knee intersections. No change to movement, anatomy, contact thresholds, rig or source assets.

### Open the current copy

Verify the [catalog](../../../outputs/fns-consumer/20261216-c9/catalog.json) and [timing.html](../../../outputs/fns-consumer/20261216-c9/timing.html) with the command below. Open that HTML and choose the [6,217,849-byte ZIP](../../../outputs/fns-consumer/20261216-c9/48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2.zip) without extracting it. Use **Play** from frame 1, then **Check every frame**. The second check runs paused. [320 px](../../../work/fns-consumer-20261216-c9/stock2/checked-320.png) · [960 px](../../../work/fns-consumer-20261216-c9/stock2/checked-960.png) · [Current verification](../../../work/fns-consumer-20261216-c9/checked/reopen.json) · [Machine receipt](../../../work/fns-consumer-20261216-c9/result.json).

The sibling `preview.html` and `checked.html` are superseded test pages. Reuse the original media and catalog with **timing.html**. Earlier pages and page digests in this handoff are historical. New packs name the current page `preview.html`. Use the [current mobile library page](../../../work/fns-consumer-20261216-c9/checked/mobile.html) with the [Cycle 8 video library](../../../outputs/fns-consumer/20261216-c8-mobile/033def70acd3184797c6408957c79831fc2010e401ea542a0e32d5cfd3fde6f6.zip) or [current three-model page](../../../work/fns-consumer-20261216-c9/checked/mixed.html) with the [three-model library](../../../outputs/fns-consumer/20261216-c8/4f616f8adc269d8b3fab4e2a58c18f75b52a0185f8de048b58aeadacd46cb5a7.zip). The [current player digests](../../../work/fns-consumer-20261216-c9/checked/players.json) supersede the Cycle 8 HTML pins. Choose Bodyweight Only, day 145, exercise 2 and a film.

~~~powershell
$d = 'outputs/fns-consumer/20261216-c9'
$zip = "$d/48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2.zip"
$index = 'deb1aa4f41967f9ae933dc9beda2c375996e39fa8d52d0352b1497ebce2e3a7c'
$html = '8c77556f4504615d6ca3053c8a14e34b0bf2c76bd7fcc988746cb9b7b0665baa'
$key = @('--movement-id','Goblet Squat','--equipment','Bodyweight Only')
python -S studio/consumer_bundle.py verify $zip --catalog "$d/catalog.json" --catalog-sha256 $index @key --player "$d/timing.html" --probe
python -S tests/test_consumer_bundle.py --real $d $index -v
$proof = 'work/clock-' + [guid]::NewGuid().ToString('N')
node studio/consumer_smoke.mjs $d $index $html $proof "$d/timing.html"
& work/toolchain/blender-4.5.11-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 -P tests/consumer_native.py -- $d $index "$proof/native.json"
~~~

Omit `--probe` for standard Python verification without FFmpeg. For the separate software control append `no-gpu` to the Node command and use another fresh evidence directory. Stock exits 1 on the callback failure here. To repack the model from the registered review, use the following commands in the same shell.

~~~powershell
$mov = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content/movements.json'
$b = 'outputs/squat-builds/c144fd8167214b13ec6319e0d15f6daf37b777a20a6de88a01efd94448be0675'
$review = '7fab4865d03f6fae03ca8fb79b1d96e08e38f761680bbf2eefab1af34439e0e1'
$out = 'outputs/fns-consumer/' + [guid]::NewGuid().ToString('N')
python -S studio/consumer_bundle.py list --movements $mov
python -S studio/consumer_bundle.py pack --movements $mov @key --review "$b/air-squat-side-7fab4865d03f6fae.zip" --review-sha256 $review --poster "$b/side-bottom.png" --include-model --out $out
~~~

### Evidence and refusals

[All ten repacks](../../../work/fns-consumer-20261216-c9/checked/proof.json) reproduced the prior ZIPs and catalogs byte for byte. Five films cover two durations, two arm paths and two cameras for one variation. The registered projection binds the recipe, motion, source review, renderer, contacts, tool versions, attribution and five license files. Selected identities follow.

| Four-second side | SHA-256 |
| --- | --- |
| Film | `60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41` |
| Source | `3900264556ce14edc9a1d1eb98af55f352f2909dbc406656c9bc5cd1910d77eb` |
| Manifest | `30db2b4cea21465c6705cea0be202424e148d5ce29671b377bd211b958d65ed1` |
| H.264 MP4 | `950174946b008e69bef9a50294fa1113e1ea32340c5b1ede2e6e9f9727789bb2` |
| PNG | `370e2880c47c89b805dec40b6390e22fb5a63db880040fe580712bb105ea8086` |
| GLB | `1b1e1b5cf489b2e9279b8405c09b5b02ec9e77c7cb2ab5ae5f17f39bc9fb49bf` |
| Decoded timeline | `cd815abffed7838b800de847ad5d460c4cf4d6edd27d21eecaab045d265b3630` |

The previous FFprobe check already measured every PTS and duration. The [new check](../../architecture/FNS-CONSUMER.md#three-timing-checks) also binds every decoded YUV420p frame to its integer timestamp. [Independent raw stream readback](../../../work/fns-consumer-20261216-c9/independent.json) split single-thread FFmpeg output into 393,216-byte frames and hashed each with Python. All 540 agreed with the FFmpeg framehash tables from the reopened media, including repeated poses. Both paths used FFmpeg `2025-10-01-git-1a02412170`. This checks two extraction methods in one decoder family. The selected 512 × 512 movie has 120 frames at 30 fps, PTS 0–60,928 with 512 ticks per frame at 1/15,360 s. Poster index 60 at 2 s measured 39.227824 dB. All five measured 38.985249–39.656718 dB against >35 dB.

- All 21 contradictory local headers were already refused. [Before](../../../work/fns-consumer-20261216-c9/before-headers.json) there were 204 payload read attempts in those refusals. [After](../../../work/fns-consumer-20261216-c9/after-headers.json) there were zero. [Real](../../../work/fns-consumer-20261216-c9/real-side4.log) [archive](../../../work/fns-consumer-20261216-c9/real-low4.log) [suites](../../../work/fns-consumer-20261216-c9/real-side3.log) passed 23/23 each including 120 local and 30 central mutations per model. Retained CRC, canonical bytes and all source and approval checks.
- [Isolated film CLI](../../../work/fns-consumer-20261216-c9/refused.json) with empty PATH accepted the verified page and rejected 45 cases, including modified or missing media, stale HTML, false licenses, grants, duplicate entries, traversal, unsupported settings and oversized input. [Library CLI](../../../work/fns-consumer-20261216-c9/offline.json) accepted eight, rejected 30 and returned two argument errors. The [library audit](../../../work/fns-consumer-20261216-c9/audit-workouts/audit.json) refused all 78 mutations. [Crosswalk](../../../work/fns-consumer-20261216-c9/crosswalk.json) and [plan coverage](../../../work/fns-consumer-20261216-c9/coverage.json) reproduced 218 IDs, 872 pairs, 11 candidates, ten blocked, 861 unmapped, zero confirmed. Bodyweight Only covers 8/1,723 active slots with the fourth day off and 20/2,139 with it on.
- [Blender 4.5.11 LTS](../../../work/fns-consumer-20261216-c9/native-side4.json) `4db51e9d1e1e` on MPFB 2.0.16 with 163 joints, 17 watched heads and 70,325 vertices. The four-second control, [Low Arm](../../../work/fns-consumer-20261216-c9/native-low4.json) and [three-second](../../../work/fns-consumer-20261216-c9/native-side3.json) models retained 2.679600/2.181125/2.048137 µm maxima against strict <10 µm over 241/241/181 frames, half-frames and endpoints. Symmetric nearest surface only. [Khronos and contact replay](../../../work/fns-consumer-20261216-c9/geometry.json) matched the original sole and strict reports. Gap ≤0.019154 mm and travel ≤0.180472 mm against ≤1 mm, minimum floor −0.234198 mm against ≥−1 mm, seam zero against ≤0.1 mm. Validator 2.0.0-dev.3.10 returned zero errors and one skin-node warning each.

### Playback evidence

Chromium 145.0.7632.6 with Playwright 1.58.2 offline, 320 × 640 touch and 960 × 768 desktop. Each [measured sequence](../../../work/fns-consumer-20261216-c9/frames.json) includes individual seeks, a fresh paused sweep, and playback at 1×. Both seek series and 72 fractional observations had maximum error below 0.334 µs against <10 µs. RGBA matched the previous run within each mode. No cross-renderer or physical display parity claim.

| Reader | Individual seeks | Paused sweep | Continuous callbacks after zero |
| --- | ---: | ---: | ---: |
| [Stock single](../../../work/fns-consumer-20261216-c9/stock2/journey.json) | 240/240 | 240/240 | **214/238 FAIL** |
| [Stock three-model library](../../../work/fns-consumer-20261216-c9/library-stock4/journey.json) | 1,080/1,080 | 1,080/1,080 | **966/1,070 FAIL** |
| [GPU disabled single](../../../work/fns-consumer-20261216-c9/single-control/journey.json) | 240/240 | 240/240 | 238/238 PASS |
| [GPU disabled video library](../../../work/fns-consumer-20261216-c9/mobile-control/journey.json) | 1,080/1,080 | 1,080/1,080 | 1,070/1,070 PASS |

The [three-second trace](../../../work/fns-consumer-20261216-c9/trace-evidence.json) recorded all 89 post-zero timestamps in the stock compositor and 81 callbacks. All eight omissions preceded replacements after 17.508–17.998 ms. One more short interval had no omission. Median scheduler dispatch was 17.575 ms vs nominal 16.667 ms. GPU disabled delivered 89/89. Removing Studio controls still gave 80/89. The browser reported zero dropped frames. The evidence isolates callback loss from the stored timeline without proving a driver cause. Cycle 8 stock library 960/1,070 and this cycle 966/1,070 both fail.

A late final callback arrived 17 ms after `ended` in one of eight diagnostics. The player now waits up to 200 ms for it. A visibility pause once exposed frame index 8 under label index 7. Explicitly re-seeking the displayed frame passed [48/48 simulated pauses](../../../work/fns-consumer-20261216-c9/pause.json). Both readers clear partial checks on replacement. A 20 µs shift and a suppressed seek event failed the single-film check at both widths. Stop and close did not create a result. A [full-page screenshot](../../../work/fns-consumer-20261216-c9/layout.log) changed mobile zoom and displaced the controls. Capturing the live phone viewport preserved the unchanged fit check. [Phone](../../../work/fns-consumer-20261216-c9/library-stock4/film-2-320.png) · [Desktop](../../../work/fns-consumer-20261216-c9/library-stock4/film-2-960.png).

[Python](../../../work/fns-consumer-20261216-c9/python.log) 868 → 874/874 in 799.926 s with pinned curl. [Node](../../../work/fns-consumer-20261216-c9/node.log) 63 → 70/70. [Isolated gate](../../../work/fns-consumer-20261216-c9/source.log) 79 Python and 39 Node. No skips. The [workflow](fms-source-checks.yml) is still inactive because the supervisor excludes `.github/workflows/`. Hosted and independent supervisor checks remain unverified. [Custody](../../../work/fns-consumer-20261216-c9/custody.log) matched six owner hashes, nine read-only app inputs and 6,441 earlier scoped hashes and modification times. No Git writes.

**Next** compare actual presentation, callback gaps and refresh on a physical device. Preserve the strict gate. Movement, technique, safety, anatomy, appearance, owner artwork and redistribution remain unapproved. No Flutter integration or new variation.

## Cycle 8 · Offline plan library

**Private library integrity PASS. Playback PARTIAL. Release BLOCKED.** Open the [mobile player](../../../outputs/fns-consumer/20261216-c8-mobile/preview.html) and choose the [unopened library ZIP](../../../outputs/fns-consumer/20261216-c8-mobile/033def70acd3184797c6408957c79831fc2010e401ea542a0e32d5cfd3fde6f6.zip). Choose **Bodyweight Only → Day 145 → 2 · Bodyweight Squat → Counterbalance · 4 s · side**. The recording opens paused. [320 px](../../../work/fns-consumer-20261216-c8/mobile01/film-1-320.png) · [960 px](../../../work/fns-consumer-20261216-c8/mobile01/film-1-960.png) · [Machine receipt](../../../work/fns-consumer-20261216-c8/result.json). These are local development artifacts. Do not put the plan lookup or media in Git or ship them in the app.

Started at `33b1c3fa937644dba8fa1c400e812f7af1393e7f`. The [offline library](../../architecture/FNS-CONSUMER.md#offline-plan-library) adds one ZIP and one player for a complete set of recipes. Earlier deliveries each required their own player and ZIP. The five inner films still use `fms-consumer-bundle/1`. No motion, geometry, rig, apparel, Studio builder or exercise eligibility changed.

### Verify the saved copy

Use PowerShell from the repository root. The catalog digest must come from an independent trusted source. The first command verifies the library and supplied player before opening HTML. The second checks the exact plan position and film. Add `--probe` to measure the media again with FFmpeg and FFprobe.

~~~powershell
$d = 'outputs/fns-consumer/20261216-c8-mobile'
$zip = "$d/033def70acd3184797c6408957c79831fc2010e401ea542a0e32d5cfd3fde6f6.zip"
$index = '174c829b41b16134507993bf0f3c27fe47363be6031600fa039bc0e8ff181733'
$html = '39b23cf489d7cc241ededaf52f7b7d26885505b0f8d332cc5086622082764335'
$film = '60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41'
python -S studio/consumer_library.py verify $zip --catalog "$d/library.json" --catalog-sha256 $index --player "$d/preview.html"
python -S studio/consumer_library.py select $zip --catalog "$d/library.json" --catalog-sha256 $index --day 145 --slot 2 --fourth-day off --movement-id 'Goblet Squat' --equipment 'Bodyweight Only' --film-id $film
~~~

The [video-only catalog](../../../outputs/fns-consumer/20261216-c8-mobile/library.json) addresses a 1,171,852-byte ZIP, 93.86% smaller than the 19,086,515-byte [three-model ZIP](../../../outputs/fns-consumer/20261216-c8/4f616f8adc269d8b3fab4e2a58c18f75b52a0185f8de048b58aeadacd46cb5a7.zip). That ZIP keeps the three Side GLBs. Use its [workouts.json](../../../outputs/fns-consumer/20261216-c8/workouts.json) and [workouts.html](../../../outputs/fns-consumer/20261216-c8/workouts.html), SHA-256 `02cd257eb40e5589e344d427267b3efa2df56cb9c722a14441c2710f1f8f97ae` and `4d3b9f3fc71240f2b5f8d16d7fbe04290ecc61e98e3244f9365dcbaf6b6e4f52` respectively. Earlier pages beside that ZIP are intermediate and fail the current reader. Reused the same archive for the final page.

### What is actually selectable

[Crosswalk](../../../work/fns-consumer-20261216-c8/audit-workouts/crosswalk.json) and [raw coverage](../../../work/fns-consumer-20261216-c8/audit-workouts/coverage.json) reproduced Cycle 5 exactly. The [independent source read](../../../work/fns-consumer-20261216-c8/oracle.json) checked 218 IDs × four equipment strings, 438 display names and required/none/optional weight counts of 396/460/16. Four IDs have 11 candidate bindings. Of 872 pairs, 861 remain unmapped, ten candidates are blocked and one offers a private preview. None is confirmed or approved. The other three setups offer zero films. Diagnostic and unmapped rows show different explanations.

| Bodyweight Only | Days | Exercise rows | Rows with a private candidate |
| --- | ---: | ---: | ---: |
| Source file, all rows | 365 | 2,191 | 20 |
| Fourth day off | 261 active | 1,723 | 8 |
| Fourth day on | 313 active | 2,139 | 20 |

The raw count includes 52 rest rows and 416 optional rows. The [plan lookup](../../architecture/FNS-CONSUMER.md#which-planned-rows-can-play) follows the checked `workout_plan.dart` rule after calendar resolution. Day 6 slot 1 requires the fourth day on. Day 145 slot 2 works with either setting. Each allows five explicit choices for **one variation**. The session code in `workout_view_model.dart` copies movement IDs, labels and logging fields at start. A saved label does not establish the original setup. No media should be inferred for an older session without that context. Both Dart files that changed in Cycle 7 matched its closing hashes when reopened here. No Flutter code or sessions were modified.

[Python](../../../work/fns-consumer-20261216-c8/audit-workouts/audit.json) tested the three-model library and [JavaScript](../../../work/fns-consumer-20261216-c8/actual.json) tested both. Per library and reader, 2,191 rows × four setups × two fourth-day settings × five films gave 140 matching selections and 87,500 refusals. The CLI receipt binds the day and slot even for identical films. All 78 altered library controls were refused, including hidden-day changes, metadata edits, rewritten outer hashes, directory bytes and each of 48 inner members. In a source-only copy, [40 CLI checks](../../../work/fns-consumer-20261216-c8/offline.json) used isolated Python with empty PATH. Eight positive results, 30 explicit refusals and two missing-argument errors. The missing-argument exits are parser errors.

### Build and measure

Use the [five original reviews and stills](#reproduce-the-five-film-catalog) and [single-film export](#select-and-verify-the-three-second-front-film) for any inputs no longer on disk. Supply one inner ZIP per film in any order. This example reuses the five freshly repacked video ZIPs. Every build needs a fresh destination.

~~~powershell
$content = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content'
$book = 'work/fns-consumer-20261216-c4/final/recipes.json'
$pin = 'e6239356a356328842f8ba5134f6c4005a62474c09a446b738493b912eb1c05e'
$dest = 'outputs/fns-consumer/' + [guid]::NewGuid().ToString('N')
$inputs = foreach ($file in Get-ChildItem 'work/fns-consumer-20261216-c8/videos' -Filter '*.zip') { '--bundle'; $file.FullName }
python -S studio/consumer_bundle.py list --movements "$content/movements.json"
python -S studio/consumer_library.py build --movements "$content/movements.json" --workouts "$content/workouts_forged.json" --recipes $book $pin @inputs --out $dest
$proof = 'work/plan-player-' + [guid]::NewGuid().ToString('N')
node studio/consumer_library_smoke.mjs "$d/library.json" $index "$d/preview.html" $html $proof no-gpu
~~~

For the default Chromium gate, omit the last argument and use a new evidence path. Use `shell` for the separate headless-shell control. The [smoke check](../../../studio/consumer_library_smoke.mjs) records the browser mode and fails on an incomplete callback sequence. The existing single-film check shares its [frame observations](../../../studio/consumer_frames.mjs). No missing timestamps are filled in.

[Repack](../../../work/fns-consumer-20261216-c8/repack.json) reopened the five registered camera reviews and midpoint PNGs. Both model choices for all five films reproduced the prior catalog, ZIP and player digests. The [probe receipt](../../../work/fns-consumer-20261216-c8/mobile.json) checks all 540 H.264 frames, 512 × 512 at 30 fps with 512 ticks per frame at 1/15,360 s. Camera still vs decoded midpoint measured 38.985249–39.656718 dB against >35 dB. FFmpeg and FFprobe `2025-10-01-git-1a02412170-essentials_build-www.gyan.dev`. No rerender or alternate camera substitution.

### Playback and remaining limits

Chromium 145.0.7632.6 with Playwright 1.58.2, networking disabled. Each complete run exercised 320 × 640 touch and 960 × 768 desktop, 1,080 seeks, 30 off-grid checks, one play per film and width, and 32/32 object URLs released. Every measured presentation timestamp differed by <0.334 µs against <10 µs. Setup changes during play, day and slot switches, a delayed digest, wrong packages and close/reopen all cleared stale media. [Frame comparison and screenshot hashes](../../../work/fns-consumer-20261216-c8/frames-final.json).

| Browser path | Continuous callbacks after frame zero | Decoded pixels | Verdict |
| --- | ---: | --- | --- |
| [Stock Chromium, three models](../../../work/fns-consumer-20261216-c8/stock03/journey.json) | 960/1,070 | All 1,080 seek hashes matched Cycle 5 | **FAIL** on all ten continuous sequences |
| [Stock Chromium, video only](../../../work/fns-consumer-20261216-c8/mobile-stock/journey.json) | 961/1,070 | All 1,080 seek hashes matched Cycle 5 | **FAIL** on all ten continuous sequences |
| [Chromium headless shell, three models](../../../work/fns-consumer-20261216-c8/shell01/journey.json) | 1,070/1,070 | Both widths match | **PASS** |
| [Chromium with GPU disabled, video only](../../../work/fns-consumer-20261216-c8/mobile01/journey.json) | 1,070/1,070 | Both widths and all 540 shell frames match | **PASS** |

Stock reported zero dropped video frames during those plays. It skipped 109 callback numbers inside the observed ranges in each run, plus one initial callback in the three-model run. The [original single-film control](../../../work/fns-consumer-20261216-c8/single01/journey.json) also failed. Two [stock cadence trials](../../../work/fns-consumer-20261216-c8/cadence01.json) on that unchanged three-second film yielded 80/89 callbacks with median animation intervals 17.7 and 17.6 ms. The shell and GPU-disabled controls each observed 89/89 at 16.7 ms. Forced D3D11 and SwiftShader missed callbacks too. The evidence does not establish the driver or display cause. Repeat at a measured display refresh with compositor tracing. Keep the stock gate open.

Across browsers the same MP4 bytes can decode differently. No software-mode frame hash equalled its stock reference. [20 matched samples](../../../work/fns-consumer-20261216-c8/pixels.json) on one identical archive at 960 px showed up to 39/255 channel difference and at least 47.7627 dB PSNR. No cross-renderer pixel parity or physical phone claim.

Blender 4.5.11 LTS `4db51e9d1e1e`, MPFB 2.0.16. The same three model ZIPs were byte-verified inside the library. [Counterbalance 4 s](../../../work/fns-consumer-20261216-c8/native-side4.json), [Low Arm 4 s](../../../work/fns-consumer-20261216-c8/native-low4.json) and [Counterbalance 3 s](../../../work/fns-consumer-20261216-c8/native-side3.json) matched the CPU at 241, 241 and 181 frame, half-frame and endpoint samples. Maxima 2.679600, 2.181125 and 2.048137 µm against <10 µm. All 163 joints retained, 17 heads watched and 70,325 vertices by symmetric nearest distance. No indexed claim. [Khronos and motion replay](../../../work/fns-consumer-20261216-c8/geometry.json) found zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning per model with validator 2.0.0-dev.3.10. Sole and strict reports matched exactly at 241/241/181 and 121/121/91 samples. Gap ≤0.019154 mm and travel ≤0.180472 mm against ≤1 mm, skin minimum −0.234198 mm against ≥−1 mm, seam zero against ≤0.1 mm. Arm path, camera and duration controls only. Hip and knee appearance remains open.

[Python 3.13.7](../../../work/fns-consumer-20261216-c8/python.log) 857 → 868/868 in 616.288 s with pinned curl. [Node 22.19.0](../../../work/fns-consumer-20261216-c8/node.log) 59 → 63/63. Three real inner ZIP suites each passed 21/21. [Isolated gate](../../../work/fns-consumer-20261216-c8/source02.log) 73 Python and 32 Node, zero skips. Intermediate errors are retained under `work/fns-consumer-20261216-c8`. The first synthetic mutation was a no-op, the first isolated copy omitted `studio/review/packet.js` and the first geometry helper supplied a raw NumPy number to the JSON reader. Corrected and rerun. The [workflow file](fms-source-checks.yml) remains inactive because the live supervisor rejects paths outside its allowlist, including `.github/workflows/`. Its independent regression and hosted CI are **NOT VERIFIED**.

No technical result approves movement, technique, anatomy, appearance, exercise safety, artwork or redistribution. Carry, curl, high bar, Jumping Jacks and Pushup remain unavailable. A second family requires its own qualified source, contacts, rights and review.

## Cycle 5 · Studio export and recovery

**Private offline export PASS. Studio repeatability PARTIAL. Release BLOCKED.** Started at `ed6a9ebdd30f95fdfd1d5884fd1c823632db2191`. The [four-second Side download](../../../work/fns-consumer-20261216-c5/films-02/private-air-squat-counterbalance-4s-side-model-4a654603508e.zip) includes the model. The [three-second Front download](../../../work/fns-consumer-20261216-c5/films-02/private-air-squat-counterbalance-3s-front-video-011b046e4ea2.zip) is 254,508 bytes without it. Unzip once, open `preview.html` and select its sibling ZIP. Keep the catalog alongside both. These are local development files. No app installation or network is required for playback.

### Connect the private library

Use PowerShell from the repository root. The [library](../../architecture/FNS-CONSUMER.md#studio-download-and-recovery) needs the existing [pinned catalog](../../../work/fns-consumer-20261216-c4/final/recipes.json), original camera ZIPs and corresponding camera stills. The additional run supplies Low Arm Side. Leave the server running while using Studio.

~~~powershell
$mov = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content/movements.json'
$book = 'work/fns-consumer-20261216-c4/final/recipes.json'
$pin = 'e6239356a356328842f8ba5134f6c4005a62474c09a446b738493b912eb1c05e'
$run = '2fcf343e137548dba44e0bb698df0253'
python studio/serve.py --port 8765 --film-library $mov $book $pin --film-run $run
~~~

Open [Air squat](http://127.0.0.1:8765/studio/exercise_studio.html#air-squat). Choose **Open a film for offline preview** → **Counterbalance · 4 s · Side** → **Open film**. Under **Offline preview options**, include the GLB and choose **Prepare preview** → **Download preview**. Use **Check a saved copy before unzipping** on that download. For an external copy, independently verify the accompanying catalog, ZIP and page before opening the HTML. See the [author steps](../../../studio/README.md#exercise-studio).

| Four-second Side file | Bytes where relevant | SHA-256 |
| --- | ---: | --- |
| Download | 6,246,930 | `4a654603508ea15a7012ba9e61aa615d3bf2ebb176b65450713fc674c6a6f877` |
| [Inner media ZIP](../../../outputs/fns-consumer/20261216-c5/side4/48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2.zip) | 6,217,849 | `48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2` |
| [Catalog](../../../outputs/fns-consumer/20261216-c5/side4/catalog.json) | | `deb1aa4f41967f9ae933dc9beda2c375996e39fa8d52d0352b1497ebce2e3a7c` |
| [Offline player](../../../outputs/fns-consumer/20261216-c5/side4/preview.html) | | `61b43deaf4793784b4a49190e380655909ec3c7a393cb66e99d75349ef095242` |

To repeat, set `$book` and `$pin` as above in a second shell. Use an unused evidence directory. The final argument to the Studio check compares against the first saved downloads and avoids another copy.

~~~powershell
$dir = 'work/fns-studio-repeat-' + [guid]::NewGuid().ToString('N')
New-Item -ItemType Directory -Path $dir
node studio/exercise_films_smoke.mjs http://127.0.0.1:8765 "$dir/studio" $book $pin work/fns-consumer-20261216-c5/films-02
$dest = 'outputs/fns-consumer/20261216-c5/side4'
$film = '60e50598f28e42ab6d061a8575e7a06705821ca129507cdf08a2207024f66e41'
$catalog = 'deb1aa4f41967f9ae933dc9beda2c375996e39fa8d52d0352b1497ebce2e3a7c'
$page = '61b43deaf4793784b4a49190e380655909ec3c7a393cb66e99d75349ef095242'
$zip = "$dest/48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2.zip"
python -S studio/consumer_bundle.py verify $zip --catalog "$dest/catalog.json" --catalog-sha256 $catalog --movement-id 'Goblet Squat' --equipment 'Bodyweight Only' --selection $book $pin $film --probe --player "$dest/preview.html"
node studio/consumer_smoke.mjs $dest $catalog $page "$dir/offline"
& work/toolchain/blender-4.5.11-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 -P tests/consumer_native.py -- $dest $catalog "$dir/native.json"
~~~

### What changed for the author

| Check | Before | Result | Evidence |
| --- | --- | --- | --- |
| Pick a film | [No export controls, HTTP 404](../../../work/fns-consumer-20261216-c5/baseline/journey.json) | Five explicit recordings, one exact candidate key. No default or new generation. | [320](../../../work/fns-consumer-20261216-c5/final-studio/library-320.png) · [960](../../../work/fns-consumer-20261216-c5/final-studio/library-960.png) |
| See frame zero | [Carry opened on a different camera](../../../work/fns-consumer-20261216-c5/surface-before/farmers-carry-two-dumbbells-320-initial.png) at both widths despite identical decoded frames | Removed the build poster from the video. Opening and returning to zero matched for carry and squat at both widths. | [Before](../../../work/fns-consumer-20261216-c5/surface-before/journey.json) · [After](../../../work/fns-consumer-20261216-c5/surface-after/journey.json) · [Side image](../../../work/fns-consumer-20261216-c5/surface-after/farmers-carry-two-dumbbells-320-initial.png) |
| Recover a selection | [0/6 choices retained](../../../work/fns-consumer-20261216-c5/errors-before/journey.json) after temporary list failures | All 6 restored only after full identity matched. All 22 source failures returned 422. All 12 prepare retries kept Low Arm Side, model and frame 37. Eight unregistered camera attempts stayed blocked. | [Recovery](../../../work/fns-consumer-20261216-c5/errors-after/journey.json) · [Changed still](../../../work/fns-consumer-20261216-c5/errors-after/poster-changed-320.png) · [Unregistered](../../../work/fns-consumer-20261216-c5/errors-after/unregistered-960.png) |
| Verify the download | CLI delivery only | Two sizes for every film. The saved-copy check refused 20 changed HTML files and accepted 20 intact copies locally. | [320](../../../work/fns-consumer-20261216-c5/final-studio/delivery-320.png) · [960](../../../work/fns-consumer-20261216-c5/final-studio/delivery-960.png) |

The [five camera stills](../../../work/fns-consumer-20261216-c5/inputs-baseline.json) all differ from the general build poster. Four Counterbalance reviews record 59 inputs against 60 local inputs with ten changed entries. Their registered snapshots pass private export, but **Local match NOT VERIFIED** still blocks rebuilding them. The Low Arm review matches 54/54. Restoring the exact camera still or review enables retry. Cancellation, a changed transfer, a stale reply or a camera switch clears the old download.

### Reproduction and limits

The [first exports](../../../work/fns-consumer-20261216-c5/films-02/journey.json) and [final Studio run](../../../work/fns-consumer-20261216-c5/final-studio/journey.json) on separate servers produced byte-identical downloads across 320 × 640 touch and 960 × 768 desktop. Each run downloaded 20 files and repeated preparation for every selection. The final run released all 108 object URLs. [Ten distinct packages](../../../work/fns-consumer-20261216-c5/deliveries.json) reopened with the prior CLI catalog, player and media identities. [Five extracted deliveries](../../../work/fns-consumer-20261216-c5/command-check.json) passed both isolated Python verification with empty PATH and full media probe. A fresh Front 3 s video-only CLI pack matched all three extracted files.

Chromium 145.0.7632.6 passed 1,080 individual frame seeks, 30 off-grid seeks and 1,070 continuous callbacks after zero. The maximum PTS error was below 0.334 µs against 10 µs. RGBA matched across widths. H.264 video is 512 × 512 at 30 fps with 512 ticks per frame at 1/15,360 s. Poster frames 45 and 60 measured 38.985249–39.656718 dB against >35 dB, with exact PNG identities checked separately. The five offline runs released 270/270 recovery URLs. [Mobile](../../../work/fns-consumer-20261216-c5/play-side4/opened-320.png) · [Desktop](../../../work/fns-consumer-20261216-c5/play-side4/review-960.png) · [Side 4 s](../../../work/fns-consumer-20261216-c5/play-side4/journey.json) · [Front 4 s](../../../work/fns-consumer-20261216-c5/play-front4-video/journey.json) · [Low Arm](../../../work/fns-consumer-20261216-c5/play-low4/journey.json) · [Side 3 s](../../../work/fns-consumer-20261216-c5/play-side3/journey.json) · [Front 3 s](../../../work/fns-consumer-20261216-c5/play-front3-video/journey.json). Physical phones remain unverified.

Two actual Generate runs used MPFB 2.0.16 and the unchanged 163-joint rig. Each submitted once, checked both cameras, refused a bad checksum, reopened the review and returned to the completed run. Both new camera pairs were refused for export. [Comparison with four originals](../../../work/fns-consumer-20261216-c5/fresh-confirmed.json) showed 9/9 identical payloads per camera. Low Arm differed in validator time and the dependent manifest. Counterbalance also differed in provenance input digests. The registered packaging step is repeatable. A newly built review requires separate registration.

| Workflow | Run | Live inputs | Strict samples | Eight-pose Blender maximum |
| --- | --- | ---: | ---: | ---: |
| [320 Low Arm 4 s](../../../work/fns-consumer-20261216-c5/mobile-generate/journey.json) | [ad2ddce68d3d40649568269f4cf1a8be](../../../work/fns-consumer-20261216-c5/mobile-audit.json) | 54 | 121 | 2.010277 µm |
| [960 Counterbalance 3 s](../../../work/fns-consumer-20261216-c5/generate/journey.json) | [45bdd3feb44748a2a94adb46a640f9ee](../../../work/fns-consumer-20261216-c5/fresh-audit.json) | 60 | 91 | 1.969661 µm |

Blender 4.5.11 LTS `4db51e9d1e1e` read the exported models at every frame, half-frame and endpoint. The symmetric nearest-vertex and 17-head maximum over 70,325 vertices was [2.679600 µm over 241 samples](../../../work/fns-consumer-20261216-c5/native-side4.json), [2.181125 µm over 241](../../../work/fns-consumer-20261216-c5/native-low4.json) and [2.048137 µm over 181](../../../work/fns-consumer-20261216-c5/native-side3.json), all below 10 µm. No indexed parity claim. Khronos 2.0.0-dev.3.10 on those three models and both fresh builds returned zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning each.

The [60 Hz replay](../../../work/fns-consumer-20261216-c5/geometry.json) matched archived sole and strict motion reports exactly. Gap ≤0.019154 mm and travel ≤0.180472 mm against 1 mm, minimum floor height −0.234198 mm against ≥−1 mm, seam zero against ≤0.1 mm. Reversal must remain below 0.05 m/s and peak knee at most 1.3× control. These are timing and arm-path controls for one exercise. Diagnostic carry was a separate playback control. No retarget or anatomy correction was made.

### Remaining blockers and regression

**Strict WebGL first draw FAIL.** The [unchanged D3D11 check](../../../work/fns-consumer-20261216-c5/context/journey.json) exited 1. The first captured 960 px squat seek changed blue 198 → 197 at framebuffer (68, 20). All 18 interruption cycles matched recording, joints, resource counts and settled draws. The [opening revision's HTML, CSS and JS](../../../work/fns-consumer-20261216-c5/context-head-solo/journey.json) on the same local server also failed. Squat paused and seek showed 197 → 198 at that pixel. Curl seek changed 81 → 80 at (192, 89). Counts from two runs cannot establish improvement. The first [opening UI control](../../../work/fns-consumer-20261216-c5/context-head/journey.json) timed out opening curl. A separate [SwiftShader control](../../../work/fns-consumer-20261216-c5/context-software/journey.json) matched 16 captured first frames and timed out during 320 px curl playback recovery. Root cause remains open. Keep the exact comparison.

Earlier test harness errors are retained. The [first cancellation test](../../../work/fns-consumer-20261216-c5/films-01.log) tried to fulfill an already cancelled route. The final test holds a real response during hashing. The [first replay](../../../work/fns-consumer-20261216-c5/geometry.log) handed a NumPy scalar to a JSON type check. The [corrected replay](../../../work/fns-consumer-20261216-c5/replay.py) uses the receiver's JSON round trip and requires identical archived reports. Use the severity-1 warning in `fresh-confirmed.json`. The earlier `fresh-proof.json` recorded the first informational message as a warning.

The [full Python suite](../../../work/fns-consumer-20261216-c5/python-suite.log) passed 836/836 in 486.970 s with the pinned curl fixture. [Node](../../../work/fns-consumer-20261216-c5/node-suite.log) passed 59/59. Neither skipped tests. [Isolated source checks](../../../work/fns-consumer-20261216-c5/isolated-gate.log) passed 62 Python and 28 Node. Three model ZIP suites passed 21/21 each. [Alternating Studio reviews](../../../work/fns-consumer-20261216-c5/paired-final/journey.json) passed four cycles per width including recording-only fallback. [Research](../../../work/fns-consumer-20261216-c5/research/journey.json) kept the original two generators. Hosted CI remains blocked by the supervisor's workflow path policy. The separate supervisor regression is unverified.

[Crosswalk](../../../work/fns-consumer-20261216-c5/crosswalk.json) and [plan coverage](../../../work/fns-consumer-20261216-c5/coverage.json) matched Cycle 4 exactly. One of 872 pairs from 218 IDs offers five films. Ten other candidates are blocked and 861 pairs unmapped. Only 20 of 2,191 slots over 365 days have a film with Bodyweight Only. Zero confirmed or releasable. Squat hip and knee intersections remain. Human movement, technique, safety, anatomy, appearance, artwork and redistribution decisions are pending. Carry, curl, high bar, Jumping Jacks and Pushup remain blocked for consumer export. No Flutter change.

Next, use the [independent motion review](ASTRA63-MOTION-CONTINUATION-20261215.md) to locate the remaining Jump strain failures with Pushup and a distinct compatible CC0 control. Keep contact and loop limits unchanged. A second export family still needs its own verified adapter, rights and contacts.

## Cycle 4 · Recipe catalog

**Private selection PASS. Multi-exercise readiness PARTIAL. Release BLOCKED.** Started at `7aca0d0aef6cf8544e6a4861ffa6b5120542153d`. Open the [three-second front page](../../../outputs/fns-consumer/20261216-c4/front3/preview.html) with its [6,197,250-byte ZIP](../../../outputs/fns-consumer/20261216-c4/front3/b9af0e192040a75e2990503137f1f0cc68ac7a7e531dbbf35155fe4a3d9189e1.zip). The four-second [mobile page](#cycle-3--current-player) remains the smaller example. Both require the local private files.

Previously the [five saved delivery catalogs](../../../work/fns-consumer-20261216-c4/baseline.json) identified three films separately. The new [39,730-byte recipe catalog](../../../work/fns-consumer-20261216-c4/final/recipes.json) covers all five registered camera reviews of **one** variation. Counterbalance has Front and Side at 3 s and 4 s. Low Arm has Side at 4 s. The other Low Arm camera remains unregistered. The [source audit](../../../work/fns-consumer-20261216-c4/final/audit-run.json) checked both cameras, 54 installed inputs and the 121-sample strict motion report. Reversing the five recipe inputs produced [identical bytes](../../../work/fns-consumer-20261216-c4/final/reverse.json).

The [inventory](../../../work/fns-consumer-20261216-c4/final/inventory.json) covers six distinct variations. It preserves the measured contact veto on both carry clocks. The curl's six patches pass in its sealed study but engineering stays blocked and its motion rights are pending. High-bar has a reference packet only. The existing intake checked the Jumping Jacks and Pushup source packs, normalized clips, notices and exact support profiles. Neither clip has an export adapter. The [architecture note](../../architecture/FNS-CONSUMER.md#authoring-and-exact-film-selection) explains how to qualify another source without exposing an unverified Generate action.

### What the plan can select

The [crosswalk](../../../work/fns-consumer-20261216-c4/qualified/crosswalk.json) is unchanged at 218 IDs, 872 exact pairs, 11 candidates, 861 unmapped and zero confirmed. The [plan report](../../../work/fns-consumer-20261216-c4/final/coverage.json) checked 365 days, 2,191 exercise slots and 122 distinct IDs. It records the one-based day and position of each candidate. Each row below applies a single equipment setup to the whole plan.

| Setup | Slots with private choices | Candidate without film | Unmapped | Approved |
| --- | ---: | ---: | ---: | ---: |
| Bodyweight Only | 20 | 8 | 2,163 | 0 |
| Dumbbells Only | 0 | 24 | 2,167 | 0 |
| Home Gym (Barbell + Dumbbells) | 0 | 24 | 2,167 | 0 |
| Full Gym | 0 | 8 | 2,183 | 0 |

The 20 slots all use Goblet Squat + Bodyweight Only. Eight Push-Up slots lack an eligible film on every setup. Sixteen Farmer Carry slots have a diagnostic candidate on each of two setups. A loaded backpack stays unmapped. Jumping Jack appears zero times. No prescription, alias, display name or family match authorizes substitution.

### Reproduce the five-film catalog

Use PowerShell from the Studio root with the existing private sources and a new work directory. Use normal Studio Python for live inventory. Compilation also needs FFprobe and FFmpeg. The recipe file holds no local selection paths.

~~~powershell
$dir = 'work/fns-recipes-replay-01'
New-Item -ItemType Directory -Path $dir -ErrorAction Stop
$content = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content'
$mov = "$content/movements.json"
$carry = 'farmers-carry-two-dumbbells'
$curl = 'standing-single-arm-dumbbell-supinated-biceps-curl'
$checks = @(
  '--diagnostic',$carry,'outputs/animation-recipes/carry-b9aaa006b4d6491d81fa06b2c46f3d08/review.zip','2f2a987a958fcf2a6a4605230edc1a7a9d2f24801f0b4ddf5b40e65f68f27d90',
  '--diagnostic',$carry,'outputs/animation-recipes/carry-d919eb745b5e41a3b64d447fa6c124d8/review.zip','1e9bf7ea9f581c7982edae4257b36b3f513783c352394442739bbcb424956c5c',
  '--diagnostic',$curl,'outputs/hand-capabilities/curl-path-evening-013-review/review.zip','5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
)
python studio/consumer_bundle.py inventory --movements $mov @checks --out "$dir/inventory.json"
$three = 'outputs/squat-builds/3d1fdf4389b96e063e293627a2dde1c9c910784c060e7d08ed165d24787bf6ee'
$four = 'outputs/squat-builds/c144fd8167214b13ec6319e0d15f6daf37b777a20a6de88a01efd94448be0675'
$low = 'outputs/squat-builds/runs/2fcf343e137548dba44e0bb698df0253/10adfd1928a9b9ef89c42aa2428f80fc396a9c45a8c03cae4b74acba69364961'
$films = @()
foreach ($item in @(
  @($three,'front','8f978305359421145367d3e74ad278c16c4ac053159ca32badf2885dfb926a6d'),
  @($three,'side','8a2b60b29a9169d9ddb111df2b63d0eb7d16b51d67e2a13834fa5de4a6b9451c'),
  @($four,'front','e034f8692817dac1744bce99db120f47a94844180491118d39e2690098cd731f'),
  @($four,'side','7fab4865d03f6fae03ca8fb79b1d96e08e38f761680bbf2eefab1af34439e0e1'),
  @($low,'side','a441966fa0758fbd960196c1b000ece1d64585bfc1f195f99f2f0abf7cab2346')
)) {
  $folder,$camera,$pin = $item
  $review = "$folder/air-squat-$camera-$($pin.Substring(0,16)).zip"
  $films += @('--film','Goblet Squat','Bodyweight Only','air-squat',$review,$pin,"$folder/$camera-bottom.png")
}
python -S studio/consumer_bundle.py recipes --movements $mov @films --out "$dir/recipes.json"
$book = 'e6239356a356328842f8ba5134f6c4005a62474c09a446b738493b912eb1c05e'
python -S studio/consumer_bundle.py coverage --movements $mov --workouts "$content/workouts_forged.json" --recipes "$dir/recipes.json" $book --out "$dir/coverage.json"
~~~

### Select and verify the three-second front film

The [selection](../../../work/fns-consumer-20261216-c4/final/repack/selection.json) uses the recipe catalog digest and film ID. The [delivery catalog](../../../outputs/fns-consumer/20261216-c4/front3/catalog.json) independently pins one concrete file set. Supply both digests from a trusted record. Omitting the model retains the film ID and changes the delivery digest.

~~~powershell
$film = 'a8f4097a0ee429f48df95df79bf462f33d094c3d070fd89be57f3dd0ba673f06'
$select = @('--movement-id','Goblet Squat','--equipment','Bodyweight Only','--selection',"$dir/recipes.json",$book,$film)
$dest = "$dir/front3"
python -S studio/consumer_bundle.py pack --movements $mov @select --review "$three/air-squat-front-8f97830535942114.zip" --poster "$three/front-bottom.png" --include-model --out $dest
$catalog = '794eb7621bb186598600bdaa1f29f10572faa761050dc7ba4d738ec391063fe0'
$page = '36f3f2e03f6c234831f6433b3d06c48dfc1eae78fb0da6ef8e4de03df9a1216b'
$zip = "$dest/b9af0e192040a75e2990503137f1f0cc68ac7a7e531dbbf35155fe4a3d9189e1.zip"
python -S studio/consumer_bundle.py verify $zip @select --catalog "$dest/catalog.json" --catalog-sha256 $catalog --probe --player "$dest/preview.html"
node studio/consumer_smoke.mjs $dest $catalog $page "$dir/play"
& work/toolchain/blender-4.5.11-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 -P tests/consumer_native.py -- $dest $catalog "$dir/native.json"
~~~

The [pack receipt](../../../work/fns-consumer-20261216-c4/final/repack/pack.json) and [reopen](../../../work/fns-consumer-20261216-c4/final/repack/verify.json) agree. H.264 512 × 512 at 30 fps, 90 frames, 512 ticks each at 1/15,360 s. Poster frame 45 at 1.500 s measured 38.985249 dB against the strict 35 dB minimum. Counterbalance uses the same normalized pose source and front midpoint PNG at both durations. Those hashes alone cannot select a duration.

| Identity | SHA-256 |
| --- | --- |
| Read-only workouts | `ce0a96d33bfcd60d7295887e279375c1a2bb79480eea63168a3231c90c942863` |
| Projection | `6368de79b5a359ef8f9acdeca598184df9246d4cbdc9a05bda45ac9e8e5032ff` |
| Projection rights | `1fff35c267f032542763d8e0029b388bb22711dc753eeaf698830cb703d0fb4e` |
| Normalized motion | `9a765bff2ceccef48b7f616ba58b560fa27f11c09482f4f42f2b09a444ec9ca7` |
| Three-second model | `7e09c37e862778d74c42be2a4f9f53c64b766ac7976e7c4ec2e1da1cc3bbd6db` |
| Front recording | `755646a15328df723304a6349fd2c5ee36bda2073ad73407bbec93247dd5ec0f` |
| Front still | `521baf241d1587502b88cd0cb4f97d216be98a3ffbb174b92a7bd4626951426c` |

### Selection and measurement results

- **Selection PASS.** Of 4,360 film and key combinations, five selected, 50 diagnostic combinations failed and 4,305 were unmapped. All ten model and video-only variants reproduced in memory. Six persisted deliveries matched. [69 command-line controls](../../../work/fns-consumer-20261216-c4/final/refusals.json) exited 1 with no partial output. They include rehashed unselected rows, forged approvals, substituted sources and posters, duplicate fields, stale plan revisions, an unregistered camera, an oversized catalog and conflicting options. A [conflicting request](../../../work/fns-consumer-20261216-c4/duplicate-before.json) initially let the last selector override the first. [Now refused](../../../work/fns-consumer-20261216-c4/duplicate-after.json) before any input access. A separate check requires the exact surface set and a registered evidence verifier for each exportable contact policy.
- **Offline playback PASS.** Chromium 145.0.7632.6 ran the [three-second front](../../../work/fns-consumer-20261216-c4/play-front3/journey.json), [four-second front](../../../work/fns-consumer-20261216-c4/checked-front4/journey.json) and [Low Arm side](../../../work/fns-consumer-20261216-c4/checked-side4/journey.json) at 320 × 640 and 960 × 768. All 660 frame seeks, 18 fractional seeks and 654 callbacks after frame zero passed. The maximum timestamp error was below 0.334 µs against 10 µs. Recovery released 162/162 URLs. An [old Low Arm page](../../../work/fns-consumer-20261216-c4/play-side4.log) failed the page digest check and the newly verified page passed. [Isolated Python verification](../../../work/fns-consumer-20261216-c4/final/offline.json) reopened all three with empty PATH and no builder assets. [320 px](../../../work/fns-consumer-20261216-c4/play-front3/review-320.png) · [960 px](../../../work/fns-consumer-20261216-c4/play-front3/review-960.png) · [rotated](../../../work/fns-consumer-20261216-c4/play-front3/landscape.png).
- **MPFB 2.0.16 and Blender 4.5.11 LTS PASS within scope.** Fresh imports of the 163-joint models in the actual ZIPs measured 70,325 symmetric nearest vertices and 17 watched heads through the endpoint and every half-frame. Maxima were [2.048137 µm over 181 times](../../../work/fns-consumer-20261216-c4/native-front3.json), [2.679600 µm over 241](../../../work/fns-consumer-20261216-c4/native-front4.json) and [2.181125 µm over 241](../../../work/fns-consumer-20261216-c4/native-side4.json) against strict <10 µm. [Geometry replay](../../../work/fns-consumer-20261216-c4/geometry.json) matched the 91/121/121 strict and 181/241/241 sole reports. Maximum patch gap 0.019154 mm and travel 0.180472 mm or less against 1 mm. Minimum floor −0.234198 mm against ≥−1 mm. Seam 0 against ≤0.1 mm. Rechecked both knees at <0.05 m/s standing reversal and ≤1.3× control peak. Three Khronos 2.0.0-dev.3.10 checks produced zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning each. This is a held-out timing and camera in the same squat family. No new geometry, rerender, indexed parity or physical device claim.
- **Studio boundary PASS.** [Research and availability](../../../work/fns-consumer-20261216-c4/studio-research/journey.json) preserved all 139 variations and two Generate actions. [Alternating reviews](../../../work/fns-consumer-20261216-c4/studio-paired/journey.json) used the three-second front squat and two-second carry for four cycles per width, including camera switching and recording-only recovery. No new generator. The earlier [curl context failure](#cycle-3--current-player) remains unresolved.

### Cycle 4 regression and next action

The [final Python suite](../../../work/fns-consumer-20261216-c4/qualified/python-suite.log) passed 827/827 in 414.315 s with the pinned curl fixture, up from 811. [Node](../../../work/fns-consumer-20261216-c4/final/node-suite.log) passed 54/54. Neither skipped tests. The [isolated gate](../../../work/fns-consumer-20261216-c4/final/isolated-gate.log) passed 53 Python and 23 Node tests. The real-archive suite passed 21/21 for each of [Front 3 s](../../../work/fns-consumer-20261216-c4/final/real-front3.log), [Front 4 s](../../../work/fns-consumer-20261216-c4/final/real-front4.log) and [Side 4 s](../../../work/fns-consumer-20261216-c4/final/real-side4.log). A [separate readback](../../../work/fns-consumer-20261216-c4/final/independent.json) checked the two app data files against the saved positions and equipment maps, all five source reviews, registered hashes and playback measurements without importing Studio.

Two harness failures were corrected. The [initial isolated tree](../../../work/fns-consumer-20261216-c4/qualified/isolated-gate.log) omitted the existing `studio/review/packet.js` dependency. The [first geometry replay](../../../work/fns-consumer-20261216-c4/geometry.log) passed NumPy scalars directly into a JSON type check. [Replaying the serialized values](../../../work/fns-consumer-20261216-c4/replay.log) matched all original reports without relaxing the check. The first refusal harness also caught its own unchanged 181-sample control. The final mutation uses 180.

The [custody comparison](../../../work/fns-consumer-20261216-c4/after.json) matched all six owner files, nine read-only app inputs and the SHA-256 and timestamps of 1,390 [previously recorded files](../../../work/fns-consumer-20261216-c4/before.json). Three new delivery files appear only in the closing list. [Cycle receipt](../../../work/fns-consumer-20261216-c4/result.json). The supervisor's [previous regression](../../../work/overnight/goal-directed-motion/runs/20261216-005041/cycle-0003-python.log) reported eight access errors on `outputs/realistic-athlete/v1/athlete.glb` and 12 skipped tests. The fixture was readable here. The supervisor's own retest remains unverified. No ACL, Git write or supervisor change was made. Hosted CI remains blocked by the path restriction recorded below.

**Next** guide the operator from an unavailable source, mismatched poster or unregistered camera back to a verifiable Studio review. Preserve camera and setup on retry. Keep movement, technique, anatomy, appearance, safety, artwork and redistribution decisions open. Squat hip and knee intersections still need assessment. A second exercise needs its own validated contact verifier, compatible rights and camera evidence before private selection.

## Cycle 3 · Current player

**Use this [offline page](../../../outputs/fns-consumer/20261216-c3/low-arm4/preview.html) and choose its [229,932-byte ZIP](../../../outputs/fns-consumer/20261216-c3/low-arm4/c6e0d7fbfec71693ab55bb92f45d1c64ce6497390ab32fd28d96e0cf96780af2.zip).** The [catalog](../../../outputs/fns-consumer/20261216-c3/low-arm4/catalog.json) binds Low Arm, side, four seconds, with the original MP4, midpoint PNG, attribution and five notices. The page and ZIP work offline without a server, Python, Blender or WebGL. These links require the private workstation files. For a copy, verify the page against trusted code before opening it. Earlier HTML pages are historical evidence. Regenerate them from verified ZIPs and trusted catalog digests.

| View | First frame | Poster shortcut |
| --- | --- | --- |
| Touch, 320 × 640 | [Standing at 0.000 s](../../../work/fns-consumer-20261216-c3/checked-mobile/opened-320.png) | [Frame 61 at 2.000 s](../../../work/fns-consumer-20261216-c3/checked-mobile/review-320.png) · [Rotated 640 × 320](../../../work/fns-consumer-20261216-c3/checked-mobile/landscape.png) |
| Desktop, 960 × 768 | [Standing at 0.000 s](../../../work/fns-consumer-20261216-c3/checked-mobile/opened-960.png) | [Frame 61 at 2.000 s](../../../work/fns-consumer-20261216-c3/checked-mobile/review-960.png) |

**Play** runs once. **Go to poster frame** pauses at the exact still time. The frame counter starts at one and the file index starts at zero. **Cancel** stops verification. **Close** releases the recording. Replacing the ZIP clears the old film immediately. A failed replacement leaves the selector available. Hiding the page pauses playback. Press **Play** to resume.

### Verify or rebuild the mobile example

From the Studio root, use PowerShell and the [private contract](../../architecture/FNS-CONSUMER.md#offline-player). Ordinary verification takes the expected catalog digest independently. Add `--probe` to repeat the FFmpeg and FFprobe checks. The browser check needs the local Playwright installation and a new evidence directory.

~~~powershell
$dest = 'outputs/fns-consumer/20261216-c3/low-arm4'
$catalog = 'bbdbab404892c0838e10eac647b28c931a47ea81249525474a62dc217bf497e3'
$page = 'd7cfaacf76d4960e621e9733680e3cd081c6ac13d9b1fa97f4aa3703282dcb6a'
$zip = "$dest/c6e0d7fbfec71693ab55bb92f45d1c64ce6497390ab32fd28d96e0cf96780af2.zip"
$key = @('--movement-id','Goblet Squat','--equipment','Bodyweight Only')
python -S studio/consumer_bundle.py verify $zip --catalog "$dest/catalog.json" --catalog-sha256 $catalog @key --player "$dest/preview.html"
node studio/consumer_smoke.mjs $dest $catalog $page work/fns-mobile-check-01
~~~

To recreate the delivery, use the [side build and review digest](#reproduce-the-side-delivery) below with a fresh destination. Omit `--include-model` for the mobile variant. To update only a historical page, use that delivery's **own** ZIP and catalog, then replace `--player` with `--write-player work/new-review.html`. Supply the new trusted page digest to the browser check and append `work/new-review.html` as its fifth argument. A wrong or stale page fails verification even if the ZIP is intact.

The [four delivery records](../../../work/fns-consumer-20261216-c3/selection.json) bind every member, manifest, player, ZIP and catalog. All four regenerated identically in memory. Removing the optional model saved 5,971,365 bytes (96.29%). The eight common payloads, reviewed source and film ID `830997b28b54dd2c13834b57be5172d90e3a8c40c46658241c3aecf590b43237` matched the full Low Arm delivery. The mobile manifest SHA-256 is `6f4ec387c6095eb8816238ce25a6d79cce2762f87e95d55cf66231cb8468c370`. The [pack](../../../work/fns-consumer-20261216-c3/pack.json) and [readback](../../../work/fns-consumer-20261216-c3/verify-probe.json) agree on film, player, gates and probe. Only the pack receipt includes the catalog digest. The independent digest check passed.

### Before and after

At `b6771f6aa9f4c59c5970b65f594c7bcd5399ccdb`, Chromium displayed the [bottom pose](../../../work/fns-consumer-20261216-c3/baseline/open-320.png) at 0.000 s. A step forward and back revealed [the actual first frame](../../../work/fns-consumer-20261216-c3/baseline/zero-320.png). The video element's poster covered the decoded image. The [player](../../../studio/consumer_player.html) now keeps the verified PNG in a separate seek button and shows “Seeking…” until the requested frame is presented. Both widths matched the returned frame pixel for pixel on opening. See the [original measurements](../../../work/fns-consumer-20261216-c3/baseline/metrics.json) and [same-ZIP replay](../../../work/fns-consumer-20261216-c3/after/metrics.json).

| Measurement | Before | After |
| --- | --- | --- |
| 320 px verification message bottom | 682.34 px | 632.83 px within 640 px |
| 320 px Close bottom | 650.73 px | 605.22 px |
| Scrubber touch height | 32 px | 44 px |
| Rotated 640 × 320 playback | [Controls ended at 851.19 px](../../../work/fns-consumer-20261216-c3/second-resizing.json) before the landscape rule | Film, controls and status end by 314.57 px |
| Cancel during verification | Hidden | Available through read and both decodes |
| Delayed read completed after simulated page exit | 11 hashes | 0 hashes, 0 live URLs |
| Simulated hidden tab during play | Continued playing | Paused, stayed paused on return |

The first mobile shortcut test [failed](../../../work/fns-consumer-20261216-c3/smoke-01/journey.json) because scrolling put the top of the film 0.28125 px outside the viewport. The player now has a scroll margin. The visibility assertion stayed strict.

### Verification and limits

- **Offline Chromium 145.0.7632.6 PASS.** [Low Arm mobile](../../../work/fns-consumer-20261216-c3/checked-mobile/journey.json), [Low Arm with GLB](../../../work/fns-consumer-20261216-c3/checked-side/journey.json), [Counterbalance front 4 s](../../../work/fns-consumer-20261216-c3/checked-counter/journey.json) and [Counterbalance side 3 s](../../../work/fns-consumer-20261216-c3/checked-three/journey.json) ran at both widths. All 900 seeks, 24 off-grid seeks and 892 continuous callbacks after frame zero passed. Maximum PTS error was below 0.334 µs against 10 µs. Every frame's decoded RGBA matched across widths. All four touch rotations kept the selected frame. The [file picker, slider, keyboard and reload checks](../../../work/fns-consumer-20261216-c3/interaction.json) also passed. These are emulated viewports on one squat family. Physical phones and another exercise are **NOT VERIFIED**.
- **Recovery PASS.** [Fault injection](../../../studio/consumer_recovery.mjs) followed ordinary playback. Eight interrupted file reads and 96 combinations of delay and cancellation, replacement, invalid replacement or simulated page exit left the expected state. The eight runs also covered 32 bursts of seven seek inputs, 16 failed decodes with reopen and 32 corrupted or truncated selections. Recovery created and released 216 URLs. Separate [20 s timeout checks](../../../work/fns-consumer-20261216-c3/timeouts.json) recovered from stalled poster and video loads at both widths, with elapsed times of 20.282–20.384 s including automation. All 14 wrong deliveries stopped before reading the file. These included the unregistered front review, the larger ZIP for the same film, carry and curl.
- **Selection PASS.** [All 218 IDs and 872 pairs](../../../work/fns-consumer-20261216-c3/crosswalk.json) were replayed against the mobile ZIP. One private candidate opened, ten diagnostic candidates and 861 unmapped pairs were refused. Zero confirmed or releasable. The [run audit](../../../work/fns-consumer-20261216-c3/audit-run.json) reproduced the 121-sample strict motion and camera evidence. The [Low Arm front control](../../../work/fns-consumer-20261216-c3/refused-front.json) still failed export.
- **Native parity PASS within scope.** Blender 4.5.11 LTS reimported the same MPFB 2.0.16 model bytes from the two model-bearing ZIPs. [Low Arm](../../../work/fns-consumer-20261216-c3/native-side.json) peaked at 2.181125 µm and [Counterbalance](../../../work/fns-consumer-20261216-c3/native-counter.json) at 2.679600 µm. Each checked 241 frame, half-frame and endpoint samples, 70,325 vertices by symmetric nearest distance and 17 joint heads against strict <10 µm. No indexed or appearance claim. Three fresh Khronos checks had zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning each. The 60 Hz sole comparisons reproduced the original 241, 241 and 181 samples. No source, rig, motion or deformation change.
- **Regression PASS for the consumer and both generator review paths.** [Python](../../../work/fns-consumer-20261216-c3/python-suite.log) 811/811 in 477.801 s with the pinned curl fixture, [Node](../../../work/fns-consumer-20261216-c3/node-suite.log) 54/54, [isolated source gate](../../../work/fns-consumer-20261216-c3/isolated-gate.log) 37 Python and 23 Node, real [side](../../../work/fns-consumer-20261216-c3/real-side.log) and [front](../../../work/fns-consumer-20261216-c3/real-counter.log) suites 21/21 each. No skips. [Empty PATH verification](../../../work/fns-consumer-20261216-c3/isolated-verification.json) accepted four current pages and refused seven mismatches or historical pages. [Studio replay](../../../work/fns-consumer-20261216-c3/studio-generators/journey.json) alternated squat and diagnostic carry four times per width and compared interactive and recording-only playback. All four squat and two carry requests remain supported. No new generator or fresh render. Hosted CI remains blocked by the supervisor path policy.
- **Separate Studio curl WebGL check PARTIAL.** Both [initial](../../../work/fns-consumer-20261216-c3/studio-context/journey.json) and [repeat](../../../work/fns-consumer-20261216-c3/studio-repeat/journey.json) exact framebuffer checks exited 1 after all 12 squat and carry interruptions matched. Curl failed consecutive draws at 960 px, then at 320 px on the repeat. One 960 px seek changed blue at (192, 89) from 81 to 80. At the same 1 s wrist pose, 24 camera redraws and 24 repeated seeks per width gave one differing 320 px seek in 96 [D3D11 draws](../../../work/fns-consumer-20261216-c3/hardware-curl/journey.json), three channels and maximum delta 4. The [software control](../../../work/fns-consumer-20261216-c3/software-curl/journey.json) differed on 0/96 within its own backend. Read `strict_framebuffer` for this diagnostic, as the outer status records capture completion. No cause established, tolerance change or curl promotion.

[Cycle receipt and custody](../../../work/fns-consumer-20261216-c3/result.json) · [Player contract](../../architecture/FNS-CONSUMER.md#offline-player). Next, use one recipe and catalog preflight to return either a qualified private source or a specific refusal. Preserve the exact equipment key, family contacts, rights and human decisions. Hip and knee intersections remain. Human movement, technique, anatomy, appearance, safety, artwork and redistribution are still pending.

## Cycle 2 · Fresh Low Arm delivery

Use the [current Low Arm page with model](../../../work/fns-consumer-20261216-c3/clock.html) for this ZIP. Reproduction commands below use the updated player digest.

The [original player](../../../outputs/fns-consumer/20261216-c2/low-arm4/preview.html) is retained as a stale-page control. The [6,201,297-byte ZIP](../../../outputs/fns-consumer/20261216-c2/low-arm4/93c5b185bb3528e1cc9a190dc82653b112cca0946d905504d52760e683c91bee.zip) and [catalog](../../../outputs/fns-consumer/20261216-c2/low-arm4/catalog.json) identify one side view with its MP4, poster, GLB, attribution and five license notices. The [320 px](../../../work/fns-consumer-20261216-c2/play-side/review-320.png) and [960 px](../../../work/fns-consumer-20261216-c2/play-side/review-960.png) screenshots show the earlier player.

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
$page = 'ce4f5ad89fc8a757e253cce82b951db556b32151af1a042287ff620373882e01'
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

Cycle 3 above covers interrupted replacements, rapid seeks and close during verification.

## Cycle 1 · Counterbalance baseline

This cycle started at `6ae05d05be1efa7b8625cb1eab254ed9a2b85a3a`.

## Historical private example

Use a regenerated page for each original ZIP. All Cycle 1 HTML files are historical.

| Current page | Original archive |
| --- | --- |
| [Video only](../../../work/fns-consumer-20261216-c3/prior-mobile.html) | [Four-second front ZIP](../../../outputs/fns-consumer/20261216-c1/mobile4/8b38da3e1f110042af931c43a9a9dd05484cdb3bb5266fccac2a2fb9937571dd.zip) |
| [Front with model](../../../work/fns-consumer-20261216-c3/counter.html) | [Four-second ZIP with GLB](../../../outputs/fns-consumer/20261216-c1/front4/ffa2cf11541a911d8f9bb8bf0f191ba785503830e99a899994b1c53b020b6ab7.zip) |
| [Side control](../../../work/fns-consumer-20261216-c3/three.html) | [Three-second side ZIP](../../../outputs/fns-consumer/20261216-c1/side3/f87e6410961e2dd52072eff0158303e2c11646ea0ce90dcaf443c8a8b1d1bb4b.zip) |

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
$page = '2cb5881f2dd24141b180d8c368baf486bcc36ceb2adbaee1542192fa377bd733'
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
| Historical mobile `preview.html` | `150e3d516f5e05c3fd4fed91898ade9b1bc549649ff977ec57e044ab71253cc1` |
| Historical full `review.html` | `8bcad8c97aa83c40d514c936ea0ed80b7df9ee0d99e6f75af939f051e630e590` |
| Historical side control `review.html` | `3770cdb5ffeb750af1566389a13f1d599958588bac1d0f0e4a415d78fdb1ab4f` |

For the side control, use [the three-second build](../../../outputs/squat-builds/3d1fdf4389b96e063e293627a2dde1c9c910784c060e7d08ed165d24787bf6ee/) with `air-squat-side-8a2b60b29a9169d9.zip`, its `side3.review` digest in the source checks and `side-bottom.png`. Pass the regenerated page path as the fifth argument to `consumer_smoke.mjs` after the fresh evidence directory.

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

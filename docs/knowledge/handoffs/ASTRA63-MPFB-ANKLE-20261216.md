# Cycle 20 · Directional MPFB ankle deformation · 16 December 2026

**PARTIAL. Sampled ankle strain PASS. Whole-body transfer, motion and release BLOCKED.** The same ankle correction cleared the sampled edges and area checks on two exercises and six controls, including an unseen CC0 takeoff. Neither exercise can enter Generate or the [consumer catalog](ASTRA63-FNS-CONSUMER-READY.md). Bind geometry, number of joints, parent weights, authored transforms and the original source clips remain unchanged.

Base `75eb03b7b44f26bd34395b748cd767f919965e7a` on `codex/astra63-motion-continuation-20261214-235506`, draft #7 over #6 and #5. Paths below use `work/mpfb-20261216-c20/` for private measurements and `outputs/motion-clips/` for runs. `result.json` indexes the inputs, changed files, outputs, tests and negative evidence. Do not distribute these files.

## What changed

The [earlier motion work](ASTRA63-MOTION-CONTINUATION-20261215.md) cleared the original 50 edges for Jumping Jacks and Pushup. [Cycle 13](ASTRA63-MPFB-LEGS-20261216.md) already cleared the full sampled strain test on both. Its static transfer of weight between foot and shin caused new failures in four stress controls. Two witness edges required a common multiplier of at least 0.874933124 and at most 0.641246433 respectively. See `work/mpfb-20261216-c13/scale_bound.json`. The ankle needs different displacements as the joint turns.

* [The fit](../../../studio/motion_clip_ankle.py) rotates foot and toes together about the inverse bind pivot. It measures rotation relative to the distal shin, mirroring the axial Y and Z components. Five eased modes per foot separate positive and negative X, negative Y, and positive and negative Z. The synthetic grid uses X −60, −40, −20, 0, 20, 40, 55, 75°, Y −40, −15, 0, 10° and Z −20, 0, 23°. The ranges reflect observed motion. No motion samples enter the ankle solve.
* The [shared objective](../../../studio/motion_clip_flank.py) measures a signed face against the cross product of transported bind tangents. Taking the current pose as a reference can preserve an existing inversion. Solve 96 turns per side on 626 welded points per side supported solely by foot and shin between 55 and 200 mm of bind height. Expand position and normal deltas to the seam copies. Leave toes and low bind rows alone.
* The 72-turn exploratory fit missed 3 left and 10 right probes across 3,600 trials. The prototype also lacked the final toe transport at the boundary. Added neutral twist and tested the frozen fit on both sides with 1,800 turns per side at seed 7100 and 4,800 at seed 308612, including boundary planes. Observed 0.504572–1.925442× length and minimum 0.200865 signed area ratio. See `stressL.log`, `stressR.log` and `box.json`. Finite samples do not certify a continuous domain.
* [Export and audit](../../../studio/motion_clip_leg_review.py) take an explicit `--ankle`. That path retains all original weights, the four elbow shapes, their packed knots, and earlier leg and flank values at every existing key. Insertions interpolate the existing curves. The old path reproduced the pinned Cycle 13 Jump, Pushup and landing derivatives in `static-replay.json`. Existing action distance limits for flank, knee, hip and ankle remain 10°, 4°, 3° and 5°. Keep the separate synthetic range check. Unsupported leg and flank fields stay disabled.
* The [new control](../../../studio/motion_clip_holdout.py) is Basic index 33 `Jump_Start`. The ankle candidate was frozen before building its MPFB parent. Left Y reached −47.938218°, outside the stress range on 213 of 958 left samples. Right had zero outside. The earlier action distance test also fails on landing, walk, Victory, forward swim and takeoff. Treat these as stress tests only. No new variation or support policy follows.

## Measurements

All 70,325 indexed vertices and 163 heads were evaluated from the exported GLBs. The two comparisons below have different clocks. Parent means the pinned diagnostic before the flank and leg studies. Static means the Cycle 13 derivative. A failing ankle sample has an incident edge outside 0.5–2× at bind length ≥0.5 mm. Test all 4,795 such edges and 2,714 incident faces. Nondegenerate faces above 10⁻¹² m² must retain ≥10% area. Use 3,072 Hz Jump, 6,144 Hz Pushup and 384 Hz controls, all shape keys and midpoints, 79 irregular times and two witnesses. See `measure.py` and `*-ankle.json`.

| Take | Times | Failing times, parent → static → directional | Directional range | Minimum area ratio | Changes within ±1 mm of floor¹ |
|---|---:|---:|---:|---:|---:|
| Jumping Jacks | 5,751 | 2,964 → 0 → 0 | 0.567450–1.563220 | 0.525715 | 0 |
| Pushup | 10,102 | 0 → 0 → 0 | 0.837366–1.180090 | 0.813703 | 0 |
| Jump_Start | 1,288 | 702 → untested → 0 | 0.529988–1.797127 | 0.316509 | 686 |
| Swim_Idle | 2,753 | 1,206 → 0 → 0 | 0.632472–1.542784 | 0.557202 | 1,202 |
| Jump_Land | 1,209 | 604 → 439 → 0 | 0.545663–1.820083 | 0.337769 | 0 |
| Walk | 1,221 | 281 → 141 → 0 | 0.593728–1.629508 | 0.466443 | 0 |
| Victory | 1,334 | 584 → 537 → 0 | 0.538702–1.893582 | 0.251381 | 0 |
| Swim_Fwd | 1,157 | 1,157 → 1,157 → 0 | 0.568965–1.734383 | 0.418537 | 0 |

¹ Counts are vertex and time observations entering or leaving the band relative to the parent. Of 1,851 edited rows, 863 are in the broad foot mask. Their maximum displacement in Jump and Pushup was 6.448244 and 2.47162 mm respectively. On takeoff the edited rows reach −59.689 mm, the entire skin −152.163 mm. No support qualification transfers.

All 24,815 directional observations cleared the edge and area checks. Jump at 0.75 s, edge 10217–62703, measured 0.200093 → 0.544988 → 0.764115×. Landing at 1/6 s, edge 23525–45698, measured 0.599897 → 0.445050 → 0.623784×. Takeoff had 2,097 collapsed incident face observations before and zero after. Separately, the replay audit checked 12,730 times over the union of all edited regions including 2,571 Jump and 1,281 Pushup observations. See `f20-audit-20261216/<key>/audit.json`.

### Whole-body checks

The independent pinned `c9-product/glb.py` decoder evaluated 178,215 edges and 105,776 triangles against the same limits on original grids, every packed key and midpoint, prior observations and 65 + 43 irregular times. The Jump grid went from 498 failures to zero. Pushup retained zero across 602. The original 50 stayed clear on both. See `whole.py` and `*-whole.json` for per-time results.

| Take | Whole samples failing, parent → new | Distinct edges failing | New range | Collapsed face observations after |
|---|---:|---:|---:|---:|
| Jumping Jacks | 2,910 → 0 / 2,910 | 596 → 0 | 0.504143–1.964697 | 0 |
| Pushup | 0 → 0 / 1,332 | 0 → 0 | 0.500896–1.990621 | 0 |
| Jump_Start | 1,325 → 1,325 / 1,325 | 1,061 → 957 | 0.015389–3.367869 | 21,291 |
| Swim_Idle | 2,790 → 2,790 / 2,790 | 84 → 63 | 0.066051–2.135799 | 4,049 |
| Jump_Land | 1,256 → 1,256 / 1,256 | 1,064 → 963 | 0.015390–3.412006 | 13,444 |
| Walk | 1,284 → 1,284 / 1,284 | 374 → 321 | 0.060328–2.386511 | 5,260 |
| Victory | 1,397 → 1,397 / 1,397 | 2,160 → 1,994 | 0.021062–3.580734 | 10,976 |
| Swim_Fwd | 1,194 → 1,194 / 1,194 | 1,501 → 1,402 | 0.019372–3.774662 | 10,931 |

Across 13,488 matched times the comparisons found no new edge or face failure event relative to each parent. The joint differences were zero and stationary rows agreed within 0.000000152 mm. The entire Jump derivative, including the previously fitted flank, moves skin by up to 83.224 mm. All six control bodies fail on every observation. Some of the original 50 edges still fail on Victory and Swim_Fwd.

The right knee has a common failure in `knee.json`. Edge 7236–49689 measures 10.926559 mm in bind. Its weights on `upperleg02.R` are 0.55290 and 0.49375 with the balance on `lowerleg01.R`. At takeoff 0 s and landing 0.125 s, the mean operator gives about 6.116 mm along the edge. The difference in operators acting on the midpoint contributes 6.193 mm almost exactly opposite (cosine −0.999706). The result is just 0.168 mm. In a calculation only, equalising these weights reduces short observations from 617 to zero on takeoff and from 566 to **111** on landing, still reaching 0.476731×. These endpoints have no ankle deltas. Pelvic extension remains separate.

### Physical contacts and source evidence

Rechecked the exact reference packets for `jumping-jack` and `push-up`. The NASM text describes a narrow reset with arms down. There is no inspected local Jump visual. The actual clip's endpoints are wide with arms raised. The six cached StrengthLog frames support general palm and toe contact only. Neither packet establishes exact angles, loading or timing. See `references.json`. A lack of recorded conflict is insufficient for approval.

* **Jump remains single play.** The sparse foot morphs were included on the full 11,988-row contact mask. Over 3,841 ticks, flight intervals were 786–2287 and 2308–3812 inclusive. Both full contact faces return at ticks 2299–2305. Entry displacement was 0.734017 / 0.733236 mm against 1 mm. Whole stance failed at 6.789583 / 6.769158 mm with 26 failures per side on the 384 Hz check. Fractional classification still disagreed on 6/13 and 8/14 probes. The 58.528817 mm seam fails the strict <10 µm loop test.
* **Pushup remains blocked.** Fourteen palm and 26 toe faces per side over 9,473 ticks retained ≤0.101298 mm gap and ≤0.007661 mm drift against 0.102 and 0.080 mm. Seam zero. Wrist crease angles still reach 128.890° and 120.134°. The prior 8.451° elbow entry change remains open. See `fixed.log`, `*-fixed.json` and `fractional.json`.

### Playback and appearance

Chromium 145.0.7632.6, Playwright 1.58.2 and Three r170 evaluated the actual skinned geometry at 320 and 960 px. The browser streams agreed between widths. Blender 4.5.11 LTS `4db51e9d1e1e` imported each derivative separately at 24 and 192 fps. The common test spans 1,810 times with 294 near-key probes and 25 irregular probes per take, plus earlier comparison times. Under the strict <10 µm skin and joint gate, Chromium against CPU peaked at 0.673922 µm on skin, 192 against CPU 5.490276 µm and 192 against Chromium 5.538355 µm. All three sampled comparisons passed. Stock against CPU failed 126 times and against Chromium 125 times.

| Take | Stock CPU misses on parent and derivative | Peak skin µm vs CPU | Continuous driver misses | Peak µm |
|---|---:|---:|---:|---:|
| Jumping Jacks | 32 / 256 | 38.063622 | 0 / 9,709 | 6.514685 |
| Pushup | 0 / 166 | 5.996467 | 0 / 10,220 | 0.501679 |
| Jump_Start | 7 / 171 | 38.929215 | 0 / 10,998 | 2.226896 |
| Swim_Idle | 0 / 291 | 2.696084 | 0 / 26,871 | 0.000459 |
| Jump_Land | 6 / 215 | 25.012035 | 0 / 10,433 | 1.890788 |
| Walk | 14 / 220 | 12.367494 | 0 / 10,939 | 1.828439 |
| Victory | 43 / 272 | 37.047185 | 88 / 11,041 | 55.346275 |
| Swim_Fwd | 24 / 219 | 21.056382 | 0 / 10,875 | 0.136203 |

* Matched stock reruns found zero changed failure classifications and zero head displacement. The Cycle 13 Jump subset still has 26 failures among 202. See `f20-paired-01`, `f20-paired-f13-01` and `f20-parity-01`. This MPFB study does not qualify the original animation import.
* **Close keys remain a separate failure.** Stock imports dropped 16, 26, 26 and 10 scalar shape keys on Pushup, takeoff, Victory and forward swim respectively. At 192 fps forward swim still lost ten. Quarter points, exact keys, offsets of ±0.000099 frame at 24 fps and endpoints exposed a stock takeoff miss at 16.085288 → **17.428834 µm** (1/16). The ankle error increased at an already failing time. Forward swim retained 1/9 failures at 11.032264 µm. Its 192 and 384 probes passed at 2.265684 µm. A sampled pass does not establish lossless import. See `retention.json` and `*-close.json`.
* The continuous comparison sampled packed keys, midpoints, 6,144 Hz and 197 irregular times per take against the intended pose drivers. Victory alone fails across 101,086 total probes. Parent and derivative miss the same 88 times at the right elbow, peaking at row 53681 at 0.63264974 s. Ankle residual ≤2.209817 µm. Four rise and fall transitions in elbow channel 2 cross its saturation limit inside intervals 101, 125, 235 and 259. In memory only, inserting those four times gave an elbow error bound of 0.037503 µm across 11,079 probes. Minimum added spacing 0.013717 frame at 24 fps. No changed file or native replay of that alternative. See `victory-isolation.json`, `counterfactual.json` and `*-driver.json`.
* Incident face crossings against the entire body at 48 Hz and nine irregular times per clip fell from 2, 207, 572, 999 and 539 pair observations to zero for Jump, takeoff, landing, Victory and forward swim. The other three stayed at zero. These 817 observations do not exclude intersections away from the patch or between samples. The Jump flank still turns up to 171.654°. Inspect the 240 body views and 256 paired detail images. The [landing before](../../../work/mpfb-20261216-c20/feet/land-control-parent-right-foot-1-320.png) and [after](../../../work/mpfb-20261216-c20/feet/land-control-new-right-foot-1-320.png) show a reduced notch with a remaining fold. Check the [Jump pose](../../../outputs/motion-clips/f20-parity-01/jumping-jack/capture/mpfb-front-extreme-960.png), [narrow Pushup toe contact](../../../work/mpfb-20261216-c20/feet/push-up-new-right-foot-1-320.png) and [takeoff floor intersection](../../../work/mpfb-20261216-c20/feet/takeoff-control-new-right-foot-4-320.png). Appearance remains unapproved.

The [browser](../../../studio/motion_clip_dense.mjs) requires the blocked `fms-ankle-study/1` and pinned fit for `fms-ankle-parity/1`. Python rejects derivative or receipt changes. All 28 local and ten browser mutations were refused in `negative2.json`. The initial local harness exercised only its last binary mutation. Corrected the loop and reran.

## Reproduction and provenance

Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Node 22.19.0. The checked MPFB 2.0.16 bind is `outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb`. The Mesh2Motion CC0 originals are in `motions/cc0/mesh2motion/`. Jumping Jacks and Pushup use add-on 40 and 50, Victory 65. Takeoff direction error was 0.000001428 against 0.00001. See `f20-control-20261216/takeoff-control/study.json`, `reference-jump.log` and `reference-push.log`. Keep original notices and separate tool licenses. The reference images are restricted to internal comparison.

| Input or artifact | SHA-256 |
|---|---|
| MPFB bind | `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da` |
| Basic CC0 | `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c` |
| Add-on CC0 | `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95` |
| Jump_Start motion | `abc4fa0bde65a9caa31499ad1a928ff1e220da1db4fd8cf39639c4b7b9c8b16e` |
| Jump_Start parent | `b8401018c418479767e1f77b41524a1b248273f06f2194d2afc1c27889c1c265` |
| Cycle 6 flank | `d1c89f51330a942fb0617f4d4c62ae5099436813d33a933aad9ae7fbc7e23bb2` |
| Cycle 13 leg | `7d52d3d8f24bf0d14541a00057e177b2df31d949ab561141b197939a56a170d2` |
| Frozen and replayed ankle | `4437e3059708d8201860c68162edd3bd8610a68a970fe64cfa95069baddff719` |
| Jumping Jacks derivative | `bc128fe93c3ef36e8f0fe9bba40507358fb3bc40f738d301d595d0c4d1e6754f` |
| Pushup derivative | `137560976d0a4f819a9be3578d21330c603eab05516472a2558cfaa453ef7a08` |
| Jump_Start derivative | `c008e3d93ba96de3ce3f2dc73f89696b5fe77dd9f9ca86887f5a2891ce168f88` |

Use the pinned inputs and fresh output IDs on replay. The following PowerShell commands record the original IDs. A study command returns **2** with a blocked receipt. Check both before proceeding. Only the validators and regressions should return zero. No study outputs are release inputs.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B studio/motion_clip_leg_review.py calibrate-ankle f20-field-20261216
python -B studio/motion_clip_holdout.py f20-control-20261216 c1-shoulder-01 --control takeoff --surface-fit c2-surface-02 --elbow-fit c8-shape-02 --isolation c1-isolation
foreach ($file in 'diagnostic','control','unfitted') {
  node studio/validate_gltf.mjs "outputs/motion-clips/f20-control-20261216/takeoff-control/$file.glb"
}
$parents = [ordered]@{
  'jumping-jack'='c11-direct-01'
  'push-up'='c11-20261215'
  'takeoff-control'='f20-control-20261216'
  'idle-control'='c9-transfer-01'
  'land-control'='f13-control-20261216'
  'walk-control'='c9-transfer-01'
  'victory-control'='f6-control-20261216'
  'swim-control'='c9-transfer-01'
}
$common = @('--jump','c11-direct-01','--push','c11-20261215','--elbow','c8-shape-02')
$opts = @('--field','f6-field-20261216','--leg','f13-field-20261216','--ankle','f20-field-20261216')
foreach ($key in $parents.Keys) {
  $parent = $parents[$key]
  python -B studio/motion_clip_leg_review.py export f20-20261216 $key --parent $parent @common @opts
  node studio/validate_gltf.mjs "outputs/motion-clips/f20-20261216/$key/diagnostic.glb"
  python -B studio/motion_clip_leg_review.py audit f20-audit-20261216 $key --parent $parent --study f20-20261216 @common @opts
}
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path outputs/hand-capabilities/curl-path-evening-013-review/review.zip).Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python -m unittest discover -s tests -v
node --test 'tests/*.test.mjs'
```

Private verification helpers `batch.py`, `parity.py`, `paired.py`, `near.py`, `driver.py`, `measure.py`, `whole.py`, `cross.py`, `fixed.py` and `visual.mjs` use local fixtures and fixed destination names. Preserve these runs. The first Jump and landing scans raced the exports and failed on missing receipts. The completed scans use `*-whole-v2` except for Pushup and takeoff, which completed initially. The first close-key probe omitted endpoints. The reader rejected it. `near.py` includes both endpoints.

Khronos 2.0.0-dev.3.10 verified all eleven new GLBs, each with zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning. Nine [focused tests](../../../tests/test_motion_clip_ankle.py) passed in 65.110 s. Full Python 972 → 981 passed in 1,048.352 s, Node unchanged at 111 passing. Isolated `python -S tests/source_gate.py` passed 157 Python and 80 Node tests from a 728-file snapshot. Zero skips. See `python.log`, `node-source-seal.log`, `source-source-seal.log` and `source-seal-inputs.json`. Hosted CI and the supervisor's independent rerun are **NOT VERIFIED**.

The Cycle 19 result digest matched. One prior source changed between the recorded snapshot and starting HEAD. `studio/consumer_studio_batch.py` lost one trailing newline, 7,372 → 7,371 bytes with the same parsed tree. All 262 prior evidence pins matched. Six protected files, nine read-only app digests and 24,722 scoped earlier files with modification times matched before and after. No wider custody claim.

**Next** test a pose-dependent knee response against both operator terms and all previous controls. Keep pelvis, wrist, gait, corrupted native key retention and elbow saturation tests independent. No technique, safety, movement, anatomy, appearance, artwork or redistribution approval. No Flutter or consumer registration change.

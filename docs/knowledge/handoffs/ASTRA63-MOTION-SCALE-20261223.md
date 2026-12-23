# December 23 · MPFB deformation, source timing and contact

## Cycle 001 · PARTIAL

Branch `codex/astra63-motion-continuation-20261214-235506` at `18d524624eaf3b0f8aeb6746540c413341075a71`. [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7) was open, draft and unmerged at that head during this cycle. Changes are unstaged. The guarded runner owns any later checkpoint. Both exercises and all three controls remain **BLOCKED**. Generate, consumer release and approval flags are unchanged.

The [December 15 comparison](ASTRA63-MOTION-CONTINUATION-20261215.md) saw 498/498 failed Jump poses. The more recent [December 16 ankle experiment](ASTRA63-MPFB-ANKLE-20261216.md) had already cleared that grid on a private derivative. Use `f20-20261216` as the paired baseline here. The improvement this cycle is local knee deformation and fractional evaluation on the original source and the retargeted rig. Pushup's nearly straight knees serve as a preservation control.

### Inputs

- Mesh2Motion CC0 packs in `motions/cc0/mesh2motion/`. The add-on pack `human-addon-animations.glb` hashes to `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95`, actions 40 Jumping Jacks and 50 Pushup. The base pack `human-base-animations.glb` hashes to `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c`, actions 33 Jump_Start, 32 Jump_Land and 80 Walk. The [CC0 notice](../../../motions/cc0/mesh2motion/LICENSE-CC0.md) SHA-256 is `52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f`. See the individual `sample-input.json` files for motion and action pins, rights, joint names and actual probe seconds.
- MPFB 2.0.16 bind `outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb` SHA-256 `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`. Compare 70,325 indexed positions, 163 joints, 178,215 eligible edges and 105,776 faces. Originals have 66 joints. The study retains the parent joint animation, bind, triangles and weights. The leg replay rebuilds the pinned parents before writing the new GLBs.
- Ran `python -X utf8 reference-library/tools/lookup.py --variation jumping-jack` and the same command with `push-up`. The partial Jump packet describes a narrow reset. No inspected local video establishes the source's overhead opening as a valid start. Six cached oblique Pushup frames support palm and toe contact. They cannot establish precise wrist angles, entry or hip alignment.

### What changed

The [shared field](../../../studio/motion_clip_knee.py) turns each shin and its distal chain about the actual inverse-bind pivot in 67 mirrored synthetic poses per side. Relative upper and lower leg rotation drives six modes per knee. The solver uses transported bind tangents, surface area, welds and the original skin. The stress range was informed by known takeoff and landing failures. No action samples enter calibration. Walk is an additional transfer control. Every clip has some samples outside the synthetic box. Keep both the original coverage and extrapolation flags.

The [replay](../../../studio/motion_clip_leg_review.py) replaces the legacy knee bend, leaves the other contributions intact and retains every parent knot. Redistributing close new keys gave two driver failures in 11,548 takeoff probes, peaking at 11.004 µm near 0.075738 s on vertex 7263. Keeping all 760 adaptive knots instead of 702 clears that test. This increases stock import key loss. Landing also changed despite both versions having 597 keys. Walk and Pushup reproduced exactly.

The [Blender diagnostic](../../../studio/motion_clip_sampled.py) isolates an original action without changing the binary data, or opens a pinned target. Stock playback is measured first. The [sampler](../../../studio/motion_clip_sampler.py) then detaches animation in memory, uses Blender's imported local key basis, applies quaternion SLERP, linear or held channels in authored seconds, and reads the original linear shape coefficients. Blender evaluates skin and joint heads on both passes. No retiming, new keys, baked surface positions or modified clock tolerance. This is an offline evaluation option. Stock import still controls acceptance.

### Surface evidence

Under `outputs/motion-clips/` the fit and refit are byte-identical, SHA-256 `68fcd09918cc0f93474c05b1691ab0d04f9cb6374e679fc79177a896c6a63f16`. Each is 1,249,741 bytes. Use `d23-knee-02` for Jump, takeoff and landing, `d23-knee-01` for Pushup and Walk. Walk's `-02` export has the identical GLB hash. Ignore superseded `-01` results for the three changed files.

The local sweep covers 5,293 edges and 3,250 faces at keys, midpoints, 384 Hz and off-grid times. Whole-body counts include additional off-grid probes. The intersection counts are repeated confirmed triangle-pair observations across the sweep, including adjacent body regions. “New” means absent at that time in the baseline.

| Action | Local failures before → after | Minimum edge ratio before → after | Whole-body failures after | Crossings before → after (new) | Peak driver error µm |
|---|---:|---:|---:|---:|---:|
| Jumping Jacks | 0 → 0 / 2,665 | .543328 → .599683 | 0/517 | 0 → 0 (0) | 6.515 |
| Pushup | 0 → 0 / 1,281 | .874943 → .874943 | 0/622 | 0 → 0 (0) | .502 |
| Jump_Start | 2,011 → 0 / 2,011 | .014811 → .510070 | 101/101 | 14,771 → 5,666 (5,011) | 2.227 |
| Jump_Land | 1,666 → 0 / 1,666 | .014774 → .541491 | 97/97 | 7,170 → 2,443 (2,187) | 1.891 |
| Walk | 956 → 0 / 1,565 | .170678 → .551787 | 101/101 | 638 → 0 (0) | 1.984 |

Right-knee edge 7236–49689 measures 10.927 mm in bind. Its takeoff minimum improved from .015389 to .565007 of bind. The peak skin displacement versus the parent reached 36.357 mm. Joint displacement was zero. Takeoff introduced posterior thigh and calf intersections even as the total fell. That vetoes transfer. Walk still fails elsewhere on the body. The two exercise grids again have 0/498 and 0/602 strain failures.

The 3,841-tick Jump replay retained flights 786–2287 and 2308–3812. Entry excursions remain .734/.733 mm. Whole-stance slip remains 6.790/6.769 mm with 26 failures per side. The 58.528817 mm seam rules out looping. Pushup retained all four patches over 9,473 probes, with peak gap .101298 mm and drift .007661 mm. Local wrist creases remain 128.890° and 120.134°. Entry, wrist profile and hip anatomy still require work. No approval for movement, artwork, safety or public use.

### Indexed readback

Blender 4.5.11 LTS build `4db51e9d1e1e`, 24 fps. Both indexed skin and joint heads must be strictly below 10 µm. The sweep includes authored bone times, both sides at .000099 frame, midpoints, original quarter intervals, close morph intervals and previously failing times including 2971/3072 s. Probes differ across files. Direct sampling had zero failures in every row.

| File | Stock misses / times | Stock peak skin µm | Direct peak skin / joint µm | Stock scalar keys lost |
|---|---:|---:|---:|---:|
| Original Jumping Jacks | 114/185 | 949.687 | 1.477 / 1.145 | 0 |
| Original Pushup | 0/227 | 7.921 | 1.552 / 1.846 | 0 |
| Original Jump_Start | 38/245 | 3014.332 | 1.385 / .900 | 0 |
| Original Jump_Land | 18/233 | 304.719 | 1.324 / .971 | 0 |
| MPFB Jumping Jacks | 535/1,083 | 64.824 | 3.020 / 2.633 | 320 |
| MPFB Pushup | 0/1,641 | 6.311 | 3.603 / 3.216 | 18 |
| MPFB Jump_Start | 986/2,135 | 334.905 | 2.188 / 1.853 | 1,975 |
| MPFB Jump_Land | 212/1,360 | 144.814 | 2.605 / 2.331 | 312 |
| MPFB Walk | 112/1,284 | 12.621 | 1.737 / 1.389 | 0 |

The glTF validator 2.0.0-dev.3.10 reported zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning on each of four originals and nine diagnostic exports including intermediates. Chromium 145.0.7632.6 with Three r170 matched position hashes at 320 and 960 px for 13 times per file on both original exercises and five final targets. Direct Blender against those browser samples peaked at 3.472 µm for skin. Original Walk was not independently imported this cycle.

### Reproduction and evidence

The following are the PowerShell command forms used. Run identifiers below name existing receipts. Use fresh identifiers for a new run. Calibration, export, audit and sampling deliberately exit 2 for blocked evidence. The validator and tests must exit 0.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:FMS_CURL_REVIEW_ZIP=(Resolve-Path 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip').Path
$env:FMS_CURL_REVIEW_SHA256='5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python -S tests/source_gate.py
python -m unittest discover -s tests -v
python -m unittest -v tests.test_motion_clip_knee tests.test_motion_clip_sampler
node --test 'tests/*.test.mjs'

$env:PYTHONPATH='studio;pipeline'
$parents = [ordered]@{'takeoff-control'='f20-control-20261216'; 'jumping-jack'='c11-direct-01';'push-up'='c11-20261215';'land-control'='f13-control-20261216';'walk-control'='c9-transfer-01'}
$opts = @('--jump','c11-direct-01','--push','c11-20261215','--elbow','c8-shape-02','--field','f6-field-20261216','--leg','f13-field-20261216','--ankle','f20-field-20261216','--knee','d23-knee-fit-01')
python -B studio/motion_clip_leg_review.py calibrate-knee d23-knee-fit-01
python -B studio/motion_clip_leg_review.py calibrate-knee d23-knee-refit-01
foreach ($key in 'jumping-jack','push-up','takeoff-control','land-control') {
    python -B studio/motion_clip_sampled.py d23-source-02 $key
    node studio/validate_gltf.mjs "outputs/motion-clips/d23-source-02/$key/original.glb"
}
foreach ($key in $parents.Keys) {
    $v = if ($key -in 'walk-control','push-up') {'01'} else {'02'}
    $run = "d23-knee-$v"
    python -B studio/motion_clip_leg_review.py export $run $key --parent $parents[$key] @opts
    $dir = "outputs/motion-clips/$run/$key"
    node studio/validate_gltf.mjs "$dir/diagnostic.glb"
    $pin = (Get-Content -Raw "$dir/study.json" | ConvertFrom-Json).glb_sha256
    python -B studio/motion_clip_sampled.py "d23-sampled-$v" $key --review $run --sha256 $pin
}
foreach ($key in 'takeoff-control','jumping-jack') {
    python -B studio/motion_clip_leg_review.py audit d23-knee-audit-02 $key --study d23-knee-02 --parent $parents[$key] @opts
}
```

- **PASS** source-only 191 Python and 102 Node. Node suite 133/133. Full discovery passed 1,034 tests in 1,082.607 seconds on the in-progress tree. Later clock and test edits were covered by targeted checks. Final focused suite 14/14. No claim of full discovery after those edits. Only the existing consumer regression fixtures were exercised. New squat, carry, MP4, poster and ZIP generation were outside this cycle.
- From `outputs/motion-clips/` use `d23-source-02/<key>/sampled.json` for originals and `d23-sampled-<v>/<key>/sampled.json` for targets. Each study's `study.json` and `diagnostic.glb.gltf.json` give the GLB pin and validator report. The two official `d23-knee-audit-02` scans compare the earlier leg parents to the whole revised field. Their before counts differ from the isolated knee comparison above.
- Browser proofs are `d23-web-<v>/<key>/capture/mpfb-{front,side,rear,right}-{start,extreme,finish}-{320,960}.png` with versions from the loop above. Originals and initial parents use `d23-raw-web-01`. Inspect Jump rear and Pushup side, plus landing side and takeoff front. Floor and wrist concerns remain visible.
- Local comparison scripts and receipts are in `work/overnight/motion-scale-20261223/c01`. Use its `final/` subdirectory for Jump, takeoff and landing, and the parent for Pushup and Walk. Run `python -B local.py <key>`, `python -B driver.py <key>`, `python -B whole.py <key> f20-20261216`, `python -B cross.py <key> f20-20261216`, `python -B contacts.py` and `python -B web.py <web-run> <key>` with the script paths prefixed from the repository root. The local browser script invokes `studio/motion_clip_dense.mjs` with a pinned plan. See `final/*-browser-native.json` and the superseding `final/land-control-mpfb-browser-native2.json`. These private outputs and local comparison helpers stay ignored.
- **Next** constrain separation of opposing posterior thigh and calf faces in the shared deformation solve. Recheck takeoff at .375 s and landing at .229167 s first, then the full probes and an unused transfer take. Independently investigate a stock-compatible representation that preserves the original spherical interpolation and all close morph contributions. Keep every original failure visible until both stock readers and contact checks pass.


At 04:27 MST the cycle-specific `outputs/motion-clips/d23-*` directories held 233,926,743 bytes and `c01` held 14,415,846 bytes. C had 37,019,897,856 bytes free. All six protected SHA-256 values matched the opening inventory. The final independent readback `python -B work/overnight/motion-scale-20261223/c01/final/check-final2.py` verified all nine comparisons, including parent tracks, skin weights and browser receipts. No archive reads, ACL changes or writes to FNS.

## Cycle 002 · Recipe preflight and regression

At 04:34 MST, local HEAD and the open draft [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7) were at `d9d6e24f0c0b6b2c8da5c5c233b38d5a1510eaac`. The cycle edits are unstaged. The guarded runner owns any checkpoint.

- Recipe validation now lists the unsatisfied prerequisites for an engineering pass and identifies the field and relative path of missing evidence. The source-only fixtures cover missing motion, contact, and rights files. The imported bone sampler test rejects two distinct keys collapsed onto a single rounded frame. The existing knee tests cover oblique weight-gradient collapse and the held-out bind.
- **PASS** `python -S tests/source_gate.py` ran 193 Python and 102 Node tests. **PASS** `python -m unittest -v tests.test_animation_recipe_archive tests.test_motion_clip_sampler tests.test_motion_clip_knee tests.test_add_exercise` ran 32 tests, including the Jumping Jacks and Pushup pinned intake, contact identities, and MPFB bind checks. **PASS** `python -S -m unittest -v tests.test_animation_recipe` ran five tests. Receipts are `c02-0.log` and `c02-1.log` under the local cycle directory.
- **NOT VERIFIED on Cycle 002** full discovery, native Blender, glTF validation, Chromium, and new media. The Cycle 001 proofs above remain the latest movement evidence. The next gate is posterior thigh and calf separation at takeoff .375 s and landing .229167 s, followed by full holdout probes and a stock interpolation readback. Human movement, artwork, and safety approval remain pending.
- Cycle 002 generated zero media bytes. Its two test logs total 64,098 bytes. C had 37,010,841,600 bytes free and all six protected hashes matched the runner snapshot. No archive access.

## Cycle 003 · Contact and timing · PARTIAL

At 05:11 MST the local branch, its origin ref and the open, unmerged draft [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7) pointed to `1f15457783d79130bc5cb15d78bd8a377aa03285`. This cycle left unstaged edits for the guarded runner. Both exercises remain **BLOCKED**. No Generate, registry, approval or threshold changes.

### Source evidence and limits

Rechecked the two CC0 packs, notices, 163-joint MPFB bind and both reference packets listed under [Inputs](#inputs). The six oblique Pushup images support the choice of patches. They lack a matched wrist close-up. The Jump packet lacks a local video and describes a narrow reset. The take opens wide with hands overhead. The results below measure agreement with these specific takes. Movement, appearance, safety and public use still need human review.

The [screen](../../../studio/motion_clip_screen.py) now evaluates true indexed endpoints on survivors, plus dense clearance, slip and independent left/right event brackets for the rolling profile. `d23-screen-04/screen.json` SHA-256 `7be28e635878d27dc1fef882a55ca4e7c04f80f1133562ef3281a98e064dc00d` retained 161 of 162 named actions for measurement. Base 78 still has duplicate channels. Only add-on 40 and 50 survived the respective geometry screens. Both fail direct repeat. Base Jump_Start ends with one foot clear and one penetrating, Jump_Land has no bilateral flight, and Walk has unilateral keys. No compatible replacement emerged.

### Jumping Jacks · Reject direct repeat

Reopened the unchanged `c11-direct-01/jumping-jack` GLB pinned in the command below. The pinned original and MPFB agree on both airborne windows at 3,072 Hz, ticks 786–2,287 and 2,308–3,812 inclusive. The narrow landing spans 2,288–2,307. Right crosses first on the first takeoff and landing, left first on the second pair. Crossing bracket midpoints differ by at most 0.214 µs. **8/14** interior probes still disagree. Source sole minima reach −7.500/−7.634 mm. Only ticks 2,299–2,305 of the middle landing have an entire in-band face under each MPFB foot.

- Source uninterrupted material excursion reaches 29.679/20.569 mm. MPFB uninterrupted excursion is 0.734/0.733 mm. The stricter whole-stance test compares both the initial and current lowest vertices to their positions at stance start, even after lifting. It still fails 26 samples per side at 384 Hz, peaking at **6.790/6.769 mm** against 1 mm.
- Of 22,008 start/end pairs on the 3,072 Hz grid retaining both flights, the original full interval is a minimizer at **55.978 mm** source seam. Indexed vertex subsets bounded the maximum from below, with 129 full comparisons. The target seam is **58.529 mm**. Every shared in-band restart vertex exceeds 1 mm horizontally. No cut, speed change or bridge was applied. This search does not rule out every off-grid time.
- Receipts under `outputs/motion-clips/` include `d23-events-04/jumping-jack/support-events.json`, `d23-range-04/jumping-jack/excursion.json` and the screen. Local `c03/cuts.json` reproduces the independent whole-stance result. The stock Jump Blender failures in Cycle 001 still apply to the files tested there.

### Pushup · Single play with the original four supports

The [stationary derivative](../../../studio/motion_clip_planted.py) now has an explicit `--source-path` option. It keeps all 297 bake keys, including the first 1/24 s hold. Hip height uses both thigh origins relative to the shoulder–ankle line. Near extension the solver minimizes changes to both arm rays and shares up to 7% of measured wrist roll with the distal forearm. The fraction was calibrated on the 38 source frames for strain. It has no anatomical approval. The old repeat fit remains available separately. The first trial `d23-path-03` failed on right shoulder edge 26439–58164 at 0.499785×. Weighting each ray by inverse squared length resolved that failure without moving the anchors.

The paired control is `c11-20261215/push-up` GLB `1c6b16d6420d9746299c2b84681786ed0a3cc6f42597207a126d728e282a9db1`. The new `d23-path-04/push-up/diagnostic.glb` hashes to `c9c079e04bfb8cdbabb3f118fb9e6f25316c6435b5cd09947a43328e323d2364`. All indexed mesh attributes, weights, joint assignments, bind, faces and four corrective position/normal arrays match the control. Two new split-forearm rotation tracks and a regenerated corrective clock carry the changed poses.

| Measurement | Cycle 11 | Source path |
|---|---:|---:|
| Peak elbow error on 593 times | 8.451347° | 0.000605° |
| Peak signed hip-height error magnitude | 64.399411 mm | 0.000050 mm |
| Opening hold movement | 19.717864 mm | 0.000078 mm |
| Entry forearm direction error | 4.319° | 1.360° |
| Peak wrist bend error | 6.977° | 6.491° |
| Worst support gap / drift | 0.101298 / 0.007661 mm | 0.101312 / 0.007714 mm |
| Wrap seam | 0 mm | **19.792173 mm** |

The actual elbow goes from 12.025° through 125.486° at 0.75 s to 3.574°. The source seam is 21.026 mm. The original penetrates the floor by up to 9.259 mm. The fitted skin passed 602 strain checks at 0.501332–1.990621× plus 258 boundary checks. The slip reader enforces the original 32/30 palm and 40/40 toe vertex IDs across 4,737 ticks. An independent 6,144 Hz decode matched the original 14/14 palm and 26/26 toe face sets and anchors across 9,473 samples. Each toe patch projects to only 75.902 mm².

**Wrist appearance is blocked.** Peak hand direction error remains 7.941°. Wrist bends at entry differ from the source by 6.454°, up from 6.225°. Peak crease angles are 128.881°/120.117°. Adjacent-face observations above 90° changed from 3,205/3,461 to 3,220/3,453. Inspect the visible pinch and narrow toe footprint before considering any progression. Direction and repeat checks remain failed.

### Readback and testing

- **PASS** package integrity on generate and independent verify. Both returned diagnostic exit 2 with engineering blocked. Main ZIP 31,704,269 bytes, companion `captures.zip` 14,049,471 bytes SHA-256 `4c54904aef45c541ea9709ecefd86f9ca553185b5f13f596f711dfda5f4e0cbb`. Checked all 50 recipe tool digests. glTF validator 2.0.0-dev.3.10 reported zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning. Local preview requires identity parent transforms.
- **PASS on measured positions** in Blender 4.5.11 LTS `4db51e9d1e1e` for the new Pushup. Standard peak skin/joint errors 3.379/2.954 µm. In `d23-path-sampled-04/push-up/sampled.json`, all 1,193 fractional and near-key probes per reader stayed below 10 µm. Stock peaks 6.696/6.452 µm, direct 3.653/3.218 µm. **Stock still lost four scalar shape keys.** No lossless playback or transfer claim.
- **PASS** Chromium 145.0.7632.6 and Three r170 at 320 and 960 px. Each rig passed 19 Pushup poses per width. The two H.264 previews decoded to 37 frames each at 24 fps. Both `capture/side-start-{320,960}.png` stills matched their respective first recording inputs. Checked 64 main and 115 companion ZIP entries. These are private diagnostic stills. No release poster or consumer integration was built.
- Under `outputs/motion-clips/d23-views-04/` the supplemental captures use `{variation}/{mpfb,source}-{view}-{phase}-{320,960}.png`. See `push-up/mpfb-side-entry-960.png`, `mpfb-front-hold-320.png`, `mpfb-rear-bottom-320.png`, `mpfb-left-leftfold-960.png`, `mpfb-right-rightfold-320.png` and `mpfb-right-foot-bottom-320.png`. For Jump see `jumping-jack/mpfb-front-narrow-320.png`, `mpfb-side-air-320.png`, `mpfb-rear-return-960.png` and `mpfb-right-foot-landing-320.png`. Both `views.json` files bind all 304 images and matching per-time coordinate hashes between widths.
- **PASS** source gate 193 Python and 102 Node, standalone Node 133, final focused 127. **FAIL** discovery ran 1,044 tests in 833.104 s during development with one failure and one error. Both reproduced in isolation. The only mismatch in the 102 saved carry inputs is `studio/animation_recipe.py`. HEAD matches local bytes `da93069e…`, the saved pin matches the previous commit `ec5b6ada…`. Live carry delivery remains unavailable. Portable review `738881ed…` reopened. Squat, research and consumer regressions produced no other failures. No new squat, carry or FNS media. No changes to the carry tool or pins.

### Cycle 003 commands and next stage

Use the same thread limits and curl fixture as Cycle 001. The commands name existing receipts. New writes require fresh run IDs. Scripts under `c03` are ignored local checks tied to these hashes and earlier private decoders. The CLI screen, event, excursion, motion review and supplemental native checks return 2 for diagnostic results.

```powershell
$c='work/overnight/motion-scale-20261223/c03'
python -X utf8 reference-library/tools/lookup.py --variation jumping-jack
python -X utf8 reference-library/tools/lookup.py --variation push-up
python -S tests/source_gate.py
node --test 'tests/*.test.mjs'
python -m unittest discover -s tests -v
python -m unittest -v tests.test_motion_clip_planted tests.test_motion_clip_distal_fit tests.test_motion_clip_screen tests.test_motion_clip_events tests.test_motion_clip_landing tests.test_motion_clip_toe_roll tests.test_motion_clip_excursion tests.test_motion_clips tests.test_motion_clip_sampler tests.test_motion_clip_wrist_fit tests.test_animation_recipe_archive tests.test_add_exercise
python -B -m unittest -v tests.test_exercise_variations.VariationContractTests.test_changed_carry_tool_cannot_reissue_its_own_input_hash tests.test_exercise_variations.VariationContractTests.test_current_carry_needs_the_loose_exports_but_portable_review_does_not
$env:PYTHONPATH='studio;pipeline'
python -B studio/motion_clip_screen.py d23-screen-04 --inventory rev15-registry --inventory-sha256 bf5c2c5f824c507595acafa2d1464f04b1cf9f2adee745bddcee1bdee27fd1a5
python -B studio/motion_clip_events.py d23-events-04 jumping-jack --review c11-direct-01 --glb-sha256 6798b034713cdefaf830d4642f815d84c7e17c201910f8629606fbc279e09d9d
python -B studio/motion_clip_excursion.py d23-range-04 jumping-jack --review c11-direct-01 --glb-sha256 6798b034713cdefaf830d4642f815d84c7e17c201910f8629606fbc279e09d9d
python -B studio/motion_clip_review.py generate d23-path-04 push-up --wrist-fit thumb09 --shoulder-fit c1-shoulder-01 --surface-fit c2-surface-02 --planted-fit --elbow-fit c8-shape-02 --distal-fit --source-path
python -B studio/motion_clip_review.py verify d23-path-04 push-up --sha256 2a80115a567f26149908fe6dcdef540eb1f30ffbeeb9885d58ef97703d386b4f
python -B "$c/support4.py" d23-path-04 c9c079e04bfb8cdbabb3f118fb9e6f25316c6435b5cd09947a43328e323d2364
python -B "$c/trunk4.py"
python -B "$c/wrist-check.py"
python -B "$c/cuts.py"
python -B "$c/native4.py"
node "$c/views.mjs"
python -B "$c/media.py"
```

The eight new output directories total 162,490,741 bytes including the rejected trial. Local `c03` contains 432,131 bytes. At 05:12 MST C had 37,492,690,944 bytes free. All six protected files matched their opening hashes. No external archive access, maintenance folder access, ACL changes, Flutter edits or Git writes.

**Next stage.** Resolve the carry tool identity regression separately, preserving the trusted input set. For movement, constrain wrist creases on the unchanged support faces and obtain matched wrist and trunk views before judging the pose. Screen a new licensed two-flight take for a natural reset before another Jump fit. Retain the full stance, stock key retention and posterior knee transfer checks from Cycle 001.

## Cycle 004 · Add Exercise batch preparation

Local source `effe56bae1f76264c4b0b6377334fee19833c7af` on `codex/astra63-motion-continuation-20261214-235506` matched the head of [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7), which was open, draft and unmerged at inspection. Cycle 004 left edits unstaged for the guarded runner.

The [internal command](../../../studio/README.md#add-exercise) prepares exact registered diagnostic profiles and reports a JSON row per variation. It records the recipe and normalized SHA-256 values for prepared or reused rows. It rechecks current rights, source and normalization on every rerun. It preserves stale receipts and allows independent rows to complete. It has no effect on shipping or review eligibility.

### Verification

- `python -S tests/source_gate.py` passed 197 Python and 102 Node tests. `python -S -m unittest -v tests.test_add_exercise_batch` passed four controls. `python -B -m unittest -v tests.test_add_exercise` passed 14 existing intake tests.
- `python -B studio/add_exercise.py prepare-batch d23-authoring-proof-04 push-up jumping-jack` exited 0 twice. The first run prepared both recipes and the second reused both with identical hashes. Pushup receipt SHA-256 was `b8bc3dedb2fcdad2f697de7846e6a46519f140c6a4bb0f61f4a43eb82e00135b`. Jumping Jacks receipt SHA-256 was `91ce9002f0ba465351edd43f12c32d8d37994f2e1ee099befa9ad196701189e7`. The two receipts total 4,603 bytes. An earlier smoke run produced the same bytes. Invalid run and duplicate-ID controls exited 2.
- Two targeted carry controls reproduced existing failures. The loose delivery rejects `studio/animation_recipe.py` against the saved fingerprint. Readiness is unavailable. Rebuild and qualify the carry receipt against the current tool version.
- `python -m unittest discover -s tests -v` ran 1,051 tests in 714.612 seconds. The same carry checks account for the one failure and one error. There were 12 skipped checks. The new batch tests passed.
- This cycle produced source receipts. Refer to [Cycle 003](#cycle-003--contact-and-timing--partial) for geometry, Blender, GLB, Chromium and recordings. Side and front Pushup and rear Jumping Jacks views are available under `outputs/motion-clips/d23-views-04/`. Human movement, artwork, safety and public-use review remain pending for both diagnostic profiles. Storage remained above 24 GiB on C:.

The highest-impact movement work remains the Pushup wrist line and toe loading under the four existing contact patches. Jumping Jacks needs a compatible licensed source with a natural reset before another target fit.

## Cycle 005 · Held-out Jog

**PARTIAL.** The [unloaded stride audit](../../../studio/motion_clip_gait.py) works. The CC0 Jog fails on both the original and the MPFB skin. Keep it **BLOCKED**, research-only and single-play. No third Generate entry. The branch `codex/astra63-motion-continuation-20261214-235506`, its origin tracking ref and [open draft PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7) matched `248e52b57429e3e3269b46412c1b2d3505ba3496` during review. The PR was unmerged. The guarded runner owns subsequent checkpoints.

### Why this take

The [earlier screen](ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-6--third-source-screen-and-elbow-transfer) found no third eligible source. The strafe never brings the feet together as required for slow sideways walking. The reference index has no exact Jog packet. The existing `motion/cc0/jog` is a holdout for unloaded gait mechanics only. At each ankle's greatest forward lead the opposite wrist leads on both skins. The MPFB knees range from 0.30° to 129.38° left and 0.30° to 126.31° right. These observations support testing alternating flight and stance. They do not establish technique, a prescribed pace or a loaded carry. There is no equipment.

The old `c2-transfer/jog-control` surface fit introduced 542 new failing edges. The [shared exporter](../../../studio/motion_clip_holdout.py) reproduced the **unfitted** 5,908,784-byte control twice. Mesh2Motion base action 30 has 66 joints, 7,391 vertices, 198 channels and 28 intervals at 24 Hz. The 192 Hz bake has 225 poses. The 22-channel MPFB 2.0.16 output retains all 163 joints, 70,325 vertices, six vertex attributes, topology and inverse binds. Peak direction error is 0.000001722. The study records 57 tool hashes and the notices.

| Input or output | SHA-256 |
| --- | --- |
| `human-base-animations.glb` | `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c` |
| CC0-1.0 motion notice | `52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f` |
| Jog action | `2d712bef7608b2d104072ea28b6cad02880af1b0b27111b139170f341f98df9c` |
| Normalized take | `7ff591c4bfdcb5ce1f4e99a9297400830c14f837ea080692dd1289ff41e209b0` |
| Bake | `3ae21aaceb5234f0664c21771455181a9b517f8e7d152bf50f1237da2782e3ca` |
| MPFB parent | `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da` |
| Isolated `original.glb` | `9bc3cad62495e2b8c9a2d8201800e47d02077e00a57104300e7a9c1165e8cbbc` |
| `diagnostic.glb` | `5fd77b81037c6cff42fe6cc893063269250023bf7ebd03a8708d5e5889f4bb10` |
| `study.json` | `24d91bfb43bd293356a1b3096350c3f74652e263e0ccdc95102460f654a3af11` |

### Where support fails

The existing sole patches, whole-stance and individual vertex traces run independently by side against a stationary floor. The gait test requires one encounter per foot separated by flight. A foot below the band fails support and keeps its drift anchor until clear. The [nine controls](../../../tests/test_motion_clip_gait.py) include a real between-key contact and synthetic side swaps, roll, penetration, slip and altered receipts.

| Measurement | Original | Direct MPFB |
| --- | ---: | ---: |
| First left brush, inclusive ticks at 3,072 Hz | 219–223 | 220–222 |
| Main left and right windows | 268–645 and 1966–2437 | 268–645 and 1966–2437 |
| Peak penetration L/R, mm | 15.202 / 15.253 | 15.406 / 15.458 |
| Peak slip of an in-band vertex L/R, mm | 90.974 / 90.974 | 105.604 / 104.355 |
| Whole-stance drift L/R, mm | 583.200 / 721.693 | 611.633 / 762.713 |
| Minimum unavoidable drift at constant velocity L/R, mm | ≥3.270 / ≥7.079 | ≥3.782 / ≥5.699 |
| Indexed wrap gap, mm | 5.294 | 5.304 |
| Failed full-body strain samples | 487/487 | 487/487 |

Both skins show left, left, right. The first brush falls between 24 Hz keys. Across 3,585 ticks, left clearance differs at 219 and 223, right penetration at 2048. All eight shared fractional comparisons disagree. Other body contacts were absent at all 487 full poses per skin. MPFB edge ratios reach 0.03473 and 8.04917 with up to 33 triangles below one tenth of rest area. The contact limit remains 1 mm and the wrap limit 0.010 mm.

A constant horizontal root velocity cancels from `n*d(i) - i*d(n)` for the entry vertex's displacement at elapsed ticks `i` and `n`. Dividing its norm by `n+i` bounds the worse residual from below. MPFB vertices 20583 and 27934 exceed the limit at tick triples 268/423/645 and 1966/2048/2437. A separate two-vertex bound for time-varying translation is inconclusive at 0.472 and 0.610 mm. No correction was applied.

A fixed upward shift needs at least 14.253 mm on the original and 14.458 mm on MPFB to stay above the lower band edge. Even one tick of the brush requires a shift of at most 0.01864 and 0.00310 mm respectively. At most 50 of 378 left and 50 of 472 right ticks could remain in band on either skin. Raising the root would change the support timing.

### Independent readers and pictures

All run paths below start at `outputs/motion-clips/` and end in `jog-control/`. The original is under `d23-gait-source-05`, the export and study under `d23-gait-final-05` and the paired [Blender reader](../../../studio/motion_clip_sampled.py) results under `d23-gait-source-05` and `d23-gait-mpfb-05`.

- **glTF PASS.** Khronos 2.0.0-dev.3.10 found zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning per GLB. The isolated original retains the pack binary and reaches the validator's message cap on informational entries.
- **Stock Blender FAIL.** Blender 4.5.11 LTS `4db51e9d1e1e` missed 79/171 original and 282/1,347 MPFB probes at 10 µm. Direct sampler playback missed zero on each. The earlier identical GLB with 46 extra event probes per skin had 114/217 and 282/1,393 stock misses, peak skin error 2,569.846 and 37.067 µm. Direct sampling peaked at 1.494 and 2.221 µm. The compact MPFB check passed 56/56. Keep the dense stock failure binding.
- **Browser PARTIAL.** The local Playwright 1.58.2 harness used the Studio MPFB viewer and the same loader and camera code for the isolated original. In `d23-gait-media-05` the D3D11 first 320 px video frame differed from its still by one channel level at pixel (177, 110). The exact check rejected it. In `d23-gait-media-06` Chromium 145.0.7632.6 with SwiftShader and Three r170 passed 56 times per skin at each of 320 and 960 px, 224 comparisons total. Peak skin error was 0.757 µm original and 0.586 µm MPFB.
- **Local readback PASS.** `d23-gait-media-06/jog-control/readback.json` binds 184 stills, the GLBs and independently reopened H.264 films and PNG posters. Both films have 28 distinct frames at 24 fps. Minimum decoded PSNR was 54.04 dB at 960 and 49.29 dB at 320 with FFmpeg `1a02412170`. The 117-member `diagnostic.zip` is 16,457,626 bytes, SHA-256 `c9d80c53ccda0e66051ff81739cfbd19d3d4649bd39ca44faaa24402d61b6804`. Companion `captures.zip` is 26,579,984 bytes with 149 members. All members reopened byte-exactly. These local archives confer no Studio recipe or consumer eligibility.

Compare `capture/mpfb-side-left-320.png`, `capture/mpfb-front-brush-320.png`, `capture/mpfb-rear-flight-320.png`, `capture/mpfb-left-foot-leftdip-960.png` and `capture/mpfb-right-right-960.png` in the software run with their `source-` counterparts. Look for the long airborne extension, pointed toe through the floor and open MPFB fingers where the original fists are closed. Human movement, appearance, safety and public-use review remain pending.

Stratifying the native results by actual accessor times explains why a coarse check can pass. All original and MPFB keys and midpoints passed. On the original, 45/56 quarter-interval probes and 34/56 near-key probes failed. On MPFB, all 448 quarter-interval probes passed and 282/448 near-key probes failed. Each near-key probe is 0.000099 of a 24 fps frame, or 4.125 µs, from a key. Preserve those probes when testing a stock interpolation fix.

### Cycle 005 command record

These are the original run IDs. The builders require fresh directories. Preserve the evidence on rerun. Python 3.13.7, NumPy 2.3.5 and Node 22.19.0 were used. The local comparison harnesses live in ignored `work/overnight/motion-scale-20261223/c05` and are specific to this evidence set. Only the read-only checks should target these existing runs.

```powershell
python -X utf8 reference-library/tools/lookup.py --variation slow-sideways-walk
python -X utf8 reference-library/tools/lookup.py --variation jog
python -X utf8 reference-library/tools/lookup.py --name jog
python -X utf8 reference-library/tools/lookup.py --name run
python -B studio/motion_clip_gait.py d23-gait-05
python -B studio/motion_clip_gait.py d23-gait-final-05
node studio/validate_gltf.mjs outputs/motion-clips/d23-gait-final-05/jog-control/diagnostic.glb
python -B studio/motion_clip_sampled.py d23-gait-source-05 jog-control
node studio/validate_gltf.mjs outputs/motion-clips/d23-gait-source-05/jog-control/original.glb
python -B studio/motion_clip_sampled.py d23-gait-mpfb-05 jog-control --review d23-gait-final-05 --sha256 5fd77b81037c6cff42fe6cc893063269250023bf7ebd03a8708d5e5889f4bb10
```

The Jog variation lookup exited 2 for an unknown ID. Both gait builds and both sampled comparisons exited 2 as blocked diagnostics. The following regression runs overlap. Source gate passed 197 Python and 102 Node tests, the focused run passed 90, the full Node run passed 133 and the last focused run passed 32. Discovery began with six of the eventual nine gait tests. All nine passed in both final focused runs. Discovery ran 1,057 tests in 937.695 seconds with one failure, one error and no skips. The carry readiness and live delivery checks reproduce Cycle 004.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:PYTHONDONTWRITEBYTECODE='1'
python -S tests/source_gate.py
python -B -m unittest -v tests.test_motion_clip_gait tests.test_motion_clip_sampler tests.test_motion_clips tests.test_motion_clip_screen tests.test_motion_clip_events tests.test_motion_clip_excursion tests.test_add_exercise tests.test_add_exercise_batch
node --test 'tests/*.test.mjs'
$env:FMS_CURL_REVIEW_ZIP=(Resolve-Path -LiteralPath outputs/hand-capabilities/curl-path-evening-013-review/review.zip).Path
$env:FMS_CURL_REVIEW_SHA256='5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python -m unittest discover -s tests -v
python -B -m unittest -v tests.test_motion_clip_gait tests.test_exercise_research tests.test_fns_crosswalk tests.test_consumer_authoring tests.test_exercise_variations.VariationContractTests.test_prepared_carry_and_squat_archives_match_browser_byte_spans
```

Local evidence commands included the following. The extended native comparison used `d23-gait-05`. The compact check and captures used the final study. `native.py` exited 2, `capture.mjs` exited 1 and the software repeat and both media checks exited 0.

```powershell
$c='work/overnight/motion-scale-20261223/c05'
$env:PYTHONPATH='studio;pipeline'
python -B "$c/pilot.py"
python -B "$c/limits.py"
python -B "$c/native.py"
python -B "$c/plan.py"
$out=(Resolve-Path -LiteralPath outputs/motion-clips/d23-gait-final-05/jog-control).Path
& work/toolchain/blender-4.5.11-windows-x64/blender.exe -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 -P studio/motion_clip_native.py -- $out
node "$c/capture.mjs" d23-gait-media-05
node "$c/capture-software.mjs" d23-gait-media-06
python -B "$c/media.py" --create
python -B "$c/media.py"
python -B "$c/contracts.py"
python -B "$c/ground.py"
python -B "$c/timing.py"
python -B "$c/review.py"
```

The saved carry ZIP `738881ed51d691662929a37608071ca59a3affe1344d9a84051fcc113c7f14e1` reopens. Live carry checks reject `studio/animation_recipe.py` because the recorded `ec5b6ada…` differs from current `da93069e…`. Rebuild and requalify that receipt independently. Low-arm and counterbalance squat checked 54 and 60 inputs. Both saved review archives passed the browser byte-span test. The research snapshot retained 139 variations, 91 families and 170 references. FNS crosswalk and authoring tests passed. No Flutter or Firebase changes.

The eight `d23-gait-*` output directories total 179,873,083 bytes including the failed hardware evidence. C: remained above 24 GiB at measured checkpoints. All six protected hashes matched. The external archive and maintenance paths were left alone. Nothing was staged, committed or pushed.

**Next stage.** Require a matched licensed reference and a take with known ground travel, alternating support, visible toe roll, hand posture and a natural reset. Screen the original before fitting MPFB. Keep stock interpolation, strain and hand articulation as separate blockers. For the existing profiles, the four-support Pushup wrist and toe work remains the closest path to movement review.

## Cycle 006 · Integration checkpoint

Local HEAD and the local origin-tracking ref both started at
`a7a51c05a87160d260c2f713824ffb7e02879501` on
`codex/astra63-motion-continuation-20261214-235506`. [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7)
was independently confirmed open, draft and unmerged at that SHA via the GitHub
connector. Changes are unstaged for the guarded runner.

The native probe now caps the body-key offset at one eighth of each interval.
With float32 keys at 0.5 s and approximately 0.500000477 s, the prior 4.125 µs
offset escaped the interval on both sides. The regression requires distinct
samples approximately 0.060 µs inside both endpoints. Authored clocks,
deformation thresholds and the strict 10 µm stock Blender gate are unchanged.

| Checked movement | Fresh integration result | Remaining defect |
| --- | --- | --- |
| Pushup | Original Blender stock and direct both 0/227 failures. MPFB stock and direct both 0/1,193 position failures. Pinned 64-member diagnostic and 115-member captures ZIPs passed portable readback. At both widths, 37 H.264 frames and the starting still decoded. Fresh Chromium matched pose hashes across widths. | The single-play MPFB target passes strain and four contacts at up to 0.007714 mm drift. Stock Blender lost four scalar keys. The 19.792 mm wrap gap prevents repeat. Wrist pinch, hand direction and narrow toe loading block movement review. |
| Jumping Jacks | Original Blender stock 114/185 failures, direct 0/185. c11 MPFB stock 420/968 failures, direct 0/968. Pinned 96-member diagnostic and 133-member captures ZIPs passed portable readback. At both widths, 30 H.264 frames and the starting still decoded. Fresh Chromium matched pose hashes across widths. | The checked c11 MPFB target fails contact, strain and repeat. The signed event comparison finds 8/14 fractional clearance disagreements, 6.790/6.769 mm stance slip and a 58.529 mm seam. Screening found no directly closing two-flight replacement among the 161 readable takes. Newer private ankle derivatives have separate strain evidence. |
| Jog research control | Original Blender stock 79/171, MPFB stock 282/1,347. Direct 0/171 and 0/1,347. Pinned 117-member diagnostic and 149-member captures ZIPs passed archive readback. At both widths, 28 H.264 frames and posters decoded. 320/960 Chromium evidence is from Cycle 005. | Extra left brush, 105.604 mm MPFB material slip, 15.458 mm floor penetration, 5.304 mm seam and 487/487 sampled strain failures. It remains an unfitted holdout without a matching exercise packet. |
| Air squat | Both live input sets checked, 54 low-arm and 60 counterbalance. Existing squat and carry archives passed the saved browser byte-span contract. | The archived squat review still requires human evaluation of the hip and knee at depth. |
| Two-dumbbell carry | Pinned portable ZIP reopened. Live readiness and delivery still fail because the saved recipe tool digest starts `ec5b6ada` and the live digest starts `da93069e`. | Rebuild and independently qualify the live receipt. The loaded grip, gait and knee/hip findings remain open. |
| Standing single-arm curl | Eleven tests passed against the pinned review ZIP. They verified the package veto, the embedded GLB clock and the browser member spans. | Peak elbow contour remains blocked in the archived study. Current local source match and a new capture remain unverified. |

Pushup and Jumping Jacks are Mesh2Motion CC0 add-on actions 50 and 40 from
`a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95`.
Jog is CC0 base action 30 with normalized digest
`7ff591c4bfdcb5ce1f4e99a9297400830c14f837ea080692dd1289ff41e209b0`.
The Jumping Jacks full live verifier remeasured 6.790/6.769 mm drift and
58.529 mm seam, then rejected the saved loose recipe. Nine saved tool hashes
differ, including the build, geometry, viewer and recipe readers. The pinned ZIP
still passes portable readback. The Pushup full live verifier passed integrity
with diagnostic exit 2.

The three fresh original GLBs passed Khronos validation with zero errors and one
`NODE_SKINNED_MESH_NON_ROOT` warning each. The previous Jog live-replay tool pin
correctly rejects the updated sampler. Its sealed artifacts were checked
independently using their original ZIP pins and remain historical evidence.

Fresh Chromium 145.0.7632.6 and Three r170 sampled three phases per skin at 320
and 960 px. The new [Pushup](../../../outputs/motion-clips/d23-c06-views-01/push-up/views.json)
and [Jumping Jacks](../../../outputs/motion-clips/d23-c06-views-01/jumping-jack/views.json)
receipts bind 60 and 48 captures. Compare
[Pushup side entry](../../../outputs/motion-clips/d23-c06-views-01/push-up/mpfb-side-entry-960.png),
[front bottom](../../../outputs/motion-clips/d23-c06-views-01/push-up/mpfb-front-bottom-320.png)
and [rear bottom](../../../outputs/motion-clips/d23-c06-views-01/push-up/mpfb-rear-bottom-960.png).
For Jumping Jacks compare
[side airborne](../../../outputs/motion-clips/d23-c06-views-01/jumping-jack/mpfb-side-air-960.png),
[front narrow](../../../outputs/motion-clips/d23-c06-views-01/jumping-jack/mpfb-front-narrow-320.png)
and [rear return](../../../outputs/motion-clips/d23-c06-views-01/jumping-jack/mpfb-rear-return-960.png).
Jog side, front and rear paths are listed under Cycle 005.
The [Pushup left wrist](../../../outputs/motion-clips/d23-c06-views-01/push-up/mpfb-left-leftfold-960.png)
retains a sharp crease. The [Jog left toe](../../../outputs/motion-clips/d23-gait-media-06/jog-control/capture/mpfb-left-foot-leftdip-960.png)
visibly cuts through the floor.

Source gate passed 197 Python and 102 Node checks. The focused suite passed 56
including the crowded-key regression, source and contact tests, saved archive
contracts, research and FNS authoring. The full Node suite passed 133.
Full Python discovery started before the probe edit and ran 1,060 tests in
794.255 s, with 1 failure, 1 error and 12 skips. The two live carry tests
failed on the existing fingerprint mismatch. The 12 curl skips passed when
rerun with the pinned ZIP. The post-edit focused suite includes the new regression.
The research index remains 139 variations in 91 families. No Generate rows
changed. High-bar squat remains planned.

The highest-impact next movement work is an independently reviewed Pushup wrist
and toe-loading correction under the same four-support constraint. Preserve the
source path and rerun indexed strain, boundary and stock scalar-key checks before
considering additional families. Keep Jumping Jacks and Jog blocked pending
compatible source/contact and deformation proof. Movement, artwork, safety and
public-use approval remain pending.

### Replay commands

```powershell
$c = 'work/overnight/motion-scale-20261223'
python -S tests/source_gate.py
python -m unittest discover -s tests -v
python -B -m unittest -v tests.test_motion_clip_sampler tests.test_motion_clip_events tests.test_motion_clip_gait tests.test_motion_source_parity tests.test_exercise_research tests.test_fns_crosswalk tests.test_consumer_authoring tests.test_exercise_variations.VariationContractTests.test_prepared_carry_and_squat_archives_match_browser_byte_spans
node --test 'tests/*.test.mjs'
foreach ($name in 'push-up','jumping-jack','jog-control') {
    python -B studio/motion_clip_sampled.py d23-c06-native-01 $name
    node studio/validate_gltf.mjs "outputs/motion-clips/d23-c06-native-01/$name/original.glb"
}
python -B studio/motion_clip_sampled.py d23-c06-native-mpfb-01 jog-control --review d23-gait-final-05 --sha256 5fd77b81037c6cff42fe6cc893063269250023bf7ebd03a8708d5e5889f4bb10
python -B studio/motion_clip_review.py verify d23-path-04 push-up --sha256 2a80115a567f26149908fe6dcdef540eb1f30ffbeeb9885d58ef97703d386b4f
python -B studio/motion_clip_review.py verify c11-direct-01 jumping-jack --sha256 a9f8a22b85755c31ca49ae05c06c803caba0ecef81f016df33fd42a65b250dd2
$env:PYTHONPATH = (Resolve-Path studio).Path
python -B "$c/c06-native-push.py"
python -B "$c/c06-native-jump.py"
node "$c/c06-views.mjs"
python -B "$c/c06-archive-readback.py"
python -B "$c/c05/contracts.py"
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip').Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python -B -m unittest -v tests.test_curl_review.SealedCurlArchiveTests
python -B -m unittest -v tests.test_exercise_review_check.ReviewBatchTests.test_relabelled_curl_cannot_open_as_squat_even_with_a_matching_new_digest
```

The commands that create a native or browser receipt require a fresh output run
name on replay. Original and MPFB native position records are under
`outputs/motion-clips/d23-c06-native-01/` and `d23-c06-native-mpfb-01/`.
The local `c06-*.log` files preserve command outcomes.

At 06:29:22 MST the three fresh output directories retained 25080142 bytes. Cycle logs and local helpers total 318215 bytes. C: had 45463322624 bytes free. All six protected hashes matched, and the Git index was clean. The cycle launched no Git writes or release actions.

## Cycle 007 · Shared wrist correction and Blender timeline · PARTIAL

Local HEAD, origin tracking ref and open, unmerged [draft PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7)
were `820a2933f1a7e5ce32c5f9e5abffe32bbcee94a2` on
`codex/astra63-motion-continuation-20261214-235506`. The following work is
unstaged for the guarded runner. All three takes remain **BLOCKED**.

### What changed on the mesh

The original CC0 pack, notice and MPFB 2.0.16 bind pins in [Inputs](#inputs)
apply here. This cycle uses add-on indices 40 and 50 and base index 80.
Reconstructing the rest surface from the inverse binds gave maximum
discrepancies of 1.041 µm on MPFB, 0.597 µm on the add-on and 0.545 µm on
the base. Static wrist weight transfer shortened some edges to 0.405×.
The [shared correction](../../../studio/motion_clip_wrist.py) instead
uses the relative hand and lower-arm rotation, resolved along the
inverse-bind palm axes. The fit uses 31 Jump and 38 Pushup poses. Walk's
own wrist weights were held out. No action name, timestamp or camera
enters the driver.

The frozen field SHA-256 is `53f5e21f3e03ea2709da414e9ac6405b96b5beddb916a6f7618ada055f5e073b`.
The exact parent and output pins live in `PARENTS`, `EXPORTS` and each
`d23-wrist-07/<key>/study.json` under `outputs/motion-clips/`.
All three GLB documents and binary buffers reproduced exactly. Each preserved
its parent buffers, 163-joint animation, bind, skin weights, triangles,
original corrective values and clock. Six sparse position and normal fields
affect 1,478 indexed wrist rows, including coincident seam copies.

| Take and parent | Wrist samples | Worst adjacent face angle | Whole-body failed poses, before and after | Max displacement |
| --- | ---: | ---: | ---: | ---: |
| Jumping Jacks · `f20-20261216` | 2,571 | 46.173° → 44.223° | 0/498 | 0.576 mm |
| Pushup · `d23-path-04` | 1,058 | 128.881° → 43.139° | 0/602 | 3.191 mm |
| Walk · `c9-transfer-01` | 1,134 | 30.204° → 29.928° | 641/641 | 0.251 mm |

The Jump parent already cleared the old strain grid. The new result is
local to the wrists. Among 3,463 adjoining triangle pairs, Pushup observations
over 90° fell from 11,745 to zero. No local strain or collapse was introduced.
Exported wrist displacement differed from continuous evaluation by at most
0.200 µm. An independent decoder checked 178,215 edges and 105,776 faces
at 517/622/661 poses including extra times. Changed joint heads and movement
outside the patch both measured zero. At 71/86/92 poses the wrist faces
introduced no proper crossings against the rest of the body. Other body
regions still fail on Walk.

### Native playback and cause

[The comparison](../../../studio/motion_clip_sampled.py) retains stock
results before running the [timeline adapter](../../../studio/motion_clip_sampler.py).
Blender 4.5.11 LTS build `4db51e9d1e1e` evaluated every indexed vertex and
joint head. The same strict limit of **less than 10 µm** applies to each.
Tests include actual accessor seconds, fractional intervals, probes
0.000099 frame from keys where space permits, crowded shape knots and
reverse seeks. Direct sampling and timeline playback each missed **0/6,612**.

| GLB | Stock misses | Peak stock skin µm | Peak timeline skin / joint µm |
| --- | ---: | ---: | ---: |
| Jump original | 114/185 | 949.687 | 1.454 / 1.135 |
| Pushup original | 0/227 | 7.921 | 1.693 / 1.903 |
| Walk original | 42/245 | 20.806 | 1.236 / 1.050 |
| Jump MPFB | 420/2,245 | 40.980 | 3.218 / 2.831 |
| Pushup MPFB | 0/1,786 | 6.696 | 3.623 / 3.244 |
| Walk MPFB | 112/1,924 | 12.621 | 1.737 / 1.389 |

At the worst Jump times, replaying the stock local values reproduced the
stock skin exactly. Substituting only the quaternion arc reduced the original
error to 1.088 µm at 2971/3072 s and MPFB to 7.656 µm at 0.9583291884651184 s.
Changing only the scalar values left both peaks unchanged. For Pushup,
the stock importer omitted 1.2657254934310913 s on **each** of the four
existing and six new shape channels. In the preview the maximum scalar
error at checked seeks was 2.942 × 10⁻⁸. This separate key-loss defect still
blocks stock acceptance even when position errors pass.

The adapter works in a fresh Blender process and leaves the stock import
gate intact. The final decoder was checked again at 98 probes on all six
files. Each preview rejected a wrong receipt digest and responded to
frame changes. Another 16 probes per unchanged MPFB parent also passed
through the adapter. Preview tests were headless. A saved .blend cannot
restore the in-memory handler on its own.

### Contact, images and release boundary

- Pushup kept 14 palm faces and 26 toe faces per side over 9,473 samples at 6,144 Hz. Peak material drift was 0.00771336 mm and maximum patch gap was 0.10131232 mm. The wrist still shows a crease. Toe loading, trunk anatomy and the 19.792 mm seam need review. Keep the take single-play.
- Jump retained two flights on the 3,072 Hz contact grid. The full stance check at 384 Hz still failed 26 times per side. Slip reached 6.790/6.769 mm. The 58.529 mm wrap gap remains. No retiming, endpoint blending or foot threshold change was applied.
- Chromium 145.0.7632.6, Three r170 and Playwright 1.58.2 matched indexed samples across 320/960 at 14/15/14 times per width. Original and MPFB peak errors were at most 0.665 and 0.499 µm respectively. The original runs used the isolated source actions in a local WebGL harness. MPFB used the Studio viewer. The six GLBs passed glTF Validator 2.0.0-dev.3.10 with zero errors and one inherited `NODE_SKINNED_MESH_NON_ROOT` warning each.
- Start with `d23-wrist-web-07/push-up/capture/mpfb-left-fold-960.png` against `d23-c06-views-01/push-up/mpfb-left-leftfold-960.png` at 179/192 s. Inspect `mpfb-side-start-320.png` and `mpfb-rear-extreme-320.png` in the new Pushup folder. Jump comparison views are `d23-wrist-web-07/jumping-jack/capture/mpfb-front-start-320.png` and `mpfb-rear-fold-320.png`. Original views are under `d23-original-web-07/<key>/`. The inspected six-frame Pushup reference lacks a matched wrist close-up. Jump had no locally inspected reference footage and the wide overhead endpoints conflict with a narrow reset.
- No new Generate entry, MP4, poster, consumer ZIP or Flutter work. The two existing Generate entries, saved carry and squat review checks and 139 researched variations across 91 families remain separate. Human movement, anatomy, artwork, safety and public-use decisions are pending.

### Commands and receipts

Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0 and Node 22.19.0. Run names
below identify the recorded evidence. Use fresh names for any new writes.
The wrist and timeline commands return diagnostic **2** with receipts.
Use `browser --verify-only` for a read-only recheck of existing captures.

```powershell
$c = 'work/overnight/motion-scale-20261223/c07'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip').Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python -S tests/source_gate.py
node --check studio/motion_clip_dense.mjs
node --test 'tests/*.test.mjs'
python -m unittest discover -s tests -v
python -B -m unittest -v tests.test_motion_clip_wrist tests.test_motion_clip_sampler tests.test_motion_clip_playback tests.test_motion_clip_gait tests.test_motion_clip_planted tests.test_motion_clip_wrist_fit tests.test_exercise_research tests.test_fns_crosswalk tests.test_consumer_authoring tests.test_exercise_variations.VariationContractTests.test_prepared_carry_and_squat_archives_match_browser_byte_spans tests.test_motion_clip_crease tests.test_motion_clip_flank tests.test_motion_clip_corrective tests.test_motion_clip_ankle tests.test_motion_clip_leg tests.test_motion_clip_intersections tests.test_motion_clip_surface tests.test_motion_clip_knee tests.test_motion_clip_landing tests.test_motion_clip_forearm tests.test_motion_clip_distal_fit tests.test_motion_clip_events

$env:PYTHONPATH = 'studio;pipeline'
$parents = @{'jumping-jack'='f20-20261216'; 'push-up'='d23-path-04'; 'walk-control'='c9-transfer-01'}
$exports = @{
    'jumping-jack'='7657623e1ad0888fd0c42aef8d6386043ee392c8556163b2329c7cc1df7ab808'
    'push-up'='73fe4f8aab700213f811168ad3e7d2a59e5d27d87370bfea24f113384a9de4de'
    'walk-control'='58d6953fc7edcae64a9ad48490b7ff67c807c29a023f4171a57fc89469cc26a5'
}
python -B studio/motion_clip_wrist.py calibrate d23-wrist-fit-07 --jump f20-20261216 --push d23-path-04
foreach ($key in @('push-up','jumping-jack','walk-control')) {
    $pin = $exports[$key]
    python -B studio/motion_clip_wrist.py export d23-wrist-07 $key --parent $parents[$key] --field d23-wrist-fit-07
    node studio/validate_gltf.mjs "outputs/motion-clips/d23-wrist-07/$key/diagnostic.glb"
    python -B studio/motion_clip_wrist.py audit d23-wrist-audit-07 $key --parent $parents[$key] --study d23-wrist-07
    python -B studio/motion_clip_sampled.py d23-timeline-source-07 $key --timeline
    node studio/validate_gltf.mjs "outputs/motion-clips/d23-timeline-source-07/$key/original.glb"
    python -B studio/motion_clip_sampled.py d23-timeline-mpfb-07 $key --review d23-wrist-07 --sha256 $pin --timeline
    python -B "$c/whole.py" $key
    python -B "$c/cross2.py" $key
}
python -B "$c/contacts.py"
python -B "$c/web.py" d23-wrist-web-07 push-up jumping-jack walk-control
node "$c/source-web.mjs"
python -B "$c/check-source.py"
foreach ($key in $parents.Keys) {
    python -B studio/motion_clip_wrist.py browser d23-wrist-web-07 $key --study d23-wrist-07 --verify-only
}
python -B studio/motion_clip_wrist.py browser d23-wrist-cli-07 push-up --study d23-wrist-07
python -B "$c/repro.py"
node "$c/validate-all.mjs"
python -B "$c/../c05/contracts.py"
$blender = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
foreach ($script in @('recheck','verify-native','causes')) {
    & $blender -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 -P "$c/$script.py" --
}
$folder = (Resolve-Path 'outputs/motion-clips/d23-timeline-mpfb-07/push-up').Path
$pin = (Get-FileHash -Algorithm SHA256 -LiteralPath "$folder/sampled.json").Hash.ToLowerInvariant()
& $blender -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 -P studio/motion_clip_sampled.py -- $folder $pin --preview
```

The scripts under `$c` are local measurement aids. The repository browser
command can create new captures without those aids. Its Pushup rerun
matched the earlier input, position file and 960-pixel left wrist PNG
byte for byte. The earlier primary browser capture used an independent decoder.
The original GLBs exceeded the standard validator's 1,000-message cap.
The local validation rerun retained counts for every message with no
truncation on any of the six files. See `c07/validate-all.log`.

**PASS** for the source gate (197 Python and 102 Node), Node suite (133),
focused tests (178), saved archives and the two squat input sets. **PARTIAL**
for earlier discovery during development (1,068 tests, one error, one
failure, no skips). Both failures were in `VariationContractTests`.
`test_current_carry_needs_the_loose_exports_but_portable_review_does_not`
encountered the existing `studio/animation_recipe.py` fingerprint mismatch.
`test_changed_carry_tool_cannot_reissue_its_own_input_hash` expected a
checked builder where live validation returned unavailable. The stored
fingerprint starts with `ec5b6ada`, the current file with `da93069e`.
No reissue or change to that control.

The eight fresh output directories total 119,393,571 bytes. At 07:10:52
MST, local `c07` scripts and receipts totaled 3,961,675 bytes and C had
45,451,571,200 bytes free. All six protected hashes matched. The Git
index was empty. No archival drive access or publication.

**Next stage.** Keep native stock and adapted results separate. Test a
stock importer correction against the same rotation times and missing
scalar knot. Before expanding the catalog, obtain a licensed Jump take
with a repeatable stance and matching endpoints. Repeat the complete slip,
knee and seam checks. Compare the remaining Pushup wrist contour and
trunk with matched views while keeping all four support patches fixed.

## Focused preflight follow-up · PASS for source checks

Local HEAD and open, unmerged [draft PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7) were at `4ea89daef605994be909b874b798d6664e7676ec` on `codex/astra63-motion-continuation-20261214-235506`. The edits are unstaged for the guarded runner.

Add Exercise now refuses a missing contact policy or surface list before source lookup. Pack and rights notice errors identify the affected input. A missing or ambiguous action identifies the exact variation and clip. Single preparation reports failure with exit 1. Failed preflight writes no receipt. A small scalar-track fixture preserves the Pushup witness at 1.2657254934310913 s, checks a quarter interval and refuses an incomplete sample array.

- `python -B -m unittest -v tests.test_add_exercise tests.test_add_exercise_batch tests.test_motion_clip_sampler tests.test_motion_source_parity` passed 42 tests. `python -S tests/source_gate.py` passed 197 Python and 102 Node tests. `node --test 'tests/*.test.mjs'` passed 133 tests.
- `python -B studio/add_exercise.py prepare-batch d23-authoring-proof-04 push-up jumping-jack` reused both exact receipts. Pack actions 50 and 40 retained their normalized SHA-256 values and both recipes report `validated_export: false` and `public_ready: false`. [Run log](../../../work/overnight/motion-scale-20261223/sol-reuse.log).
- Cycle 007 supplies the Blender and browser evidence. No new media or motion measurements were generated by this follow-up. Jump [side](../../../outputs/motion-clips/d23-original-web-07/jumping-jack/source-side-extreme-320.png), [front](../../../outputs/motion-clips/d23-original-web-07/jumping-jack/source-front-start-320.png) and [rear](../../../outputs/motion-clips/d23-original-web-07/jumping-jack/source-rear-finish-320.png). [Pushup wrist](../../../outputs/motion-clips/d23-wrist-web-07/push-up/capture/mpfb-left-fold-960.png).

The next shared motion milestone is strict stock Blender fidelity at the recorded quaternion and scalar witnesses. Jump still needs a licensed naturally closing take and strict stance and landing verification. Pushup remains single-play pending matched wrist and trunk evidence with all four support patches. Movement, anatomy, artwork, safety and public-use review remain pending. [Live ledger](../../../work/overnight/motion-scale-20261223/LIVE-LEDGER.md).

Full Python discovery with the pinned curl archive ran 1,075 tests in 525.033 s. Exit 1, one failure and one error, both the carry controls described in Cycle 007. Zero skips. The five follow-up logs total 291,428 bytes. At 07:25 MST, C had 45,459,202,048 bytes free and all six protected hashes matched. [Full discovery log](../../../work/overnight/motion-scale-20261223/sol-discovery.log).

## Cycle 009 · Landing order and planted support

**PARTIAL · December 23, 2026, Phoenix.** On `codex/astra63-motion-continuation-20261214-235506`, HEAD and open draft [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7) were both at `205305a78fffb30b181cb374266d919ccfc2aa1c` during these checks. This cycle is unstaged. The guarded runner owns any later commit and push. No new Generate action, consumer delivery, loop, movement approval or publication.

### Which foot region contacts the floor

[Jumping Jacks](../../../studio/motion_clip_touchdown.py) now has a private single-play study built from the shaped `d23-wrist-07` GLB. The narrow landing used to arrive on the heel and the final landing on the forefoot. Both feet now follow the measured regional minima of the original take. The first takeoff uses the toe region, the narrow landing the forefoot, the second takeoff the heel and the final landing the heel. These are geometric regions. The evidence cannot establish pressure or technique.

The input pins are the [Cycle 001 inputs](#inputs), Mesh2Motion add-on 40 and 50 and base 80 for the held-out Walk. [The input log](../../../work/overnight/motion-scale-20261223/c09/inputs.log) records CC0 source, notice, action, normalization and MPFB hashes. Both exact reference packets were retrieved again. The Jump packet calls for a narrow reset and lacks a local video. This take starts wide and overhead. The six cached Pushup frames are oblique and lack a matched wrist close-up.

The solver fits scaled heel–forefoot heights and compensates for complete triangle support, then refines pitch against the per-side crossing after float32 packing. The largest left/right foot rotations were 0.9702° and 1.2069°, below the 2° cap. Shared root displacement reached 2.349 mm. Only two foot rotations, root translation and the ten existing ankle shape columns changed. Both endpoint surfaces, 242 body keys, 1,093 shape times, 163 joints, bind, skin weights and topology were retained. [Rebuild](../../../work/overnight/motion-scale-20261223/c09/replay.log) reproduced the GLB, study and source. Diagnostic GLB SHA-256 `f8f5030c536e83e97dc3a86d9ce60291fc7c4fdfa5c9dbca89941665a7d82d38`. Study SHA-256 `6303091eee1c7a66b08751a98d01a76c976b2f39cb2df718e47ae47a06315166`.

| Test | Shaped parent | Reopened study |
| --- | --- | --- |
| Wrong clearance states in the 14 frozen interior probes | 8 | 0 |
| Wrong signed states in those probes | 10 | 2, source left sole below the floor band |
| Middle landing excursion L/R, mm | 0.004773 / 0.004737 | 0.024021 / 0.022023 |
| Last landing excursion L/R, mm | 0.057721 / 0.058302 | 0.248437 / 0.194075 |
| Peak rolling material drift L/R, mm | 0.734017 / 0.733236 | 0.734017 / 0.733236 |
| Whole-stance drift L/R, mm | 6.790 / 6.769 | 6.790 / 6.769, **FAIL** |
| Full-surface wrap error, mm | 58.528817 | 58.528817, **FAIL** |
| Whole-body strain failures | 0 of 539 | 0 of 539 |

[Reopened contact receipt](../../../outputs/motion-clips/d23-contact-audit-09/jumping-jack/contacts.json) · [Parent probes](../../../work/overnight/motion-scale-20261223/c09/d23-wrist-07-fresh.json) · [Study probes](../../../work/overnight/motion-scale-20261223/c09/d23-contact-09-fresh.json) · [Independent contact](../../../work/overnight/motion-scale-20261223/c09/jumping-jack-fixed.json)

Across 3,841 ticks at 3,072 Hz, bilateral flight spans 786–2287 and 2308–3812. Both soles have complete supporting triangles at 0–784, 2299–2305 and 3814–3840. The eight clearance brackets agree after sixteen bisections per tick. Fresh intervals show 0/6 clearance differences. At ticks 531 and 3823 the source left sole crosses below −1 mm while MPFB stays in band. The source right sole reaches −7.634 mm elsewhere. Preserve those signed differences. This method bounds sign changes and cannot exclude every tangency within a tick.

The 1 mm whole-stance gate still fails at samples 73–98 at 384 Hz on **both** feet. At tick 784 the original low witnesses 52445 and 32393 have risen about 74.862 mm. A common translation cannot bring both the heel and toe within tolerance on this roll. The left/right lower bounds are 2.765/2.755 mm. Keep the separate rolling result and the conservative rejection. [Regional probes and bounds](../../../work/overnight/motion-scale-20261223/c09/quick.log)

[Whole-body replay](../../../work/overnight/motion-scale-20261223/c09/whole.json) covered the original 498 poses, eight crossings, fourteen frozen probes and nineteen seeded holdouts. The 178,215 eligible edge ratios stayed within 0.521870–1.964697× and no indexed face met the collapse criterion. [Intersection replay](../../../work/overnight/motion-scale-20261223/c09/cross.json) found zero confirmed intersections on the 18,912 incident foot and ankle faces at 100 selected times. This limited check leaves earlier posterior knee findings open.

### Why both takes stay single-play

The old `rev15-registry` was refused because its `studio/motion_clips.py` hash is stale. Rebuilt the [inventory](../../../outputs/motion-clips/d23-registry-09/inventory.json) without overriding the check. Of 162 named clips, 161 normalize and base 78 still has a duplicate channel target. The [fresh screen](../../../outputs/motion-clips/d23-screen-09/screen.json) differs from `d23-screen-04` only by inventory hash. Only add-on 40 and 50 survive the respective exclusion screens. Neither permits direct repeat. Screen SHA-256 `33a5d6be7c2d2ab01670a4b6d177af7705ff395560cc605a21814b43e88a0357`.

Across [22,008 original grid cuts](../../../work/overnight/motion-scale-20261223/c09/cuts.json) retaining both flights, the smallest maximum indexed gap is 55.977774 mm at the uncut endpoints. The limit is less than 0.010 mm. There is no evidence here for stitching the start to the end or substituting an unrelated action.

### Pushup after wrist shaping

The [wrist audit](../../../studio/motion_clip_wrist.py) now reads the original planted material IDs through the [shape-aware sampler](../../../studio/motion_clip_sampled.py). At every tick the audit checks membership, nonzero projected faces, minimum height and horizontal drift from entry. The authenticated `d23-path-04` parent and `d23-wrist-07` joint tracks are identical. No additional wrist rotation or trunk adjustment was justified by the available views.

| Original support | Vertices | Complete faces | Minimum summed projection, mm² | Maximum gap / drift, mm |
| --- | ---: | ---: | ---: | ---: |
| Left palm | 32 | 14 | 112.064 | 0.101312 / 0.007713 |
| Right palm | 30 | 14 | 112.063 | 0.100993 / 0.007703 |
| Left toes | 40 | 26 | 75.902 | 0.099942 / 0.000609 |
| Right toes | 40 | 26 | 75.902 | 0.099937 / 0.000617 |

All 9,473 samples at 6,144 Hz preserved the four original patches against the 0.102 mm gap and 0.080 mm drift controls. The [independent decoder](../../../work/overnight/motion-scale-20261223/c09/supports.json) also matched the pre-shaping supporting positions exactly. [Wrist and support receipt](../../../outputs/motion-clips/d23-contact-audit-09/push-up/audit.json) shows no new local strain events over 1,058 probes. The earlier wrist field reduced the peak adjacent face angle from 128.881° to 43.139°. The visible inner wrist crease still warrants review.

[Posture replay](../../../work/overnight/motion-scale-20261223/c09/posture.json) measured 593 times. During the first 1/24 s the source is still and the shaped skin moves at most 0.000078 mm. Peak elbow angle error was 0.000605° and hip height relative to the shoulder–ankle line differed by at most 0.000050 mm. Wrist bend and hand direction still differ by 6.491° and 7.941°. Source and MPFB seam errors remain 21.026440 and 19.792173 mm. Joint agreement and a small toe footprint cannot establish realistic loading, entry or trunk anatomy.

### Runtime evidence

glTF Validator 2.0.0-dev.3.10 returned zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning. Blender 4.5.11 LTS build `4db51e9d1e1e` ran three separate paths against the indexed reader at 24 fps. Each indexed skin and joint maximum must be below 10 µm.

| Take | Stock misses / samples | Peak stock skin, µm | Direct / timeline misses |
| --- | ---: | ---: | ---: |
| Jump CC0 | 114 / 185 | 949.687 | 0 / 0 |
| Pushup CC0 | 0 / 227 | 7.921 | 0 / 0 |
| Walk CC0 | 42 / 245 | 20.806 | 0 / 0 |
| [Jump study](../../../outputs/motion-clips/d23-native-09/jumping-jack/sampled.json) | 420 / 2,253 | 40.980 | 0 / 0 |

Jump study direct and timeline maxima were 3.218 µm skin and 2.831 µm joint. [Twenty-five additional shaped probes per take](../../../work/overnight/motion-scale-20261223/c09/shape-recheck.json) passed both adapters. The stock Pushup importer lost ten scalar keys, even though those 25 sampled poses were within tolerance. Stock playback remains blocked.

[Chromium 145.0.7632.6 and Three r170](../../../outputs/motion-clips/d23-contact-web-09/jumping-jack/comparison.json) read 19 times for both Jump skins at 320 and 960, including near-key probes and all eight crossings. Both widths returned identical position hashes. Peak source/MPFB errors were 0.476/0.478 µm. Rechecked the saved Pushup and Walk browser measurements at both widths. Fresh captures include 48 Jump and 60 Pushup views plus 48 two-lane comparison views.

- Jump [front](../../../outputs/motion-clips/d23-contact-views-09/jumping-jack/mpfb-front-air-320.png) · [side](../../../outputs/motion-clips/d23-contact-views-09/jumping-jack/mpfb-side-narrow-320.png) · [rear](../../../outputs/motion-clips/d23-contact-views-09/jumping-jack/mpfb-rear-return-320.png) · [narrow contact](../../../outputs/motion-clips/d23-contact-views-09/jumping-jack/mpfb-right-foot-narrow-960.png) · [source](../../../outputs/motion-clips/d23-contact-views-09/jumping-jack/source-side-narrow-320.png)
- Pushup [front](../../../outputs/motion-clips/d23-contact-views-09/push-up/mpfb-front-bottom-320.png) · [side](../../../outputs/motion-clips/d23-contact-views-09/push-up/mpfb-side-entry-320.png) · [rear](../../../outputs/motion-clips/d23-contact-views-09/push-up/mpfb-rear-bottom-320.png) · [wrist](../../../outputs/motion-clips/d23-contact-views-09/push-up/mpfb-left-leftfold-960.png) · [source](../../../outputs/motion-clips/d23-contact-views-09/push-up/source-side-entry-320.png)

### Cycle 009 commands and status

Commands below identify the recorded runs. Writers require fresh destination IDs. Keep the recorded inputs and substitute fresh output names throughout a rerun. The inventory, screen, export, contact, wrist and Blender diagnostics returned **2**. The glTF and Chromium checks passed. The first attempt to screen `rev15-registry` failed closed on the stale tool pin. No existing receipt was changed.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$c='work/overnight/motion-scale-20261223/c09'
$pin='f8f5030c536e83e97dc3a86d9ce60291fc7c4fdfa5c9dbca89941665a7d82d38'
python -B reference-library/tools/lookup.py --variation jumping-jack
python -B reference-library/tools/lookup.py --variation push-up
python -B studio/motion_clips.py d23-registry-09
python -B studio/motion_clip_screen.py d23-screen-09 --inventory d23-registry-09 --inventory-sha256 e770bdb6e1db5ea6406ef000bd1f48515f3b0f6e0a76e1ac6b07a3b535d2f3e2
python -B studio/motion_clip_touchdown.py d23-contact-09 --parent d23-wrist-07 --reference c11-direct-01
node studio/validate_gltf.mjs outputs/motion-clips/d23-contact-09/jumping-jack/diagnostic.glb
python -B studio/motion_clip_touchdown.py d23-contact-audit-09 --audit d23-contact-09
python -B studio/motion_clip_wrist.py audit d23-contact-audit-09 push-up --study d23-wrist-07 --parent d23-path-04
python -B studio/motion_clip_sampled.py d23-native-09 jumping-jack --review d23-contact-09 --sha256 $pin --timeline
foreach ($key in 'jumping-jack','push-up','walk-control') {
    python -B studio/motion_clip_sampled.py d23-native-source-09 $key --timeline
}
foreach ($key in 'push-up','walk-control') {
    python -B studio/motion_clip_wrist.py browser d23-wrist-web-07 $key --study d23-wrist-07 --verify-only
}
```

[Local comparison scripts](../../../work/overnight/motion-scale-20261223/c09) and generated data stay ignored. The first `d23-touchdown-09` export and the final `d23-contact-09` export have identical GLB bytes. The quick comparison used the first export. The other comparisons used the final one. The old screen and current screen have identical clip observations.

```powershell
$env:PYTHONPATH='studio;pipeline'
python -B "$c/inputs.py"
python -B "$c/regions.py"
python -B "$c/quick.py" d23-touchdown-09 $pin
python -B "$c/independent.py" whole
python -B "$c/independent.py" cross
python -B "$c/contacts.py"
python -B "$c/fresh.py" d23-contact-09
python -B "$c/fresh.py" d23-wrist-07
python -B "$c/cuts.py"
python -B "$c/posture.py"
python -B "$c/replay.py"
python -B "$c/web.py"
node "$c/views.mjs"
& 'work/toolchain/blender-4.5.11-windows-x64/blender.exe' -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 -P (Resolve-Path "$c/recheck.py").Path
python -B work/overnight/motion-scale-20261223/c05/contracts.py
```

The Python 3.13.7 and Node v22.19.0 test runs used the pinned local curl review. The source-only and test commands ran without the helper-specific `PYTHONPATH`.

```powershell
$env:FMS_CURL_REVIEW_ZIP=(Resolve-Path 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip').Path
$env:FMS_CURL_REVIEW_SHA256='5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python -S tests/source_gate.py
node --test 'tests/*.test.mjs'
python -m unittest discover -s tests -v
python -B -m unittest -v tests.test_motion_clip_touchdown tests.test_motion_clip_wrist tests.test_motion_clip_sampler tests.test_motion_clip_planted tests.test_motion_clip_events tests.test_motion_clip_excursion tests.test_motion_clip_landing tests.test_motion_clip_toe_roll tests.test_motion_clip_gait tests.test_motion_clips tests.test_motion_source_parity tests.test_exercise_research tests.test_fns_crosswalk tests.test_consumer_authoring tests.test_exercise_variations.VariationContractTests.test_prepared_carry_and_squat_archives_match_browser_byte_spans
python -B -m unittest -v tests.test_motion_clip_touchdown tests.test_motion_clip_wrist
```

- **PASS** for the [source gate](../../../work/overnight/motion-scale-20261223/c09/source-gate.log) with 197 Python and 102 Node tests, [full Node](../../../work/overnight/motion-scale-20261223/c09/node.log) with 133, [targeted Python](../../../work/overnight/motion-scale-20261223/c09/targeted.log) with 154 and [final focused replay](../../../work/overnight/motion-scale-20261223/c09/final-focused.log) with 23. Counts overlap. The final run includes the crossing rejection fixture and both pinned integration tests added after discovery collected its tests.
- **PARTIAL** for [Python discovery](../../../work/overnight/motion-scale-20261223/c09/discovery.log). It ran 1,085 tests in 626.169 seconds, zero skips, one error in `test_current_carry_needs_the_loose_exports_but_portable_review_does_not` and one failure in `test_changed_carry_tool_cannot_reissue_its_own_input_hash`. Both were present before this cycle. [Saved package checks](../../../work/overnight/motion-scale-20261223/c09/contracts.log) reopened the carry ZIP. The live builder remains unavailable because the saved `studio/animation_recipe.py` pin begins `ec5b6ada` and current bytes begin `da93069e`. The existing 54 and 60 squat inputs, both saved browser byte-span contracts, research counts of 139 variations across 91 families and FNS crosswalk checks passed.
- **NOT VERIFIED** for new MP4, poster or ZIP delivery of either study. No such package was created. Neither study is eligible for the consumer workflow. No Flutter or Firebase changes. No new assessment or public-use claim.
- **Storage** across nine `outputs/motion-clips/d23-*-09` runs was 68,099,816 bytes in 189 files. The local `c09` helpers and logs totaled 818,377 bytes in 68 files. C had 45,369,176,064 bytes free at 08:03 MST. The six protected file hashes matched. Historical outputs and external archival work remained untouched.

**Next development stage.** Prioritize a licensed take with a natural narrow reset and repeat the per-side brackets and whole-stance test before spending time on a full export. On the present take, isolate the heel and toe witnesses at tick 784 before changing the ankle solve. Obtain matched side and palm views for Pushup alongside the four original patches. Preserve the stock Blender, knee, carry and human movement, anatomy, artwork, safety and public-use gates. [Live ledger](../../../work/overnight/motion-scale-20261223/LIVE-LEDGER.md)

## Cycle 010 · Exact Add Exercise choices and batch failures

On `codex/astra63-motion-continuation-20261214-235506`, local HEAD and the
open, unmerged draft [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7)
matched at `09d1ca483383d3ff36a13b5ef4a28cdbf706db64`. Changes are unstaged
for the guarded runner.

`list` exposes the two registered diagnostic variation IDs with their exact
asset, clip, contact, grip and equipment mapping. It reads no motion packs and
labels source status unchecked. `prepare-batch` numbers each progress line.
Its stdout manifest records whether an error occurred in source verification
or receipt handling. A rerun revalidates the source, rights and normalized
motion before comparing saved recipe bytes. All successful rows in the
existing proof run were reused. Pushup still maps to action 50 and Jumping
Jacks to action 40 of the pinned add-on pack. Both recipe and normalized
motion hashes are in the [batch readback](../../../work/overnight/motion-scale-20261223/authoring-reuse.json).

```powershell
python -B studio/add_exercise.py list
python -B studio/add_exercise.py prepare-batch d23-authoring-proof-04 push-up jumping-jack
python -B studio/add_exercise.py prepare-batch d23-authoring-proof-04 push-up Pushup
python -B studio/add_exercise.py prepare-batch d23-authoring-proof-04 push-up push-up
python -S tests/source_gate.py
python -B -m unittest -v tests.test_add_exercise tests.test_add_exercise_batch tests.test_motion_clip_sampler tests.test_motion_source_parity tests.test_exercise_research tests.test_fns_crosswalk tests.test_consumer_authoring tests.test_exercise_variations.VariationContractTests.test_prepared_carry_and_squat_archives_match_browser_byte_spans
node --test 'tests/*.test.mjs'
```

The list and reuse commands exited 0. The alias and duplicate controls exited
2. The [source gate](../../../work/overnight/motion-scale-20261223/authoring-source-final.log)
passed 197 Python and 102 Node tests. The
[focused checks](../../../work/overnight/motion-scale-20261223/authoring-focused-final.log)
passed 66 tests including saved carry and squat archives, reference research,
the FNS crosswalk and consumer authoring. The
[Node suite](../../../work/overnight/motion-scale-20261223/authoring-node.log)
passed 133 tests. Counts overlap.

No new captures or media were required for the CLI change. The last motion
evidence is in [Cycle 009](#cycle-009--landing-order-and-planted-support).
The six protected files matched their SHA-256 records. No historical outputs
or external archives were accessed for modification. Human movement, anatomy,
artwork, safety and public-use review remain pending for the diagnostic takes.

For the next stage, use the same receipt workflow for a licensed jump take
with a natural reset and full-stance support. If a matching take is still
unavailable, keep Jumping Jacks blocked and resolve the Pushup wrist shape
and repeat while preserving all four support patches. Keep the existing
stock Blender parity and carry input checks in that qualification.

Full discovery ran with the absolute `FMS_CURL_REVIEW_ZIP` pointing to
`outputs/hand-capabilities/curl-path-evening-013-review/review.zip` and
`FMS_CURL_REVIEW_SHA256=5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf`.
`PYTHONDONTWRITEBYTECODE`, `OPENBLAS_NUM_THREADS` and `OMP_NUM_THREADS` were set to 1.

```powershell
python -m unittest discover -s tests -v
```

**PARTIAL.** Discovery ran 1,089 tests in 553.058 seconds. The existing
`test_current_carry_needs_the_loose_exports_but_portable_review_does_not`
error reports the stale `studio/animation_recipe.py` fingerprint. The
existing `test_changed_carry_tool_cannot_reissue_its_own_input_hash` failure
reports unavailable builder where the fixture expected checked input. The
CLI logs and readbacks total 453,806 bytes, and C had 45,103,951,872 bytes free
at 08:25 MST. [Full discovery log](../../../work/overnight/motion-scale-20261223/authoring-discovery-final.log)

## Independent checkpoint review

**PARTIAL.** Local source HEAD and [draft PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7) matched at
`83fe8dfc2b0780d92ef5222aca4c526610da5be2` on
`codex/astra63-motion-continuation-20261214-235506`. The GitHub connector
reported open and unmerged. The working-tree follow-up is unstaged for the
guarded runner.

The checkpoint adds choice discovery, batch progress and exact receipt reuse.
The follow-up makes `add_exercise.py check` return exit 1 and identify the
variation when an evidence pin is rejected or a file is unavailable. Both
cases previously escaped as exceptions. A completed integrity check keeps
its diagnostic exit 2 and blocked exercise status.

### Movement status

| Movement | Engineering evidence and disposition |
| --- | --- |
| Jumping Jacks | **PARTIAL, eligibility BLOCKED.** The current touchdown diagnostic has 0/539 failed strain poses including the strict 498. Clearance disagreements dropped from 8 to 0 on the 14 frozen probes. Two signed source-floor disagreements remain, along with 26 failed stance samples per side, 6.790/6.769 mm slip and a 58.529 mm seam. Stock Blender missed 420/2,253 MPFB samples. Direct and timeline adapters each missed zero. |
| Pushup | **PARTIAL, eligibility BLOCKED.** The shaped single-play derivative has 0/602 failed strain poses. All four support patches held in 9,473 samples at 6,144 Hz with up to 0.007713 mm drift and 0.101312 mm gap. The wrist still shows a sharp transition in close-up. Hand direction, trunk/entry, toe loading and the 19.792 mm repeat seam remain open. Stock Blender lost ten scalar keys on the shaped take despite passing the position probes. |
| Walk holdout | **BLOCKED.** 641/641 whole-body strain samples failed. Stock MPFB Blender missed 112/1,924; adapted playback passed. Use the holdout to detect regressions only. |
| Jog holdout | **BLOCKED.** The saved gait diagnostic reports 487/487 failed strain poses, 105.604 mm material slip, 15.458 mm penetration, an extra brush and a 5.304 mm seam. Pinned historical package readback passed. Matching technique/reference and fresh stock playback are NOT VERIFIED. |
| Air squat | **PASS for saved technical delivery checks.** Reopened the saved byte spans. Hip/knee anatomy at depth and human movement review remain BLOCKED. |
| Two-dumbbell carry | **PARTIAL.** Saved byte spans pass. Live delivery is BLOCKED by the stale `studio/animation_recipe.py` fingerprint and unavailable builder state. Grip, gait and hip/knee remain open. |
| Standing single-arm curl | **PARTIAL.** Pinned archive tests passed in the prior replay. Elbow contour remains BLOCKED. Fresh source and visual evidence are NOT VERIFIED. |
| High-bar back squat | **NOT VERIFIED.** Planned catalog row. |

The Studio catalog still exposes two Generate rows, air squat for technical
preview and two-dumbbell carry for engineering diagnostics. The saved FNS
crosswalk and consumer authoring contracts passed the focused suite.

Fresh read-only Khronos validation found zero errors and one warning each
on the saved Jump touchdown, shaped Pushup, shaped Walk and Jog GLBs. The
Jump GLB and both contact receipt hashes match Cycle 009. Reviewed the Jump
[side airborne](../../../outputs/motion-clips/d23-contact-views-09/jumping-jack/mpfb-side-air-320.png),
[front narrow](../../../outputs/motion-clips/d23-contact-views-09/jumping-jack/mpfb-front-narrow-320.png)
and [rear return](../../../outputs/motion-clips/d23-contact-views-09/jumping-jack/mpfb-rear-return-320.png)
views and the [Pushup wrist close-up](../../../outputs/motion-clips/d23-contact-views-09/push-up/mpfb-left-leftfold-320.png).
The Blender and Chromium 320/960 figures above derive from the saved
[Cycle 009 receipts and commands](#cycle-009-commands-and-status). Fresh
Blender and Chromium capture and updated MP4, poster and ZIP delivery for
the contact derivatives are **NOT VERIFIED** in this follow-up.

The source rerun checked CC0-1.0 Mesh2Motion add-on actions 40 and 50 using
pack SHA-256 `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95`
and notice SHA-256 `52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f`.
The base pack hash matches the earlier Walk and Jog receipts. Retain the
CC BY-SA 4.0 notices and provenance on Heatsy-derived anatomy. Reference
imagery and private diagnostics carry no new redistribution clearance.

### Follow-up reproduction and next stage

```powershell
python -B studio/add_exercise.py prepare-batch d23-authoring-proof-04 push-up jumping-jack
python -B studio/add_exercise.py check d23-authoring-proof-04 push-up --review d23-path-04 --sha256 ('a'*64) --native d23-native-source-09 --native-sha256 ('b'*64)
python -B studio/add_exercise.py check d23-authoring-proof-04 push-up --review d23-c06-push-01 --sha256 ('a'*64) --native d23-native-source-09 --native-sha256 ('b'*64)
python -B -m unittest -v tests.test_add_exercise tests.test_add_exercise_batch tests.test_motion_clip_touchdown tests.test_motion_clip_wrist tests.test_motion_clip_sampler tests.test_motion_source_parity tests.test_exercise_research tests.test_fns_crosswalk tests.test_consumer_authoring tests.test_exercise_variations.VariationContractTests.test_prepared_carry_and_squat_archives_match_browser_byte_spans
python -S tests/source_gate.py
node --test 'tests/*.test.mjs'
```

The batch exited 0 and reused both receipts byte-for-byte. Both negative
commands exited 1, on a wrong archive pin and an absent review archive.
The focused Python suite passed 90, the source gate passed 197 Python and 102 Node checks, and
standalone Node passed 133. The [browser readback](../../../work/overnight/motion-scale-20261223/bounded-browser-readback.log)
reran the Cycle 009 verify-only commands and reopened the saved Pushup and
Walk 320/960 samples successfully.

**PARTIAL** for `python -m unittest discover -s tests -v` with the pinned
curl ZIP and SHA from Cycle 010. Discovery ran 1,090 tests in 682.158 s,
with one failure, one error and zero skips. Both known live carry cases
reproduced the stale tool fingerprint and unavailable builder result.
The saved archive contract passed. [Discovery log](../../../work/overnight/motion-scale-20261223/bounded-discovery.log)

Next, qualify a single-play Pushup as the first reusable unloaded
palm/toe-support profile. Acquire matched lateral wrist, trunk and toe
views. Hold the four existing contact faces fixed while changing one
bounded wrist/toe-loading parameter at a time. Rerun dense patch drift,
gap, strain and intersection checks and require unchanged four-contact
support on off-grid samples. In parallel, address stock scalar retention
at 1.2657254934310913 s and test the Jump quaternion witness and Walk holdout
at the unchanged 10 µm limit. Keep repeat disabled until the seam passes.
Screen for a licensed naturally resetting Jump take before another full
bake. Require human movement, anatomy, artwork and safety review before
promotion or public use. Live carry needs a complete rebuilt and independently
checked receipt before delivery can reopen.

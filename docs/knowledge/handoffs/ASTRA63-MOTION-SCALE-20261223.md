# December 23 · Shared MPFB knee deformation and Blender sampling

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

# Two-dumbbell carry · MPFB leg weights · 16 December 2026

**Cycle 14 · PARTIAL.** The private Walk derivatives clear the sampled leg strain and crossing tests on two strides. Carry remains **BLOCKED**. Upper-body strain, loss of the earlier contact faces and a missing loaded source each prevent acceptance. Keep this field out of the shared skin. No Studio, consumer, catalog, apparel or Flutter changes.

## Review the same poses

| View | [Cycle 7 grip](ASTRA63-CARRY-GRIP-20261216.md) | Leg correction |
|---|---|---|
| Standard hip at 1.383 s | [Front](../../../work/mpfb-20261216-c14/final/standard-chromium/before-202-front-960.png) · [Oblique](../../../work/mpfb-20261216-c14/final/standard-chromium/before-202-oblique-960.png) | [Front](../../../work/mpfb-20261216-c14/final/standard-chromium/after-202-front-960.png) · [Oblique](../../../work/mpfb-20261216-c14/final/standard-chromium/after-202-oblique-960.png) |
| Standard knee near 0.4 s | [Side](../../../work/mpfb-20261216-c14/final/standard-chromium/before-50-side-960.png) | [Side](../../../work/mpfb-20261216-c14/final/standard-chromium/after-50-side-960.png) |
| Short stride at 0.413 s | [320 px](../../../work/mpfb-20261216-c14/final/short-chromium/before-201-oblique-320.png) | [320 px](../../../work/mpfb-20261216-c14/final/short-chromium/after-201-oblique-320.png) |

[Front recording](../../../outputs/animation-recipes/carry-leg-g14b-standard/front.mp4) · [Side recording](../../../outputs/animation-recipes/carry-leg-g14b-standard/side.mp4) · [Short stride](../../../outputs/animation-recipes/carry-leg-g14b-short/front.mp4) · [Private evidence](../../../work/mpfb-20261216-c14/)

The sharp hip crease is smoother in the larger views. The planted leg partly hides the bent knee from the side. The mobile difference is subtle. These local technical views do not establish anatomy or suitability for display.

The exact [two-dumbbell packet](../../../reference-library/packets/farmers-carry-two-dumbbells.md) remains proposed. The [six related frames](../../../work/reference-media/previews/3a41d7e20e7a39db2777db36562b101cb297367531d5a0edb2b814c3c5e4b8a0.png) show long paired handles, pickup and partial side or rear travel. They lack synchronized front and side views, close bilateral seats, a complete loaded stride and a redistribution grant. No reference pixels were used. The [curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) lacks matching peak views. The [previous elbow view](../../../work/mpfb-20261216-c7/curl-reopen/right-peak-320.png) still shows a deep pocket. Keep curl blocked and the [gray outfit](ASTRA63-APPAREL-FIT-20261214.md) squat-only with owner artwork reserved. Farmer Carry with Dumbbells Only stays distinct from Loaded Backpack Carry under Bodyweight Only.

## Cause and correction

Both 1.6 s derivatives use Mesh2Motion Walk CC0 `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c`, normalized `5ef74bc82759d55d3cde9bb06479f1d6f97ec475c3e3b42f6c0f70b0efbcf5ef`. MPFB 2.0.16 bind `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`. MIT dumbbell `eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d`. Both studies verify all nine notices and attribution files. The [exporter](../../../studio/carry_leg_study.py) pins the two grip studies and reproduces the complete derivative before audit.

At 1.383 s the 9.445241 mm bind edge 17480–69822 shrinks to 0.050509×. Giving both ends the same local blend predicts 0.942188×. The corrected edge measures 0.570068×. At the packed key 0.4000000059604645 s, knee edge 49685–61306 changes from 0.185120× to 0.542283× with a common-blend prediction of 0.775447×. These [controls](../../../work/mpfb-20261216-c14/witness.json) isolate a spatial gradient in the weights under identical joint motion.

- The [shared solver](../../../studio/motion_clip_flank.py) can orient a face using both bind tangents transported by the mean linear operator of its corners. Using the already folded surface as reference would reward retaining an inversion. Only the carry fit opts in. Soft optimization targets remain separate from measured gates.
- The [exchange](../../../studio/carry_leg.py) uses one scalar per eligible weld. In bind metres, hip (0.740, 1.055) trades upper leg against torso, pelvis or root, knee (0.390, 0.670) trades shin against upper leg, and ankle (0.055, 0.180) trades foot against shin. Retain each group's proportions, positive slots, opposite-side mass, foot majority, toe and sole witnesses. Cap transfer at 0.25 and weight sum error at 2 × 10⁻⁷.
- Unrestricted groups touched 105 mixed hip and 23 mixed knee rows. Reverting those rows after fitting left 0.462245–2.382062× at the hip. A second fit revealed 19 ambiguous near-midline rows across bind representations. Fix |x| ≤1 µm and opposite-side influences during optimization. Initial float rounding at the weld exceeded the decoder sum limit. The largest movable slot now absorbs the rounding residual before expansion. See `ablate.log`, `other.log` and `fitb.log` in the evidence folder.
- Calibrate on 51 alternate packed keys of the 1.12 m stride. Withhold the 0.98 m stride with its different pelvis path and 55% swing scale. Both use identical new weights. Across 5,213 changed render rows, hip, knee and right ankle counts are 2,605 / 1,822 / 786. Peak mass transfers are 0.206909 / 0.250000 / 0.055821. The GLB appends one accessor and updates diagnostic metadata. Both parent binary prefixes, mesh, slots, 163 joints, inverse binds, hand targets, animation, tools and mounts remain intact.

## Independent leg replay

The [packed decoder check](../../../work/mpfb-20261216-c14/final_check.py) evaluates both static hand targets and the original MPFB bind. Check all 14,150 incident edges at least 0.5 mm long against 0.5–2×, and all 8,547 incident faces with rest area above 10⁻¹² m² against ≥10% retained area. Include 101 packed keys, 100 midpoints, 0.413 and 1.383 s, 31 earlier irregular times, 500 Hz and 65 new seeded offsets. Near-coincident floating-point times are retained.

| Measure | [Standard](../../../work/mpfb-20261216-c14/standard-final-local.json) | [Held-out stride](../../../work/mpfb-20261216-c14/short-final-local.json) |
|---|---|---|
| Failing samples | 1,098 → 0 of 1,098 | 1,099 → 0 of 1,099 |
| Distinct failed edges | 255 → 0 | 186 → 0 |
| Edge observations outside bounds | 68,537 → 0 | 44,335 → 0 |
| Area observations below threshold | 2,858 → 0 | 323 → 0 |
| Edge range | 0.050370–4.029218× → 0.540808–1.942554× | 0.099303–3.462520× → 0.534973–1.863665× |
| Minimum area ratio | 0.017464 → 0.209709 | 0.028234 → 0.290715 |
| Maximum point change | 22.807475 mm | 19.495781 mm |

## Crossings, loaded gait and the two independent grip checks

The [audit](../../../studio/carry_leg_audit.py) reopens the exported GLB and earlier grip evidence. For each of 234 times per stride, retain the old masks, also evaluate the new masks and inspect every triangle touching a changed row against the body. Confirm intersections with interval and segment tests and count single shared corners separately. Each count is a pair at a time. Angle counts cover adjacent incident triangles. Dense strain checks above use a different sampling grid and scope.

| Measurement | [Standard audit](../../../outputs/animation-recipes/carry-leg-g14b-standard/qualification.json) | [Short audit](../../../outputs/animation-recipes/carry-leg-g14b-short/qualification.json) |
|---|---|---|
| Original hip / knee / ankle failed samples | 234 / 234 / 26 → 0 / 0 / 0 | 234 / 220 / 0 → 0 / 0 / 0 |
| Confirmed crossings | 2,314 → 0 | 25 → 0 |
| Shared-corner crossings | 408 → 0 | 18 → 0 |
| Turns over 60° | 8,988 → 0 | 4,972 → 0 |
| Largest turn | 179.986394° → 53.301444° | 179.341423° → 53.590799° |
| Maximum absolute support gap | 0.309799 mm | 0.303083 mm |
| Relative seam | 0.154376 µm | 0.135079 µm |
| Registered hold retained | 234/234 | 234/234 |
| Earlier four-patch hold lost | 234/234 | 234/234 |

- Every foot witness and world transform matched. Across both, floor ≥0.059420 mm vs ≥−1 mm, edited points ≥41.321180 mm, flat drift ≤0.011617 mm and contact step ≤0.042501 mm. Absolute support gap, drift and step must each stay below 1 mm. Minimum peak swing 44.936242 mm vs >25 mm. Translation tolerance 10 µm per component and relative seam <10 µm. This is a translating stride. Loaded technique remains unverified.
- Every registered patch requires ≥3 edge-connected wall faces, all corners and centroid on the finite shaft, opposing normal dot ≤−0.5, digit gap ≤2 mm and thumb or palm gap ≤5 mm. Left/right retained face counts in palm, thumb, index, middle, ring, little order are 100/100, 40/41, 19/19, 9/9, 14/14, 11/11. Worst CPU gaps 1.996923 and 4.967786 mm, dot −0.676249. Wrist neutral <0.001°, inward >0.8, mount error and hand drift <10⁻⁵, penetration ≤1 µm and no entering faces or proper solid crossings. Minimum leg and pair clearance bounds 53.917909 and 470.910383 mm. Earlier face IDs still lose 75/74 palm, 15/15 ring and 4/4 little, with no thumb loss. Keep this veto.
- Final runs used `--reuse-fixed-arms`. Authenticate both parent contact reports, compare every world transform and all fixed rows exactly, remeasure all finite pads, and require exact scores. For both snapshots each incident triangle must have box separation from every solid greater than the largest prior measured equipment gap. Recheck leg and tool clearance, all incident crossings and both grip references. Omitting the flag runs full hand inspection. A [regression](../../../tests/test_carry_leg.py) compares both hands to fresh inspection at 1.383 s. Passing a Python float in place of the reader's NumPy time changed points by up to 1.20 × 10⁻¹⁵ m and failed exact equality. Using the audit clock on both paths passed unchanged. The failed test remains in `targeted-final.log`.

## Transfer and remaining geometry

**Whole-body FAIL.** The independent reader identifies 176 residual edges in the upper body at bind heights 1.249–1.473 m. At 0, 0.4, 0.413, 1.383 s and the packed endpoint, edges 22134–58375 and 24225–64702 reach approximately 0.271273× and 4.390846×. Faces 28140 and 80461 collapse on the right and left upper arms. The [standard](../../../work/mpfb-20261216-c14/standard-whole-final.json) and [short](../../../work/mpfb-20261216-c14/short-whole-final.json) whole-body replays checked 178,215 edges and 105,776 faces at all 1,098 and 1,099 times. Both still fail every sample. Distinct failed edges fell from 431 and 362 to 176 each. Area failures fell from 5,054 to 2,196 and 2,521 to 2,198. Neither replay introduced a new edge or area failure.

**Global use rejected.** Other retargets have different skin weights. Direct substitution failed the row check. Instead, in memory, apply their pinned motion operators to the original carry skin and both trial fields using identical joints, inverse binds and regional rest positions. Test the union of the two trial incident sets at packed keys, midpoints and 37 seeded times. In `*-stress.json`, `model` names the preliminary comparison. The [binding check](../../../work/mpfb-20261216-c14/stress-pin.json) verifies that the `pinned` column reconstructs the final fit and both exported weight arrays byte for byte. This is a stress experiment without additional exercise exports.

| Control | Failed samples before → after / total | New distinct edges | New edge observations | New area failures |
|---|---|---|---|---|
| Jump_Land | 650 → 650 / 650 | 236 | 69,703 | 3,940 |
| Generic Walk | 678 → 516 / 678 | 96 | 10,230 | 0 |
| Jumping Jacks | 482 → 437 / 520 | 9 | 1,244 | 0 |
| Pushup | 721 → 0 / 858 | 0 | 0 | 0 |
| Victory | 646 → 550 / 694 | 96 | 33,975 | 953 |
| Swim_Idle | 1,642 → 1,145 / 1,642 | 10 | 2,668 | 0 |

## External readers

- Blender 4.5.11 LTS `4db51e9d1e1e`, stock imports at 24 and 25 fps. For each of the two clocks per lane, all 234 times compare 70,325 indexed vertices, 163 heads and the symmetric nearest distance for both implements against CPU. Peaks 1.751531 / 1.733180 µm vs strict <10 µm. [Native finite wall replay](../../../work/mpfb-20261216-c14/final/native-faces.json) used 358 indexed points and both evaluated tool frames. 387 faces × 234 × 4 = 362,232 face observations, zero missing or failed. Worst native digit gap 1.997368 mm leaves only about 2.63 µm margin.
- Chromium 145.0.7632.6 and Playwright 1.58.2 at 320 and 960 px. [Standard](../../../work/mpfb-20261216-c14/final/standard-chromium/readback.json) and [short](../../../work/mpfb-20261216-c14/final/short-chromium/readback.json) report 936 exact seeks with maxima 0.739315 / 0.375296 µm vs <10 µm. Rechecked 168 comparison image digests. The existing 41-probe readers also passed on each. FFmpeg 2025-10-01-git-1a02412170 produced four 320 × 320 H.264 films, each 40 frames at 25 fps. Minimum decoded PSNR by film 47.12–48.08 dB vs ≥34. Two Khronos 2.0.0-dev.3.10 validations each have zero errors, one NODE_SKINNED_MESH_NON_ROOT and four ACCESSOR_JOINTS_USED_ZERO_WEIGHT warnings.
- The first short audit reached the consumer check before `browser.json` existed and failed without a receipt. The full retry after capture completed produced a blocked receipt. See `b-short-audit.log`, `b-short-audit2.log`, [combined readings](../../../work/mpfb-20261216-c14/collected-final.log) and [build scripts](../../../work/mpfb-20261216-c14/buildb.ps1).

## Reproduction and custody

At `89f0cde93948248ccc01fbbb3b56e0b03aaee0d4` on `codex/astra63-motion-continuation-20261214-235506` plus the local Cycle 14 changes. Draft #7 over #6 and #5. Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0 and Node 22.19.0. Use fresh local names and the sealed `carry-grip-g7b-standard` and `carry-grip-g7b-short` parents under `outputs/animation-recipes`. Original evidence used `carry-leg-g14b-fit`, `carry-leg-g14b-standard` and `carry-leg-g14b-short`. Earlier `g14` trials are superseded.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$fit = 'carry-leg-fresh-fit'
$blender = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
python -B studio/carry_leg_study.py calibrate $fit
if ($LASTEXITCODE -ne 2 -or !(Test-Path "outputs/animation-recipes/$fit/fit.json")) { throw 'Missing fit' }
foreach ($lane in 'standard','short') {
    $run = "carry-leg-fresh-$lane"
    $dir = "outputs/animation-recipes/$run"
    python -B studio/carry_leg_study.py export $run $lane --fit $fit
    if ($LASTEXITCODE -ne 2 -or !(Test-Path "$dir/study.json")) { throw 'Missing derivative' }
    $pin = (Get-FileHash "$dir/study.json").Hash.ToLowerInvariant()
    node studio/validate_gltf.mjs "$dir/carry.glb"
    if ($LASTEXITCODE) { throw 'Validator failed' }
    & $blender --background --factory-startup -t 2 --python-exit-code 1 -P studio/carry_native.py -- $run
    if ($LASTEXITCODE) { throw 'Blender failed' }
    node studio/carry_capture.mjs $run
    if ($LASTEXITCODE) { throw 'Browser failed' }
    python -B studio/carry_leg_audit.py $run --fit $fit --study-sha256 $pin --workers 6 --reuse-fixed-arms
    if ($LASTEXITCODE -ne 2 -or !(Test-Path "$dir/qualification.json")) { throw 'Missing audit' }
}
```

Calibration, export and qualification intentionally exit 2 with authenticated blocked receipts. Verify their pins and actual flags. The original run used six workers for standard and seven for the short retry. Supplemental evidence in `work/mpfb-20261216-c14` uses `whole-final.py standard` and `whole-final.py short`, `final_check.py`, Blender `-P final/dense3.py -- <lane> <fps>`, `final/native-faces.py` and Node `final/dense.mjs`. These helpers refer to local pinned paths and create new files exclusively. Use separate destinations for another run.

| SHA-256 | Standard | Short |
|---|---|---|
| Parent GLB | `a6b61dd74cf05fc1f0d20b1b26e92b720c19d83fd732d23360466cb18d18f386` | `ecc4b9e08af73e7e6646e50d2cfd2219de2f657d1ab1555a05a7b4ca54922a7a` |
| GLB | `1c05c62bc05fafba02add5ae440f94398e5fb5688ab0ab44be34ab96114d8483` | `cfb1441ad0afe481390b803a80f10b35880669c128287782c99a7e1bf55abdc7` |
| Study | `d7665d52423be86fd73a4a12fe12e472af31d46730b1c9ba05973fb6ee1a7a38` | `c9791ac7a2c955dca3dc20f0e3f935ea49c34e10b029734d94f7ede9d72e46d7` |
| Qualification | `d63eb8d5beff8230a0cff5e7f6d323e9e7a9efe1b6a421f81ba8e0e7c63e5193` | `0371bb99e48f450431eb753afcf8ac9586b31a30335d9447cb41cb0987c5e0e2` |

Fit `b3a82c56861d00341a9f167d8adc2ec93484b641f447553fdd51a2cee7c9a85e`. Weights `4a3f5c41da19bcbe0f5d58326210499f6e786c26a031686c9a145ff77ba25911`. [Cycle receipt](../../../work/mpfb-20261216-c14/result.json) records the local source and evidence hashes. Six protected owner files, nine read-only app inputs and 13,492 scoped earlier digests and modification times matched. No broader custody claim.

Full `python -m unittest discover -s tests -v` with the pinned curl review passed 916/916 in 1,192.653 s during iteration. Two tests were added later. Final focused discovery passed all 26 carry tests including the 11 new cases and all 11 flank tests. No full 918-test claim. `node --test tests/*.test.mjs` passed 83/83. `python -B -S tests/source_gate.py` passed 103 Python and 52 Node in isolation. No skips. See `python.log`, `carry-all-final.log`, `flank-final.log`, `targeted-final2.log`, `node.log` and `source.log`. Hosted CI and supervisor regression NOT VERIFIED.

**Next** isolate the upper-arm and torso weight gradients using the two edge and two face witnesses. Lock both wrists and tool seats, preserve both grip references, test the full cycle and reserve an independent take. A rights-cleared, load-specific bilateral source and separate human movement, technique, safety, anatomy, appearance, artwork and redistribution decisions are still required.

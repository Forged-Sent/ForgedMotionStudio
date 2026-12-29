# Two private carry strides with the arms held

**Cycle 21 · PARTIAL · 16 December 2026.** The shoulder and arm folds that failed [the leg study](ASTRA63-CARRY-LEGS-20261216.md) now clear the sampled strain and crossing checks. **Carry remains BLOCKED.** Both hands lose earlier faces on every audit sample. Both takes are adaptations of the same unloaded Walk. No generator, workout mapping, consumer package or approval changed.

Started at `7b827e9e2f0a3911af6e1d139b4243d632f5c71c` on `codex/astra63-motion-continuation-20261214-235506`, draft #7 over #6 and #5. The [consumer handoff](ASTRA63-FNS-CONSUMER-READY.md) and [ankle study](ASTRA63-MPFB-ANKLE-20261216.md) still apply. The prior receipt matched all nine changed files, 825 inputs and 1,025 evidence files. The changed flank solver fingerprint invalidates the historical leg receipts. The new leg exports reproduced both GLBs exactly. No prior output was overwritten.

## Source limits

The proposed [two-dumbbell packet](../../../reference-library/packets/farmers-carry-two-dumbbells.md) lacks a complete matched loaded stride and bilateral seat views. Its [six related frames](../../../work/reference-media/previews/3a41d7e20e7a39db2777db36562b101cb297367531d5a0edb2b814c3c5e4b8a0.png) show long handles, pickup and partial travel. The [standing curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) supplies no measured peak. The [seated wrist curl](../../../work/reference-media/previews/70bd75b920dffdfa5b83ef1d9aa9a74344838d893b8d40dbd8ebfd526a6685ef.png) has a different support and action. Neither source supplied pixels or motion to this export. Keep the [gray outfit](ASTRA63-APPAREL-FIT-20261214.md) squat-only and the artwork owner-reserved.

Mesh2Motion Walk CC0 `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c`, normalized `5ef74bc82759d55d3cde9bb06479f1d6f97ec475c3e3b42f6c0f70b0efbcf5ef`. MPFB 2.0.16 bind `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`. MIT dumbbell `eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d`. Both derivatives verify nine notices. Rights to redistribute and human review remain open.

## Geometry and result

The parent has 176 bad edges across the upper arms and torso. Replacing both endpoint operators with their mean for each offending edge gives 0.825579–0.994165× on 51 alternating keys. This isolates the spatial change of blend weights under the held shoulder pose. The [correction](../../../studio/carry_upper.py) minimizes disagreement with those midpoint vectors on welded edges, weighting by (10 mm / length)² with a 0.2 diagonal tether. The gradient step alone left four short edges and a 77.31° crease. The existing patch solver then restores signed area and limits adjacent turns. Posed smooth normals are pulled back through the same skin matrices.

Fit only the first frame of the standard 1.12 m stride. Freeze one sparse `HeldUpperBody` target across both 1.6 s exports, including the withheld 0.98 m stride with a different pelvis path and 55% swing scale. Require fixed contributing joints below `spine05`, matching static scales and disjoint hand targets. The original scales differ slightly from one. Reject animated scales. All 5,379 position and 5,858 normal rows match between strides. Peak movement 20.172724 mm vs ≤22 mm. Six neck points with minor jaw contribution moved ≤1.985076 mm. Fixing those separately left a 72.85° fold. Preserve the binary prefix, 70,325 indexed vertices, 163 joints, topology, skin weights, tracks, both hand targets, mounts and foot witnesses.

| Parent → held correction | Standard | Short |
| --- | ---: | ---: |
| Whole-body failed times | 1,933 → 0 / 1,933 | 1,934 → 0 / 1,934 |
| Whole edge range | 0.271273–4.390846 → 0.520569–1.967952× | 0.271273–4.390845 → 0.520569–1.967952× |
| Collapsed face observations | 3,866 → 0 | 3,868 → 0 |
| Minimum retained area across body | 1.403% → 20.971% | 1.403% → 29.071% |
| Confirmed crossings on affected faces | 29,484 → 0 | 29,484 → 0 |
| Shared-corner crossings | 936 → 0 | 936 → 0 |
| Peak adjacent turn including leg and boundary | 168.696° → 53.301° | 168.696° → 53.591° |
| Peak support gap | 0.309800 mm | 0.303084 mm |
| Relative seam | 0.154376 µm | 0.135079 µm |

The [independent reader](../../../work/mpfb-20261216-c21/whole.py) uses the original bind and packed targets. Check all 178,215 edges ≥0.5 mm at 0.5–2× and 105,776 triangles at ≥10% area for bind >10⁻¹² m². Union 1 kHz, 101 keys, 100 midpoints, 0.413 and 1.383 s, 31 + 65 + 17 irregular times and 20 offsets of ±1 µs. Of these, 14,692 edges and 9,118 faces touch the field. At standard time zero, edges 22134–58375 and 24225–64702 went from 0.271273 and 4.390839 to 0.545001 and 1.707721×. Faces 28140 and 80461 rose from about 1.4% to 42.3%. No new failed edge or area observation. [Standard replay](../../../work/mpfb-20261216-c21/standard-whole.json) · [Short replay](../../../work/mpfb-20261216-c21/short-whole.json)

On 234 times per stride (keys, midpoints, two explicit times and 31 irregular), compare every triangle affected by either correction to the body. Both intersection methods agree. The separate all-pairs runs at five poses each found 126 confirmed and four shared-corner pairs per pose before and zero after. They still find 27–30 turns >60° per pose with no newly introduced ones. Peak 85.697° near head, jaw and neck on unchanged faces 26356/26357. On 271 CPU poses per stride the signed minimum against transported bind tangents improves from −0.395350 to 0.349727 and 14,634 negative observations clear per stride. Worst linear normal error against welded area normals goes from 164.864° through 43.649° with positions alone to ≤0.004438°. This calculation cannot certify rendered shading. Inspect the remaining armpit ridge in [before](../../../work/mpfb-20261216-c21/detail/standard-before-2-oblique-960.png) and [after](../../../work/mpfb-20261216-c21/detail/standard-after-2-oblique-960.png) and the [short stride](../../../work/mpfb-20261216-c21/detail/short-after-1-front-320.png).

## Why the grip still fails

Repeat both six-pad inspections at every one of the 234 audit times per lane. No contact reuse. Both original and revised hip, knee and ankle masks pass. Minimum floor 0.059420 mm vs ≥−1 mm. Gap, flat drift and contact step <1 mm, drift ≤0.011617 mm and step ≤0.042501 mm. Minimum peak swing 44.936241 mm vs >25 mm. Translation tolerance 10 µm per component and seam <10 µm after subtracting travel.

* Registered faces retained left/right in palm, thumb, index, middle, ring, little order are 100/100, 40/41, 19/19, 9/9, 14/14, 11/11. Require ≥3 connected faces each, corners and centroid on the finite wall. Digit and palm/thumb gaps ≤1.996923 and ≤4.967786 mm vs ≤2 and ≤5. Dot ≤−0.676248 vs ≤−0.5. Neutral wrists 0° vs <0.001°, inward ≥0.934653 vs >0.8. Mount error ≤5.789 × 10⁻⁸ and drift ≤0.150204 µm vs 10⁻⁵ transform and 10 µm limits. Zero measured penetration vs ≤1 µm, no solid entry. Minimum leg and implement-pair clearance bounds 53.917909 and 470.910383 mm.
* Earlier palm, ring and little patches lose 75/74, 15/15 and 4/4 faces respectively at **every time**. Earlier thumbs lose none. Gap alone fails. In the [transverse check](../../../work/mpfb-20261216-c21/bounds.py), two wall samples at fixed shaft direction can span at most two radii plus the two gap limits. Old little 65887/59346 to registered thumb 15041/4298 spans about 49.104 mm vs 41.000011 mm. All 936 hand observations exceed the bound by ≥8.103976 mm. Even if both move, at least one must move ≥4.051988 mm with the axis held. The earlier set alone also exceeds its bounds by ≥8.05738 mm left and ≥7.45329 mm right. Translation and roll cannot fix this with frozen hands. A changed grip requires a fresh test.

**Next** return to the original bilateral wrist seats and constrain the four earlier patches before fitting index and middle contact. Check transverse feasibility first. Require independent loaded motion evidence before any gait promotion. Retain both references, full-body and close-up review, and human movement, technique, anatomy, safety, appearance, artwork and distribution decisions.

## Playback and controls

Stock Blender 4.5.11 LTS `4db51e9d1e1e` and the browser replayed the 41 inherited probes per export, peak errors 1.698471 and 0.739315 µm. Extended tests used 271 times per stride including the 234 audit points, 17 new irregular times and the 20 near-key samples. Chromium 145.0.7632.6, Three r170 and Playwright 1.58.2 at 320 and 960 px, 1,084 observations. Blender at both 24 and 25 fps, 1,084 observations. Compared all indexed body positions, joints and both implements with CPU at <10 µm. Standard/short peaks were 0.792962/0.612377 µm web, 3.257447/2.759530 µm native 24 and 3.257447/2.989072 µm native 25. The extended web test uses the packed float endpoint. Native readback also checked 358 hand vertices and 387 registered faces per observation, zero lost in 419,508 face checks, maximum digit gap 1.997368 mm.

Four Khronos 2.0.0-dev.3.10 validations had zero errors, one NODE_SKINNED_MESH_NON_ROOT and four ACCESSOR_JOINTS_USED_ZERO_WEIGHT warnings each. FFmpeg 2025-10-01-git-1a02412170 verified four private 320 px side and front H.264 recordings, each 40 frames at 25 fps for 1.6 s, minimum decoded PSNR 47.01 dB vs ≥34. See the [standard recording](../../../outputs/animation-recipes/carry-upper-g21-standard/browser.json), [short recording](../../../outputs/animation-recipes/carry-upper-g21-short/browser.json), [body](../../../work/mpfb-20261216-c21/standard-chromium/after-202-front-960.png) and [detail index](../../../work/mpfb-20261216-c21/detail/readback.json). These are private diagnostic renders.

**Moving-arm transfer fails.** All nine controls were rejected by the station check. Forcing the target in memory with the existing morphs on matching topology produced the following incident strain failures. The original files remain unchanged.

| Control | Parent → forced | Samples |
| --- | ---: | ---: |
| Standing curl | 166 → 166 | 166 |
| Jumping Jacks | 0 → 2,280 | 2,280 |
| Pushup | 0 → 981 | 981 |
| Walk | 873 → 873 | 873 |
| Jump_Start | 521 → 939 | 939 |
| Jump_Land | 531 → 881 | 881 |
| Victory | 981 → 981 | 981 |
| Swim_Fwd | 807 → 807 | 807 |
| Swim_Idle | 1,221 → 1,764 | 1,764 |

The [curl](../../../work/mpfb-20261216-c21/curl-stress.json) drops from 77 to 28 distinct bad edges but introduces 22 new ones. Its [elbow pocket](../../../work/mpfb-20261216-c21/detail/curl-3-right-320.png) still blocks generation. Independently replayed unchanged curl `b74993cdfb00195348b35122c0a225789e5f5ff3e74207adf8488d786e588dd7` and Jump_Start `c008e3d93ba96de3ce3f2dc73f89696b5fe77dd9f9ca86887f5a2891ce168f88` at 166 times each. Native 24/192 fps maxima across rates 3.867412/7.736643 µm by take, web 320/960 maxima 0.360036/0.489388 µm. This smaller grid does not clear the prior stock near-key failures.

## Reproduce locally

Use the [bilateral fixtures](ASTRA63-CARRY-GRIP-20261216.md), original leg fit `b3a82c56861d00341a9f167d8adc2ec93484b641f447553fdd51a2cee7c9a85e` and the same source and tools. Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0 and Node 22.19.0. Run from the repository root. Choose fresh suffixes. Existing directories are refused. Calibration, export and qualification must emit the expected blocked receipts and exit **2**. Other commands require zero. Stop on missing evidence, any digest mismatch or unexpected exit.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$tag='replay21'
$legFit='carry-leg-g14b-fit'
$fit="carry-upper-$tag-fit"
$blender='work/toolchain/blender-4.5.11-windows-x64/blender.exe'
$pins=@{
  standard='38eaa1b912642fdf8c6e073c62dbe216ddeb074a8f6650abd48221afac6927d8'
  short='601369cbcbdbf0c72548afe2dfec93c8671c533e7d6d91da7efa107df0441f32'
}
foreach ($lane in 'standard','short') {
  $leg="carry-leg-$tag-$lane"
  $run="carry-upper-$tag-$lane"
  $dir="outputs/animation-recipes/$run"
  python -B studio/carry_leg_study.py export $leg $lane --fit $legFit
  if ($LASTEXITCODE -ne 2) {throw 'Leg export'}
  node studio/validate_gltf.mjs "outputs/animation-recipes/$leg/carry.glb"
  if ($LASTEXITCODE) {throw 'Leg GLB'}
  if ($lane -eq 'standard') {
    python -B studio/carry_upper_study.py calibrate $fit --leg $leg --leg-fit $legFit
    if ($LASTEXITCODE -ne 2) {throw 'Calibration'}
  }
  python -B studio/carry_upper_study.py export $run $lane --leg $leg --leg-fit $legFit --fit $fit
  if ($LASTEXITCODE -ne 2 -or (Get-FileHash "$dir/study.json").Hash -ne $pins[$lane]) {throw 'Upper export'}
  node studio/validate_gltf.mjs "$dir/carry.glb"
  if ($LASTEXITCODE) {throw 'Upper GLB'}
  & $blender --background --factory-startup -t 2 --python-exit-code 1 -P studio/carry_native.py -- $run
  if ($LASTEXITCODE) {throw 'Blender'}
  node studio/carry_capture.mjs $run
  if ($LASTEXITCODE) {throw 'Browser'}
  python -B studio/carry_leg_audit.py $run --study-sha256 $pins[$lane] --fit $legFit --held $leg $fit --workers 6
  if ($LASTEXITCODE -ne 2 -or !(Test-Path "$dir/qualification.json")) {throw 'Missing blocked result'}
}
```

Measured suffix `g21`, under `outputs/animation-recipes/`. The frozen upper fit is `e0e95468b7b446ae0d7d48fcb13d385a1960bec5e59a3e728640be2c7f57f6c5`.

| SHA-256 | Standard | Short |
| --- | --- | --- |
| Leg GLB | `1c05c62bc05fafba02add5ae440f94398e5fb5688ab0ab44be34ab96114d8483` | `cfb1441ad0afe481390b803a80f10b35880669c128287782c99a7e1bf55abdc7` |
| Held GLB | `37a5988cb82786ce6dfd912523941be5b9847bdad85a536d44bf48a6ef2fdced` | `a62ea25bb259b31ff4d7c3f850aa1a39506fd8cfee9b2ec4d516105171c36623` |
| Measured qualification | `e796f39a3a75a392f555f851bd49865add26d3d57c5df98c7cc8ab091181bda8` | `a456e74761ffb073ad60730627939a5f849fa82fff61dd2625f59b3b5a04d4f7` |

## Verification boundary

[Standard](../../../outputs/animation-recipes/carry-upper-g21-standard/qualification.json) and [short](../../../outputs/animation-recipes/carry-upper-g21-short/qualification.json) preserve the [verifier used for measurement](../../../work/mpfb-20261216-c21/measured-audit.py). Review found that a caller could supply a fresh digest for empty parity probes. The [final audit](../../../studio/carry_leg_audit.py) pins the two known studies before opening a held run. Use this entry point for qualification. The lower-level loader assumes a trusted digest. Console output now separates the lower masks, upper incident strain and whole strain. The historical JSON `lower_shape_pass` includes the incident check.

The [final replay](../../../work/mpfb-20261216-c21/recheck.log) verified both exact plans and 41 inherited probes each, rejected repinned empty probes and invalid pins, recomputed both 234-row summaries and remeasured six poses per stride including the endpoint, 0.413, 1.383 and an irregular time. The 12 rows matched byte for byte. Original receipts retain their verifier hash. A fresh run will have a different qualification hash. No second full audit was run after that guard and reporting change.

* Before the final guard, `python -m unittest discover -s tests -v` with the private curl fixture passed 988/988 in 1,084.209 s. [62 mutation checks](../../../work/mpfb-20261216-c21/negative.json) refused. After the guard and two more tests, `python -m unittest discover -s tests -p 'test_carry*.py' -v` passed 35/35 in 55.140 s. The enlarged full suite was not rerun.
* Final `node --test tests/*.test.mjs` passed 111/111. Isolated `python -S tests/source_gate.py` passed 157 Python and 80 Node with 731 source hashes. Zero skips. Hosted CI and supervisor regression unverified.
* Machine receipt `work/mpfb-20261216-c21/result.json`. Six protected hashes, nine read-only app hashes and 26,481 prior scoped digests and modification times matched. No wider custody claim. No Flutter, branch, Git write, publication or approval action.

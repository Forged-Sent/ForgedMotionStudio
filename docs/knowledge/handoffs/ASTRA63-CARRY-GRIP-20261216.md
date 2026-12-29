# Two-dumbbell carry grip qualification · 16 December 2026

**PARTIAL. Six registered contacts PASS on both hands. Transfer to Studio FAIL. Loaded gait and release BLOCKED.**

Cycle 7 started at `f827ede902ced719e8e16365630313d6a02f386f` on `codex/astra63-motion-continuation-20261214-235506`, draft PR #7 over #6 and #5. The two exported files are private diagnostic derivatives. Studio still generates the four-patch carry. The [consumer contract](ASTRA63-FNS-CONSUMER-READY.md) still refuses carry, curl and any unconfirmed exercise. No app integration, new recipe, release or human approval.

## Inspect the result

| Same phase in Chromium | Earlier hold | Registered hold |
|---|---|---|
| Left, 0.413 s | [320 px](../../../work/mpfb-20261216-c7/standard-chromium/before-201-l-palm-320.png) | [320 px](../../../work/mpfb-20261216-c7/standard-chromium/after-201-l-palm-320.png) |
| Right, 1.383 s | [320 px](../../../work/mpfb-20261216-c7/standard-chromium/before-202-r-palm-320.png) | [320 px](../../../work/mpfb-20261216-c7/standard-chromium/after-202-r-palm-320.png) |
| Left, 1.383 s | [960 px](../../../work/mpfb-20261216-c7/standard-chromium/before-202-l-palm-960.png) | [960 px](../../../work/mpfb-20261216-c7/standard-chromium/after-202-l-palm-960.png) |
| Short stride, 0.400 s | [Oblique](../../../work/mpfb-20261216-c7/short-chromium/before-50-oblique-320.png) | [Oblique](../../../work/mpfb-20261216-c7/short-chromium/after-50-oblique-320.png) |

[Front MP4](../../../outputs/animation-recipes/carry-grip-g7b-standard/front.mp4) · [Side MP4](../../../outputs/animation-recipes/carry-grip-g7b-standard/side.mp4) · [Short stride](../../../outputs/animation-recipes/carry-grip-g7b-short/front.mp4) · [Measured results](../../../work/mpfb-20261216-c7/readings.json) · [Cycle receipt](../../../work/mpfb-20261216-c7/result.json)

The two fingers that previously hung below the shaft now curl around it. A head obscures some thumb and palm detail. The wrist framing cuts off the lower fingers. The [hip and knee](../../../work/mpfb-20261216-c7/standard-chromium/after-202-oblique-960.png) remain visibly pinched and the leading foot reaches the left crop in the [last side frame](../../../outputs/animation-recipes/carry-grip-g7b-standard/capture/frames-side/0039.png). The recordings contain the existing technical body. Keep them in local review.

## Source and boundary

The exact [two-dumbbell packet](../../../reference-library/packets/farmers-carry-two-dumbbells.md) is a proposal. The [related catalog record](../../../reference-library/exercises/carry/farmers-walk.md) covers paired carry handles. The [six cached views](../../../work/reference-media/previews/3a41d7e20e7a39db2777db36562b101cb297367531d5a0edb2b814c3c5e4b8a0.png) show long loaded implements, pickup and partial walking with hidden finger detail. No measured dumbbell seat, simultaneous front and side take, full cycle, performer grant or load evidence. No reference pixels went into either derivative.

Both 1.6 s controls derive from the same CC0 Mesh2Motion Walk, SHA-256 `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c`, normalized `5ef74bc82759d55d3cde9bb06479f1d6f97ec475c3e3b42f6c0f70b0efbcf5ef`. The held-out 0.98 m control has a different pelvis trajectory and 55% swing scale. It is a stress test of transfer within Walk. No different performer, loaded source, setup or stopping sequence was established.

- MPFB 2.0.16 bind `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`. MIT dumbbell `eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d`. The [earlier neutral calibration](SOL-MAX-HAND-SYSTEM-EVENING.md#cycle-010--bilateral-neutral-grip-holdouts) supplies static bilateral manifest `cd97635668fc2b4a2260b549e6a5de966735fdf67d6572ca82e0f7d949953585`. All nine notice and attribution files matched. Each study records the source and tool fingerprints.
- The [exporter](../../../studio/carry_grip_stride.py) reuses the calibrated 19 digit and metacarpal rotations per hand, wrist-relative tool seats and two disjoint static sparse position and normal targets. Position rows L/R 8,334/8,331 and normal rows 8,391/8,386. Only weight rows 3204, 26598, 26619 and 58765 use the earlier right-index repair. All 163 joints, joint slots, inverse binds, original binary prefix, base positions, materials, triangles, wrist transforms and animation samplers remain. No new moving bones. The centers move about 23.999 mm relative to the old seats.
- The first short export refused the standard clock. Reconstructing its original packed end time explains 17 differing float32 knots, maximum 0.119210 µs. Each of nine tracks must match its own exact clock. The [contact reader](../../../studio/carry_grip_contacts.py) reconstructs the exported document and binary, then applies the actual static shape weights before skinning. The [qualification](../../../studio/carry_grip_audit.py) grades the registered and older contacts separately.
- The [original four-patch study](SOL-MAX-HAND-SYSTEM-CYCLE-010.md) and newer 1.6 and 2 s Studio /4 ZIPs reopened with BLOCKED verdicts. All three had matching body attributes, default transforms, rotation and translation values across 101 keys, and retained their old faces. The 2 s clock differs. [Archive and component comparisons](../../../work/mpfb-20261216-c7/ablation.json). No 2 s replacement recording was made.

## Contact decision

Every stride used 101 actual keys, 100 adjacent midpoints, the earlier 0.413 and 1.383 s controls and 31 new deterministic offsets. For each welded patch, at least three edge-connected faces must each pass at all three corners and centroid on the exposed finite shaft, closest opposing normal dot ≤ −0.5, gaps ≤2 mm for digits or ≤5 mm for palm and thumb. The original analytic shaft test, calibrated face IDs, solid entry, crossing and hand deformation checks also run. Strict mount and hand drift <10⁻⁵, neutral wrist error <0.001°, inward palm >0.8, positive leg, head and pair clearance. Measured geometric proximity cannot establish grip force.

| Shared connected faces, palm / thumb / index / middle / ring / little | Left | Right |
|---|---|---|
| Earlier hold | 172 / 13 / 0 / 0 / 18 / 4 | 171 / 12 / 0 / 0 / 18 / 4 |
| Registered hold | 100 / 40 / 19 / 9 / 14 / 11 | 100 / 41 / 19 / 9 / 14 / 11 |
| Original analytic faces lost, union | 75 / 0 / — / — / 15 / 4 | 74 / 0 / — / — / 15 / 4 |

Both registered grips kept every one of their own face IDs across 468 poses. Index and middle closest gaps changed from 38.395 and 46.598 mm to 0.074 and 0.277 mm. Largest qualifying digit and palm/thumb samples were 1.996923 and 4.967786 mm. Least opposed dot −0.676249. Hand edges 0.578204–1.609766×. No measured solid entry or proper incident hand crossing. Added weld separation zero. Hand drift ≤0.151 µm, wrist error zero, inward palm ≥0.93465. Minimum head gaps 0.500 and 1.019 mm, leg clearance ≥53.917 mm, tool pair ≥470.910 mm.

**Retain the original failure.** Applying the [existing face test](../../../studio/carry_loaded_geometry.py) to the old named IDs passed on each parent. It failed on the replacements at **234/234 times per stride**. The table reports this analytic test separately from membership in the new largest connected finite patch. The combined `grip_transfer_pass` is false. No receiver, pin or acceptance rule was relaxed.

At 0.413 s moving only the seats left only palm contact. Transferring just index and middle rotations left the index unseated with 10/14 solid entries L/R. All digit rotations without the new seats or fields produced up to 24.876 mm penetration. New seats and rotations without the surface fields still reached 2.398 mm penetration. The complete pair cleared entry. Removing the four-row repair alone still kept all six groups in this pose. It does not explain closure. [Ablations](../../../work/mpfb-20261216-c7/ablation2.log).

At the same pose a 3 µm displacement along each selected shaft facet normal preserved the 19 index faces. At 4 µm face 64947 on the left and 12622 on the right dropped out on both strides. Treat the margin as narrow. [Perturbations and 66 rejected evidence changes](../../../work/mpfb-20261216-c7/negative.json).

## Foot support and skin

All 201 original stance and lower-body results per control reproduced exactly. Interleaved probes keep the original intervals in the test. Original and changed non-hand vertices were identical. Minimum floor ≥0.0594 mm, maximum absolute support gap ≤0.309800 mm, flat drift ≤0.011617 mm, adjacent witness travel ≤0.042501 mm, swing clearance >44.93 mm and stride-relative seam ≤0.151 µm. Gates retain the 1 mm floor, support and slip limits, >25 mm swing and strict <10 µm seam after translation.

| Stride | Hip failures, minimum / maximum | Knee failures, minimum | Ankle failures, minimum |
|---|---|---|---|
| 1.12 m | 234/234, 0.050509 / 4.029216× | 234/234, 0.185120× | 26/234, 0.413844× |
| 0.98 m | 234/234, 0.099497 / 3.462519× | 220/234, 0.213614× | 0/234, 0.529634× |

Edges ≥0.5 mm must stay within [0.5, 2]×. Faces with rest area >10⁻¹² m² must retain ≥10%. Up to six hip and five knee faces collapsed on the longer stride. At 1.383 s edge 17480–69822 spans 0.050509×. With identical mean weights on its ends the linear term alone predicts 0.942188×. Knee edge 49685–61306 at 0.400 s gives 0.185120× versus 0.775447×. The [bone contributions](../../../work/mpfb-20261216-c7/negative.json) isolate the spatial weight changes. No weight edit on either leg.

## Reproduce

Use fresh run names from the repository root with the pinned local inputs. Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Node 22.19.0, Khronos 2.0.0-dev.3.10, Blender 4.5.11 LTS `4db51e9d1e1e`, Chromium 145.0.7632.6, FFmpeg 2025-10-01 `1a02412170`. The exporter and completed audit intentionally exit **2**. Require the respective receipts. A syntax or usage error is not a completed diagnosis. Missing or changed inputs must stop the run.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$blender = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
foreach ($lane in @('standard','short')) {
    $run = "carry-grip-replay-$lane"
    $folder = "outputs/animation-recipes/$run"
    python studio/carry_grip_stride.py $run $lane
    if ($LASTEXITCODE -ne 2 -or !(Test-Path "$folder/study.json")) { throw 'Export failed' }
    $pin = (Get-FileHash "$folder/study.json").Hash.ToLowerInvariant()
    node studio/validate_gltf.mjs "$folder/carry.glb"
    if ($LASTEXITCODE) { throw 'Validation failed' }
    & $blender --background --factory-startup -t 2 --python-exit-code 1 -P studio/carry_native.py -- $run
    if ($LASTEXITCODE) { throw 'Native parity failed' }
    node studio/carry_capture.mjs $run
    if ($LASTEXITCODE) { throw 'Browser parity failed' }
    python studio/carry_grip_audit.py $run --study-sha256 $pin --workers 7
    if ($LASTEXITCODE -ne 2 -or !(Test-Path "$folder/qualification.json")) { throw 'Audit failed' }
}
~~~

Here the expensive measurement ran separately with seven workers using the same `measure` function in [the launcher](../../../work/mpfb-20261216-c7/qualify.py). The audit consumed its independently recorded `--contacts-sha256` in place of `--workers`. Use only the explicit study and contact digests below for these local files. Consumer reports and recordings can vary with timestamps and GPU. The earlier standard `audit.json` predates the original-ID replay. Use **qualification.json** for both verdicts.

| File under `outputs/animation-recipes` | SHA-256 |
|---|---|
| Standard parent | `477b8ad45b1563b1ea0cb88f480c2dc4313fa769a0a8747cfe06be40a93982a2` |
| [Standard derivative](../../../outputs/animation-recipes/carry-grip-g7b-standard/carry.glb) | `a6b61dd74cf05fc1f0d20b1b26e92b720c19d83fd732d23360466cb18d18f386` |
| [Standard study](../../../outputs/animation-recipes/carry-grip-g7b-standard/study.json) | `bf1dd88cc0c4568c5834d68d3ad8e517edd3091ff35fd283155fe8fefc653ab9` |
| [Standard contacts](../../../outputs/animation-recipes/carry-grip-g7b-standard/contacts.json) | `d92f03ac02a8dc095086c4dd80d08ca849801109525d980536d98c7afe5336d0` |
| [Standard qualification](../../../outputs/animation-recipes/carry-grip-g7b-standard/qualification.json) | `975127ebcc0d18f3ba0f50f452440822a0de79e7d2ba39c950d70c332ddaea4a` |
| Short parent | `539556e5edc13ebcebd8cc4b15a3292c6bb7a18dd65c08e8a42c4026b1c03de3` |
| [Short derivative](../../../outputs/animation-recipes/carry-grip-g7b-short/carry.glb) | `ecc4b9e08af73e7e6646e50d2cfd2219de2f657d1ab1555a05a7b4ca54922a7a` |
| [Short study](../../../outputs/animation-recipes/carry-grip-g7b-short/study.json) | `adbd7b349fa1084b1b58d739af1d6a9aa7a84ed31e6ec858302b797e05aed923` |
| [Short contacts](../../../outputs/animation-recipes/carry-grip-g7b-short/contacts.json) | `9da1e6ebdda9d68afd9b905d58a83fa6899567a406f06f2649b2076c56567ba1` |
| [Short qualification](../../../outputs/animation-recipes/carry-grip-g7b-short/qualification.json) | `9bb63f71f615720b29541254ff096d895f6de88c7366539e20a3e49411bcf5d9` |

## Playback, checks and decision

- Both Khronos reports have zero errors, one inherited skin-node warning and four zero-weight joint warnings from retaining the original slots. The ordinary carry readers passed 41 probes each, including ten off-grid. Chromium captured two 40-frame H.264 films per stride at 320 × 320, 25 fps. Minimum frame PSNR 47.01 dB against 34 dB. All saved frame hashes checked.
- The independent [packed-key replay](../../../work/mpfb-20261216-c7/dense3.py) checked 70,325 indexed vertices, 163 heads and both implements at 234 instants per stride at 24 and 25 fps in Blender. Equipment uses symmetric nearest surface vertices. Peaks 1.751531 and 1.733180 µm. [Blender patch replay](../../../work/mpfb-20261216-c7/native-faces.json) checked the 387 registered faces on 15 poses per clock and stride. All 23,220 face observations retained their IDs. Maximum qualifying digit gap 1.997256 mm.
- The [browser replay](../../../work/mpfb-20261216-c7/dense.mjs) used the actual float32 endpoint for the seek cap. [Standard](../../../work/mpfb-20261216-c7/standard-chromium/readback.json) and [short](../../../work/mpfb-20261216-c7/short-chromium/readback.json) gave 936 exact seeks across 320 and 960 px, maxima 0.739315 and 0.375296 µm. The same error measurements reproduced at both widths. All 336 before/after capture digests matched their files. Physical phones and uninterrupted between-sample contact are NOT VERIFIED.
- The [curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) lacks synchronized standing views and measured peak contours. The [existing review](SOL-MAX-HAND-SYSTEM-CYCLE-013.md) remains BLOCKED. The [new read-only replay](../../../work/mpfb-20261216-c7/curl-reopen/journey.json) synchronized ten frames and rejected ten opens. The [right profile](../../../work/mpfb-20261216-c7/curl-reopen/right-peak-320.png) and prior close-up still show a deep inner pocket and rounded elbow. No path or curl generator change. The [apparel review](ASTRA63-APPAREL-FIT-20261214.md#morning-review) remains squat-only. No new use of the owner's graphics.
- The earlier supervisor regression reported eight access errors on `outputs/realistic-athlete/v1/athlete.glb` and 12 skips. The fixture was readable here. The supervisor's next run, hosted CI and the separate Studio first-draw WebGL failure are NOT VERIFIED here. The supervisor owns all Git updates. No permission changes.

## Regression and custody

The [ten new tests](../../../tests/test_carry_grip_stride.py) include real MPFB reconstruction and divergent left and right contact loss. [Python discovery](../../../work/mpfb-20261216-c7/python-final.log) went from 847 to 857 passing tests in 716.593 s with the existing curl review pinned. [Node](../../../work/mpfb-20261216-c7/node.log) passed 59/59. The [isolated source gate](../../../work/mpfb-20261216-c7/source.log) passed 62 Python and 28 Node tests. Zero skips. These local results do not establish hosted CI.

~~~powershell
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip').Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
python -S tests/source_gate.py
~~~

In the [evidence directory](../../../work/mpfb-20261216-c7/), `second.log` records the short clock refusal. The first short validator, Blender and browser jobs had no input. Only the two `g7b` runs above count. The first dense helper had a syntax error. The first archive comparison mixed NumPy and Python time scalars. The corrected replay used Python floats on both sides and exact equality. The first synthetic side-specific contact test placed a sample on a floating-point boundary. It now brackets 2 mm at 1.5 and 2.5 mm. The geometric limit is unchanged. See `standard-dense-25.log`, `ablation.log`, `targeted2.log` and `targeted3.log`.

**Studio custody PASS within scope. External comparison FAIL.** [Opening](../../../work/mpfb-20261216-c7/before.json), [05:27 comparison](../../../work/mpfb-20261216-c7/after.json) and [post-suite verification](../../../work/mpfb-20261216-c7/post-suite.json) agree on six protected hashes and 4,627 earlier files by SHA-256 and modification time. Seven of nine read-only Flutter hashes matched, including both data files and the library. The hashes for `workout_page.dart` and `workout_view_model.dart` changed, with observed modification times at 05:24:48 MST. The comparison exited 1. The same two differences remained after the suite. I made no writes to Flutter and did not identify the writer. Leave those changes in place and recheck the app contract before any future integration. No Git writes or branch changes.

**Next.** Keep both earlier seats and required faces fixed while testing a constrained index and middle fit. Reject head or shaft entry, lost witnesses and new strain before exporting. Independently address the hip and knee weight gradients with the same sole controls. Obtain matched, rights-cleared loaded footage and separate human technique, anatomy, safety, appearance, artwork and redistribution decisions before any adoption.

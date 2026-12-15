# Multi-exercise Studio | Independent review · 12 Dec 2026

**FMS-07 · PARTIAL.** [Exercise Studio](http://127.0.0.1:8765/studio/exercise_studio.html) generated two exercises locally. The generic CLI can misidentify a relabeled curl. Carry rebuilds failed exact camera equality. Movement, anatomy, appearance, redistribution and release still require human review.

Reviewed `codex/astra63-multi-exercise-20261212-055646` from `a46f02b` through `6466f5c` (capture), `f8cc089` (rebuild) and `161f51ed15a4fd40e73db288a7a41007d6343c80` (curl proof). Review edits are uncommitted. Evidence links require the local ignored [review folder](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/).

## Chromium at both widths

| Exact variation | 960 px | 320 px | Verified boundary |
| --- | --- | --- | --- |
| `air-squat` | [Counterbalance 3 s](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/main/squat-960-preview-960.png), [Low arm 3 s](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/low/squat-960-preview-960.png) | [Low arm 4 s](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/main/squat-320-preview-320.png), [Counterbalance 4 s](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/counter/squat-320-preview-320.png) | **PASS** for synthetic generation at 30 fps, one ZIP per camera. Hip and knee intersections remain at depth. |
| `farmers-carry-two-dumbbells` | [1.6 s stride](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/main/carry-960-preview-960.png) | [2 s stride](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/main/carry-320-preview-320.png) | **PASS** for diagnostic generation at 25 fps, both cameras in one ZIP. Grip, loaded gait and hip/knee shape **BLOCKED**. [Left](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/main/carry-960-left.png) and [right](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/main/carry-960-right.png) index and middle fingers miss the handles. |
| `standing-single-arm-dumbbell-supinated-biceps-curl` | [Peak](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/picker-final/oblique-peak-960.png) | [Peak](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/picker-final/right-peak-320.png) | **Review only**, 2 s at 24 fps. Inner elbow pocket and outer bulge still block generation. |
| `high-bar-barbell-back-squat` | [Planned](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/main/pending-960.png) | [Planned](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/main/pending-320.png) | **PENDING**. Generate hidden and disabled here and on curl. A [wrong curl message](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/cross-reader.json) on forced high-bar upload now [identifies high-bar](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/cross-reader-final.json). |

[Same-screen builds](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/main/journey.json) showed progress, disabled resubmission, played 3D and both MP4s, downloaded ZIPs and SHA-256 files and reopened saved frames. [Fresh replay](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/endpoint-readback/readback.json) matched 24 presented frames. [320 px fit](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/paired/farmers-carry-two-dumbbells-320-fit.png) · [126 refusal checks plus six curl controls](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/faults/journey.json).

- **PASS for artifacts.** [Six settings](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/initial-comparison.json) matched cycle 012 on models, posters, 12 MP4s and 1,020 decoded frames. [Input checks](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/check/readback.json) matched 54 Low arm, 60 Counterbalance and 102 carry records. [All 18 models including controls](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/final-consumers.json) had zero glTF errors and one `NODE_SKINNED_MESH_NON_ROOT` warning each. Maximum errors were 2.011 µm in Blender 4.5.11 LTS and 0.330 µm in Chromium 145.0.7632.6.
- **PARTIAL for repeats.** [Four browser rebuilds](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/repeat/journey.json) issued new ZIP hashes. [Media](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/comparison.json) matched all 600 decoded frames and 24 presented samples. [Strict checker exited 1](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/recheck.log). [Per-run comparison](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/parts/individual.json) passed both squats. Against cycle 012 only the frame-zero hand camera and target coordinates differed, by 2.78 × 10⁻¹⁷ m on the right at 960 and 8.33 × 10⁻¹⁷ m on the left at 320. [Sixteen seeks](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/camera-paths/journey.json) reproduced the dependence on starting frame. Wrist and knuckle coordinates and frame-zero canvas pixels matched within each width. The gate remains unchanged.
- **Original routes.** [Four cached squats and eight downloads](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/legacy-input/cached/result.json), [existing carry](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/legacy-existing/journey.json) and [isolated curl](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/portable-final/journey.json) passed. [Legacy carry](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/legacy-carry/journey.json) timed out after 480 s with no sealed ZIP. [Fresh retry](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/legacy-retry/journey.json) generated 1.6 s and reopened.
- **WebGL.** [24 returns per width](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/wrist/journey.json) held 11 buffers, 8 textures and 3 VAOs. Created 487/193/138, deleted 476/185/135. Withheld deletes added 14/6/4. Teardown left zero tracked objects including context invalidations. Driver memory **NOT VERIFIED**. [Exercise switching](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/variation-switch/journey.json) also held steady. [Failed capture](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/receipt-custody.json) preserved all 12 files.

## Curl integrity

[Authentic study](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/curl-check/readback.json) verified 140 inputs, 569 sampled times and 48 frames. [Both readers](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/historical/journey.json) opened eight historical studies and refused ten. [Rehashed controls](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/isolated-controls/controls.json) passed envelope checks. [Live picker](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/release-check/journey.json) refused 18 conflicts per width covering stale media, pad witnesses and totals, missing pose, model SHA/bytes, ID, native, browser and rights evidence. The original and a manifest-only repack opened with engineering **BLOCKED**.

**Fixed here.** The [test helper](../../../tests/test_curl_review.py) now preserves unchanged report bytes after a [false failure](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/controls.log) from rewriting Blender JSON. The [page](../../../studio/curl_review.js) initially accepted [old replies](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/stale-before/journey.json) and [copied proofs missing reports](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/binding/journey.json) under simulated HTTP success. It now checks the pinned model study against the selected ZIP and rejected [eight stale replies](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/stale-final/journey.json) and [36 copied proofs](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/binding-final/journey.json).

**Open false acceptance.** Relabeling a curl as `air-squat` and supplying that same ID to [generic verify](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/declared-air-squat.log) returned integrity and contact PASS. [Exact curl](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/declared-standing-single-arm-dumbbell-supinated-biceps-curl.log) and [six HTTP cases](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/cross-reader-final.json) rejected it. Use dedicated receivers.

[Before](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/before.json) · [Media scan](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/final.json) · [Reviewed code and tools](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/source-review.json) · [Inventory](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/final-inventory.json) · [GitHub](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/remote.json). Six owner files and backups, 45 historical records, 2,886 pre-existing GLBs, 575 MP4s and 205 ZIPs matched. External repo unchanged. No push observed. [All new GLBs and MP4s](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/media-reuse.json) matched existing bytes, including those in 17 ZIPs with notices. A [GPU debug log](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/real/root-debug-131017.log) from the custom Chromium probe was moved intact out of the root.

## Reproduce from the repository root

With installed fixtures, use `python studio/serve.py --port 8765` for the URL above. Automated runs start separate servers. [509 Python tests](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/python-verified.log) and [33 Node tests](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/node-verified.log) passed.

~~~powershell
$d = (New-Item -ItemType Directory "work/overnight/review-$([guid]::NewGuid())").FullName
$env:FMS_EVIDENCE_ROOT = $d
$env:CHROME_LOG_FILE = "$d/chromium.log"
$env:OPENBLAS_NUM_THREADS = '1'
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path outputs/hand-capabilities/curl-path-evening-013-review/review.zip).Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
node studio/appearance_resources_smoke.mjs "$d/wrist"
python studio/curl_study_check.py $env:FMS_CURL_REVIEW_ZIP "$d/study" --sha256 $env:FMS_CURL_REVIEW_SHA256
node studio/curl_review_smoke.mjs $env:FMS_CURL_REVIEW_ZIP $env:FMS_CURL_REVIEW_SHA256 "$d/curl"
node studio/exercise_studio_smoke.mjs "$d/main"
python studio/exercise_journey_check.py "$d/main" "$d/check"
$controls = 'work/overnight/astra63-multi-exercise-20261212/cycle-001-mxkf6l9i/curl-controls'
node studio/exercise_faults_smoke.mjs "$d/faults" $controls "$d/main/squat-960.zip" "$d/main/carry-960.zip"
$prior = 'work/overnight/astra63-multi-exercise-20261212/cycle-012-0a8713d2/combined'
node studio/exercise_studio_smoke.mjs "$d/repeat" --rebuild-from $prior
python studio/exercise_journey_check.py "$d/repeat" "$d/recheck" --rebuild-from $prior
node studio/exercise_studio_smoke.mjs "$d/low" 960 air-squat low-arm
node studio/exercise_studio_smoke.mjs "$d/counter" 320 air-squat counterbalance
~~~

Local [control generator](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/isolated-controls.py) and [picker test](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/isolated-controls.mjs). The exact comparison uses the local cycle 012 folder. The CLI failure uses the preserved [relabeled ZIP](../../../work/overnight/astra63-multi-exercise-20261212/independent-1300/isolated-controls/variation.zip).

~~~powershell
$z = 'work/overnight/astra63-multi-exercise-20261212/independent-1300/isolated-controls/variation.zip'
python studio/animation_recipe_archive.py verify $z --variation air-squat --sha256 (Get-FileHash $z).Hash.ToLowerInvariant()
~~~

## Next

1. Bind generic verification to the embedded motion and model ID. The archiver is a pinned input. Requalify both carry clocks and retain historical checks.
2. Make [hand camera tracking](../../../studio/exercise_preview.js) repeatable across seek paths without losing manual pan or zoom. Rerun the strict comparisons.

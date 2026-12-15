# Motion continuation · 15 December 2026

## Cycle 1 · Shared MPFB strain

**PARTIAL. Jumping Jacks and Pushup remain BLOCKED.** The same four-influence field removed the 50 persistent edge failures in both clips and on a third motion. It introduced new failures elsewhere. Use these files for private, single-play comparison only. Movement, contact realism, appearance, anatomy, safety, commercial use and public release await human review.

Verified base `f877fe62cdee895628cb097cfa9a900f7dbd7f32` on child branch `codex/astra63-motion-continuation-20261214-235506`. The runner owns local checkpoints. No staging, commit, push, publication, catalog expansion, new generator or apparel transfer. The [previous handoff](ASTRA63-MOTION-SCALE-20261214.md) identifies the original archives. Their recipes pin the earlier tools. Use that revision for strict historical recipe replay.

### Open the new evidence

| Motion | Fresh local artifacts | Visual comparison |
| --- | --- | --- |
| Jumping Jacks · addon 40 | [GLB](../../../outputs/motion-clips/c1-20261215/jumping-jack/diagnostic.glb) · [MP4](../../../outputs/motion-clips/c1-20261215/jumping-jack/preview.mp4) · [ZIP](../../../outputs/motion-clips/c1-20261215/jumping-jack/diagnostic.zip) | [Before](../../../outputs/motion-clips/final-proof/jumping-jack/capture/front-start-960.png) · [After](../../../outputs/motion-clips/c1-20261215/jumping-jack/capture/front-start-960.png) · [Source](../../../outputs/motion-clips/c1-20261215/jumping-jack/capture/source-front-start-320.png) |
| Pushup · addon 50 | [GLB](../../../outputs/motion-clips/c1-20261215/push-up/diagnostic.glb) · [MP4](../../../outputs/motion-clips/c1-20261215/push-up/preview.mp4) · [ZIP](../../../outputs/motion-clips/c1-20261215/push-up/diagnostic.zip) | [Before](../../../outputs/motion-clips/final-proof/push-up/capture/side-extreme-960.png) · [After](../../../outputs/motion-clips/c1-20261215/push-up/capture/side-extreme-960.png) · [Source](../../../outputs/motion-clips/c1-20261215/push-up/capture/source-side-extreme-320.png) |
| Crawl · addon 11 | [Control](../../../outputs/motion-clips/c1-holdout/crawl-control/control.glb) · [Fit](../../../outputs/motion-clips/c1-holdout/crawl-control/diagnostic.glb) · [Study](../../../outputs/motion-clips/c1-holdout/crawl-control/study.json) | Unregistered stress test. No contact solver, wrist fit, exercise mapping or movement claim. |

The [batch receipt](../../../outputs/motion-clips/c1-20261215/batch.json) pins motion, GLB, video, captures and both reopened archives. SHA-256 `8bc90b5c7109f21791b94609c33994397add29a9aa059ab0025aa08822d2bce8`. Both ZIPs passed replay and integrity checks with diagnostic exit **2**. The jump ZIP has 86 entries and the push-up ZIP has 62. Keep the CC0 [motion](../../../motions/cc0/mesh2motion/LICENSE-CC0.md) and [MPFB](../../../studio/licenses/MPFB-ASSETS-CC0.md) notices, project and Three.js licenses. No owner artwork or external reference media are included.

### What caused the shared failures

The [edge audit](../../../studio/motion_clip_strain.py) independently scanned 178,215 MPFB edges of at least 0.5 mm against unanimated POSITION at 384 Hz and on the original off-grid schedule. It recovered 183 and 102 persistent edges. Their sorted intersection matches the [original 50 pairs](../../../work/overnight/astra63-motion-scale-20261214/final-review/shared-edges.json) exactly. Each clip had 46 persistently long and four persistently short edges on 83 unique vertex rows. [Jump traces](../../../outputs/motion-clips/c1-isolation/jumping-jack-edges.json) and [push-up traces](../../../outputs/motion-clips/c1-isolation/push-up-edges.json) include rest positions, four slots per vertex, times, joint contributions, lengths, ratios and the equal-weight control.

The export retains all 70,325 positions, topology, 163 joint names, inverse binds and animation bytes. These clips have 60 and 64 authored channels respectively. No morph targets. Largest reconstructed bind error was 1.041 µm. Wrist fitting did not touch the failing rows. The original 66-joint skin has different topology. Across its own 21,039 eligible edges, 80 jump and 58 push-up edges failed at least once, peaking at 2.406× and 2.349×. Its row numbers cannot identify MPFB faults.

For each edge, transporting the bind vector with the mean endpoint weights isolates rotation blending. The remainder is the difference in weights applied to the edge midpoint. Summing those weight changes down each joint subtree and multiplying by the difference between child and parent skin transforms gives an additive joint breakdown. The code reconstructs the original vector within 1e-10 m. Equalizing the two endpoint weights per edge while retaining all original poses cleared **all 55,000** shared failures. This local control cannot be used as a consistent mesh.

- **Jump 2823–44200, 0 s.** A 6.448 mm edge crosses from breast.R to upperarm02.R in slot four. The combined upper-arm weight jumps by 0.21449. Clavicle.R, upperarm01.R, spine01 and shoulder01.R contribute vectors of magnitude 18.21, 16.22, 14.71 and 9.95 mm. Ratio 9.23345×, equal-weight control 0.64649×, fitted 1.82638×.
- **Push-up 24225–64702, 37/24 s.** The 11.022 mm edge has spine01 dominant on both ends. The spine01 subtree mass changes by 0.4530, contributing 48.71 mm, and upperarm01.L contributes 34.63 mm. Ratio 6.36325×, control 0.95704×, fitted 1.78703×. Magnitudes do not add as scalars.

### One field and its limits

[Calibration](../../../studio/motion_clip_shoulder.py) welds coincident rows for fitting only, groups bones moving together, seeds same-side influences from bind adjacency, then minimizes edge error with displacement and smoothness penalties. It uses nine evenly spaced jump and five push-up poses, with no failing-pair lookup. The fixed 250-iteration budget was reached. Two runs reproduced [the field](../../../outputs/motion-clips/c1-shoulder-01/shoulder-fit.json) SHA-256 `c5f5039a56070164322efe443c674f797aad9d3fb49d4303e5ac4e6a1e8c982b`. On 8,234 changed rows, 8,224 weight rows and 8,175 joint-index rows changed. The standard export refuses a different pre-fit GLB, fit bytes, open seams or changed hand masks. Calibration and diagnostic paths leave the canonical athlete untouched.

| Decoded measurement, before → after | [Jump · 498 poses](../../../outputs/motion-clips/c1-isolation/jumping-jack.json) | [Push-up · 602 poses](../../../outputs/motion-clips/c1-isolation/push-up.json) | [Crawl · 665 poses](../../../outputs/motion-clips/c1-holdout/crawl-control/study.json) |
| --- | ---: | ---: | ---: |
| Failures on the 50 edges across all samples | 24,900 → 0 | 30,100 → 0 | 27,195 → 0 |
| Fitted range on those edges | 0.832–1.885× | 0.825–1.788× | 0.913–1.784× |
| Edges ever failing | 1,911 → 924 | 740 → 172 | 2,556 → 1,845 |
| Edges always failing | 183 → 0 | 102 → 0 | 809 → 419 |
| Whole-body peak | 9.233 → 4.535× | 6.363 → 2.420× | 14.413 → 14.413× |
| Newly failing edges / newly collapsed faces | 230 / 1 | 0 / 0 | 223 / 8 |
| Peak surface change at row 2465 | 88.679 mm | 33.269 mm | 75.204 mm |

The separate reconstructed-bind gate still fails **498/498** jump and **579/602** push-up samples. Full-body triangle collapses across samples fell from 2,072 to 735 on jump and stayed at 3,946 on push-up. Both now peak at edge 39297–70174 near the left hip. Every untouched row, including hand, wrist and foot witnesses, had zero measured displacement. All non-strain per-time fields matched the previous geometry reports exactly. No new crossing or pressure qualification.

**Negative controls.** At 11/12 s jump face 82456 drops from 1.18669 to 0.09430 of bind area. On Crawl, face 10446 at 617/384 s drops from 34.830 to 0.046 mm² with all three lengths individually passing. [Regression tests](../../../tests/test_motion_clip_shoulder.py) pin the shear failure. A separate [projected-area trial](../../../work/overnight/astra63-motion-continuation-20261214/c1/area.py) on the same training poses removed the 10 remaining jump patch collapse events. Crawl worsened from 389 to 1,009, with ten newly collapsed faces. **Rejected.** [Three-way measurements](../../../work/overnight/astra63-motion-continuation-20261214/c1/area-metrics.log) · [Held-out traces](../../../outputs/motion-clips/c1-area-01/held-out-edges.json). Crawl was held out from the initial fit. Its failures were known before the follow-up trial.

### Playback, technique and contacts

[Blender source adapter](../../../studio/motion_clip_source_curve.py) · [Jump scene](../../../outputs/motion-clips/c1-source-final/jumping-jack/source-curve.blend) · [Push-up scene](../../../outputs/motion-clips/c1-source-final/push-up/source-curve.blend) · [Independent readback](../../../work/overnight/astra63-motion-continuation-20261214/c1-source/final/readback.json)

Stock Blender 4.5.11 converts LINEAR quaternion intervals into separate scalar curves. The source decoder follows the spherical arc. Editing the imported rotation handles on 244 and 132 intervals retained every key coordinate and every nominal sample. Saved and reopened scenes passed all 498 and 602 probes, with skin/joint maxima of 1.340/1.145 and 1.603/1.819 µm. Jump at 0.966145833 s improved from 939.065 to 1.200 µm. **Stock jump still fails 373/498**, stock push-up passes. The adapted actions are separate and ineligible for the native source gate.

- **Jump.** The NASM packet describes feet together with arms down. The clip starts and ends wide overhead. No local publisher video. [Source hand](../../../outputs/motion-clips/c1-20261215/jumping-jack/capture/source-right-extreme-320.png) and [MPFB hand](../../../outputs/motion-clips/c1-20261215/jumping-jack/capture/right-extreme-320.png) both show an open hand with thumb apart. MPFB fingers look straighter. The wrist silhouette is unchanged from the control. The two flights occupy ticks 786–2287 and 2308–3812 at 3,072 Hz. Middle stance lasts 20 ticks. Left/right slip still reaches 1.093/1.079 mm at ticks 664/648, 210 ticks per foot over 1 mm. Source → MPFB seam 55.978 → 58.529 mm.
- **Push-up.** The six locally cached StrengthLog frames show palm and toe support. [Source hand](../../../outputs/motion-clips/c1-20261215/push-up/capture/source-right-extreme-320.png) and [MPFB hand](../../../outputs/motion-clips/c1-20261215/push-up/capture/right-extreme-320.png) have spread fingers. The sharp wrist crease, raised hips and limited toe support remain. Four patches stay in band for all 4,737 ticks, gap ≤0.102 mm and drift ≤0.080 mm. Seam 21.026 → 19.715 mm.

The original floor failures remain 98/481 and 593/593. No retiming, endpoint stitch, support edit or change to thresholds. The [original comparison](ASTRA63-MOTION-SCALE-20261214.md) retains source and reference conflicts. [Matched Blender hands](../../../work/overnight/astra63-motion-continuation-20261214/c1-source/final/hand-views) show about 1.87 px of jump fingertip movement at 960 px under the interpolation change and less than 0.015 px push-up thumb movement. These are technical comparisons only.

### Reproduce on this workstation

Use new run names. Outputs are ignored. The pinned MPFB parent is `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`. The CC0 addon is `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95`. Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Node 22.19.0, Chromium 145.0.7632.6, Blender 4.5.11 LTS 4db51e9d1e1e, Khronos 2.0.0-dev.3.10, FFmpeg 2025-10-01 1a02412170. The calibration returns 0 for exact bytes. Each diagnostic command returns 2 on completion.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
python studio/motion_clip_shoulder.py fresh-fit
python studio/motion_clip_review.py retarget fresh-batch motion/cc0/jumping-jacks motion/cc0/pushup --inventory final-registry --inventory-sha256 bf5c2c5f824c507595acafa2d1464f04b1cf9f2adee745bddcee1bdee27fd1a5 --wrist-fit thumb09 --shoulder-fit fresh-fit
python studio/motion_clip_strain.py fresh-batch fresh-edges
python studio/motion_clip_holdout.py fresh-holdout fresh-fit --isolation fresh-edges
python studio/motion_clip_source_curve.py fresh-source jumping-jack
python studio/motion_clip_source_curve.py fresh-source push-up
~~~

### Verification and independent review

- [Dense Blender](../../../work/overnight/astra63-motion-continuation-20261214/c1/dense.log) ran the [independent decoder](../../../work/overnight/astra63-motion-continuation-20261214/c1/dense.py) against both written MPFB models. Jump 498/498 and push-up 602/602 passed at 10 µm. Maxima for skin/joint were 3.012/2.717 and 3.442/3.074 µm. [Crawl](../../../outputs/motion-clips/c1-holdout-traced/crawl-control/blender-parity.json) passed 17 poses at 3.770/3.492 µm. The [repeat with shared IDs](../../../outputs/motion-clips/c1-holdout-traced/crawl-control/study.json) reproduced both holdout GLBs, bake, normalized motion and source receipt byte for byte. The two selected exports, two Crawl skins and both original-source selections each passed Khronos validation with zero errors and one warning. MPFB reports a non-root skinned mesh.
- [Jump Chromium](../../../outputs/motion-clips/c1-20261215/jumping-jack/browser.json) and [push-up Chromium](../../../outputs/motion-clips/c1-20261215/push-up/browser.json) checked front, side, hands and feet at 960 and 320 px. Each rig passed 35 and 19 poses per width. MPFB maximum errors were 0.436/0.241 µm, source 0.529/0.322 µm. [Pixel repeatability](../../../work/overnight/astra63-motion-continuation-20261214/c1/results.json) is PARTIAL. Three jump and four push-up source screenshots changed by one or two pixels each, at most 30/255 per channel, all at 960. The shoulder can also change the crop background and shadow. Repeated Blender buffers matched, scene file bytes varied and [one of eight hand renders](../../../work/overnight/astra63-motion-continuation-20261214/c1-source/final/repeated-pixels.json) differed at one pixel by 2/255.
- [Python](../../../work/overnight/astra63-motion-continuation-20261214/c1/python-final.log) 664/664 with the pinned curl ZIP. The first run skipped 12 tests without it. [Shoulder tests](../../../work/overnight/astra63-motion-continuation-20261214/c1/shoulder-final.log) 9/9 include one additional ID substitution test added after full-suite discovery. [Node](../../../work/overnight/astra63-motion-continuation-20261214/c1/node.log) 47/47. Use `python -m unittest discover -s tests -v` and `node --test tests/*.test.mjs`. Set `FMS_CURL_REVIEW_ZIP` to `outputs/hand-capabilities/curl-path-evening-013-review/review.zip` resolved from the repository and `FMS_CURL_REVIEW_SHA256` to `5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf`.
- Fresh Chromium [research](../../../work/overnight/astra63-motion-continuation-20261214/c1/research/journey.json), [curl file picker](../../../work/overnight/astra63-motion-continuation-20261214/c1/curl/journey.json) and [v16 with v11 fallback](../../../work/overnight/astra63-motion-continuation-20261214/c1/fit/journey.json) passed. The [builder readback](../../../work/overnight/astra63-motion-continuation-20261214/c1/builder-readback/readback.json) reopened the prior 3 s counterbalance and 4 s low-arm squats and 1.6/2 s carries, 600 frames. No fresh generation of those four. Existing carry and curl vetoes and high-bar disabled status stand.
- A separate read-only reviewer independently checked the shared rows on all three clocks, source reopens and the new face regressions. No lower-cost tier or billing comparison was established. Cycle review is separate from scheduled overnight review and human sign-off. All six protected files retained their starting SHA-256.
- [First-stance check](../../../work/overnight/astra63-motion-continuation-20261214/c1/support-bound.json) found both sole witnesses entering at tick 546. At tick 648 the measured fore-aft drifts are +1.084 and +1.077 mm. The best common translation at that instant would leave 0.063 mm on this pair alone. This gives no guarantee for other active points, the complete stance, source fidelity or the next landing. No root edit was applied.

### Next milestones

1. Before another fit, inspect localized shear and preserve a fresh motion for blind validation. Retain both failed trials. Examine hip edge 39297–70174, then the jump sole witnesses 30159/54663 entering at tick 546. Keep the stock importer result visible.
2. For 25 variations, require exact source and rights matches, reviewed contact policies and a held-out replay for each family. For 50, require cross-family shape, support and loop measurements on internal builds. For 100, require reliable recipe replay and independent human movement and appearance decisions per variation. These are proposed evidence milestones. The research catalog stays at 139 variations across 91 families.

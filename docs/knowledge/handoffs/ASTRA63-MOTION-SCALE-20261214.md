# Motion source intake and MPFB diagnostics | 14 December 2026

## Independent final review

**PARTIAL · 14 December 2026 MST.** One adapter reproduced two recognizable movements. **Both exercises remain BLOCKED.** The [two assessments](../../../work/overnight/astra63-motion-scale-20261214/final-review/reopened.json) and [batch replay](../../../work/overnight/astra63-motion-scale-20261214/final-review/verify-batch.log) returned 2 with integrity **PASS**. No new Studio generators. Human visual, anatomical, biomechanical, safety, commercial-use and release approvals remain pending.

| Clip, zero-based addon index | Named movement · PARTIAL | Why promotion is blocked |
| --- | --- | --- |
| [Jumping Jacks 40](../../../outputs/motion-clips/final-intake/jumping-jack/assessment.json) | Two flights. Arms drop as feet close and rise as they spread. Ankle span 179–849 mm in source and 220–906 mm on MPFB. | Starts and ends wide overhead, hands apart. Original Blender playback, floor, stance slip, direction fidelity, strain and loop fail. |
| [Pushup 50](../../../outputs/motion-clips/final-intake/push-up/assessment.json) | Both elbows flex from 3.57° to 125.49° as the body lowers and returns. Head lowest at 0.75 s. MPFB palm and toe contacts **PASS**. | Original floor, direction fidelity, strain and loop fail. Raised hips, angular wrist crease and limited toe contact need review. |

Front and side views agree on the movement families. The [jump packet](../../../work/overnight/astra63-motion-scale-20261214/final-review/jumping-jack.json) and [NASM description](https://www.nasm.org/resource-center/exercise-library/jumping-jacks) give a narrow, arms-down setup. The clip reaches it mid-cycle. Landing video remains unverified. Six cached [StrengthLog](https://www.strengthlog.com/push-up/) frames support the [push-up comparison](../../../work/overnight/astra63-motion-scale-20261214/final-review/push-up.json). At depth, pelvis offsets from the shoulder–ankle line are 66 mm in source and 108 mm on MPFB, with different landmarks.

### Open the final evidence

Run `python studio/serve.py --port 8765` from the repository root for [Studio](http://127.0.0.1:8765/studio/exercise_studio.html#air-squat). Research shows **cycle05**. These [tested viewers](../../../work/overnight/astra63-motion-scale-20261214/final-review/links/journey.json) preserve phase across source and MPFB at 960/320 px. **final-proof** files are local and Git-ignored.

| Diagnostic | Local playback and screenshots | Export and normalized input | Private archives |
| --- | --- | --- | --- |
| Jump | [Viewer at landing](http://127.0.0.1:8765/studio/motion_clip_view.html?run=final-proof&variation=jumping-jack&sha256=02339e913f6d5f3c344ecab82f44b771809b018f928ac5c8a4dfeabf1e08e624&view=front&time=0.7447916666666666) · [flight 960](../../../outputs/motion-clips/final-proof/jumping-jack/capture/front-q3-960.png) · [landing 320](../../../outputs/motion-clips/final-proof/jumping-jack/capture/front-landing1-320.png) | [GLB](../../../outputs/motion-clips/final-proof/jumping-jack/diagnostic.glb) · [MP4](../../../outputs/motion-clips/final-proof/jumping-jack/preview.mp4) · [motion](../../../outputs/motion-clips/final-proof/jumping-jack/motion.json) | [Diagnostic](../../../outputs/motion-clips/final-proof/jumping-jack/diagnostic.zip) · [captures](../../../outputs/motion-clips/final-proof/jumping-jack/captures.zip) |
| Push-up | [Viewer at depth](http://127.0.0.1:8765/studio/motion_clip_view.html?run=final-proof&variation=push-up&sha256=2365ff2fe523dded0a4deea42198da579f269836893a935695101d07da204466&view=side&time=0.75) · [side 960](../../../outputs/motion-clips/final-proof/push-up/capture/side-extreme-960.png) · [hand 320](../../../outputs/motion-clips/final-proof/push-up/capture/right-extreme-320.png) · [toes 320](../../../outputs/motion-clips/final-proof/push-up/capture/right-foot-extreme-320.png) | [GLB](../../../outputs/motion-clips/final-proof/push-up/diagnostic.glb) · [MP4](../../../outputs/motion-clips/final-proof/push-up/preview.mp4) · [motion](../../../outputs/motion-clips/final-proof/push-up/motion.json) | [Diagnostic](../../../outputs/motion-clips/final-proof/push-up/diagnostic.zip) · [captures](../../../outputs/motion-clips/final-proof/push-up/captures.zip) |

**Exact source and rights ledger** — [inventory](../../../outputs/motion-clips/final-registry/inventory.json), [jump source](../../../outputs/motion-clips/final-proof/jumping-jack/source.json) and [recipe](../../../outputs/motion-clips/final-proof/jumping-jack/recipe.json), [push-up source](../../../outputs/motion-clips/final-proof/push-up/source.json) and [recipe](../../../outputs/motion-clips/final-proof/push-up/recipe.json). [Independent rights and archive readback](../../../work/overnight/astra63-motion-scale-20261214/final-review/archives.json) matched the original pack, motion notice, MPFB, project and Three.js files inside both diagnostic ZIPs, all 216 recipe references and both capture archives. [Batch JSON](../../../outputs/motion-clips/final-proof/batch.json) records full normalized, GLB, MP4 and ZIP hashes.

| Local input | SHA-256 |
| --- | --- |
| [Mesh2Motion addon](../../../motions/cc0/mesh2motion/human-addon-animations.glb), 75 clips, both selections here | `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95` |
| [Base](../../../motions/cc0/mesh2motion/human-base-animations.glb), 87 clips | `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c` |
| [Local CC0 notice](../../../motions/cc0/mesh2motion/LICENSE-CC0.md) | `52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f` |

[Mesh2Motion](https://github.com/Mesh2Motion/mesh2motion-app#licenses) and [Quaternius](https://quaternius.com/packs/universalanimationlibrary.html) identify CC0 material. [Asset records](../../../assets/ASSET_LIBRARY.json) trace Pushup to a retarget via `2d3d1ff` and Jumping Jacks to the pack. Use `derivation` and source hashes for provenance. Legacy `motion.kind` says `synthetic`. Upstream binary lineage and commercial clearance remain pending. Reference media and owner artwork are outside these packages.

### What one recipe can do

**Catalog PASS.** [All 139 variations](../../../work/overnight/astra63-motion-scale-20261214/final-review/catalog.json) match 91 families, 43 equipment entries and 170 references. The 23 grip references stay separate. Only 38 rows record visual inspection. All 139 research rows were refused as requests. Only air squat shares an existing Studio ID. Two rows have checked diagnostics, 137 have no candidate. Titles produce no motion.

**Import PARTIAL.** Of 162 actions, 159 normalized for research and two produced diagnostics. Base index 78 failed for 198 duplicate targets. [Numeric replay](../../../work/overnight/astra63-motion-scale-20261214/final-review/full-inventory.json) reproduced all 161 hashes and checked 7,010 frames for finite data, clock order, bone completeness and left/right correspondence. Base 13 also carries an armature translation. Peak direction error was 0.00000863. On 16 research clips, interpolating at fraction zero gave roll errors up to 0.00001463. [Reading the exact first key](../../../work/overnight/astra63-motion-scale-20261214/final-review/roll-boundary.json) as the importer does reduced the peak to 0.00000836 across those 1,032 frames.

Each [selected clip](../../../work/overnight/astra63-motion-scale-20261214/final-review/source-checked.json) has 66 bones and 198 unique channels. The adapter holds the first key at 1/24 s back to zero. The 31 jump and 38 push-up frames match every eighth 192 Hz key. Peak error across 8,608 direction/roll pairs was below 0.000009. All 27 negative controls failed closed, including side swaps, mirrors, NaN, bad clocks, missing bones and unregistered Walk.

**Reuse PARTIAL.** Of 16 files, eight share intake, export, distal handling, playback and capture without profile branches. Five branch by profile or policy in intake, retargeting, contact, geometry and review. Two solvers assume [bilateral rolling stance](../../../studio/motion_clip_flight.py) or [stationary palm and toe anchors](../../../studio/motion_clip_support.py). The jump pattern requires two flights and three supports. One [fit](../../../studio/motion_clip_wrist_fit.py) uses both clips. Neither is a held-out test.

The [batch entry point](../../../studio/motion_clip_review.py) ran Pushup then Jumping Jacks through [from_m2m](../../../pipeline/motion.py), [16-segment retargeting](../../../studio/motion_clip_rig.py), track writing, measurement, capture and packaging. Jump uses 75% forearm twist transfer and free fingers. Push-up uses 0%. [Prepare](../../../studio/add_exercise.py) creates a pending receipt. A third exercise still needs an exact source profile, evidence and a compatible contact policy.

To rebuild, use `retarget` with a fresh run name in place of `verify-batch final-proof` below and replace the final `--sha256` argument and value with `--wrist-fit thumb09`. The existing batch reopens with exit 2.

```powershell
python studio/motion_clip_review.py verify-batch final-proof motion/cc0/pushup motion/cc0/jumping-jacks --inventory final-registry --inventory-sha256 bf5c2c5f824c507595acafa2d1464f04b1cf9f2adee745bddcee1bdee27fd1a5 --sha256 3640b1d0b0343ff596d471b49fc8baba1671b7eb101c68b78b6e82aa486bd09d
```

### Joint, surface and support measurements

Both retain the [MPFB parent](../../../outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb) bind pose, 163 bones and 70,325 vertices. The opt-in [thumb09 fit](../../../outputs/motion-clips/thumb09/wrist-fit.json) changes 1,528 weight rows. One textureless, double-sided Technical clay material uses RGBA (0.48, 0.54, 0.60, 1), metallic 0 and roughness 0.88. No apparel.

[Jump](../../../work/overnight/astra63-motion-scale-20261214/final-review/jumping-jack-checked-skin.json) and [push-up](../../../work/overnight/astra63-motion-scale-20261214/final-review/push-up-checked-skin.json) GLBs match solved roots within 0.093 µm and unit directions within 0.00000226. Contact corrections move the right foot up to 11.913° on jump and right hand 7.942° on push-up relative to the raw directions.

| Check | Jumping Jacks | Pushup |
| --- | --- | --- |
| Original surface below floor by more than 1 mm | 98/481, worst 7.633 mm | 593/593, worst 9.259 mm |
| MPFB support at 3,072 Hz | 3,841 ticks. Only 20 middle stance ticks (2288–2307, about 6.5 ms). Left/right peak slip 1.093/1.079 mm, 210 ticks each over 1 mm. | Four patches in band for all 4,737 ticks. Gap ≤0.102 mm, drift ≤0.080 mm. Only toes 1 and 2 touch on each foot. Pressure unknown. |
| Source → MPFB loop seam | 55.98 → 58.53 mm | 21.03 → 19.72 mm |
| Whole-body strain failures, including holdouts | [498/498](../../../work/overnight/astra63-motion-scale-20261214/final-review/jumping-jack-strain.json), up to 9.23× edge length | [602/602](../../../work/overnight/astra63-motion-scale-20261214/final-review/push-up-strain.json), up to 6.36× |
| Original Blender at 10 µm | [FAIL](../../../outputs/motion-clips/final-dense/jumping-jack/sweep.json) 22/35 standard, 373/498 dense. Peak skin/joint 939.065/934.392 µm at 0.966146 s. | [PASS](../../../outputs/motion-clips/final-dense/push-up/sweep.json) 19/19 standard, 602/602 dense. Peak 7.630/7.236 µm. |
| Dense MPFB Blender against independent decoder, maximum skin/joint in µm | [PASS 498/498](../../../work/overnight/astra63-motion-scale-20261214/final-review/jumping-jack-dense-mpfb.json) 3.012/2.717 | [PASS 602/602](../../../work/overnight/astra63-motion-scale-20261214/final-review/push-up-dense-mpfb.json) 3.442/3.074 |
| Chromium, each rig at each of 960/320 px | [PASS 35 poses](../../../outputs/motion-clips/final-proof/jumping-jack/browser.json), ≤0.530 µm | [PASS 19 poses](../../../outputs/motion-clips/final-proof/push-up/browser.json), ≤0.323 µm |

Both rotation controls passed separately. Dense sampling used 384 Hz plus 17 and 9 holdouts. Chromium covered selected phases and subframes. Wrist and hand strain passed on both fitted clips.

Of 178,215 edges, 183 failed throughout jump and 102 throughout push-up. [Fifty overlap](../../../work/overnight/astra63-motion-scale-20261214/final-review/shared-edges.json). On the [stored surfaces](../../../work/overnight/astra63-motion-scale-20261214/final-review/shared-labels.json), 46 exceed twice rest length and four fall below half. Dominant weights localize these defects to upper arms and torso. Cause remains open.

### Existing exercises and regression

| Capability | Final check |
| --- | --- |
| Air squat · **PASS generate** | 3 s counterbalance and 4 s low arm. [Older front/side previews](../../../work/bodyweight-contact/review-browser/run-k0qPPj/report.json) and [two prior ZIPs](../../../work/overnight/astra63-motion-scale-20261214/final-review/old-squat.json) reopened. Hip and knee intersections remain. |
| Farmer carry · **PARTIAL diagnostic generate** | 1.6 and 2 s builds. Grip and gait remain blocked. |
| [Curl](../../../work/overnight/astra63-motion-scale-20261214/final-review/curl-final/journey.json) · **review only** | Ten frames synchronized. Ten invalid opens rejected. Elbow review pending. |
| High-bar · **planned** | No build action. |
| [Owner apparel](../../../work/overnight/astra63-motion-scale-20261214/final-review/fit-final/journey.json) · **PARTIAL** | v16 and v11 playback passed at 960/320. Fit remains open. |

[Studio builds](../../../work/overnight/astra63-motion-scale-20261214/final-review/builders/journey.json) and [readback](../../../work/overnight/astra63-motion-scale-20261214/final-review/receipt/readback.json) passed at 960 and 320 px across 600 frames and four recent-run checks. [Nine downloads](../../../work/overnight/astra63-motion-scale-20261214/final-review/product.json) passed integrity. Four carry outputs and one curl remained blocked.

[651 Python](../../../work/overnight/astra63-motion-scale-20261214/final-review/python-final.log) and [47 Node](../../../work/overnight/astra63-motion-scale-20261214/final-review/node-final.log) tests passed. Python 3.13.7, Node 22.19.0, Blender 4.5.11 LTS `4db51e9d1e1e`, Chromium 145.0.7632.6, Three r170. Khronos 2.0.0-dev.3.10 reported zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning per GLB across six files.

**Capture PARTIAL.** Cycle 09 timed out with an incomplete push-up and [stale jump package](../../../work/overnight/astra63-motion-scale-20261214/final-review/cycle09-assess.log). New GLBs matched earlier model hashes. The first jump failed [still versus frame zero](../../../work/overnight/astra63-motion-scale-20261214/final-review/mismatch.json) by one red level at (413, 440). A fresh batch passed capture unchanged. [Recapture](../../../work/overnight/astra63-motion-scale-20261214/final-review/recapture.json) reproduced both 24 fps MP4s, 67/67 frames and 207/208 stills. The source jump still differed by one red level at (502, 103).

**Review diff.** A [modified research response with a recomputed digest](../../../work/overnight/astra63-motion-scale-20261214/final-review/projection-check/journey.json) could show Pushup against kneeling push-up or duplicate a clip. The [API](../../../studio/exercise_research_sources.py) now supplies exact reference hashes. The [browser](../../../studio/exercise_research.js) checks them, rejects duplicate assets and requires unique names and indices per pack. [Retest](../../../work/overnight/astra63-motion-scale-20261214/final-review/research-final/journey.json) rejected 23 alterations per width with zero build POSTs or media fetches while browsing. Only this display check, its tests and documentation changed. No threshold or solver edits.

### Branch and file custody

**PASS for recorded baselines.** `codex/astra63-motion-scale-20261214-131213` from `e7097404b6c6ada7f08a87ccb5d868804f50a865` through [runner checkpoint](../../../work/overnight/astra63-motion-scale-20261214/runs/20261214-131213/cycle-009-checkpoint.json) `c6941b9d552e52d34a6e8644f59333f0b275e76d`. Nine linear commits, 37 files, +8,320/−63 before review. The uncommitted review diff covers seven files. [Previous heads](../../../work/overnight/astra63-motion-scale-20261214/final-review/history.json) include apparel fit `e709740`, apparel `c160ebc` and multi-exercise `fda1d3c`. Flutter state matched the earlier snapshot.

[Custody](../../../work/overnight/astra63-motion-scale-20261214/final-review/custody-close.json) matched 4,527 paths and timestamps, including 2,902 GLBs, 581 MP4s, 210 ZIPs and [six owner hashes](../../../work/overnight/astra63-motion-scale-20261214/runs/20261214-131213/owner-hashes.json). Twelve canonical inputs matched the base allowing checkout line endings. [Extra coverage](../../../work/overnight/astra63-motion-scale-20261214/final-review/extra-coverage.json) corroborated 222 older media hashes. Another 76 JSON files outside the canonical inputs lacked prior pins. All 598 extra files stayed unchanged during review.

No review commit, push, merge, Flutter, license or ACL change. Git tracks no `work/` or `outputs/` files. External pushes beyond local history and prior machine-wide ACL changes are **NOT VERIFIED**.

### Next two development efforts

1. Verify the landing and source interpolation independently. Resolve stance slip and both seams against the original clocks. Preserve the original failure, rotation controls and existing limits.
2. Isolate the 50 shared torso and arm edges. Preserve support while rechecking hip height, forefoot and wrist shape. Test one held-out movement per policy before extending either family or transferring weights.

## Cycle 08

**PARTIAL · 14 December 2026 MST.** Runner checkpoint
`0a83b683eb63a7950c3fd24e734c1781e06858f9` on
`codex/astra63-motion-scale-20261214-131213` from `e709740`. Both private
diagnostic packages replayed with integrity **PASS** and exercise **BLOCKED**
(exit 2). No movement, appearance, anatomy, rights-for-release or commercial
approval. Neither candidate is a Studio generator.
The [full native comparison](#dense-source-playback) uncovered a 939.06 µm
jump error between the standard probes.

### What changed and what the source actually does

[Clip intake](../../../studio/motion_clips.py) decodes a single verified pack
snapshot and gives those bytes to the unchanged `pipeline.motion.from_m2m`.
Separate reads had allowed a 10 mm hip change to retain the original digest.
The receiver rechecks heading, legacy root and relative height, 16 directions,
axial references and actual world travel against the named clip. The
[adapter](../../../studio/motion_clip_rig.py) binds segment mapping, athlete,
support vertices and source samples. [Review](../../../studio/motion_clip_review.py)
replays exact source times, contact rows and holdouts. A swapped side or
invented contact can be numerically plausible and still fail this comparison.

[Inventory](../../../outputs/motion-clips/registry08/inventory.json) reproduced
161/162 normalized actions. Base index 78 still fails with 198 duplicate targets.
The 101-key Walk input matched three historical carries. Addon indices 40 and 50
each have 66 joints and 198 distinct channels. The first key at 1/24 s is held
back to zero. [Independent source readback](../../../work/overnight/astra63-motion-scale-20261214/review08/verified08.json)
reconstructed the 7,399-vertex skin at 1,100 poses and 8,608 direction and
roll pairs at bake keys. Worst vector differences were below 0.000009.
These are source observations, separate from the qualitative references.

| Observation | Jumping Jacks | Pushup |
| --- | --- | --- |
| Candidate packet | [jumping-jack](../../../work/overnight/astra63-motion-scale-20261214/packet08-jumping-jack.json) | [push-up](../../../work/overnight/astra63-motion-scale-20261214/packet08-push-up.json) |
| 24 Hz normalized / 192 Hz baked / 384 Hz sampled + off-grid | 31 / 241 / 481 + 17 | 38 / 297 / 593 + 9 |
| Original motion | Starts and ends overhead. Ankle span 0.179–0.849 m. Wrist relative to head −0.685 to +0.463 m. | Elbow flexion 3.57–125.49°. Lowest head at 0.75 s. |
| Original floor | 98/481 penetrate, worst 7.633 mm. Only eight bilateral samples in band. Flights at indices 99–285 and 289–476. | 593/593 penetrate, worst 9.259 mm. |
| MPFB supports | Only 20 middle landing ticks at 3,072 Hz. Slip 1.093/1.079 mm exceeds 1 mm. | All 4,737 readings per palm and toe pass, maximum gap under 0.102 mm. Only the first two distal toes on each side reach the floor. |
| Source / MPFB loop seam | 55.98 / 58.53 mm | 21.03 / 19.72 mm |
| Largest constrained deviation | Right foot 11.913° | Right hand 7.942° |

The jack packet describes a feet-together, arms-down reset. No local video
confirmed this clip's landing or phase. Six cached oblique push-up frames
suggest palm and toe support but cannot establish finger depth, pressure
or return timing. The hip still looks raised at depth. The side-line offsets
are 66.2 mm on source and 107.9 mm at the MPFB root, with different landmarks.
Neither reference establishes exercise equivalence. Both 70,325-vertex,
163-joint technical exports fail body strain at every regular sample.
[Measured geometry](../../../work/overnight/astra63-motion-scale-20261214/readback08.json) · [Input and archive audit](../../../work/overnight/astra63-motion-scale-20261214/audit08.json)

### Wrist and hand inspection

[18 matched stills](../../../outputs/motion-clips/cycle08/wrist-comparison.html)
compare source, prior control and the isolated `fold07` fit. In the
[front jump](../../../work/overnight/astra63-motion-scale-20261214/wrist-browser08/jumping-jack-960.png) the hands stay apart
above the head. The wrist still looks narrow in profile. At
[push-up depth](../../../work/overnight/astra63-motion-scale-20261214/wrist-browser08/push-up-320.png) fingers spread flat
and the outer wrist looks rounder, with a small angular fold at the wrist.
[Comparison hashes](../../../work/overnight/astra63-motion-scale-20261214/images08.json) · [Skin differences](../../../work/overnight/astra63-motion-scale-20261214/surfaces08.json)

Relative to `baseline07` the fit changes 1,478 weight rows. Jump wrist
boundary failures drop from 54 left and 51 right to zero. Push-up drops
from 593 per side to zero. All off-grid wrist boundaries pass. No clothing
or new fit was applied in this cycle. The [whole-hand readback](../../../work/overnight/astra63-motion-scale-20261214/hand-residual08.json)
isolates a different issue. Right jump edge 4364–59457 compresses to 0.446
of bind length at 1 s and fails at 12 poses. Nine thumb-region edges per
push-up hand fail all 602 poses, reaching 2.288 times bind length. None
touches a refitted vertex. Preserve the wrist control and investigate the
thumb pose before changing weights again.

### Independent gates

[Source Blender v2](../../../studio/motion_clip_source_native.py) saves actual
evaluated skin and joint heads. [Add Exercise](../../../studio/add_exercise.py)
recomputes distances and rebuilds the separate normalized component-linear
quaternion prediction from pinned bytes. The rotation-only subdivision
control remains separate. Original, predicted and control errors below are
maximum skin distances in µm. The original still has to pass 10 µm.

| Gate | Jump | Push-up |
| --- | --- | --- |
| Blender original | **FAIL** 22/35, 149.358 skin, 148.473 joints | PASS 19/19, 5.700 skin, 6.000 joints or less |
| Same Blender poses vs component prediction | 1.124 skin, 1.094 joints or less | 1.350 skin, 1.601 joints or less |
| Rotation control | PASS 2.238 or less | PASS 1.518 or less |
| MPFB Blender | PASS 2.744 or less | PASS 3.301 or less |
| Both rigs in Chromium 960/320 | PASS ≤0.530, 35 poses per layout | PASS ≤0.323, 19 poses per layout |
| MP4 at 24 fps / stills | 30 frames / 128 stills | 37 frames / 80 stills |
| Primary / captures ZIP members | 85 / 94 | 61 / 77 |

The subframe error is consistent with component interpolation. This does
not prove Blender internals or repair the original. [Independent prediction](../../../work/overnight/astra63-motion-scale-20261214/review08/verified-native.json)
agreed within 0.123 µm. All six GLBs passed Khronos 2.0.0-dev.3.10 with
zero errors and one warning each. Blender 4.5.11 LTS `4db51e9d1e1e`,
Chromium 145.0.7632.6, Three r170, FFmpeg `2025-10-01-git-1a02412170`,
Python 3.13.7 and Node 22.19.0 were used.

[Independent review](../../../work/overnight/astra63-motion-scale-20261214/review08/checked08.json) caught the separate pack
reads. Additional checks exposed an exchange of reported error values and
an extra approval field inside a pose. The v2 reader verifies measured
coordinates and exact pose fields. [Final native mutations](../../../work/overnight/astra63-motion-scale-20261214/review08/verified-native-controls.json)
were rejected with and without the receipt hash.
[30 witness controls](../../../work/overnight/astra63-motion-scale-20261214/witness08-final.json) · [41 consumer controls](../../../work/overnight/astra63-motion-scale-20261214/consumer08/controls.json)
· [24 archive controls](../../../work/overnight/astra63-motion-scale-20261214/seal08.json) · [645 Python](../../../work/overnight/astra63-motion-scale-20261214/python08-final.log)
· [47 Node](../../../work/overnight/astra63-motion-scale-20261214/node08.log) · [4,527 custody checks](../../../work/overnight/astra63-motion-scale-20261214/custody08.json).

### Dense source playback

The [additional local Blender run](../../../work/overnight/astra63-motion-scale-20261214/native-sweep08.py)
reused the two verified actions and controls at every 384 Hz skin sample
and off-grid holdout. All original 35/19 probe measurements reproduced
exactly on both actions and both controls. The standard probe maxima
understate the largest observed subframe errors.

| Original source | Failing poses at 10 µm | Peak skin / joint (µm) | Time of peak skin | Largest residual against the separate prediction |
| --- | --- | --- | --- | --- |
| [Jump](../../../outputs/motion-clips/native08-sweep/jumping-jack/sweep.json) | **373 / 498** | 939.065 / 934.392 | 0.966146 s | 1.353 µm |
| [Push-up](../../../outputs/motion-clips/native08-sweep/push-up/sweep.json) | 0 / 602 | 7.630 / 7.236 | 1.218750 s | 1.813 µm |

Both rotation-only controls passed all of these times. Neither can replace
the original. The [single-channel experiment](../../../work/overnight/astra63-motion-scale-20261214/peak-groups08.json)
isolated the jump peak between source keys at 0.958333 s and 1.0 s.
The two upper arms rotate about 46.55° and the hands about 40.08° there.
In an in-memory prediction, using spherical interpolation on the upper
arms alone left 162.25 µm maximum point error. Including both hands brought
that one pose to 4.01 µm. The [same four channels over the full clock](../../../work/overnight/astra63-motion-scale-20261214/arm-transfer08.json)
still exceeded 10 µm at 198/498 poses, reaching 111.64 µm at 0.157552 s.
That experiment compares corresponding points in memory. It supplies no
Blender approval. A fixed four-channel correction is insufficient. Test
intervals selected by measured error, with both the unmodified original
and full subdivision control retained. No source clip was changed.

Independent review matched all 1,100 source times and surface hashes,
the previous probe values, both evaluated runs and their prediction
buffers. For push-up the simulated maximum was at 1.216146 s. The
measured skin maximum occurred at 1.218750 s.

Reproduce the supplemental run with
`python "$w/native-sweep08.py" $id $nativeSha` using the local evidence
directory as `$w`, the corresponding standard native digest below and a
fresh destination in a copy of the script. The [isolation script](../../../work/overnight/astra63-motion-scale-20261214/peak-isolate08.py)
uses both sweep directories. The sweep reports and scripts are local
evidence only. The hash-bound inputs to the assessment remain the standard
reports. Each sweep summary contains the SHA-256 of its full native report.

### Local review and regeneration

Serve with `python studio/serve.py --port 8765`. [Checked links](../../../work/overnight/astra63-motion-scale-20261214/wrist-browser08/journey.json)
use the original review clock. The comparison page also opens from disk.

- [jumping-jack 960](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle08&variation=jumping-jack&sha256=39b861a5ec417158412f6782087ef421d5e763f50cc92763a1e9c480853a6d76&width=960&view=front&time=0)
- [push-up 960](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle08&variation=push-up&sha256=a46198569b08c6750d9eb13bdb944e43a05ade359cba6a2bb625c2ccfe71fb22&width=960&view=side&time=0.7708333333333334)
- [jumping-jack 320](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle08&variation=jumping-jack&sha256=39b861a5ec417158412f6782087ef421d5e763f50cc92763a1e9c480853a6d76&width=320&view=right&time=0)
- [push-up 320](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle08&variation=push-up&sha256=a46198569b08c6750d9eb13bdb944e43a05ade359cba6a2bb625c2ccfe71fb22&width=320&view=left&time=0.7708333333333334)

Use fresh run names to regenerate. The observed names below already exist.
Use the environment from the Reproduce section of Cycle 01 and the
[experimental wrist fit](../../../studio/README.md#reproduce-the-experimental-wrist-fit). Keep
`TEMP`, `TMP` and `CHROME_LOG_FILE` in the ignored evidence directory.
Run each per-clip command for `jumping-jack` and `push-up`. Supply the
matching independently recorded ZIP and native hashes. The mixed inventory,
diagnostic generation, native probe and blocked check return 2.

```powershell
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
python studio/motion_clips.py registry08
$id = 'jumping-jack'
python reference-library/tools/lookup.py --variation $id --format json
python studio/add_exercise.py prepare intake08-final $id
python studio/motion_clip_review.py generate cycle08 $id --wrist-fit fold07
python studio/motion_clip_source_native.py native08-final $id
python studio/add_exercise.py check intake08-final $id --review cycle08 --sha256 $zipSha --native native08-final --native-sha256 $nativeSha
```

For a source-only inspection without loading the athlete, the same
measurement routine is available through
`python studio/motion_clip_build.py fresh-source $id --source-only`.
The native run above also executes that routine. Exit 2 retains the
experimental status.

### Input and artifact SHA-256

- Addon `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95`
- Base `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c`
- Local CC0 notice `52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f`
- Source rig `73d4bbb7ed60006ff1964442c95d07c43569bcc77e29b038d129dc91cb91db3b`
- MPFB parent `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`
- Wrist fit `b0b4462156e3d65d534403a8b736a5d6528ac95202dde9a45d3ff8340ae90790`

| jumping-jack | SHA-256 |
| --- | --- |
| Selected animation descriptor | `34654ea26139ecb04a050f0a06dde6a5bfa70f35c76573a051579af97ae75306` |
| [source.json](../../../outputs/motion-clips/cycle08/jumping-jack/source.json) | `4f3b651622207adbd8df012797c4a1265761f252ab103963c5b894f56234f237` |
| [motion.json](../../../outputs/motion-clips/cycle08/jumping-jack/motion.json) | `38ac0c1c4792da1b581d965f27aefa8b395c9dae67313edfa025c656689de44c` |
| [bake.json](../../../outputs/motion-clips/cycle08/jumping-jack/bake.json) | `585c33aa85ad70f765fbbe89b60f804d4992e40b33bae23bb3fb874d09e47520` |
| [diagnostic.glb](../../../outputs/motion-clips/cycle08/jumping-jack/diagnostic.glb) | `39b861a5ec417158412f6782087ef421d5e763f50cc92763a1e9c480853a6d76` |
| [preview.mp4](../../../outputs/motion-clips/cycle08/jumping-jack/preview.mp4) | `3f564a593abc64241b81ae614ae0193d14c94ef99bf1e083ddd41d2f8e85ca2d` |
| [captures.zip](../../../outputs/motion-clips/cycle08/jumping-jack/captures.zip) | `de1344edad6785248b8ab2ba61d2dc13e2917b1e99d73a69d4c160dbdb46d6c7` |
| [diagnostic.zip](../../../outputs/motion-clips/cycle08/jumping-jack/diagnostic.zip) | `c135dc1c17802ef28042bfe519dec4be23540024818204da5d19fc4b69d70efc` |
| [source-native.json](../../../outputs/motion-clips/native08-final/jumping-jack/source-native.json) | `b1fe82302b99bd1bf2ebe64869a7ec44ba9d5a6e441c6245df893c81a8ad66f0` |
| [assessment.json](../../../outputs/motion-clips/intake08-final/jumping-jack/assessment.json) | `8ae6aae34b656929c4e6420567b14ad82a00cb843da831e2b77fe17754882c9b` |

| push-up | SHA-256 |
| --- | --- |
| Selected animation descriptor | `0d2d88617fc7f2a9e77ecce010a6dbd1e7cf6237eebf5a39ed17830678355bb8` |
| [source.json](../../../outputs/motion-clips/cycle08/push-up/source.json) | `e5d3c5988b02bc235d4adb3b77af468e681abe7b82a03b05c463a2395573d6b3` |
| [motion.json](../../../outputs/motion-clips/cycle08/push-up/motion.json) | `a376b734a8b077a585328a418245aa83c403509a6daa00ddae082a96dd42dcca` |
| [bake.json](../../../outputs/motion-clips/cycle08/push-up/bake.json) | `35dc2f145ca404ab1ad6a84dd5a4ac44425ddf95704d058efaa638f82b787a91` |
| [diagnostic.glb](../../../outputs/motion-clips/cycle08/push-up/diagnostic.glb) | `a46198569b08c6750d9eb13bdb944e43a05ade359cba6a2bb625c2ccfe71fb22` |
| [preview.mp4](../../../outputs/motion-clips/cycle08/push-up/preview.mp4) | `27a5ae34e8629b2152d15ba685dbc4b7dba292044cd0c76bd6b7fc840c093de0` |
| [captures.zip](../../../outputs/motion-clips/cycle08/push-up/captures.zip) | `890ddffe7eabfdc5b6035d5cefc4bc18e9db9e908fe731c651d4d9243030decc` |
| [diagnostic.zip](../../../outputs/motion-clips/cycle08/push-up/diagnostic.zip) | `d9ac3002936c75f6c6378ee00fc10bb91e7c8a537c4939be8f381291e598d83e` |
| [source-native.json](../../../outputs/motion-clips/native08-final/push-up/source-native.json) | `ae46e2308df399ae8ea5b904a004c540c1f269d22a96744db2fdc1155c6f8d59` |
| [assessment.json](../../../outputs/motion-clips/intake08-final/push-up/assessment.json) | `cf7b46acace5a883a41f7d7925cfb242d927648e06e677b34eedfbbc03011af9` |

### Product and next work

[600 frames and recent runs](../../../work/overnight/astra63-motion-scale-20261214/receipt08/readback.json) · [Nine downloads](../../../work/overnight/astra63-motion-scale-20261214/product08.json)
· [Curl](../../../work/overnight/astra63-motion-scale-20261214/curl08/journey.json) · [Apparel](../../../work/overnight/astra63-motion-scale-20261214/fit08/journey.json)
· [139 variations, 170 sources, two candidates](../../../work/overnight/astra63-motion-scale-20261214/research/cycle08/journey.json).
Only air squat and two-dumbbell carry generate. Loaded carry remains blocked,
curl review-only and high-bar planned. Search issued no build or media request.
To reach 25, qualify one further rights-checked clip per support policy,
get independent landing evidence and resolve hand, loop and trunk failures.
For 50, replay held-out clips and batch assessments across families. At 100,
count distinct passing variation IDs with independent review decisions.
Camera settings and diagnostic exports never increase that count.

## Cycle 07

**PARTIAL · recovered from the runner checkpoint.** The opt-in
[wrist fit](../../../studio/motion_clip_wrist_fit.py) and catalog guards
survived. One jump capture differed by [one pixel](../../../work/overnight/astra63-motion-scale-20261214/mismatch07.json).
The interrupted final push-up run lacked a recording. Cycle 08 reproduced
both earlier GLBs, the `cycle07-final` jump MP4 and `cycle07-review` push-up
MP4 byte for byte. Fresh receipts and archives reflect the new runs. Both
captures passed this time. The intermittent pixel discrepancy is unresolved.
No change to the default athlete or redistribution status.

## Cycle 06

**PARTIAL · independent regression, 14 December 2026 MST.** From runner checkpoint
`c3f77ade4c78392be4fc80dffec1ed796b3a88b2` on
`codex/astra63-motion-scale-20261214-131213`, based on `e709740`.
Air squat and two-dumbbell carry retain Generate. Carry remains a blocked
diagnostic. Curl remains review-only and high-bar planned. Jump and push-up
remain **BLOCKED**. No changes to movement, mesh, skin weights, clothing,
source media or approvals. Only the runner checkpoints safe source files.

### What the regression found

- A reissued squat could change the upstream revision, license roles and
  reference limits. [Builder](../../../studio/squat_timed_build.py) and
  [receiver](../../../studio/squat_portable.py) now bind the same inherited
  record to each arm path, including the v1 low-arm packages.
- Early carry packages could replace Walk with Jog, change source rights or
  claim public readiness. [Carry review](../../../studio/carry_review.py) now
  binds all four versions to measured motion, model, geometry and recordings.
  The comparison removes only the validated run path and its dependent hash
  fields for v1–v3. V4 keeps full file digests. The nine carry poses and four
  original or five later control poses must match the recorded schedule in
  both consumers. [Fresh 1.6 and 2 s rebuilds](../../../work/overnight/astra63-motion-scale-20261214/legacy06-replay.json)
  reproduced the two historical v1 studies with the exact current archive
  tool revision. Both returned 2 with gait control failure and grip and
  lower-body deformation blocked. The new digests retain that tool difference.
- The direct source commands had fewer checks than Add Exercise.
  [Shared intake](../../../studio/motion_clips.py) validates catalog status
  and reference ownership, exact file and clip uniqueness, commercial-use
  flags and pinned pack-index and individual asset records before sampling.
  Keep the local rights record separate from upstream redistribution review.
  [Initial failures](../../../work/overnight/astra63-motion-scale-20261214/rights06-before.log) ·
  [early stride failures](../../../work/overnight/astra63-motion-scale-20261214/legacy06-before.log) ·
  [final controls](../../../work/overnight/astra63-motion-scale-20261214/rights06-final.log).
- Use the [batch checker](../../../studio/README.md#recheck-several-reviews-together)
  for exact exercise checks. [Seven packages](../../../work/overnight/astra63-motion-scale-20261214/batch06.json) verified
  across three distinct IDs, five blocked reviews, exit 2.
  [Two wrong IDs](../../../work/overnight/astra63-motion-scale-20261214/batch06-cross.json) failed without hiding a valid curl,
  exit 1. A [reissued curl labeled as squat](../../../tests/test_exercise_review_check.py)
  passes generic envelope checks and fails the batch reader. The pinned
  generic packer is unchanged. Its integrity result alone cannot verify
  exercise identity. A missing optional scientific dependency affects only
  the corresponding batch entry.

The independent [historical sweep](../../../work/overnight/astra63-motion-scale-20261214/historical06.json) checked 162 timed
squat ZIPs (142 indexed, 20 content-only) and 66 carry ZIPs with receipts.
All preserved their technical verdicts. Eight of 18 curl studies remained
readable with movement blocked and rights pending. Seven failed coverage,
two failed engineering and one lacked fold recording provenance. Only the
documented curl used its independent handoff hash. A local index or a digest
of the supplied bytes alone does not authenticate the original author.

### Private playback and independent measurements

Run `python studio/serve.py --port 8765`. Use **Show source** to retain the
same camera and time. [Matched wrists](../../../outputs/motion-clips/cycle06-proof/wrist-comparison.html)
· [Loopback](http://127.0.0.1:8765/outputs/motion-clips/cycle06-proof/wrist-comparison.html)
· [960/320 link checks](../../../work/overnight/astra63-motion-scale-20261214/wrist-browser06/journey.json).
These are local, ignored artifacts.

| Variation | Live viewer | Private files |
| --- | --- | --- |
| `jumping-jack` | [960 body](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle06-jump&variation=jumping-jack&sha256=2c44b2261e64ecd2c09461fe58ecf56ff87054d1060d02a33bfa8c977caaed34&width=960&view=front&time=0.75) · [320 wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle06-jump&variation=jumping-jack&sha256=2c44b2261e64ecd2c09461fe58ecf56ff87054d1060d02a33bfa8c977caaed34&width=320&view=right&time=0) | [GLB](../../../outputs/motion-clips/cycle06-jump/jumping-jack/diagnostic.glb) · [MP4](../../../outputs/motion-clips/cycle06-jump/jumping-jack/preview.mp4) · [review ZIP](../../../outputs/motion-clips/cycle06-jump/jumping-jack/diagnostic.zip) · [captures](../../../outputs/motion-clips/cycle06-jump/jumping-jack/captures.zip) |
| `push-up` | [960 body](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle06-proof&variation=push-up&sha256=394643026c12d7f595151e861be7d52a367ac16f15873b9673c65206d12379f3&width=960&view=side&time=0.75) · [320 wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle06-proof&variation=push-up&sha256=394643026c12d7f595151e861be7d52a367ac16f15873b9673c65206d12379f3&width=320&view=left&time=0.77083333333) | [GLB](../../../outputs/motion-clips/cycle06-proof/push-up/diagnostic.glb) · [MP4](../../../outputs/motion-clips/cycle06-proof/push-up/preview.mp4) · [review ZIP](../../../outputs/motion-clips/cycle06-proof/push-up/diagnostic.zip) · [captures](../../../outputs/motion-clips/cycle06-proof/push-up/captures.zip) |

The [jump packet](../../../work/overnight/astra63-motion-scale-20261214/packet06-jumping-jack.json) describes arms down and
feet together. No local visual establishes landing timing. The clip starts
overhead with feet apart. Fingers overlap from the lateral camera while the
front shows separated hands. The gray wrist narrows before the palm. Strain
fails at 54 left and 51 right of 481 samples, plus four of 17 extra poses
per side. All failing wrist edges shorten. The middle contact is 20 ticks
at 3,072 Hz. Left slip is 1.093 mm against 1 mm. Loop gap is 58.53 mm.

The [push-up packet](../../../work/overnight/astra63-motion-scale-20261214/packet06-push-up.json) and its six oblique preview
frames support qualitative hand and toe placement only. The MPFB fingers
spread along the floor. The loaded wrist forms an angular crease and the
side view shows a raised hip. All four target patches pass 4,737 readings
with peak gap 0.102 mm. Both wrists fail all 593 regular and nine extra
poses. Loop gap is 19.72 mm. Both original clips fail their source contact
and loop checks. Both constrained exports fail original-direction agreement.

**New wrist evidence.** An [independent skin decode](../../../work/overnight/astra63-motion-scale-20261214/wrist06.py)
reproduced every wrist measurement. Of the persistently failing push-up
edges, 23 left and 21 right stay below half their bind length, 13 left and
14 right stay above twice it. Decomposing each posed edge into the transform
shared by its endpoints and the contribution from their different joint
weights reproduced the vectors to within 1.4 × 10⁻¹⁵ m per component.
[The shared term alone](../../../work/overnight/astra63-motion-scale-20261214/wrist06.json) stayed inside the length band
for both clips. Each edge has its own average. These averages do not define
a coherent replacement mesh or demonstrate a working correction.

### Source and export identity

[Inventory](../../../outputs/motion-clips/registry06-proof/inventory.json)
· [Independent hash and consumer audit](../../../work/overnight/astra63-motion-scale-20261214/audit06.json)
· [Decoded readback](../../../work/overnight/astra63-motion-scale-20261214/readback06.json).
The 75 add-on and 87 base entries, families and normalized hashes match cycle
05. The inventory tool hash changed. 161 clips normalize. Base index 78 still
fails with 198 duplicate targets. The original 101-key Walk reimport at 60 Hz
matched all 16 direction tracks in the historical and fresh v1 packages.
The 24 Hz source keys and 192 Hz bakes, MPFB geometry, GLBs, recordings and
capture ZIPs reproduced. Fresh run paths, reports and tool fingerprints
changed the recipes and primary ZIPs. The [audit script](../../../work/overnight/astra63-motion-scale-20261214/audit06.py)
checked both ZIP pairs against disk, 208 stills and 67 video inputs.

The add-on pack is `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95`.
Base is `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c`.
The local CC0-1.0 notice is `52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f`.
The plain 163-joint MPFB input is `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`.
No independent upstream clearance, branded outfit transfer, human movement,
appearance, anatomy or commercial approval.

| SHA-256 | Jumping Jacks · 40 | Pushup · 50 |
| --- | --- | --- |
| Selected animation | `34654ea26139ecb04a050f0a06dde6a5bfa70f35c76573a051579af97ae75306` | `0d2d88617fc7f2a9e77ecce010a6dbd1e7cf6237eebf5a39ed17830678355bb8` |
| motion.json | `38ac0c1c4792da1b581d965f27aefa8b395c9dae67313edfa025c656689de44c` | `a376b734a8b077a585328a418245aa83c403509a6daa00ddae082a96dd42dcca` |
| diagnostic.glb | `2c44b2261e64ecd2c09461fe58ecf56ff87054d1060d02a33bfa8c977caaed34` | `394643026c12d7f595151e861be7d52a367ac16f15873b9673c65206d12379f3` |
| preview.mp4 | `1b673316cc59f70a9a630295bc239319bd9c039531c52da2fb7d6ff009bdaac4` | `155a97e039509a687dc32cdc5675c738735837da2cf1e1b8b81006dcd9999f9d` |
| captures.zip | `ebd26a42eba6ff22a4df437dad15de4e3bc3b303cee4bc229bf8cee43cf84866` | `833a58a791d1863094d2478aee9ccc2529b4cc038dd7921ad223f034a0acd055` |
| diagnostic.zip | `836da61daba1b278a48e134a9fc9b9cbd15ad201aa38141e2775a2fb5578b9e7` | `43c6830abe564998bf12dc7d614198e137cd16620fc372e35947bc5207855a11` |
| Original Blender report | `e6918d3ca3fa7e1dd803255e1128386f0c1333a090e9289f694f55ecd605bd62` | `5f6c488f1c4b565919694efacc0fc409af506e5bd82d1d9bb5944baaf8b74c0a` |

Python 3.13.7, Node 22.19.0, Khronos 2.0.0-dev.3.10, Blender 4.5.11 LTS
`4db51e9d1e1e`, Chromium 145.0.7632.6, Three r170 and FFmpeg
`2025-10-01-git-1a02412170`. All six glTF reports had zero errors and
one warning each. Original jump Blender failed 22/35 poses at 149.36 µm.
Push-up passed 19/19 at 6.00 µm. Rotation controls passed independently.
Target Blender maxima were 2.743 and 3.301 µm. Both rigs in Chromium 960/320
were below 0.53 µm for joints and skin. The threshold remains strictly below
10 µm. [41 consumer controls](../../../work/overnight/astra63-motion-scale-20261214/consumer06/controls.json) include a
rehashed 10 mm surface change. These controls and the wrist decomposition
used `cycle06-final`. I compared both GLBs, normalized inputs, geometry
reports and MP4s byte for byte with the final runs. All matched.
[30 witness controls](../../../work/overnight/astra63-motion-scale-20261214/witness-final06.json) and [24 archive controls](../../../work/overnight/astra63-motion-scale-20261214/seal-controls06.json)
rejected altered evidence on the final runs.

Two jump captures failed exact first-frame equality. The
[first comparison](../../../work/overnight/astra63-motion-scale-20261214/mismatch06.json) and [second](../../../work/overnight/astra63-motion-scale-20261214/mismatch06-second.log)
each isolate one red-channel level at pixel (413, 440) of the opening 960 px
still. Independent fresh renders of the same export passed and reproduced
the previous film. The cause remains unresolved. Failed attempts are retained.
Use `cycle06-jump` for jump and `cycle06-proof` for push-up. The earlier
`cycle06-final` and `cycle06-checked` folders predate the last catalog guard.

### Reproduction and review order

Use the cycle 01 environment below, including the curl archive and external
digest. Select fresh names for new work. The installed evidence uses the
following runs. The two `check` commands verify existing assessments without
overwriting them. They both returned 2 with integrity PASS and exercise BLOCKED.
The direct builder commands for new runs are in the [developer workflow](../../../studio/README.md#add-exercise).
The final captures used fresh directories containing the already measured
inputs and GLBs, then the same Khronos, native, Chromium and `seal` steps.
Sealing rebuilt the solve and compared the exported geometry byte for byte.

~~~powershell
python studio/add_exercise.py check intake06-proof jumping-jack --review cycle06-jump --sha256 836da61daba1b278a48e134a9fc9b9cbd15ad201aa38141e2775a2fb5578b9e7 --native native06-final --native-sha256 e6918d3ca3fa7e1dd803255e1128386f0c1333a090e9289f694f55ecd605bd62
python studio/add_exercise.py check intake06-proof push-up --review cycle06-proof --sha256 43c6830abe564998bf12dc7d614198e137cd16620fc372e35947bc5207855a11 --native native06-final --native-sha256 5f6c488f1c4b565919694efacc0fc409af506e5bd82d1d9bb5944baaf8b74c0a
python studio/exercise_review_check.py --assessment jumping-jack intake06-proof 6c4d6cb0fd53cea2516abff677e704259d2d66c3d90b3e42e0803f2aefcdb2f9
python studio/exercise_review_check.py --assessment push-up intake06-proof a91a8a9ed373ed7fae2251d31ae48ca374a0505143894af33f05fb11c12855a6
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
node studio/exercise_research_smoke.mjs "$w/research/new-run"
node studio/exercise_studio_smoke.mjs "$w/new-run"
python studio/exercise_journey_check.py "$w/new-run" "$w/new-receipt"
node studio/curl_review_smoke.mjs $env:FMS_CURL_REVIEW_ZIP $env:FMS_CURL_REVIEW_SHA256 "$w/new-curl-run"
node studio/athlete_fit_smoke.mjs "$w/new-fit-run" v16
~~~

[Jump assessment](../../../outputs/motion-clips/intake06-proof/jumping-jack/assessment.json)
· [Push-up assessment](../../../outputs/motion-clips/intake06-proof/push-up/assessment.json)
· [Jump producer](../../../work/overnight/astra63-motion-scale-20261214/replay06-jumping-jack-production.log)
· [Push-up producer](../../../work/overnight/astra63-motion-scale-20261214/proof06-push-up-production.log).
Studio continues to show the pinned cycle 05 observations as historical
measurements. No new menu actions were registered.

[628 Python](../../../work/overnight/astra63-motion-scale-20261214/python06-final.log) and [47 Node](../../../work/overnight/astra63-motion-scale-20261214/node06.log)
tests passed. The [research journey](../../../work/overnight/astra63-motion-scale-20261214/research/proof06/journey.json)
retained 139 research IDs, two exact diagnostic candidates and four action
boundaries at 960/320. The [curl journey](../../../work/overnight/astra63-motion-scale-20261214/curl06/journey.json) synchronized
ten frames and rejected ten opens. The [peak view](../../../work/overnight/astra63-motion-scale-20261214/curl06/palm-peak-320.png)
shows fingertips curved over the shaft and the thumb along its underside.
Elbow appearance and rights remain pending. [V16 comparison](../../../work/overnight/astra63-motion-scale-20261214/fit06/journey.json)
passed with v11 still the default. The [custody check](../../../work/overnight/astra63-motion-scale-20261214/custody06.json)
matched 4,527 prior files including the six protected files and all recorded
media timestamps. No staging, commits, pushes or publication.

The new receiver independently replayed [jump](../../../work/overnight/astra63-motion-scale-20261214/batch06-jumping-jack.json)
and [push-up](../../../work/overnight/astra63-motion-scale-20261214/batch06-push-up.json) from their assessment hashes.
Both returned 2 with verified integrity and blocked engineering. A separate
read-only review rejected 36 changed catalog records and confirmed that
missing analysis dependencies leave the affected assessments unverified.

The [fresh Studio runs](../../../work/overnight/astra63-motion-scale-20261214/builders06/journey.json) covered counterbalance
squat at 3 s and carry at 1.6 s on the 960 px layout, then low-arm squat at
4 s and carry at 2 s on the 320 px layout. [Independent readback](../../../work/overnight/astra63-motion-scale-20261214/receipt06/readback.json)
passed 600 frames and four recent-run reopens. Peak hand difference was
0.083 µm or less. The [low-arm hand](../../../work/overnight/astra63-motion-scale-20261214/builders06/squat-320-left.png)
stays open. Two fingers extend below the handle in the
[carry close-up](../../../work/overnight/astra63-motion-scale-20261214/builders06/carry-960-right.png). Agreement between
players does not establish a secure grip. The [product batch](../../../work/overnight/astra63-motion-scale-20261214/batch06-product.json)
rechecked all eight downloaded packages and the pinned curl ZIP. Nine
integrity checks passed across three distinct IDs. The four squat downloads
passed engineering. Both downloads per carry clock and the curl stayed
blocked. Each carry clock uses one ZIP for both views. Exit 2 was expected.

### Priorities for 25, 50 and 100 variations

1. **Before expanding**, test a single consistent four-weight solution per
   vertex on the 36 left and 35 right persistent loaded edges. Preserve
   palm, fingertip and toe support and inspect the same edges on the jump,
   carry and curl. Seek independent landing evidence and diagnose the
   original Blender interpolation failure before retiming the jump.
2. **Toward 25**, qualify a second independently sourced clip for each
   contact policy before reusing it. Prioritize families with exact
   documented inputs, inspected phases and no missing supports. Reject
   name-only matches. Require one source profile, measured exports and
   negative controls per new ID. Resolve the one-pixel recording discrepancy
   before relying on unattended captures.
3. **Toward 50**, use mixed review batches with held-out clocks, rigs,
   grips and equipment placements. Keep original, control and exported
   results separate. Track failed and missing receipts for each ID.
4. **Toward 100**, close gaps in source rights, complementary visual views
   and unsupported family constraints before growing the list. Count only
   distinct variations that clear every technical gate. Record separate
   human and distribution decisions. Cameras, clocks, sets and reps do not
   add variations. No new variation cleared all gates this cycle.

## Cycle 05

**PASS for research search and diagnostic intake. Both exercises remain BLOCKED.**
Work started at `86422434ea69c2a58b7eb5bbe52f2919f6c342e1` on the runner's
`codex/astra63-motion-scale-20261214-131213` branch above `e709740`.
Only air squat and two-dumbbell farmer’s carry generate. The carry remains a
blocked engineering diagnostic. The curl stays review-only and high-bar stays
planned. No new motion, apparel transfer, instruction, anatomy, appearance or
release approval. The runner owns Git checkpoints.

### Find a source and inspect the gates

Run `python studio/serve.py --port 8765`, open
[Exercise Studio](http://127.0.0.1:8765/studio/exercise_studio.html) and choose
**Browse exercise research → Evidence → CC0 candidates**.
[960 px](../../../work/overnight/astra63-motion-scale-20261214/research/cycle05/jumping-jack-960.png)
· [320 px](../../../work/overnight/astra63-motion-scale-20261214/research/cycle05/push-up-checks-320.png)
· [Developer recipe](../../../work/overnight/astra63-motion-scale-20261214/research/cycle05/push-up-recipe-320.png).

The [source projection](../../../studio/exercise_research_sources.py) connects
139 research variations in 91 families to 170 variation-owned references and
147 source IDs. Only 38 variations have any recorded visual inspection. Search
`NASM`, `ref.543f04ef593d`, `palm.R` or an asset ID. Only the two exact
[profiles](../../../studio/motion_clips.py) have motion matches. Search and
alias matches carry no generation authority. Missing local motion inputs leave
reference search available. Missing or changed pinned assessments suppress the
historical measurements. No third-party media is served by this projection.

The [developer workflow](../../../studio/README.md#add-exercise) requires an
exact ID, a unique asset and clip, matching pack and notice bytes, a supported
family and contact policy, verified motion, and pending human decisions.
[Add Exercise](../../../studio/add_exercise.py) checks two independent hashes,
replays the MPFB export through the dedicated receiver and verifies the
original Blender probe separately from its rotation control. The assessment
shows measured gates. It cannot register a Studio adapter.

### Source versus MPFB

[Private comparison and failure intervals](../../../outputs/motion-clips/cycle05-review/wrist-comparison.html)
· [Loopback comparison](http://127.0.0.1:8765/outputs/motion-clips/cycle05-review/wrist-comparison.html)
· [12 matched stills](../../../work/overnight/astra63-motion-scale-20261214/wrist-images05.json)
· [Chromium readback](../../../work/overnight/astra63-motion-scale-20261214/wrist-browser05/journey.json).
These links require the ignored local files. **Show source** switches bodies at the same time.

| ID | Live MPFB views | Local diagnostics |
| --- | --- | --- |
| `jumping-jack` | [960 front](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle05-review&variation=jumping-jack&sha256=2c44b2261e64ecd2c09461fe58ecf56ff87054d1060d02a33bfa8c977caaed34&width=960&view=front&time=0.75) · [320 right wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle05-review&variation=jumping-jack&sha256=2c44b2261e64ecd2c09461fe58ecf56ff87054d1060d02a33bfa8c977caaed34&width=320&view=right&time=0) | [GLB](../../../outputs/motion-clips/cycle05-review/jumping-jack/diagnostic.glb) · [MP4](../../../outputs/motion-clips/cycle05-review/jumping-jack/preview.mp4) · [Review ZIP](../../../outputs/motion-clips/cycle05-review/jumping-jack/diagnostic.zip) · [Captures ZIP](../../../outputs/motion-clips/cycle05-review/jumping-jack/captures.zip) |
| `push-up` | [960 side](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle05-review&variation=push-up&sha256=394643026c12d7f595151e861be7d52a367ac16f15873b9673c65206d12379f3&width=960&view=side&time=0.75) · [320 left wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle05-review&variation=push-up&sha256=394643026c12d7f595151e861be7d52a367ac16f15873b9673c65206d12379f3&width=320&view=left&time=0.77083333333) | [GLB](../../../outputs/motion-clips/cycle05-review/push-up/diagnostic.glb) · [MP4](../../../outputs/motion-clips/cycle05-review/push-up/preview.mp4) · [Review ZIP](../../../outputs/motion-clips/cycle05-review/push-up/diagnostic.zip) · [Captures ZIP](../../../outputs/motion-clips/cycle05-review/push-up/captures.zip) |

**Jumping Jacks · index 40.** The [NASM packet](../../../work/overnight/astra63-motion-scale-20261214/packet05-jumping-jack.json)
describes a narrow arms-down start. The clip starts wide and overhead.
There is no inspected visual to validate the landing. The wrist camera shows
overlapping fingers and a narrowed wrist. The frontal camera separates the
hands. The wrists fail at both ends of the clip, 54 left and 51 right
samples of 481, plus four of 17 extra samples per side. Every regular failure
has the corresponding wrist above the head joint on both rigs. The left sole
still slides 1.093 mm against a 1 mm limit. The middle landing lasts 20 ticks
at 3,072 Hz. The surface seam is 58.53 mm.

**Pushup · index 50.** The [StrengthLog packet](../../../work/overnight/astra63-motion-scale-20261214/packet05-push-up.json)
and cached oblique frames show hands and toes on the floor. They cannot
establish precise wrist angles or pressure. Both MPFB palms and toes pass
all 4,737 sampled floor checks. The fingers stay spread and the wrist still
folds into a narrow crease. Both wrists fail at 593 regular and nine extra
samples. The side view still shows a higher hip contour. The seam is 19.72 mm.

**New edge evidence.** A separate [GLB scan](../../../work/overnight/astra63-motion-scale-20261214/wrist05-decoded.py)
reproduced each wrist report from the decoded skin. The first comparison
found a [floating-point difference](../../../work/overnight/astra63-motion-scale-20261214/wrist05-probe.log)
near 10⁻¹⁴. Matching the producer's numeric clock types gave exact equality
with the original thresholds. Of 1,774 left and 1,776 right eligible edges,
14 and 12 leave the 0.5–2× band on the jump. The push-up has 90 and 82,
including 36 and 35 that fail at every sampled pose. The [failing edge sets](../../../work/overnight/astra63-motion-scale-20261214/wrist05.json)
are disjoint. They [share five left and three right vertex indices](../../../work/overnight/astra63-motion-scale-20261214/boundary05.json).
This supports testing the two regions separately with cross-clip checks.

### Reproduction and custody

Use the cycle 01 environment below. For fresh builds substitute unused runs
and retain the newly produced hashes separately. For exact rechecks of the
installed runs, keep the following hashes.

~~~powershell
python studio/motion_clips.py registry-cycle05
# Repeat the three producer steps with push-up as the exact ID.
python studio/add_exercise.py prepare cycle05-checked jumping-jack
python studio/motion_clip_source_native.py native-cycle05 jumping-jack
python studio/motion_clip_review.py generate cycle05-review jumping-jack
python studio/add_exercise.py check cycle05-checked jumping-jack --review cycle05-review --sha256 0401bc2ba021ee45cbddd4a007f2b09599641c5a23bac921b44f2ca66cfaf474 --native native-cycle05 --native-sha256 bf93a3a2fd4f178668dc0c3e050e1c352cb288921853d7e5761778e712ca3784
python studio/add_exercise.py check cycle05-checked push-up --review cycle05-review --sha256 f573c7533b46141ae0291a8d98802919c249c095c5ac7e70c1878b8a6b7e04e2 --native native-cycle05 --native-sha256 bc9e46231d8680d9abe0f2b902000a360c2745003569376f94fbe80197bad533
~~~

The [inventory](../../../outputs/motion-clips/registry-cycle05/inventory.json)
matches cycle 04 byte for byte. It normalized 161/162. Base index 78 retains
198 duplicate channel targets. The add-on pack SHA-256 is
`a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95`.
The local CC0-1.0 notice is
`52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f`.
No independent upstream byte or redistribution clearance. The
[readback](../../../work/overnight/astra63-motion-scale-20261214/readback05.json)
confirms unchanged 24 Hz inputs, 192 Hz bakes, MPFB geometry, GLBs, recordings,
all stills and capture archives. The new route and validator report changed
the browser and glTF receipts, recipes and primary ZIPs. The [final audit](../../../work/overnight/astra63-motion-scale-20261214/audit05.json)
matched all 16 distinct hashes recorded here, both ZIP pairs and all four
viewer routes. Tool versions match [cycle 04](#cycle-04).

| SHA-256 | Jumping Jacks | Pushup |
| --- | --- | --- |
| Canonical motion | `38ac0c1c4792da1b581d965f27aefa8b395c9dae67313edfa025c656689de44c` | `a376b734a8b077a585328a418245aa83c403509a6daa00ddae082a96dd42dcca` |
| MPFB GLB | `2c44b2261e64ecd2c09461fe58ecf56ff87054d1060d02a33bfa8c977caaed34` | `394643026c12d7f595151e861be7d52a367ac16f15873b9673c65206d12379f3` |
| MP4 | `1b673316cc59f70a9a630295bc239319bd9c039531c52da2fb7d6ff009bdaac4` | `155a97e039509a687dc32cdc5675c738735837da2cf1e1b8b81006dcd9999f9d` |
| Capture ZIP | `ebd26a42eba6ff22a4df437dad15de4e3bc3b303cee4bc229bf8cee43cf84866` | `833a58a791d1863094d2478aee9ccc2529b4cc038dd7921ad223f034a0acd055` |
| Final assessment | [`9bed018d5df936552b0ffbe0d4c06e5879387ceda3e590478fbf4fdbcce6fe42`](../../../outputs/motion-clips/cycle05-checked/jumping-jack/assessment.json) | [`ab1cb0677260a51adadf1e367cdd7b1b21847466c3df036657946da46b623837`](../../../outputs/motion-clips/cycle05-checked/push-up/assessment.json) |

[Jump](../../../work/overnight/astra63-motion-scale-20261214/checked05-jumping-jack.log)
and [push-up](../../../work/overnight/astra63-motion-scale-20261214/checked05-push-up.log)
both returned 2 with integrity PASS and exercise BLOCKED. Both fail strain,
source direction agreement and looping. All six Khronos reports have zero
errors and one warning each. Original jump Blender playback fails at 22/35
poses, worst 149.36 µm. Original push-up passes at 6.00 µm. Both subdivided
controls pass independently. MPFB Blender maxima were 2.743 and 3.301 µm.
Both rigs in Chromium 960/320 remained below 0.53 µm. The limit remains
strictly below 10 µm for both joints and skin.

### Cycle 05 independent review and product checks

A separate read-only reviewer matched all four ZIPs, 208 stills, 67 recorded
frames, the original action and notices, native samples and source plans.
The review exposed a catalog family reassignment, a second asset using the
legacy `file#clip` spelling and a loose report swap after verification.
[Regression tests](../../../tests/test_add_exercise.py) cover these cases.
The final reviewer check independently rejected 16 altered registry or
catalog inputs and both post-verification substitutions. It confirmed the
final assessment pins and gates against the exported geometry and saved
browser results. Use `cycle05-checked`. Earlier `intake05` and
`cycle05-intake` files predate these checks.

[Chromium research journey](../../../work/overnight/astra63-motion-scale-20261214/research/cycle05/journey.json)
passed at 960 and 320. It rejected ten changes per width and exercised
unavailable motion inputs and recovery. Browsing issued zero POSTs and
zero media requests. Both diagnostic IDs failed request and job submission.
The [first expanded probe](../../../work/overnight/astra63-motion-scale-20261214/research/cycle05-probe/journey.json)
failed an option-state assertion. The final check inspects both option
properties and the browser's disabled selector, including after recovery.
[41 consumer controls](../../../work/overnight/astra63-motion-scale-20261214/consumer05/controls.json)
include a rehashed 10 mm change rejected independently by Blender and Chromium.
[24 archive controls](../../../work/overnight/astra63-motion-scale-20261214/seal-controls05.json)
and [30 source and floor controls](../../../work/overnight/astra63-motion-scale-20261214/witness-controls05.json)
also passed. No thresholds changed.

[623 Python tests](../../../work/overnight/astra63-motion-scale-20261214/python05-final.log)
and [47 Node tests](../../../work/overnight/astra63-motion-scale-20261214/node05-final.log)
passed. [Four fresh Studio runs](../../../work/overnight/astra63-motion-scale-20261214/builders05/journey.json)
and [independent readback](../../../work/overnight/astra63-motion-scale-20261214/receipt05/readback.json)
covered 600 frames and four recent reopens. Peak hand difference was
0.0821 µm. The [squat hand](../../../work/overnight/astra63-motion-scale-20261214/builders05/squat-320-left.png)
stays open. Two [carry fingers](../../../work/overnight/astra63-motion-scale-20261214/builders05/carry-320-right.png)
still extend below the shaft. [Curl](../../../work/overnight/astra63-motion-scale-20261214/curl05/journey.json)
synchronized ten frames and rejected ten opens. The peak elbow remains blocked.
The [opt-in v16 comparison](../../../work/overnight/astra63-motion-scale-20261214/fit05/journey.json)
passed at 960 and 320 without changing the v11 squat default. Neither
outfit was applied to the new diagnostics.
[Custody](../../../work/overnight/astra63-motion-scale-20261214/custody05-final.json)
matched 4,527 files including all six protected owner files and the recorded
media timestamps. No staging, commits, pushes or publication.

~~~powershell
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
node studio/exercise_research_smoke.mjs "$w/research/cycle05"
node studio/exercise_studio_smoke.mjs "$w/builders05"
python studio/exercise_journey_check.py "$w/builders05" "$w/receipt05"
node studio/curl_review_smoke.mjs $env:FMS_CURL_REVIEW_ZIP $env:FMS_CURL_REVIEW_SHA256 "$w/curl05"
node studio/athlete_fit_smoke.mjs "$w/fit05" v16
~~~

**Next.** Isolate the 36 and 35 persistent loaded edges against the unchanged
palm, fingertip and toe contacts. Retest the overhead windows separately.
Obtain independent evidence for landing timing before changing the clock.
Toward 25, test each policy on another rights-documented source and require
per-ID export and review evidence. Toward 50, repeat held-out checks for new
rig and equipment configurations. Toward 100, fill the remaining source and
contact gaps and preserve individual human decisions. Count qualified
variations separately from references, actions and workout programming.

## Cycle 04

**PARTIAL · 14 December 2026 MST.** Both exercises remain **BLOCKED**. The
MPFB push-up passes sampled support. The jump still slips. Both bodies
fail strain, original-direction agreement after constraints and loop
closure. The original jump also fails native Blender parity. No generation
capability, movement instruction, anatomy, appearance, sharing or commercial
release was approved. Work continued on the runner's
`codex/astra63-motion-scale-20261214-131213` branch at
`7bd60c45b8832d7f4adeef9f67d98a1d8b28deab` above `e709740`.
The runner owns Git checkpoints.

### Inspect the actual motion

Open the [21 matched images and floor timelines](../../../outputs/motion-clips/cycle04-review/comparison.html).
For playback run `python studio/serve.py --port 8765` and open the
[comparison on loopback](http://127.0.0.1:8765/outputs/motion-clips/cycle04-review/comparison.html).
Chromium checked all links and the live views at
[960](../../../work/overnight/astra63-motion-scale-20261214/consumer04-review/comparison-960.png)
and [320](../../../work/overnight/astra63-motion-scale-20261214/consumer04-review/comparison-320.png).
Use **Show source** to switch bodies without changing the clock or camera.
These local links require the ignored output directories.

| Candidate | Same-time playback | Single-play diagnostic files |
| --- | --- | --- |
| Jumping Jacks | [960 front](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle04-review&variation=jumping-jack&sha256=2c44b2261e64ecd2c09461fe58ecf56ff87054d1060d02a33bfa8c977caaed34&width=960&view=front&time=0.75) · [320 overhead wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle04-review&variation=jumping-jack&sha256=2c44b2261e64ecd2c09461fe58ecf56ff87054d1060d02a33bfa8c977caaed34&width=320&view=right&time=0) | [GLB](../../../outputs/motion-clips/cycle04-review/jumping-jack/diagnostic.glb) · [MP4](../../../outputs/motion-clips/cycle04-review/jumping-jack/preview.mp4) · [Review ZIP](../../../outputs/motion-clips/cycle04-review/jumping-jack/diagnostic.zip) · [Captures ZIP](../../../outputs/motion-clips/cycle04-review/jumping-jack/captures.zip) |
| Pushup | [960 side](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle04-review&variation=push-up&sha256=394643026c12d7f595151e861be7d52a367ac16f15873b9673c65206d12379f3&width=960&view=side&time=0.75) · [320 loaded wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle04-review&variation=push-up&sha256=394643026c12d7f595151e861be7d52a367ac16f15873b9673c65206d12379f3&width=320&view=left&time=0.75) | [GLB](../../../outputs/motion-clips/cycle04-review/push-up/diagnostic.glb) · [MP4](../../../outputs/motion-clips/cycle04-review/push-up/preview.mp4) · [Review ZIP](../../../outputs/motion-clips/cycle04-review/push-up/diagnostic.zip) · [Captures ZIP](../../../outputs/motion-clips/cycle04-review/push-up/captures.zip) |

### What the measurements show

The [contact audit](../../../studio/motion_clip_contacts.py) measures each
patch's lowest signed Y at 3,072 Hz on the original and exported skin.
It distinguishes penetration, support and clearance. It checks every
stationary tick even if slip appears zero, and compares the jump's actual
phases with the source clock. It also checks remaining body vertices and
whole in-band triangles on all stationary patches at 384 Hz and on the
independent holdouts. Contact needs all existing drift and step checks.
The floor band and slip limit remain 1 mm. Actual load, continuous-time
clearance and anatomical correctness remain unknown.

**Jump · contact FAIL.** The [original](../../../outputs/motion-clips/cycle04-review/jumping-jack/source.json)
and [MPFB](../../../outputs/motion-clips/cycle04-review/jumping-jack/geometry.json)
show bilateral flight at ticks 786–2,287 and 2,308–3,812. Both feet enter
the floor band for just 20 middle ticks, 2,288–2,307. The original also
penetrates by up to 7.634 mm. The export clears the floor and passes the
phase check, but the continuously tracked left and right sole vertices
slide 1.093 and 1.079 mm. Each sole has 210 failing dense readings.
Whole-stance drift reaches 7.935 mm. [Alternative pivot estimates](../../../work/overnight/astra63-motion-scale-20261214/roll04.json)
on the existing skin still exceeded 1 mm. The rolling animation stays
unchanged. Its GLB hash changed with the source receipt. Both versions
start and finish wide with arms overhead. The [packet](../../../work/overnight/astra63-motion-scale-20261214/jumping-jack.json)
describes a narrow reset with lowered arms. There is no local visual to
establish landing timing. The overhead fingers overlap in the wrist camera
and the near wrist narrows sharply. The frontal view separates the hands.
Wrist strain passes 427 left and 430 right samples out of 481.

**Push-up · sampled contact PASS, deformation FAIL.** The
[original](../../../outputs/motion-clips/cycle04-review/push-up/source.json)
penetrates on all four supports at every dense tick. The exact
[packet](../../../work/overnight/astra63-motion-scale-20261214/push-up.json)
and six local StrengthLog preview frames show a supported oblique view.
They do not establish finger angles, pressure or a measured timing model.
No reference images entered the export. The [new plane fit](../../../studio/motion_clip_support.py)
chooses a larger support triangle and separately closes hovering fingertips.
[Plane trials](../../../work/overnight/astra63-motion-scale-20261214/palm04.json)
show why the plane alone left one tip 6.84 mm high.

On the [export](../../../outputs/motion-clips/cycle04-review/push-up/geometry.json),
both palms and both toes stay supported through all 4,737 dense readings.
The highest absolute patch minimum on the regular grid is 0.102 mm or less.
The nearest remaining body vertex is 19.34 mm above the floor in 593
regular and nine extra samples. All ten fingertips enter the band on
every regular sample. Only distal toes one and two do so. The visible hand
stays spread and the wrist still pinches into a narrow crease. At setup,
metacarpal regions 2 and 4 now reach the band on both sides, previously
only 4. The sum of projected in-band palm triangle areas **fell** from
184.54 to 112.06 mm² per hand. Across both wrists the number of failing
edge measurements fell from 80,248 to 72,946. Neither wrist passes any
of the 593 strain checks. [Before and after](../../../work/overnight/astra63-motion-scale-20261214/audit04.json).
The side view shows a raised hip contour. At the lowest head position the
vertical offset from the shoulder-to-ankle line is +66.2 mm for the source
pelvis and +107.9 mm for the MPFB root. These rig landmarks differ.

### Independent consumer evidence

All distances below are maxima in µm, skin / joint. The limit is strictly
below 10 for each. Both camera widths used the same sampled geometry and
the same 35 jump and 19 push-up times.

| Consumer or screen | Jumping Jacks | Pushup |
| --- | --- | --- |
| Original action in Blender | [FAIL 149.358 / 148.473](../../../outputs/motion-clips/native-cycle04-verified/jumping-jack/source-native.json) | [PASS 5.699 / 5.999](../../../outputs/motion-clips/native-cycle04-verified/push-up/source-native.json) |
| Rotation control in Blender | 2.237 / 2.058 | 1.517 / 1.726 |
| MPFB in Blender | [2.743 / 2.346](../../../outputs/motion-clips/cycle04-review/jumping-jack/blender-parity.json) | [3.301 / 2.971](../../../outputs/motion-clips/cycle04-review/push-up/blender-parity.json) |
| Original in Three.js | [0.529 / 0.520](../../../outputs/motion-clips/cycle04-review/jumping-jack/browser.json) | [0.322 / 0.237](../../../outputs/motion-clips/cycle04-review/push-up/browser.json) |
| MPFB in Three.js | 0.436 / 0.231 | 0.241 / 0.123 |
| MPFB edge ratio range | 0.069–9.234× | 0.033–6.363× |
| Original / MPFB loop seam, mm | 55.98 / 58.53 | 21.03 / 19.72 |
| Maximum constrained direction error / root error, µm for root | 2.26 × 10⁻⁶ / 0.093 | 1.74 × 10⁻⁶ / 0.029 |
| Largest departure from original direction | 11.913° foot | 7.942° hand |

The separate [native probe](../../../studio/motion_clip_source_native.py)
isolates one animation from the original pack with unchanged binary data.
On the jump, 22 of 35 native observations exceed tolerance. The largest
error occurs at 0.938802 s near the right middle finger. Adding seven
intermediate samples per LINEAR rotation interval preserves all 630 jump
and 814 push-up rotation keys on the changed tracks. Both controls pass.
This isolates sensitivity to interpolation. It leaves the original jump
failure in force. The native source evidence lives separately from the
MPFB review ZIP. All six GLBs had zero Khronos errors and one warning
each. [Sampled hand and foot intersections](../../../work/overnight/astra63-motion-scale-20261214/cross04.json)
found no proper crossings at 37 jump and 22 push-up times. This excludes
weld neighbors, coplanar overlap and containment.

### Inputs, receipts and reproduction

The [inventory](../../../outputs/motion-clips/registry-cycle04/inventory.json)
again normalized 161/162 actions. The rejected base animation at index
78 has 198 duplicate channel targets. The original pack, local CC0 notice,
UE rig, MPFB body and both canonical clocks match cycle 02. Upstream byte
equivalence and distribution clearance are unverified. The original
animation record hashes for index 40 and 50 respectively are
`34654ea26139ecb04a050f0a06dde6a5bfa70f35c76573a051579af97ae75306`
and `0d2d88617fc7f2a9e77ecce010a6dbd1e7cf6237eebf5a39ed17830678355bb8`.
The [independent readback](../../../work/overnight/astra63-motion-scale-20261214/readback04.json)
includes normalized motion, bake, source and skin receipts. The
[jump recipe](../../../outputs/motion-clips/cycle04-review/jumping-jack/recipe.json)
and [push-up recipe](../../../outputs/motion-clips/cycle04-review/push-up/recipe.json)
record exact tool hashes.

| File SHA-256 | Jumping Jacks | Pushup |
| --- | --- | --- |
| MPFB GLB | `2c44b2261e64ecd2c09461fe58ecf56ff87054d1060d02a33bfa8c977caaed34` | `394643026c12d7f595151e861be7d52a367ac16f15873b9673c65206d12379f3` |
| 24 fps MP4 | `1b673316cc59f70a9a630295bc239319bd9c039531c52da2fb7d6ff009bdaac4` | `155a97e039509a687dc32cdc5675c738735837da2cf1e1b8b81006dcd9999f9d` |
| Capture ZIP | `ebd26a42eba6ff22a4df437dad15de4e3bc3b303cee4bc229bf8cee43cf84866` | `833a58a791d1863094d2478aee9ccc2529b4cc038dd7921ad223f034a0acd055` |

Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Blender 4.5.11 LTS
`4db51e9d1e1e`, Node 22.19.0, Three r170, Playwright 1.58.2,
Chromium 145.0.7632.6, FFmpeg `1a02412170` and glTF Validator
2.0.0-dev.3.10. Use cycle 01's environment below. Use new run names.
Keep the trusted review ZIP hashes below outside the archives.

~~~powershell
python studio/motion_clips.py new-registry
python studio/motion_clip_source_native.py new-native jumping-jack
python studio/motion_clip_source_native.py new-native push-up
python studio/motion_clip_review.py generate new-motion jumping-jack
python studio/motion_clip_review.py generate new-motion push-up
python studio/motion_clip_review.py verify cycle04-review jumping-jack --sha256 14600955dc9e41ef82619edb2d3910d9cee6cc872d730948d432235f9d8fdbb8
python studio/motion_clip_review.py verify cycle04-review push-up --sha256 35e976b4f9c996d75dabb7026fff857a3ea86f76ff3ad33252b8ddce02c78464
~~~

The [jump](../../../work/overnight/astra63-motion-scale-20261214/cycle04-review-jumping-jack-verify.log)
and [push](../../../work/overnight/astra63-motion-scale-20261214/cycle04-review-push-up-verify.log)
both returned 2 with integrity PASS and exercise BLOCKED. The receiver
reproduced all geometry and re-encoded the recordings. The first
`cycle04` jump still differed from frame zero by one channel value in
one pixel. It was retained unsealed. The capture tool now redraws at the
selected state and requires exact first-frame equality before reporting
success. Fresh captures in `cycle04-review` met this check and matched
both initial MP4s. The [archive audit](../../../work/overnight/astra63-motion-scale-20261214/audit04.py)
matched all 208 stills and 67 recording frames. [41 controls](../../../work/overnight/astra63-motion-scale-20261214/consumer04-review/controls.json)
and [24 archive checks](../../../work/overnight/astra63-motion-scale-20261214/seal-controls04.json)
include a stale recording, changed verdicts, missing phases and a 10 mm
off-grid perturbation rejected independently in Blender and Chromium.

### Cycle 04 regression and independent review

The [research search](../../../work/overnight/astra63-motion-scale-20261214/research/cycle04/journey.json)
retained all 139 entries and the original four capabilities. The
[Studio browser run](../../../work/overnight/astra63-motion-scale-20261214/builders04/journey.json)
generated both squat options and both carry clocks. Independent
[readback](../../../work/overnight/astra63-motion-scale-20261214/receipt04/readback.json)
passed 600 frames and four recent checks, with maximum hand difference
0.0821 µm. [Curl review](../../../work/overnight/astra63-motion-scale-20261214/curl04/journey.json)
and the [opt-in v16 fit](../../../work/overnight/astra63-motion-scale-20261214/fit04/journey.json)
passed at both widths. Loaded carry and curl remain blocked. The
[custody check](../../../work/overnight/astra63-motion-scale-20261214/custody04.json)
matched 4,527 distinct paths and all recorded media timestamps, including
the six owner files in the hash check. No staging, commits or publishing.

Independent read-only review reproduced the one-tick loss of palm support
in the prior slip-only check and verified the source animation, binary,
timestamps, control keys and failed original jump. The native receiver now
checks model identity and recomputes the verdicts from numeric errors.
The [fresh audit](../../../work/overnight/astra63-motion-scale-20261214/audit04-verified.json)
matches the first audit byte for byte. The source-native table links the
checked replay. The comparison page links the earlier identical measurements.
[Negative tests](../../../work/overnight/astra63-motion-scale-20261214/checks04.log)
reject substituted labels, false passes and missing evidence.
[47 Node tests](../../../work/overnight/astra63-motion-scale-20261214/node04-final.log)
passed. The earlier [614-test run](../../../work/overnight/astra63-motion-scale-20261214/python04-final.log)
exposed a synthetic dense fixture using array scalars. The fixture now
uses the serialized list format emitted by the producer. All [615 Python tests](../../../work/overnight/astra63-motion-scale-20261214/python04-verified.log) passed on the rerun. The floor gate
remains unchanged.

The [30 tests on copies of the real results](../../../work/overnight/astra63-motion-scale-20261214/witness-controls04.json)
also rejected swapped native reports, truncated sampling and a one-tick
lift or penetration. The [consumer log for jump](../../../work/overnight/astra63-motion-scale-20261214/consumer04-review/jumping-jack.log)
and [push-up log](../../../work/overnight/astra63-motion-scale-20261214/consumer04-review/push-up.log)
record playback at both widths and refusal of a wrong model hash or notice.

### Next work

Keep both profiles diagnostic. Isolate the loaded wrist crease and raised
pelvis against the new regional evidence. Seek a separately reviewed jump
with an observable landing and matching reset before changing the clock.
For 25 variations require a second held-out action per support family with
exact rights and source parity. For 50 batch the same contact, strain and
consumer checks against additional equipment and rig fixtures. For 100
obtain missing licensed actions and per-variation human decisions. No
branded outfit transfer or expansion of Studio generators.

## Cycle 03

The runner preserved `7bd60c4` before a handoff was written. Its rolling
stance, distributed toe extension, free finger rays and denser landing
checks are the controls above. [Landing brackets](../../../work/overnight/astra63-motion-scale-20261214/landing03.json)
measure 6.247 ms for the original middle landing and 6.553 ms for MPFB.
The [jump seal failed](../../../work/overnight/astra63-motion-scale-20261214/cycle03-final-jumping-jack-seal.log)
with 40,226,577 referenced bytes before ZIP overhead. The push-up seal was
incomplete. Keep those files as unsealed evidence. Cycle 04 splits the
captures into a bound companion archive under the same 32 MiB limit.

## Cycle 02

**PARTIAL · 14 December 2026.** On the runner's branch `codex/astra63-motion-scale-20261214-131213`, from checkpoint `d36415ab70fd00b0ec9b7249e5ee08f79272a49b` above reviewed `e709740`. Both real sources and their exported MPFB bodies now play at matched times. **Push-up passed the four sampled surface checks. Both exercises remain BLOCKED.** The source contacts, anatomy, movement instruction, appearance, rights for distribution and commercial release have no approval. All artifacts are local. The external runner owns Git checkpoints.

### Compare the results

Open the [14-image comparison](../../../outputs/motion-clips/cycle02-review/comparison.html) or its [local server view](http://127.0.0.1:8765/outputs/motion-clips/cycle02-review/comparison.html) for the source, earlier hand and current support. The sheet lives beside the archives. Its [image hashes](../../../work/overnight/astra63-motion-scale-20261214/comparison02.json) include the earlier controls. [Chromium](../../../work/overnight/astra63-motion-scale-20261214/consumer02/comparison.log) opened all 14 stills and followed live links at [960](../../../work/overnight/astra63-motion-scale-20261214/consumer02/comparison-960.png) and [320](../../../work/overnight/astra63-motion-scale-20261214/consumer02/comparison-320.png).

Run `python studio/serve.py --port 8765`. **Show source** and **Show MPFB** preserve the time, view and width. The links below use 0.75 s. The small view also works in a desktop browser. The source is the original 66-joint mannequin. The export uses plain technical MPFB with 163 joints, without branded clothing.

| Candidate | Same-time review | Private files |
| --- | --- | --- |
| Jumping Jacks | [960 front](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle02-review&variation=jumping-jack&sha256=13c35f572ec67f2d3addba38d452ef052df5a65fcf1b667e890fc4f0fb91ab35&width=960&view=front&time=0.75) · [320 wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle02-review&variation=jumping-jack&sha256=13c35f572ec67f2d3addba38d452ef052df5a65fcf1b667e890fc4f0fb91ab35&width=320&view=right&time=0.75) · [320 source foot](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle02-review&variation=jumping-jack&sha256=13c35f572ec67f2d3addba38d452ef052df5a65fcf1b667e890fc4f0fb91ab35&width=320&view=left-foot&time=0.75&source=1) | [GLB](../../../outputs/motion-clips/cycle02-review/jumping-jack/diagnostic.glb) · [MP4](../../../outputs/motion-clips/cycle02-review/jumping-jack/preview.mp4) · [ZIP](../../../outputs/motion-clips/cycle02-review/jumping-jack/diagnostic.zip) · [recipe](../../../outputs/motion-clips/cycle02-review/jumping-jack/recipe.json) |
| Pushup | [960 side](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle02-review&variation=push-up&sha256=92c44cdd6bf2230b696a25bbd9d4a685bcb963a5415ea39504a435e294a7886c&width=960&view=side&time=0.75) · [320 wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle02-review&variation=push-up&sha256=92c44cdd6bf2230b696a25bbd9d4a685bcb963a5415ea39504a435e294a7886c&width=320&view=left&time=0.75) · [320 source foot](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle02-review&variation=push-up&sha256=92c44cdd6bf2230b696a25bbd9d4a685bcb963a5415ea39504a435e294a7886c&width=320&view=left-foot&time=0.75&source=1) | [GLB](../../../outputs/motion-clips/cycle02-review/push-up/diagnostic.glb) · [MP4](../../../outputs/motion-clips/cycle02-review/push-up/preview.mp4) · [ZIP](../../../outputs/motion-clips/cycle02-review/push-up/diagnostic.zip) · [recipe](../../../outputs/motion-clips/cycle02-review/push-up/recipe.json) |

### Verified inputs and changes

- The [fresh inventory](../../../outputs/motion-clips/registry-cycle02/inventory.json) has SHA-256 `0c59e8dc35606abb8789e203f8a5a0fbc47afdc819c15cd66d1ce7f8c13f6e05`. 161 of 162 actions normalized. Base index 78 still fails duplicate targets. The [intake](../../../studio/motion_clips.py) pins both pack identities, rejects invalid index aliases and hashes the importer's endpoint map independently from the skin. Rest-space roll transport and pelvis axes are compared with source joint transforms. [Tests](../../../tests/test_motion_clips.py) include same-side endpoint edits, a proper but reversed pelvis, swapped sides, changed roots, clock defects, missing contacts and invalid buffer views.
- [Jump source receipt](../../../outputs/motion-clips/cycle02-review/jumping-jack/source.json) and [push source receipt](../../../outputs/motion-clips/cycle02-review/push-up/source.json) bind add-on SHA-256 `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95`, [local CC0 notice](../../../motions/cc0/mesh2motion/LICENSE-CC0.md) `52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f` and source rig `73d4bbb7ed60006ff1964442c95d07c43569bcc77e29b038d129dc91cb91db3b`. The MPFB input stays `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`. The local records establish identity and the notice. Upstream byte equivalence remains unverified.
- Zero-based indices 40 and 50 each have 198 unique TRS channels, including 22 and 23 LINEAR tracks respectively. The first key is at 1/24 s. The [31-frame motion](../../../outputs/motion-clips/cycle02-review/jumping-jack/motion.json) and [38-frame motion](../../../outputs/motion-clips/cycle02-review/push-up/motion.json) retain their cycle 01 hashes below. Both 192 Hz bakes also match cycle 01 byte for byte. A [source-only run](../../../outputs/motion-clips/source-cycle02/) reproduced the new receipts and canonical files without loading MPFB. The [decoded audit](../../../studio/motion_clip_geometry.py) preserves the original whole-stance witness and also tracks individual vertices continuously from entry until they leave the 1 mm floor band.
- [Stationary support](../../../studio/motion_clip_support.py) calibrates each palm from its downward supporting plane, measures the skinned fingers, and solves a bounded foot roll for distal toes one and two. One shared sagittal root displacement must satisfy independent arm and leg reach on both sides. A rigid turn of each chain retains its bend. No child translations, weight changes or frame-specific poses were authored. [Direct and constrained targets](../../../outputs/motion-clips/cycle02-review/push-up/retarget.json) remain separate. The solved push-up differs from the original directions by up to 10.504° at the hands and 6.156° at the feet. Its original-direction check is **false**. Maximum observed elbow flexion difference is 0.00061°.
- [Studio research](../../../work/overnight/astra63-motion-scale-20261214/research/browser03/journey.json) still covers 139 IDs and 91 families. Only air squat and the blocked farmer’s carry diagnostic generate. Curl remains review-only and high-bar squat remains planned. The [curl](../../../work/overnight/astra63-motion-scale-20261214/curl02/journey.json) and [v16 apparel](../../../work/overnight/astra63-motion-scale-20261214/fit02/journey.json) checks leave their existing limits intact.

### Movement and hand evidence

**Jumping jack · BLOCKED.** The [exact packet](../../../work/overnight/astra63-motion-scale-20261214/jumping-jack.json) has no cached visual. The source starts and ends wide and overhead, reversing the described setup. Only 8 of 481 observations place both soles in band. There are 98 penetrating samples. The two flight windows enclose three supported samples at 0.74479–0.75000 s. Even the continuously tracked source vertices drift up to 1.98 mm. [MPFB](../../../outputs/motion-clips/cycle02-review/jumping-jack/geometry.json) fails 84 left and 83 right samples with up to 71.48 mm continuous drift. [Original overhead hands](../../../outputs/motion-clips/cycle02-review/jumping-jack/capture/source-right-start-320.png) are more upright than the [MPFB hands](../../../outputs/motion-clips/cycle02-review/jumping-jack/capture/right-start-320.png), whose fingertips overlap in projection. The [moving wrist](../../../work/overnight/astra63-motion-scale-20261214/consumer02/live-jumping-jack-left-320.png) still pinches sharply. Wrist strain passes 370 left and 365 right samples. The recording matches cycle 01. No timing or landing changes were made.

**Push-up · sampled floor PASS, movement BLOCKED.** The [reference packet](../../../work/overnight/astra63-motion-scale-20261214/push-up.json) and six cached preview frames show the palms and shoes at floor level. Detailed joint angles and pressure remain unknown. Source elbows flex from about 12° to 125.49° at 0.75 s, then extend to 3.57°. The original skin penetrates at all 593 samples, by up to 9.26 mm. The [old hand](../../../outputs/motion-clips/cycle01/push-up/capture/left-start-320.png) slopes toward the fingers with the palm raised. [First solve](../../../outputs/motion-clips/cycle02/push-up/capture/left-start-320.png) seats the palm but lifts the thumb tip. [Final hand](../../../outputs/motion-clips/cycle02-review/push-up/capture/left-start-320.png) and [lowered position](../../../outputs/motion-clips/cycle02-review/push-up/capture/left-extreme-960.png) have a flatter palm and thumb. A tight crease remains at the wrist. Compare the [source wrist](../../../outputs/motion-clips/cycle02-review/push-up/capture/source-left-extreme-320.png).

The [decoded derivative](../../../outputs/motion-clips/cycle02-review/push-up/geometry.json) keeps all four minima within 0.102 mm of the floor and the whole skin at least 0.0916 mm above it. Maximum rolling-patch drift is 0.00763 mm. All ten distal finger patches reach the 1 mm band. Each foot now has two contacting toes, with 50 left and 49 right in-band vertices. Toes three through five remain 9.02, 23.70 and 34.63 mm high. [MPFB](../../../outputs/motion-clips/cycle02-review/push-up/capture/left-foot-start-320.png) stands on the tips while the [source](../../../outputs/motion-clips/cycle02-review/push-up/capture/source-left-foot-start-320.png) bends its forefoot forward. Both feet pass sampled strain. Both wrists and hands fail all 593 samples.

The 16 directions stop at the ball of the foot. Comparing the next source segment with the MPFB middle toe gives 72.41–73.04° versus 8.20° of segment turn. These are different rig landmarks. [Rejected control](../../../work/overnight/astra63-motion-scale-20261214/distal02.json) and [reproduction](../../../work/overnight/astra63-motion-scale-20261214/distal02.py) rotate the five toe roots at setup, bottom and return. Applying the source change from rest stretches left foot edges up to 2.95× at setup. Matching the full turn reaches 3.51×. Both exceed 2× and lose the second contact. Neither is in the exported GLB.

### Reproduction and independent checks

| Gate | Jumping Jacks | Pushup |
| --- | --- | --- |
| Khronos errors / warnings | [0 / 1](../../../outputs/motion-clips/cycle02-review/jumping-jack/diagnostic.glb.gltf.json) | [0 / 1](../../../outputs/motion-clips/cycle02-review/push-up/diagnostic.glb.gltf.json) |
| Blender MPFB skin / joints, µm | [2.908 / 2.460](../../../outputs/motion-clips/cycle02-review/jumping-jack/blender-parity.json) | [3.106 / 2.981](../../../outputs/motion-clips/cycle02-review/push-up/blender-parity.json) |
| Three.js original skin / joints, µm | [0.495 / 0.432](../../../outputs/motion-clips/cycle02-review/jumping-jack/browser.json) | [0.322 / 0.237](../../../outputs/motion-clips/cycle02-review/push-up/browser.json) |
| Three.js MPFB skin / joints, µm | 0.468 / 0.241 | 0.230 / 0.083 |
| Solved direction difference / root error | 2.25 × 10⁻⁶ / 0.075 µm | 1.70 × 10⁻⁶ / 0.026 µm |
| Source / MPFB loop seam | 55.98 / 57.86 mm | 21.03 / 19.71 mm |
| MPFB body edge ratios | 0.069–9.234× | 0.033–6.365× |
| Frames at 24 Hz / minimum PSNR | 30 / 54.60 dB | 37 / 54.59 dB |
| GLB SHA-256 | `13c35f572ec67f2d3addba38d452ef052df5a65fcf1b667e890fc4f0fb91ab35` | `92c44cdd6bf2230b696a25bbd9d4a685bcb963a5415ea39504a435e294a7886c` |
| MP4 SHA-256 | `bce97459e75929cb852b0552bce3f305b319813a645f29c1666df5b56bd45691` | `4d14cd8302dc56cae434289c06105b814076fc60b37774cf65d056a20931543c` |
| ZIP SHA-256 | [`0b409b4b7c7db016c242fbb30ac956df06e795d7d63c7c84ca8775c6f4d8d4a1`](../../../work/overnight/astra63-motion-scale-20261214/cycle02-review-jumping-jack-verify.log) | [`d351db0d429f2ec0ca9684a6081a22d437e638f2d1fe2a5b5aec7cfd11bff68a`](../../../work/overnight/astra63-motion-scale-20261214/cycle02-review-push-up-verify.log) |

The cycle 01 tool versions and 10 µm threshold still apply. Blender reopens MPFB. Chromium samples both rigs at 960 and 320 pixels at 19 times each, including nine independent quarter-key samples. The first [source comparison](../../../work/overnight/astra63-motion-scale-20261214/final02-jumping-jack-capture.log) incorrectly expected the MPFB joint count. The viewer now requires 66 for the source and 163 for MPFB. Both [jump](../../../work/overnight/astra63-motion-scale-20261214/consumer02/jumping-jack.log) and [push](../../../work/overnight/astra63-motion-scale-20261214/consumer02/push-up.log) preserved time and foot view on switching and rejected a changed license response and a wrong model SHA. No browser or native threshold changed.

The [receiver](../../../studio/motion_clip_review.py) rebuilds the GLB, decoded evidence and consumer inputs before sealing and rechecking. Each 100-member ZIP passed [local readback](../../../work/overnight/astra63-motion-scale-20261214/readback02.json) and independent member inspection. A separate decoder matched all 76 sampled skins and rig poses within 0.468 µm. [29 controls](../../../work/overnight/astra63-motion-scale-20261214/consumer02/controls.json) and [24 archive and report controls](../../../work/overnight/astra63-motion-scale-20261214/seal-controls02.json) include the old video with its SHA and size reissued, shortened clocks, false passes and a 10 mm perturbation rejected by [native](../../../work/overnight/astra63-motion-scale-20261214/consumer02/native-control.log) and [browser](../../../work/overnight/astra63-motion-scale-20261214/consumer02/browser-control.log). The receiver verifies secondary still hashes, dimensions, names and times. It cannot independently authenticate pixels with a replaced receipt before sealing. A [fresh Chromium rendering](../../../work/overnight/astra63-motion-scale-20261214/rerender02.json) exactly matched all 160 stills, 67 frame PNGs and two recordings. Preserve trusted ZIP digests separately.

[605 Python](../../../work/overnight/astra63-motion-scale-20261214/python02.log) and [47 Node](../../../work/overnight/astra63-motion-scale-20261214/node02.log) tests passed without skips. [Custody](../../../work/overnight/astra63-motion-scale-20261214/custody02.json) matched 4,527 paths and recorded media timestamps, including the six protected files. No staging, commits, publication or changes to the Flutter project.

Use the environment settings and regression commands in cycle 01 with fresh output directories. Run the following from this cycle's checkout. Source checks and diagnostic commands exit 2 for unqualified results. A verification should print `integrity PASS, exercise BLOCKED`. Check older archives at their producing revision.

~~~powershell
python studio/motion_clips.py next-registry
python studio/motion_clip_build.py next-source jumping-jack --source-only
python studio/motion_clip_build.py next-source push-up --source-only
python studio/motion_clip_review.py generate next-review jumping-jack
python studio/motion_clip_review.py generate next-review push-up
python studio/motion_clip_review.py verify cycle02-review jumping-jack --sha256 0b409b4b7c7db016c242fbb30ac956df06e795d7d63c7c84ca8775c6f4d8d4a1
python studio/motion_clip_review.py verify cycle02-review push-up --sha256 d351db0d429f2ec0ca9684a6081a22d437e638f2d1fe2a5b5aec7cfd11bff68a
~~~

**Next work.** Test distributed forefoot bending and wrist deformation against the pinned two-toe control. Retain the measured source landing and compare its heel and toe trajectories with an independent exact reference before solving stance. For 25 technically valid variations, prove each family on a second rights-cleared action with holdout contacts. For 50, batch replay and reject incompatible rigs and equipment. For 100, fill measured coverage gaps with new licensed motion and separate per-variation human review. No increase in the number of executable exercises this cycle.

**Regression PASS.** [Fresh Studio runs](../../../work/overnight/astra63-motion-scale-20261214/builders02/journey.json) and [independent readback](../../../work/overnight/astra63-motion-scale-20261214/receipt02/readback.json) exercised both squat settings and both carry clocks at 960 and 320. All four generated GLBs had zero schema errors and one warning each. All 600 frames and four recent-run checks passed. Maximum hand position difference was 0.0821 µm. The [final source-only replay](../../../work/overnight/astra63-motion-scale-20261214/source02-replay.log) matched 23 output files per action, including all 19 source surface buffers.

## Cycle 01 · PARTIAL

Branch `codex/astra63-motion-scale-20261214-131213` from `e7097404b6c6ada7f08a87ccb5d868804f50a865`. These are private technical diagnostics. **Both exercises are BLOCKED.** The GLBs move, both recordings decode, and both packages reopen with pending human review. Neither movement is ready for instruction, commercial distribution or public release. No publishing or Git checkpoint by the agent. Local evidence links require the ignored outputs on this machine.

### Open the results

Start `python studio/serve.py --port 8765` from the repository root. The isolated viewer checks the requested model SHA-256. Play once, scrub, or switch to either wrist. The archived MP4 is one pass even though the existing recipe uses the field name `loop`.

| Motion candidate | Live local view | Single-play recording | Diagnostic model and private archive |
| --- | --- | --- | --- |
| Jumping Jacks | [960 front](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle01&variation=jumping-jack&sha256=67c50b07d9d9209583db8484dd2b70d3fe84c94e76e538c364904c9332681a1d&width=960&view=front) · [320 wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle01&variation=jumping-jack&sha256=67c50b07d9d9209583db8484dd2b70d3fe84c94e76e538c364904c9332681a1d&width=320&view=right) | [30 frames at 24 fps](../../../outputs/motion-clips/cycle01/jumping-jack/preview.mp4) | [GLB](../../../outputs/motion-clips/cycle01/jumping-jack/diagnostic.glb) · [ZIP](../../../outputs/motion-clips/cycle01/jumping-jack/diagnostic.zip) · [recipe](../../../outputs/motion-clips/cycle01/jumping-jack/recipe.json) |
| Pushup | [960 side](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle01&variation=push-up&sha256=5366e35d71477e17985744b723043671c1dfd25c79313e15b89e863bc20356bb&width=960&view=side&time=0.75) · [320 wrist](http://127.0.0.1:8765/studio/motion_clip_view.html?run=cycle01&variation=push-up&sha256=5366e35d71477e17985744b723043671c1dfd25c79313e15b89e863bc20356bb&width=320&view=left&time=0.75) | [37 frames at 24 fps](../../../outputs/motion-clips/cycle01/push-up/preview.mp4) | [GLB](../../../outputs/motion-clips/cycle01/push-up/diagnostic.glb) · [ZIP](../../../outputs/motion-clips/cycle01/push-up/diagnostic.zip) · [recipe](../../../outputs/motion-clips/cycle01/push-up/recipe.json) |

[Exercise Studio](http://127.0.0.1:8765/studio/exercise_studio.html) → **Browse exercise research**. Search `star jack`, `push-up` or a family/equipment term. Expand a result for its evidence gaps, conflicts and reference IDs. [960](../../../work/overnight/astra63-motion-scale-20261214/research/browser02/jumping-jack-960.png) · [320](../../../work/overnight/astra63-motion-scale-20261214/research/browser02/push-up-320.png) · [loopback checks](../../../work/overnight/astra63-motion-scale-20261214/research/browser02/journey.json).

### What changed

- [Intake](../../../studio/motion_clips.py) resolves the [existing asset library](../../../assets/ASSET_LIBRARY.json) against actual GLB animation indices and channels. [Inventory](../../../outputs/motion-clips/registry02/inventory.json) SHA-256 `5076003048a558866984e6786091de50452ba3741fd54745e0df6c7cd5c66498`. **161/162** normalized, 7,010 frames. The [add-on](../../../work/overnight/astra63-motion-scale-20261214/pack-qa/human-addon-animations.glb.gltf.json) has 75/75. The [base](../../../work/overnight/astra63-motion-scale-20261214/pack-qa/human-base-animations.glb.gltf.json) has 86/87. At index 78, `Sword_Regular_C_RM` has 396 channels but only 198 distinct targets. Khronos independently flags all 198 duplicates. The reader rejects this animation before the legacy sampler can overwrite a track. Walk remains intact.
- [Reference search](../../../studio/exercise_research.py) joins all 139 curated IDs, 91 represented families and 43 represented equipment IDs. Only 38 records have even limited variation-owned visual inspection. The [research UI](../../../studio/exercise_research.js) submits no builds. The four existing capabilities are unchanged. Air squat generates a technical preview. Two-dumbbell farmer’s carry generates a blocked gait and grip diagnostic. Standing single-arm dumbbell supinated curl remains review-only with a blocked peak elbow. High-bar barbell back squat remains planned. The research and Studio ID sets overlap only at `air-squat`.
- [Two exact profiles](../../../studio/motion_clips.py) select `motion/cc0/jumping-jacks` → `jumping-jack` and `motion/cc0/pushup` → `push-up`. Other names confer no exercise capability. Both use [one adapter](../../../studio/motion_clip_rig.py), [one decoded audit](../../../studio/motion_clip_geometry.py) and [one diagnostic receiver](../../../studio/motion_clip_review.py). Add a compatible clip with a registered asset, a profile and tests. A new contact pattern still needs a measured policy. No caller can supply validated-export or human-approved status.
- The adapter reuses `motion.from_m2m`, restores world pelvis travel lost by the in-place floor subtraction, projects each roll into the segment plane, and checks the 16 named directions against source joints on the correct side. The two source clocks begin with a hold from 0 to 1/24 s. It resamples the same source at 192 Hz while preserving all original poses, solves parent-local TRS with the existing MPFB pose and track writer, and uses a plain gray material. The target retains 70,325 vertices, 163 joints, all decoded attributes, topology and inverse binds. Historical motion, textures and garments are absent. No Walk, squat, curl or branded apparel builder changed.

### Provenance and limits

[Local notice](../../../motions/cc0/mesh2motion/LICENSE-CC0.md) `52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f` documents CC0-1.0 for the art and animations. The asset record cites upstream revision `2d3d1ff` for Pushup. That provenance is recorded locally. Upstream byte equivalence and commercial clearance are unverified. No external research media or restricted motion enters either ZIP. [MPFB notice](../../../studio/licenses/MPFB-ASSETS-CC0.md) `f6089cba01cb570a24712b41ab8a586ccd3cc5ef53dc266ca50b95c288956d2c`. Each ZIP binds the actual source pack, notices, body, animation, recording, 32 screenshots and reports. Raw comparison buffers and frame sequences remain local. Use the dedicated receiver with a trusted ZIP SHA-256 and the exact checkout for revalidation.

| Input | Bytes or role | SHA-256 |
| --- | --- | --- |
| Add-on GLB | 5,292,804 | `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95` |
| Base GLB | 5,656,648 | `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c` |
| Add-on skeleton | rest nodes, joint order and inverse binds | `73d4bbb7ed60006ff1964442c95d07c43569bcc77e29b038d129dc91cb91db3b` |
| Base skeleton | same digest procedure | `cacff563172d05a15d2e1c0debccade774b161cb8c7193871105bde4dae815cc` |
| [MPFB elbow-blend](../../../outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb) | 7,432,600 | `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da` |
| [Reference data](../../../reference-library/data/exercise-variations.json) | curated variations | `166ef756b6529c15e9d0f38667183ecc91abbcee5dc1b3381a27561e991d1748` |

| Artifact | Jumping Jacks SHA-256 | Pushup SHA-256 |
| --- | --- | --- |
| 24 Hz motion | [`38ac0c1c4792da1b581d965f27aefa8b395c9dae67313edfa025c656689de44c`](../../../outputs/motion-clips/cycle01/jumping-jack/motion.json) | [`a376b734a8b077a585328a418245aa83c403509a6daa00ddae082a96dd42dcca`](../../../outputs/motion-clips/cycle01/push-up/motion.json) |
| GLB | `67c50b07d9d9209583db8484dd2b70d3fe84c94e76e538c364904c9332681a1d` | `5366e35d71477e17985744b723043671c1dfd25c79313e15b89e863bc20356bb` |
| MP4 | `bce97459e75929cb852b0552bce3f305b319813a645f29c1666df5b56bd45691` | `d31186884b0561e655f11fa76c255803660b55dd1c70c71f20d70854f7043896` |
| ZIP | `d6e5902f3da88b7c2f0af72b441e685e2e777f4db718249f73e1b0751f377fac` | `c920b56c22d3aa3114e139df70fe5cc217e39741ee36381549b328d7d96d2fe6` |

### Measurements

The [source and export readback](../../../work/overnight/astra63-motion-scale-20261214/readback.json) uses Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Node 22.19.0, validator 2.0.0-dev.3.10, Blender 4.5.11 LTS, Three.js r170, Chromium 145.0.7632.6 and FFmpeg build 1a02412170. Each consumer compared 19 poses including nine quarter-interval samples. The **10 µm** limit applies separately to skin and joint positions.

| Gate | Jumping Jacks | Pushup |
| --- | --- | --- |
| Source duration and keys | [1.25 s, 31](../../../outputs/motion-clips/cycle01/jumping-jack/source.json) | [1.541667 s, 38](../../../outputs/motion-clips/cycle01/push-up/source.json) |
| Baked keys, TRS channels, keys plus midpoints | [241, 24, 481](../../../outputs/motion-clips/cycle01/jumping-jack/retarget.json) | [297, 22, 593](../../../outputs/motion-clips/cycle01/push-up/retarget.json) |
| Maximum direction vector difference and solved root error | 2.25 × 10⁻⁶, 0.0744 µm | 1.89 × 10⁻⁶, 0.0308 µm |
| Khronos errors / warnings | [0 / 1](../../../outputs/motion-clips/cycle01/jumping-jack/diagnostic.glb.gltf.json) | [0 / 1](../../../outputs/motion-clips/cycle01/push-up/diagnostic.glb.gltf.json) |
| Blender skin / joint µm | [2.908 / 2.460](../../../outputs/motion-clips/cycle01/jumping-jack/blender-parity.json) | [3.050 / 2.841](../../../outputs/motion-clips/cycle01/push-up/blender-parity.json) |
| Chromium 960 and 320 skin / joint µm | [0.468 / 0.241](../../../outputs/motion-clips/cycle01/jumping-jack/browser.json) | [0.230 / 0.115](../../../outputs/motion-clips/cycle01/push-up/browser.json) |
| Minimum decoded-frame PSNR | 54.60 dB | 55.05 dB |
| Maximum loop surface displacement | [57.86 mm](../../../outputs/motion-clips/cycle01/jumping-jack/geometry.json) | [18.93 mm](../../../outputs/motion-clips/cycle01/push-up/geometry.json) |
| Full-body edge ratio range, accepted band 0.5–2 | 0.069–9.234× | 0.033–6.378× |

Both models inherit `NODE_SKINNED_MESH_NON_ROOT`. [Original jump pilot](../../../outputs/motion-clips/pilot02/jumping-jack/blender-parity.json) failed at 153.73 µm between keys. Dense resampling retained those times and added new off-grid probes. Rehashed 10 mm perturbations failed the [native](../../../work/overnight/astra63-motion-scale-20261214/consumer/native-fail.log) and [browser](../../../work/overnight/astra63-motion-scale-20261214/consumer/capture-fail-a1.log) controls. Live play, pause, wrist switching and wrong-SHA rejection ran at both sizes for [jump](../../../work/overnight/astra63-motion-scale-20261214/live-jump.log) and [push](../../../work/overnight/astra63-motion-scale-20261214/motion-live01.log).

**Jumping jack · movement BLOCKED.** The [exact packet](../../../work/overnight/astra63-motion-scale-20261214/jumping-jack.json) has NASM text and a player link with no local visual. The source starts wide and overhead, instead of the described narrow, arms-down setup. Its ankle span ranges from 179 to 849 mm, with hands moving from below the head to 463 mm above it. At a fixed 1 mm floor band the two measured flight intervals begin near 0.258 and 0.753 s. The middle support window is only 7.8 ms. Source skin penetrates by up to 7.63 mm. MPFB reaches a 218–906 mm ankle span and retains both flights. Its vertical correction spans −47.81 to +32.16 mm. The left and right sole checks fail at 84 and 83 samples. Peak same-vertex motion between adjacent supported samples reaches 3.08 mm. The conservative 71.3 mm stance witness displacement includes foot roll. It does not measure pure shoe slip.

**Wrist comparison · PARTIAL.** [Before](../../../outputs/motion-clips/proof01/jumping-jack/capture/right-start-320.png) · [after](../../../outputs/motion-clips/cycle01/jumping-jack/capture/right-start-320.png) · [960 overhead](../../../outputs/motion-clips/cycle01/jumping-jack/capture/left-start-960.png) · [lowered](../../../outputs/motion-clips/cycle01/jumping-jack/capture/left-extreme-320.png). Sharing half of the residual axial rotation with the distal forearm visibly softens the overhead pinch. A narrow angled transition remains. Left and right wrist strain passes rose from 228/481 and 231/481 to 370/481 and 365/481. Peak collapsed wrist faces fell from one per side to zero. The lowered hand looks much the same. [Matched split trial](../../../work/overnight/astra63-motion-scale-20261214/split.json) worsened push-up strain, so that profile retains zero sharing.

**Push-up · movement BLOCKED.** The [exact packet](../../../work/overnight/astra63-motion-scale-20261214/push-up.json) and six cached oblique frames show palms and toes on the floor. There is no measured wrist preset, validated timing or approved return path. The source elbow flexes from about 3.57° to 125.49° and the reposed elbows follow, but the source skin itself reaches 9.26 mm below ground. A common vertical shift of 62.48–72.39 mm seats the thumb geometry first. [Side](../../../outputs/motion-clips/cycle01/push-up/capture/side-extreme-960.png) · [wrist](../../../outputs/motion-clips/cycle01/push-up/capture/left-extreme-320.png). The angled palms and suspended toes are visible. Palm gaps reach 36.15 mm, toe gaps 99.48 mm, and all four patches fail at every sample. Both wrist boundaries fail throughout. No independent four-point IK or continuous collision proof is claimed.

**Translation alone cannot repair these supports.** For each push-up sample,
the floor band requires a vertical shift of at least `−1 mm − body minimum`
and at most `1 mm − highest support gap`. The intervals are empty at 593/593
samples, separated by 80.76–97.47 mm. At the jump’s initial stance, translating
both feet together preserves the relative horizontal displacement of the two
starting sole witnesses. Half that displacement lower-bounds the larger drift.
It exceeds 1 mm at 79/99 samples and reaches 33.30 mm. This is specific to the
current fixed-witness test, which also detects rolling. [Calculation](../../../work/overnight/astra63-motion-scale-20261214/support-bounds.py)
and [hash-bound measurements](../../../work/overnight/astra63-motion-scale-20261214/support-bounds.json).

### Reproduce

Use the [developer workflow](../../../studio/README.md#add-a-source-clip-for-internal-review). New run folders are exclusive. The inventory and the two generated diagnostics intentionally exit 2. Each archive verification must say integrity PASS and exercise BLOCKED. The 51-member ZIP check is local and separate from permission to release.

~~~powershell
$w = 'work/overnight/astra63-motion-scale-20261214'
$env:TEMP = (Resolve-Path $w).Path
$env:TMP = $env:TEMP
$env:CHROME_LOG_FILE = "$env:TEMP/chromium.log"
$env:FMS_EVIDENCE_ROOT = $env:TEMP
$env:OPENBLAS_NUM_THREADS = '1'
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path outputs/hand-capabilities/curl-path-evening-013-review/review.zip).Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python studio/motion_clips.py fresh-registry
python studio/motion_clip_review.py generate fresh-motion jumping-jack
python studio/motion_clip_review.py generate fresh-motion push-up
python studio/motion_clip_review.py verify cycle01 jumping-jack --sha256 d6e5902f3da88b7c2f0af72b441e685e2e777f4db718249f73e1b0751f377fac
python studio/motion_clip_review.py verify cycle01 push-up --sha256 c920b56c22d3aa3114e139df70fe5cc217e39741ee36381549b328d7d96d2fe6
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
node studio/exercise_research_smoke.mjs "$w/new-research"
node studio/exercise_studio_smoke.mjs "$w/new-builders"
python studio/exercise_journey_check.py "$w/new-builders" "$w/new-check"
node studio/curl_review_smoke.mjs $env:FMS_CURL_REVIEW_ZIP $env:FMS_CURL_REVIEW_SHA256 "$w/new-curl"
node studio/athlete_fit_smoke.mjs "$w/new-fit" v16
~~~

### Independent review and regression

A separate read-only reviewer matched both ZIPs and their 51 members each, registry and rights hashes, 64 stills, 67 video frame hashes, and 38 decoded joint and surface poses. Two false acceptances during review led to additional checks for null contact witnesses and shortened parity schedules. Both controls and flipped contact, strain or loop claims now fail. [Tests](../../../tests/test_motion_clips.py) · [jump verification](../../../work/overnight/astra63-motion-scale-20261214/cycle01-jumping-jack-verify.log) · [push verification](../../../work/overnight/astra63-motion-scale-20261214/cycle01-push-up-verify.log).

Historical ZIP regression remains **PARTIAL**. [Saved media replay](../../../work/overnight/astra63-motion-scale-20261214/research/replay-presentation/journey.json) matched all 24 presented frames and wrist/knuckle samples. The two earlier squat archives contain an [older capture tool](../../../work/overnight/astra63-motion-scale-20261214/research/old-squat-inputs.json), so the [strict local match](../../../work/overnight/astra63-motion-scale-20261214/research/paired/journey.json) correctly failed. Only two of eight hand crops matched byte for byte. The carry still shows index and middle fingers below the handle. [Fault controls](../../../work/overnight/astra63-motion-scale-20261214/research/faults/journey.json) retained the blocked cases.

**PASS · source repeat and regression.** A [fresh replay](../../../work/overnight/astra63-motion-scale-20261214/byte-replay.log) reproduced both GLBs and the source, 24 Hz motion, 192 Hz bake, retarget, geometry and parity JSON byte for byte. This comparison excludes fresh PNG/MP4 encoding and ZIP bytes. [24 archive and receipt controls](../../../work/overnight/astra63-motion-scale-20261214/seal-controls.json) rejected changed identities, claimed rights, substituted clips, rehashed verdicts, missing support and reduced consumer samples. Both local archive commands returned 2 with integrity PASS and exercise BLOCKED.

[598 Python tests](../../../work/overnight/astra63-motion-scale-20261214/python01.log) and [47 Node tests](../../../work/overnight/astra63-motion-scale-20261214/node01.log) passed without skips. The [curl picker](../../../work/overnight/astra63-motion-scale-20261214/curl01/journey.json) synchronized ten frames and rejected ten opens. The [apparel v16 comparison](../../../work/overnight/astra63-motion-scale-20261214/fit01/journey.json) exercised both widths and restored the default. The separate bands03 GLB retained `437a6dd8112b5fc87f8dc45fc98ca1c5afc82373b2fb7ca248a22d70222d73f8`. The [custody check](../../../work/overnight/astra63-motion-scale-20261214/custody01.json) matched 4,527 distinct paths across 3,666 historical and 862 recent records and six owner files after removing overlap. Recorded media timestamps also matched. [Recheck script](../../../work/overnight/astra63-motion-scale-20261214/custody01.py).

**Fresh Studio builds · PASS for generation and replay.** [Squat 960, 3 s counterbalance](../../../work/overnight/astra63-motion-scale-20261214/builders01/squat-960-preview-960.png) · [squat 320, 4 s low arm](../../../work/overnight/astra63-motion-scale-20261214/builders01/squat-320-preview-320.png) · [carry 960, 1.6 s](../../../work/overnight/astra63-motion-scale-20261214/builders01/carry-960-preview-960.png) · [carry 320, 2 s](../../../work/overnight/astra63-motion-scale-20261214/builders01/carry-320-preview-320.png). [Chromium](../../../work/overnight/astra63-motion-scale-20261214/builders01/journey.json) and [independent readback](../../../work/overnight/astra63-motion-scale-20261214/receipt01/readback.json) passed 600 frames and four recent-run rechecks. Maximum hand position difference was 0.0821 µm. All four GLBs had zero schema errors and one warning each. The [lowered squat hand](../../../work/overnight/astra63-motion-scale-20261214/builders01/squat-320-left.png) has open fingers. The [carry hand](../../../work/overnight/astra63-motion-scale-20261214/builders01/carry-320-right.png) still has two fingers extending below the shaft. The [curl wrist](../../../work/overnight/astra63-motion-scale-20261214/curl01/wrist-peak-320.png) remains review-only. These checks leave all movement, anatomy and appearance limitations in force.

### Next engineering decisions

1. Resolve the short landing interval against additional exact evidence. Track load-bearing sole patches through roll and flight, and qualify a seam without hiding the source endpoints. For push-up, solve both wrist and ankle targets against the actual thumb, palm and toe surfaces before another recording.
2. **Toward 25** — qualify reusable family constraints against a second source each. Add only exact profiles with cleared inputs, negative tests, independent contacts, deformation, playback and archive receipts. The 161 normalized actions are insufficient evidence for 25 exercises.
3. **Toward 50** — batch these checks against held-out sources, rigs and equipment placements, preserving rejected inputs and bindings. **Toward 100** — expand licensed coverage where a family lacks motion, retain per-variation regression evidence and human review records, and keep sets, repetitions and rest outside the variation registry.

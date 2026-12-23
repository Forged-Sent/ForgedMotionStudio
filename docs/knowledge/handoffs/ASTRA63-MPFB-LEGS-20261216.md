# Cycle 13 · MPFB ankle weights and leg folds · 16 December 2026

**PARTIAL. Both exercises and general transfer remain BLOCKED.** The private derivative clears the sampled whole-body edge and area limits for Jumping Jacks and retains Pushup support. A third take clears the ankle limits only. A fresh landing take exposes new compression. Keep all results outside Generate, clothing, sealed archives and the [consumer catalog](ASTRA63-FNS-CONSUMER-READY.md).

Base `3f7ade9dcbe9264621de4e5e3cb673990ba025b6` on `codex/astra63-motion-continuation-20261214-235506`, draft #7 over #6 and #5. See the [motion review](ASTRA63-MOTION-CONTINUATION-20261215.md) for source selection and contact controls and the [flank study](ASTRA63-MPFB-FLANK-20261216.md) for the preceding solver. The original 50 shared edge failures were already clear. The latest flank experiment left 172 compressed Jump edges, 70 around the ankle, 68 around the knee and 34 around the hip. Its stock Blender import added five Jump misses.

Evidence below uses `work/mpfb-20261216-c13/` for local measurements and `outputs/motion-clips/` for runs. `result.json` indexes input, study and evidence hashes. These directories stay private. Replaying requires the pinned parents. No source replacement or new exercise is implied.

## What caused the collapse

At 0.75 s the 12.674 mm edge 10217–62703 shrank to 0.200093× on both the original and flank derivative. Its endpoints carried 0.655600 and 0.320823 of foot.R. Giving the two endpoints a common weight distribution in a local calculation predicted 0.953536×. Across the 172 edges at their worst calibration poses, this test predicted 0.875129–0.975909×. Coincident copies already shared weights. See `triage.log`, `trace.json`, `red.log` and `green.log`. The exported fix gives 0.544988× at that witness.

Freezing every vertex classified as foot would leave six failures. For example at 1.125 s edge 10168–45739 measured 0.421247× of 6.740201 mm. Reaching 0.5× requires 0.530813 mm more length, hence at least 0.265406 mm motion of one endpoint. Both are above support. The derivative gives 0.545055×. See `bounds.json`.

A static weight exchange alone left knee and hip minima of 0.426651× and 0.328470×. A wider synthetic ankle sweep reached 0.092086–2.248952× with a reversal. Holding central hip rows fixed left about 0.451×. See `proto.log`, `stress.log`, `pose.log` and `inspectpose.log`. These results motivated separate responses for ankle and leg folds and a restricted calibration range.

* [The solver](../../../studio/motion_clip_leg.py) uses the existing welded surface objective. Its scalar derivative is the difference between foot transport and the proportional shin transports. A single static exchange at 1,058 welded points changes 1,596 render rows between 55 and 180 mm in bind height. Maximum mass moved 0.123734 versus 0.25 allowed. Preserve side, slot, foot majority, toe weights, contact membership and duplicate agreement.
* The vector solve uses knee flexion, hip flexion and combined spread and flexion per side with posed normals. Same-side hip rows extend to 7 mm from the centre. The same field and the frozen flank fit use 61 Jump and 17 Pushup poses only. No selected failure list, timing correction or learned holdout offset enters the solve.
* [Replay](../../../studio/motion_clip_leg_review.py) compares relative bone rotations at 384 Hz and parent keys to the closest calibration pose on each side. Shoulder and arm must share that pose. Both sides must qualify for the whole take. Limits rounded up from the 192 Hz calibration replay are 10° flank, 4° knee, 3° hip and 5° ankle. These are extrapolation screens only. The fixed ankle is deliberately tested on every control with out-of-range use flagged. Jump uses 12 extra targets, Pushup four flank targets and all five controls zero pose targets. Transfer of the pose fields remains unverified.
* The bind positions, normals, triangles, 163 joints, skin slots, original four elbow shapes, elbow knots and all transform channels survive. The shape sampler retains every original time. Crowded new subdivisions below 0.0101/24 s spacing are distributed uniformly inside the parent interval. Verify the continuous driver separately after packing.

## Independent replay

`whole.py` uses the pinned independent `c9-product/glb.py` decoder and evaluated bind. Test all 178,215 edges at least 0.5 mm long against **0.5–2×** and all 105,776 faces with rest area above 10⁻¹² m² against **at least 10%** retained area. Include the old grid, every packed key, consecutive midpoints, 65 seeded off-grid times and every earlier flank sample for Jump. Counts below compare the pinned pre-flank parent and new derivative at identical times. An event counts a failure at a specific edge and time even if that edge already failed elsewhere.

| Take | Grid failures | Full failures | Distinct bad edges | New distinct / new events | New area events |
|---|---:|---:|---:|---:|---:|
| Jumping Jacks | 498 → 0 / 498 | 2,741 → 0 / 2,741 | 596 → 0 | 0 / 0 | 0 |
| Pushup | 0 → 0 / 602 | 0 → 0 / 1,289 | 0 → 0 | 0 / 0 | 0 |
| Swim_Idle | 1,609 → 1,609 | 2,747 → 2,747 | 84 → 63 | 0 / 0 | 0 |
| Jump_Land | 617 → 617 | 1,095 → 1,095 | 1,064 → 1,062 | 10 / 3,081 | 0 |
| Walk control | 649 → 649 | 1,142 → 1,142 | 374 → 370 | 2 / 93 | 0 |
| Victory | 649 → 649 | 1,162 → 1,162 | 2,160 → 2,130 | 16 / 2,973 | 531 |
| Swim_Fwd | 649 → 649 | 1,151 → 1,151 | 1,501 → 1,490 | 0 / 2,510 | 0 |

Jump range 0.200093–2.992544× → 0.504143–1.964697×. Pushup retains 0.500896–1.990621×. Neither has a collapsed face. Zero measured joint change, unchanged rows within 0.000000122 mm. The separate study audit reopens exact bytes and evaluates revised operators over incident geometry. Jump has 34,543 edges and 21,083 faces with 2,461 → 0 failing samples. Pushup retains zero across 1,281. See `*-whole.json` and `f13-audit-20261216/*/audit.json`.

`*-cross.json` tests local intersections at 48 Hz plus nine irregular times. Confirmed pair observations fell from two to zero across 70 Jump samples and stayed zero across 85 Pushup samples. Jump turns above 60° fell from 1,763 to 1,346, still reaching 171.654°. Maximum surface motion including the flank is 83.224 mm on Jump and 1.919 mm on Pushup. The silhouette and folds still need review. This sampled test cannot exclude crossings between observations.

### Support and source limits

Of the changed ankle rows, 725 belong to the broad foot mask. Maximum motion within that mask was 3.810878 / 1.151106 mm on Jump / Pushup. Across all edited ankle rows it was 4.126547 / 1.403697 mm. Minimum revised heights were 46.050041 / 116.333977 mm with zero floor-band hits. The 4,127 incident edges failed at 2,029 → 0 of 3,841 Jump samples and 0 → 0 of 9,473 Pushup samples. See `ankle_support.json`. The independent contact replay uses the revised weights.

* **Jumping Jacks** retains two flights at 3,072 Hz on ticks 786–2,287 and 2,308–3,812 with complete centre support at 2,299–2,305. Left and right entry travel 0.734017 / 0.733236 mm passes 1 mm. Whole stance remains 6.789583 / 6.769158 mm with 26 failures each at 384 Hz. Fractional classification mismatches remain 6/13 and 8/14 on the two witness sets. Seam 58.528817 mm fails strict <10 µm. Preserve single play. The exact `jumping-jack` reference has no local NASM visual. Its narrow arms-down reset appears between flights in the CC0 take. The wide overhead endpoints and previous cut tests give no basis for an invented two-flight loop.
* **Pushup** retains 14 palm and 26 toe faces per side at 6,144 Hz. Gap ≤0.101298 mm and drift ≤0.007661 mm pass 0.102 / 0.080 mm across 9,473 ticks. Seam zero. Wrist angles 128.890 / 120.134°, visible crease and the previously measured 8.451° elbow entry change remain open. Six cached StrengthLog previews for `push-up` support broad contact only. They cannot establish exact angles, pressure or technique. No independent agreement or human approval follows from a lack of reported conflict.

See `fixed.log`, `*-fixed.json` and `fractional.json`. Compare the [original ankle](../../../work/mpfb-20261216-c13/feet/jumping-jack-parent-right-foot-4-960.png) with the [revised ankle](../../../work/mpfb-20261216-c13/feet/jumping-jack-new-right-foot-4-960.png). The instep change is subtle. Inspect [Jump front](../../../outputs/motion-clips/f13-parity-01/jumping-jack/capture/mpfb-front-extreme-960.png), [Pushup side](../../../outputs/motion-clips/f13-parity-01/push-up/capture/mpfb-side-extreme-320.png) and [toe support](../../../work/mpfb-20261216-c13/feet/push-up-new-right-foot-1-320.png).

### Disqualifying transfer results

`Swim_Idle` was outside fitting but seen in exploratory checks. Its ankle region clears 1,208 → 0 / 2,747, 21 distinct edges, range 0.298606–1.946239× → 0.507102–1.601496×. No confirmed local crossings across 211 poses. The [foot intersects the floor](../../../work/mpfb-20261216-c13/feet/idle-control-new-left-foot-2-320.png), whole minimum −156.812 mm. Edited-row floor-band observations change 4,932 → 4,945 at 384 Hz. **No contact transfer.**

Fresh CC0 [Jump_Land](../../../work/mpfb-20261216-c13/feet/land-control-new-left-foot-0-320.png) is a stress control with no exact catalog variation. Ankle distance reaches 38.465°. Incident failed samples improve 521 → 376 / 1,095, area failures 1,351 → 0 and confirmed local crossings 572 → 0 across 87 poses. However edge 23525–45698 at 1/6 s regresses 0.599897 → 0.445050×. Floor minimum −10.085 mm. Victory confirmed observations drop 999 → 246 across 91 poses but introduce 207 new ones and 17 new corner observations. Reject global use. Next isolate the direction of relative foot rotation, keep these exact rejection controls, require zero new failures and reserve another untouched take. Preserve both flights, all stance witnesses and Pushup support.

## Interpolation and import

The continuous pose driver at 6,144 Hz plus keys, midpoints and 197 seeded times peaks at 6.514685 µm over 9,613 Jump times and 0.460098 µm over 10,220 Pushup times against **strict <10 µm**. Jump uses 242 → 1,038 shape times. Pushup keeps 411. In actual Blender the prior Jump stock import kept 8,820/9,340 shape scalars. Both new Jump imports kept 16,608/16,608. Pushup stock retains 3,280/3,288 and 192 fps retains 3,288/3,288. The original close times remain. See `*-driver.json` and `retention.json`.

Chromium 145.0.7632.6 via Playwright 1.58.2 and Three r170, Blender 4.5.11 LTS `4db51e9d1e1e`, MPFB 2.0.16. Reopen each real derivative. Compare 70,325 indexed vertices and 163 heads at 48 Hz, selected keys, 36–37 near-key probes, 25 deterministic irregular times, earlier flank replay times where available and explicit witnesses. Web hashes agree at 320 and 960 px. All seven comparisons stay under 10 µm for web versus CPU (peak 0.673922), Blender 192 fps versus CPU (5.490276) and Blender 192 versus web (5.538355). No claim of identical pixels.

| Stock Blender 24 fps vs CPU | Failures / poses | Peak skin µm |
|---|---:|---:|
| Jumping Jacks | 26 / 202 | 38.063622 |
| Pushup | 0 / 166 | 5.996467 |
| Swim_Idle | 0 / 291 | 2.696084 |
| Jump_Land | 4 / 166 | 25.012035 |
| Walk | 7 / 172 | 12.367494 |
| Victory | 26 / 220 | 37.047185 |
| Swim_Fwd | 24 / 219 | 21.056382 |

Matched parent runs had identical failure counts, no new failed times and zero head change for all seven. Against the previous flank derivative, Jump stock misses fall 17 → 12 / 148 on its old times and 31 → 26 / 202 on the expanded set. The peak falls from 77.970530 to 38.063622 µm. Stock still fails. See `f13-paired-01/*/pairs.json`, `f13-paired-f6-01/jumping-jack/pairs.json`, `f13-parity-01/*/parity.json` and `f13-parity-01-192`. The local `parity.py` uses `studio/motion_clip_dense.mjs` and `studio/motion_clip_dense.py`. There are 210 captures plus 120 in `feet/receipt.json`.

## Reproduction and pins

Run from the repository root with Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0 and Node 22.19.0. Keep the existing input directories. Choose fresh run identifiers for each replay. The study, control and calibration commands deliberately exit **2** with blocked receipts. Check the receipts and digests before proceeding. Validators must exit zero. These commands show the original run identifiers.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B studio/motion_clip_holdout.py f13-control-20261216 c1-shoulder-01 --control land --surface-fit c2-surface-02 --elbow-fit c8-shape-02 --isolation c1-isolation
node studio/validate_gltf.mjs outputs/motion-clips/f13-control-20261216/land-control/diagnostic.glb
$common = @('--jump','c11-direct-01','--push','c11-20261215','--elbow','c8-shape-02')
python -B studio/motion_clip_leg_review.py calibrate f13-field-20261216 @common
$parents = @{
  'jumping-jack' = 'c11-direct-01'
  'push-up' = 'c11-20261215'
  'idle-control' = 'c9-transfer-01'
  'land-control' = 'f13-control-20261216'
  'walk-control' = 'c9-transfer-01'
  'victory-control' = 'f6-control-20261216'
  'swim-control' = 'c9-transfer-01'
}
foreach ($key in $parents.Keys) {
  $opts = @('--parent',$parents[$key],'--field','f6-field-20261216','--leg','f13-field-20261216')
  python -B studio/motion_clip_leg_review.py export f13-20261216 $key @common @opts
  node studio/validate_gltf.mjs "outputs/motion-clips/f13-20261216/$key/diagnostic.glb"
  python -B studio/motion_clip_leg_review.py audit f13-audit-20261216 $key --study f13-20261216 @common @opts
}
```

| SHA-256 input or output | Digest |
|---|---|
| MPFB `outputs/realistic-athlete/wrist-elbow-cycle002/elbow-blend.glb` | `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da` |
| CC0 add-on | `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95` |
| CC0 basic | `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c` |
| Flank fit independently reproduced | `d1c89f51330a942fb0617f4d4c62ae5099436813d33a933aad9ae7fbc7e23bb2` |
| Leg fit | `7d52d3d8f24bf0d14541a00057e177b2df31d949ab561141b197939a56a170d2` |
| Jumping Jacks diagnostic | `af12b6ae2767812201487631c3ac249d66a407660bba12a89beefff73a818d6e` |
| Pushup diagnostic | `e6b5947eb4682e03da1ad2a5820e3169cfd286591aec2327e10d4e17bedd3aed` |
| Jump_Land diagnostic | `e65089ebe8f479a7bee7e1ab88525129bea9f24937b82bd21e096890330cc1b7` |

Eight Khronos 2.0.0-dev.3.10 runs, zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning each. Seven browser and 23 local negative cases refused. The initial negative harness had a name collision. Two early control sweeps started before export completed. See retained errors, `negative2.log` and `*-whole-2.log` for reruns.

`python -m unittest discover -s tests -v` with the pinned curl review passed 907/907 in 822.775 s, up from 898. [Nine focused tests](../../../tests/test_motion_clip_leg.py) passed. Node passed 83/83. `python -B tests/source_gate.py` passed 103 Python and 52 Node. Zero skips. See `python.log`, `targeted.log`, `node.log` and `source.log`. Hosted CI and independent supervisor rerun remain NOT VERIFIED. Six protected file hashes, nine read-only app input hashes and 12,284 scoped earlier file hashes and modification times matched. See `before.json` and `after.json`. No Flutter change. Movement, technique, anatomy, appearance, safety, artwork and redistribution require separate human review.

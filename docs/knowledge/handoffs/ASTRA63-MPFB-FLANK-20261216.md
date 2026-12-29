# MPFB flank correction and transfer test · 16 December 2026

**PARTIAL. Reject default adoption.** The diagnostic clears the affected Jump region, preserves the Pushup strain and support results, and fails to generalize. It introduces local collapses and crossings on Victory, new compressed edges on Swim and new stock Blender mismatches. Motion, anatomy, appearance, safety, artwork and distribution remain blocked or pending human review. No exercise, consumer mapping, garment, ZIP or app was added.

Cycle 6 started at `84242c1624d20d5d227caf5cb36ded5cfd42a290` on `codex/astra63-motion-continuation-20261214-235506`, draft #7 over #6 and #5. Use the [December 15 independent review](ASTRA63-MOTION-CONTINUATION-20261215.md) for historical controls. The original 50 shared failures were already clear on both parents. The [consumer handoff](ASTRA63-FNS-CONSUMER-READY.md) remains unchanged. Local evidence lives under `work/mpfb-20261216-c6` and `outputs/motion-clips`. The [cycle receipt](../../../work/mpfb-20261216-c6/result.json) includes tool and evidence digests. Ignored inputs are required to reproduce these checks.

## Evidence and cause

Looked up `jumping-jack` and `push-up` using the [targeted lookup](../../../reference-library/integration-guide.md#targeted-lookup). The NASM text describes a narrow arms-down reset. The verified player was unavailable. The CC0 take has that phase between its flights, with wide overhead poses at its ends. Six cached StrengthLog frames support palm and toe contact, without resolving finger or joint angles. No reported conflicts do not establish agreement. Neither Victory nor Swim_Fwd has an exercise packet here. The [third-source screen](ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-6--third-source-screen-and-elbow-transfer) found no third qualified contact take. Both controls test skin transfer only. Preserve the [two-flight cut bound](../../../work/overnight/astra63-motion-continuation-20261214/c4-loop/README.md) and single play. No cut, fabricated transition, speed change or flight removal.

- At 1.25 s the 8.558 mm edge 46501–64897 stretched to 2.993×. Equal endpoint weights predict 0.695×. The clavicle and split shoulder subtree weights change by about 0.118. Their peak vector magnitudes are 11.263 and 7.881 mm against 0.451 mm for the upper arm. These are vectors, so their magnitudes do not add as scalars. See [joint transports](../../../work/mpfb-20261216-c6/jumping-jack-trace.json).
- The old patch fixes both ends of a welded 25-edge chain from 49496 to 58453. Its 215.532684 mm rest path can span at most 431.065369 mm at the 2× limit. The measured separation is 481.241519 mm. The triangle inequality requires at least one edge ≥2.232801× if both anchors stay fixed. [Graph search](../../../work/mpfb-20261216-c6/bounds.log) and [executable witness](../../../tests/test_motion_clip_flank.py). A single-pose solve peaked at 2.380× inside that patch. Extending down the flank reached 1.924× at the endpoint but failed elsewhere. Excess bending regularization, a late lift onset and overlapping calibration modes also failed. See `probe.log`, `wide.log` and `fit1.log` through `fit5.log`.
- The [field](../../../studio/motion_clip_flank.py) frees the lower anchor, welds UV seams and excludes elbow and distal rows. Sparse optimization uses skinned edge lengths, oriented face areas, adjacent normals and displacement smoothing. Two overlapping lift modes and a separate lower mode per side depend on mirrored chest-relative shoulder and upper-arm rotations. Only 61 Jump and 17 Pushup poses enter training. There is no time or clip selector in the driver.
- The [study writer](../../../studio/motion_clip_flank_review.py) fits normals in posed space and stores six sparse position and normal targets on 6,726 rows. It retains the four elbow targets and their original weight knots, adaptively bisects the shared LINEAR weight clock, and checks exact reopened data. The 2 µm midpoint refinement threshold is a sampling heuristic. Check the actual continuous driver separately. The legacy four-target reader and ordinary two-lane browser contract remain strict.

## Whole-mesh results

Independent indexed decode of the actual files using the original evaluated bind. Across 70,325 vertices, every one of 178,215 edges of rest length ≥0.5 mm must remain within [0.5, 2]×. Every triangle of rest area >10⁻¹² m² must keep ≥10% of it. Checked all 105,776 faces. The affected set includes every edge and face touching a changed vertex, even across the fixed boundary. Counts below are failures before → after. The expanded clock takes the union of the prior probes, packed keys, all consecutive midpoints and 65 seeded random instants per action.

| Clip | Prior grid, whole | Expanded, whole | Expanded, affected | Distinct bad edges, whole | Peak whole ratio |
|---|---|---|---|---|---|
| Jump | 498 → 378 / 498 | 2,270 → 1,735 / 2,270 | 1,978 → 0 | 596 → 172 | 2.992544 → 1.964720 |
| Pushup | 0 → 0 / 602 | 0 → 0 / 1,289 | 0 → 0 | 0 → 0 | 1.990621 → 1.990621 |
| Victory | 649 → 649 / 649 | 1,704 → 1,704 / 1,704 | 1,704 → 1,704 | 2,160 → 2,102 | 3.580734 → 3.484119 |
| Swim | 649 → 649 / 649 | 1,768 → 1,768 / 1,768 | 1,768 → 1,768 | 1,501 → 1,447 | 3.774662 → 3.774662 |

See `*-whole.json`, `whole.py` and [failure localization](../../../work/mpfb-20261216-c6/diagnose.json). Jump's patch cleared 455 failing original poses and spans 0.541536–1.964720× across expanded probes. Pushup's whole minimum remained 0.500896×. Both have zero newly failing edge or face events. All 172 remaining Jump edges compress below half length. Rest midpoint height groups contain 70 at 0–200 mm, 68 at 500–600 mm and 34 at 800–1,000 mm. At 0.75 s ankle edge 10217–62703 reaches 0.200093×. Equal weights predict 0.954×. Its foot.R influence falls from 0.655600 to 0.320823.

The [replay audit](../../../studio/motion_clip_flank_audit.py) regenerates the study and checks all 18,430 incident edges and 11,472 faces at 384 Hz plus keys, midpoints and random times. Without the extra historical probes it finds 0/2,253 and 0/1,281 affected failures on Jump and Pushup, 1,696/1,696 and 1,761/1,761 on Victory and Swim. Compare with the larger independent clock above.

**Holdout veto.** Victory introduces 18 distinct failing edges, 8,593 newly failing edge observations and 792 new collapse observations at matched times. At 1.2734375 s face 8760 falls from 11.839% to 8.232% of rest area. Swim introduces 16 distinct bad edges and 7,547 newly failing edge observations. Edge 13187–46443 drops from 0.561410× to 0.416298× at 2/3 s. No retuning on either control.

**Appearance veto.** At 48 Hz plus nine off-grid instants and endpoints, two independent intersection predicates tested the incident faces against the full surface. Confirmed pair observations went 2 → 0, 0 → 0, 2,985 → 3,308 and 56 → 49 across 70/85/91/91 probes respectively. Victory adds 629 and resolves 306. Swim adds a corner case. Jump turns above 60° fall from 1,543 to 1,249, with a 171.654° maximum and up to 83.224 mm movement of the newly freed torso row. Pushup moves up to 1.919 mm. See `*-cross.json`. This sampled comparison gives no continuous collision guarantee. Inspect [parent](../../../outputs/motion-clips/c11-direct-01/jumping-jack/capture/front-start-960.png), [Jump](../../../outputs/motion-clips/f6-parity-01/jumping-jack/capture/mpfb-front-start-960.png), [Pushup](../../../outputs/motion-clips/f6-parity-01/push-up/capture/mpfb-side-extreme-320.png), [Victory](../../../outputs/motion-clips/f6-parity-01/victory-control/capture/mpfb-front-extreme-320.png) and [Swim](../../../outputs/motion-clips/f6-parity-01/swim-control/capture/mpfb-side-early-320.png). Underarm shading, the narrow stretched contour, hand spread and wrist crease need review.

## Contact, timing and readers

- Exact skeleton, skin, TRS channels and 163 joint heads preserved. Largest measured displacement on the distal mask across all four comparisons was below 0.000001 mm from reinterpolating float32 elbow keys. Neither new field nor weights edit a contact row. See [support replay](../../../work/mpfb-20261216-c6/fixed.log).
- Pushup retained four patches at 9,473 times at 6,144 Hz. Maximum gap 0.101298 mm and drift 0.007661 mm meet the 0.102/0.080 mm limits. Each palm retains 14 faces and each forefoot 26. Seam 0 mm. The 128.890°/120.134° wrist folds and previously measured 8.451° elbow entry change remain unresolved.
- Jump retained both flights at inclusive ticks 786–2287 and 2308–3812 of 3,841 at 3,072 Hz. Bilateral full-face support during the central landing spans only 2299–2305. Entry displacements 0.734017/0.733236 mm pass. Whole-stance 6.789583/6.769158 mm exceeds 1 mm with 26 failures per side. [Fractional checks](../../../work/mpfb-20261216-c6/fractional.json) retain 6/13 previous and 8/14 fresh source threshold mismatches. No penetration below −1 mm on either exercise. Jump seam 58.528817 mm at vertex 7290 fails strict <10 µm. Victory's 151.023 mm seam and Swim's zero seam confer no contact qualification.

**Indexed reader comparison.** Blender 4.5.11 LTS `4db51e9d1e1e` and Chromium 145.0.7632.6 at 320 and 960 px. Compared every vertex and head with CPU at 48 Hz plus packed keys, 37 near-key probes, 25 random probes and witnesses per action. Browser coordinate hashes matched across widths. Recorded 120 screenshots. Values are peak skin errors in µm, strict <10 µm for both skin and joints. See `f6-parity-01/<key>/parity.json` and `f6-parity-01-192`.

| Clip | Weight keys | Browser | Blender 24 fps | Stock failures | Blender 192 fps | Pose driver max µm / samples |
|---|---|---|---|---|---|---|
| Jump | 242 → 934 | 0.527285 | 77.970530 | 17/148 | 2.986860 | 3.622943 / 9,408 |
| Pushup | 411 → 411 | 0.302843 | 5.996467 | 0/166 | 3.445740 | 0.460098 / 10,220 |
| Victory | 329 → 600 | 0.463363 | 276.342709 | 30/172 | 5.490276 | 55.346275 / 11,363 |
| Swim | 325 → 634 | 0.369288 | 21.056382 | 11/173 | 2.603775 | 1.566388 / 11,435 |

The 192 fps comparison also stayed below 5.539 µm against Chromium. Stock failures stand. Reopened each parent at the derivative's stock failures plus five timeline probes. Failures were 12 → 17 of 22, 0 → 0 of 5, 10 → 30 of 34 and 11 → 11 of 16. Identical native heads on these paired probes. This selected comparison measures added failures, without estimating an unbiased parent failure rate. See `f6-native-before-01/<key>/pairs.json`. No new original-source parity claim.

**New stock failures localized to the imported shape curves.** Simply snapping weights to their nearest packed time explains none of the 25 added failures. Direct [Blender curve inspection](../../../work/mpfb-20261216-c6/curve_probe.json) counts 8,820/9,340 Jump scalar shape keys and 5,000/6,000 Victory keys at 24 fps. At 192 fps those counts are 9,340 and 5,950. Keeping CPU transforms and substituting the actual 24 fps shape values for diagnosis reduces the maximum unexplained differences to 1.507800 and 5.490276 µm across all 25 cases. See [reconstruction](../../../work/mpfb-20261216-c6/imported.json). No substitution enters the parity gate. Check imported key retention before further driver subdivision.

The separate `*-driver.json` comparison samples the continuous ten-mode function at 6,144 Hz, actual keys, midpoints and 197 random instants. Victory fails 100 times, all on rows with only the original right elbow channels. Its worst vertex 53681 at 0.632649740 s reproduces the same 55.346275 µm in the parent. This cannot explain or excuse the independent face regressions.

## Reproduction

Use Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0 and Node 22.19.0. Replace all new run names consistently for another invocation. The study, calibration, holdout and audit commands deliberately exit **2** with blocked receipts. An unexpected error or missing receipt is a failure. Use a fresh validator report for each new GLB.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
python -B studio/motion_clip_holdout.py f6-control-20261216 c1-shoulder-01 --control victory --surface-fit c2-surface-02 --elbow-fit c8-shape-02 --isolation c1-isolation
python -B studio/motion_clip_flank_review.py calibrate f6-field-20261216 --jump c11-direct-01 --push c11-20261215 --elbow c8-shape-02
$parents = @{'jumping-jack'='c11-direct-01'; 'push-up'='c11-20261215'; 'victory-control'='f6-control-20261216'; 'swim-control'='c9-transfer-01'}
foreach ($key in $parents.Keys) {
    $parent = $parents[$key]
    python -B studio/motion_clip_flank_review.py export f6-20261216 $key --parent $parent --field f6-field-20261216 --elbow c8-shape-02
    node studio/validate_gltf.mjs "outputs/motion-clips/f6-20261216/$key/diagnostic.glb"
    python -B studio/motion_clip_flank_audit.py f6-audit-20261216 $key --study f6-20261216 --parent $parent --field f6-field-20261216 --elbow c8-shape-02
}
```

Mesh2Motion addon indices 40, 50 and 65 use `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95`. Base 67 uses `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c`. MPFB 2.0.16 `wrist-elbow-cycle002/elbow-blend.glb` is `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`. Frozen elbow fit `77d8e5f6b0c6aa8e79a5c206ffae2aac20ac8027a63b1badda6e3e5e6e81393f`. Displacement `6be7f529904038a8e5e461b6dd3097746e5a7eba60266a4ae567e28cf256236c`. Two calibrations produced the same full fit `d1c89f51330a942fb0617f4d4c62ae5099436813d33a933aad9ae7fbc7e23bb2`. Exact parent GLB pins are in the study writer. The cycle receipt binds normalized motion and output hashes for all four.

The [qualification run](../../../work/mpfb-20261216-c6/qualification.json) reproduced all four GLBs and receipts byte for byte and rejected 12 changes. Four malformed browser jobs failed before capture. Khronos 2.0.0-dev.3.10 returned zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning each. The [ordinary preflight](../../../work/mpfb-20261216-c6/negative.json) refused eight requests. The registered older elbow fit now fails before writing any files in single and mixed batches. Existing sealed archives still require their original tool bytes.

**Regression PASS.** Python 836 → 847 tests in 473.318 s with the pinned curl ZIP. Node 59/59. Isolated source gate 62 Python and 28 Node. Zero skips. [Full Python](../../../work/mpfb-20261216-c6/python-final.log) · [Node](../../../work/mpfb-20261216-c6/node-suite.log) · [Source only](../../../work/mpfb-20261216-c6/source-gate.log). Six protected files and nine read-only app inputs retained their hashes. SHA-256 and modification times matched for 4,113 scoped prior files. No general timestamp assurance. Hosted CI, supervisor verification and the earlier Studio WebGL context issue were not tested here.

**Next action.** Keep these derivatives quarantined. Test foot and lower-leg transport on the 70 low edges with fixed sole witnesses, both flights and the complete stance trajectories. For flank work, guard against plane and twist extrapolation with independent crossing constraints and a fresh unseen source. Reject any new collapses, near-key failures or shifted supports. Preserve the wrist and entry objections and require independent human review before any promotion.

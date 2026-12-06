# MPFB elbow calibration handoff

**December 6, 2026 · Technical PARTIAL. Held Gate A BLOCKED. Accepted articulation interval empty.** The best static derivative, `combined`, passes the original elbow and forearm strain limits and preserves every face in all six grip patches. It still has 56 margin-qualified crossing pairs in the original arm scope and 50 additional pairs in the historical supplemental scope. Visual quality is PARTIAL. Human approval is pending. Exercise animation, bilateral work and Handhold remain blocked.

**Next milestone:** establish collision-free clearance over both the torso/arm interface and the inner-elbow crease at the held wrist target. Start from the combined derivative, keep its strain limits as hard constraints, and include neighboring triangle pairs that could enter collision as the surface moves. Require both historical crossing counts to reach zero and check the shoulder/distal boundary before sampling any movement.

[Open the offline gallery](../../../outputs/hand-capabilities/elbow-calibration-reviewed/review.html) · [Original GLB](../../../outputs/hand-capabilities/elbow-calibration-reviewed/control.glb) · [Combined GLB](../../../outputs/hand-capabilities/elbow-calibration-reviewed/combined.glb) · [320 px comparison](../../../outputs/hand-capabilities/elbow-calibration-reviewed/control-vs-combined-side-320.png) · [960 px comparison](../../../outputs/hand-capabilities/elbow-calibration-reviewed/control-vs-combined-side-960.png)

## Diagnosis at the held grip

The 98 original crossing pairs form four connected groups of 35, 31, 24 and 8. A group joins faces through an actual crossing or a shared welded edge on the implicated surface. The groups of 35 and 8 involve spine-weighted torso faces against upper-arm skin. All six corners of each of those 43 pairs lie outside the exclusive two-bone elbow blend. A weight change confined to that blend therefore leaves all 43 crossings exactly in place. Sharing the same connected body shell did not identify which anatomical surfaces crossed in the earlier report.

The other two groups involve the folding arm. For every one of the 21 compressed edges, applying the mean endpoint weight uniformly predicts a length of 0.859–0.906× rest. Adding the measured spatial weight change reconstructs the actual compressed edge. This distinguishes contraction from the blend matrix itself from cancellation introduced by the weight gradient. The worst actual ratio is 0.331573×. The earlier sampled arm results go from 98 pairs at 90° to 131 at 110° with nonmonotonic pair counts. These are archived rejected poses.

The [diagnostic map](../../../outputs/hand-capabilities/elbow-calibration-reviewed/diagnosis.json) records crossing-pair membership, bind and held operators, node IDs, singular values, per-edge gradients, and the full angle series. The [source witness map](../../../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/diagnosis.json) supplies exact triangle corners and source skin weights. Crossing depth in this study means the smaller endpoint-to-plane distance for an actual piercing edge, maximized over hits in both directions. It reproduces the existing 0.1 mm margin and is a fold-severity measure.

## Fixed-endpoint placement

The lateral separation deficit of the 43 torso pairs predicts a 6.693° swivel about the shoulder-to-distal-forearm chord. Two rotations at existing joints implement that swivel and restore the distal world frame. The elbow moves 13.948 mm while the wrist and equipment stay at the held target. All 43 original torso pairs clear, though different faces intersect. The inherited crossing count falls from 98 to 74 and the separate supplemental count from 82 to 50. All 21 compressed elbow edges remain, as predicted for this common rigid rotation of their two skin operators. [Pivot-only export measurements](../../../outputs/hand-capabilities/elbow-calibration-reviewed/pivot-measurement.json)

## Work packets

| Packet | Hypothesis and implementation | Check and decision |
| --- | --- | --- |
| A · Locate the failure | [Field diagnosis](../../../studio/hand_elbow_field.py) splits the actual intersecting faces by welded edge connectivity and decomposes edge motion algebraically. | Reproduced 98 pairs and 21 compressed edges. Two spatially distinct mechanisms require separate constraints. |
| B · Place the arm | [Pivot experiment](../../../studio/hand_elbow_calibration.py) derives one fixed-endpoint swivel from lateral torso clearance. | All original torso witnesses clear. Different torso faces intersect. The distal frame, segment lengths and grip pass. |
| C · Reweight the crease | [Weight solver](../../../studio/hand_elbow_weights.py) varies one scalar on each of 423 welded points, comprising 493 exported vertices. Only the two original nonzero arm weights may change. | Three bounded active-set steps, each capped at 250 optimizer iterations. The final fit misses both strain limits. A subsequent minimum-change edge projection moves 12 welds and passes strain, but increases worst crossing severity to 4.183 mm. Rejected for combination. |
| C · Recover the feasible step | Rechecked the three existing optimizer iterates against the same full eligible-edge and face limits and the pre-existing crossing-depth bound. | Step one passes strain and reduces local crossings from 55 to 37. Later steps reduce local crossings to 34 and 19 but fail strain. Step one was separately exported as `retained` and checked on the full body. [Iterate audit](../../../outputs/hand-capabilities/elbow-calibration-reviewed/iterate-audit.json) |
| D · Combine | Apply precisely the retained field to the measured swivel. No second fit or new hand correction. | Best held comparison. Both original strain regions pass. The remaining 37 local crease pairs and 19 torso/arm pairs fail the original crossing gate. Another 50 pairs involve a torso-weighted cluster in the supplemental scope. [Remaining face IDs](../../../outputs/hand-capabilities/elbow-calibration-reviewed/remaining-folds.json) |
| E · Articulate | Held Gate A is a prerequisite. | Blocked. The 13.948 mm difference in elbow position is a placement difference between held exports. No animation, loop, or accepted motion range. |
| F · Select an architecture | Inspected MPFB rig helpers, the existing portable corrective pipeline, and MyoArm's upstream rig definition. | Retain the MPFB hand and grip. Architectural ranking and migration costs appear below. |
| G · Regression and review | [Tests](../../../tests/test_hand_elbow_calibration.py), [gallery](../../../studio/hand_elbow_calibration_gallery.py) and [verification](../../../studio/hand_elbow_calibration_verify.py) bind the exact source, witnesses, GLBs and matched cameras. | Six focused regressions and 325 total tests pass. Geometry and contact were measured on decoded exports. Blender and Chromium independently reproduce the held surfaces. |

## Matched measurements

All six cases use the same static dumbbell and unchanged acceptance thresholds. Each row retains 99 palm, 7 thumb, 4 index, 5 middle, 11 ring and 11 little-finger faces in the original connected patches. Both crossing columns use the 0.1 mm margin. The supplemental column excludes pairs already counted in the original scope.

| Held case | Original crossings | Supplemental crossings | Elbow min–max edge ratio | Edges <0.5× / >2× | Faces <0.1× area | Worst crossing straddle, mm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 98 | 82 | 0.331573–1.622071 | 21 / 0 | 0 | 3.442 |
| Pivot only | 74 | 50 | 0.331573–1.622071 | 21 / 0 | 0 | 2.749 |
| Weight fit, final step | 62 | 82 | 0.350589–2.016527 | 4 / 1 | 0 | 3.442 |
| Weight fit, hard-edge projection | 80 | 82 | 0.505072–1.990110 | 0 / 0 | 0 | 4.183 |
| Weight fit, retained step one | 80 | 82 | 0.528945–1.949476 | 0 / 0 | 0 | 3.442 |
| Combined | **56** | **50** | **0.528945–1.949476** | **0 / 0** | **0** | **2.929** |

The original elbow mask includes 2,154 eligible edges and 1,322 triangles. The original forearm mask includes 3,138 edges and 1,885 triangles. Combined forearm ratios span **0.529493–1.949476×**. The minimum area ratio in each region is **0.130546×**, against the unchanged 0.1× floor. Edge and area limits alone miss the intersecting triangles. Face pair `75312 / 75467` is the deepest remaining crease witness. [Full case measurements](../../../outputs/hand-capabilities/elbow-calibration-reviewed/gate-a.json)

The placement changes which skin operators move together. An additional fixed shoulder/distal-boundary scan covers 7,536 edges and 4,491 triangles. It finds 35 short and 65 long edges even in the original hold, and 31 short and 57 long edges in the combined hold (0.276070–4.462255×). Its crossing scan adds zero pairs beyond the two historical scopes. Those broader strain failures are recorded separately and remain unresolved.

| Held measurement | Original | Combined |
| --- | ---: | ---: |
| Elbow flexion | 90.000° | 90.000° |
| Wrist / dumbbell center displacement from original | 0 / 0 | 0.00784 µm / 0 |
| Maximum grip vertex shift from original | 0 | 0.01944 µm |
| Minimum palm band margin | 0.032245 mm | 0.032251 mm |
| Shaft clearance | 0.073820 mm | 0.073831 mm |
| Little-finger head / opposite-head clearance | 0.500127 / 1.018983 mm | 0.500140 / 1.018975 mm |
| Body–equipment penetration | 0 mm | 0 mm |
| Blender body parity error | 1.2535 µm | 1.0717 µm |
| Chromium body parity error | 0.2774 µm | 0.2774 µm |

All six exports pass Khronos validation with zero errors and five warnings each. The existing 10 µm correspondence gate checks held body, joints and equipment. The largest dumbbell surface error in Blender is 0.127 µm. The independent repeat reproduces all six GLB byte streams. [Consumer and repeat-build seal](../../../outputs/hand-capabilities/elbow-calibration-reviewed/validation.json) · [Native import](../../../outputs/hand-capabilities/elbow-calibration-reviewed/blender-parity.json) · [Chromium import](../../../outputs/hand-capabilities/elbow-calibration-reviewed/capture/browser.json)

## Visual review

At 320 pixels the combined hold shows a rounded outer elbow and a stable hand around the handle. In the 960-pixel oblique comparison a narrow crease persists where the proximal forearm meets the upper arm. The torso and the near surface occlude part of the fold. The gallery layers projected witnesses over matched raw images so a reviewer can locate those pairs from either side. Visual quality remains PARTIAL. Continuous contact, anatomical acceptability under load, exercise technique and movement safety remain unverified. [Oblique close-up](../../../outputs/hand-capabilities/elbow-calibration-reviewed/control-vs-combined-three-960.png) · [Contact patches](../../../outputs/hand-capabilities/elbow-calibration-reviewed/control-vs-combined-fingers-960.png)

## Ranked architecture decision

| Rank | Representation | Expected benefit, cost and evidence |
| --- | --- | --- |
| 1 | Improve MPFB arm placement and local skinning | This trial actually clears both original strain regions and retains the hand and equipment interfaces. Keep the same glTF skin and bind pose. Add simultaneous separation constraints for the entire opposing surface neighborhoods. Validate the upper-arm/torso boundary as well as the crease. This is a localized offline implementation with the lowest integration cost. A fit to one held target has unknown reuse across arm angles. [MPFB arm helper](../../../work/toolchain/addons/mpfb/entities/rigging/righelpers/armhelpers/defaultarmhelpers.py) |
| 2 | Portable pose-conditioned elbow correctives | The exporter can encode an approved crease target as standard morph deltas. Existing code supports pose interpolation and independent consumer verification. A passing target, held-out angle/roll coverage and fold-free interpolation are prerequisites. Each added control increases maintenance and risk between samples. The earlier DQS-derived target failed. [Corrective implementation](../../../studio/hand_reusable.py) · [Earlier held trial](../../MPFB_ELBOW_RECOVERY_REVIEW.md) |
| 3 | Different upper-limb skinning representation | Dual-quaternion support exists in the offline lab. Its tested elbow target increased crossings to 118. A different collision-aware skinning method could provide a better target, but the numerical skin output, normal transport and GLB bake would all need validation. Higher implementation and maintenance cost than retaining the current LBS weights. [Local DQS implementation](../../../studio/hand_deformation_lab.py) |
| 4 | Replace the upper limb | The inspected MyoArm XML supplies a right elbow hinge and collision primitives. A compatible left character skin, shoulder/wrist seams, region transfer, grip remapping and GLB playback remain unproved. A replacement adds the largest maintenance burden and a fresh anatomical and asset-rights review. LibHand supplies a hand reference without an elbow solution. [MyoArm chain](../../../work/hand-research/myo_sim/myo_sim/models/arm/assets/myoarm_r_chain.xml) · [Rights ledger](../../HAND_INTERACTION_LICENSES.md) |

The existing MPFB core assets carry CC0 terms and the MPFB build code carries GPL-3.0-or-later terms. The derivative retains the existing notices and uses the existing NumPy/SciPy toolchain. No external rig, mesh or dependency was added. The MyoSim root license leaves individual anatomical-mesh provenance to verify before reuse. [Bundle attribution](../../../outputs/hand-capabilities/elbow-calibration-reviewed/ATTRIBUTION.md)

## Repository and reproduction

Local branch `codex/mpfb-elbow-calibration-overnight`, based on `9bdf652`. Engineering checkpoints are `531c0d3` (cause map), `48d0512` (placement), `5c3fe9c` (bounded weight fit), `fd32243` (retained and combined calibration) and `c8ecd5f` (consumer checks and gallery). All 24,095 protected hashes match, including the six pre-existing user edits. The inspection outputs, reference cache and media stay local. [Preservation audit](../../../outputs/hand-capabilities/elbow-calibration-reviewed/preservation.json) · [Test log](../../../work/elbow-calibration-overnight-tests.log)

The first capture temporarily extended the historical capture script to request all seven views. Its original bytes have been restored. On the repeat build the pinned script and a standalone supplemental capture reproduced all 84 PNGs byte-for-byte. The sealed viewer also passed case switching, orbit, resource disposal and five missing/stale-evidence checks. [Reviewed capture](../../../outputs/hand-capabilities/elbow-calibration-reviewed/capture/arm-views.json) · [Repeat capture](../../../outputs/hand-capabilities/elbow-calibration-repeat/capture/arm-views.json) · [Sealed viewer smoke test](../../../outputs/hand-capabilities/elbow-calibration-reviewed/capture/sealed-review/report.json)

Run these commands at the repository root with the archived fixture, pinned browser and Blender installation present. Choose unused run names. Each builder refuses to overwrite its evidence.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
$run='elbow-calibration-fresh'
$repeat='elbow-calibration-fresh-repeat'
foreach ($name in @($run,$repeat)) {
    python studio/hand_elbow_field.py --run $name
    if ($LASTEXITCODE) { throw 'Diagnosis failed' }
    foreach ($packet in 'pivot','weights','projected','retained','combined','bundle') {
        python studio/hand_elbow_calibration.py $packet --run $name
        if ($LASTEXITCODE) { throw "Calibration failed at $packet" }
    }
}
Get-ChildItem "outputs/hand-capabilities/$run" -Filter '*.glb' | ForEach-Object {
    node studio/validate_gltf.mjs $_.FullName
    if ($LASTEXITCODE) { throw 'glTF validation failed' }
}
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background -t 2 --python-exit-code 1 --python studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
node studio/hand_elbow_static_capture.mjs $run
python studio/hand_elbow_calibration_gallery.py --run $run --selected combined
python -B work/elbow-overnight-audit.py check
python -m unittest discover -s tests -v
```

After inspecting the fresh images, run `studio/hand_elbow_calibration_verify.py` with `--run`, `--repeat`, `--preservation` pointing to the checked preservation seal, and `--visual-notes` containing the observation. To rotate the reviewed GLBs, serve the repository with `python -m http.server 8765 --bind 127.0.0.1` and open the [local static viewer](http://127.0.0.1:8765/studio/hand-capabilities.html?run=elbow-calibration-reviewed). The offline gallery opens directly from disk.

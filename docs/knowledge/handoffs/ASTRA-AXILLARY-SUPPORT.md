# Axillary support on the held MPFB arm

Cycle 3 started at `f0d362fb80085197d22637f749aa239b4828bc30` on the runner's continuation branch. **Held Gate A passes for this engineering fixture.** The exported underarm clears all 14 fold failures on the 290-helper lattice. The wrist, dumbbell and exact six contact patches retain their targets. The engineering visual review covers this hold. Human assessment of anatomy, exercise technique and public use remains pending.

## What changed

The [weight refit](../../../studio/hand_axillary_support.py) follows welded mesh edges from the 14 failing hinges. Chest-side and arm-side skin can adjust independently within four surface rings. Each weld can redistribute mass among its existing four joints. The optimizer limits strain and prefers the smallest weight transfer that meets the fold limits. It checks each proposed step against the nonlinear surface. The final held file differs from the [lattice parent](ASTRA-ARM-LATTICE.md) only in its body weight accessor. The bind uses the same weights. The helper transforms, inverse binds, topology, positions, normal attributes, equipment and four grip morphs retain their parent values.

A first export measured 9.520° against the sealed joint, but two hinges regained 18.749° and 17.296° of fold relative to the immediate lattice parent. At faces 62682/62490 the unsigned angle went from 82.227° on the sealed joint to 22.835° on the lattice and back to 41.583° on this trial. The final fit also bounds the **signed** change from the lattice, including reversals through flat. The largest transferred fraction dropped from 5.522% to 3.356%. [First trial](../../../outputs/hand-capabilities/dec9-axilla-material/geometry.json) · [Independent comparison](../../../work/astra-dec9-axilla/independent/audit.json)

| Exported held measurement | Lattice parent | Final |
| --- | ---: | ---: |
| Hinges over 10° added fold relative to the sealed joint, of 9,112 | 14 | 0 |
| Worst added fold | 17.750° | 9.5004° |
| Largest signed change from the lattice | 0° | 9.5004° |
| Proper crossings / shared-corner piercings on 6,008 incident faces against the body | 0 / 0 | 0 / 0 |
| Wider edges outside 0.5–2×, of 7,536 | 0 | 0 |
| Collapsed incident faces / opposed shader corners | 0 / 0 | 0 / 0 |
| Palm / thumb / index / middle / ring / little patch faces | 99 / 7 / 4 / 5 / 11 / 11 | Same face IDs |

The exporter changed 32 skin rows at 23 welded points. Peak additional travel was 0.705 mm at vertex 13832. Bind differed from the source control by 0.232 µm. The 9,973 eligible incident edges spanned 0.510–1.615× rest length. All 9,083 distal-influenced vertices matched the sealed joint. The shaft and two dumbbell heads retained clearances of 0.074, 0.500 and 1.019 mm. Repeated exports reproduced held SHA-256 `61aed680d5a8dd822d8d4a205b209bc2926d83efc08ac610f252302827113a69` and bind SHA-256 `158c3c24a0db3f87eeae89bbd7d634115492fad60eec8611ce454e89eb913767`. The 320 px whole-arm view and 960 px underside view show a continuous opening and similar silhouette. The isolated seated wrist-curl reference supplies one underhand view and no measured axillary shape. [Held GLB](../../../outputs/hand-capabilities/dec9-axilla-final/held.glb) · [Geometry](../../../outputs/hand-capabilities/dec9-axilla-final/geometry.json) · [320 px arm and grip](../../../work/astra-dec9-axilla/independent/dual/context-320.png) · [960 px underside](../../../work/astra-dec9-axilla/independent/dual/oblique-960.png) · [Reference packet](../../../reference-library/exercises/wrist-curl/dumbbell-wrist-curl.md)

## Fixed-wrist articulation

The [arc builder](../../../studio/hand_arm_swivel.py) consumes the specific held GLB and current bind, model and consumer receipts. The two-second diagnostic rotates `upperarm01.L` outward around the chord to `lowerarm02.L`, which counterrotates. The original finger transforms, grip correctives and dumbbell stay in place. The GLB has 17 keys on each of two rotation channels. The angle and chord are engineering test choices. The seated wrist-curl packet provides no calibration for this swivel.

**The 3° arc is rejected.** At peak, faces 81571/81570 add 52.860° of fold relative to the sealed joint. Edge 14070/38281 reaches 2.122× rest length. One side of that hinge follows shared arm helpers. The neighboring vertex 67933 is primarily weighted to the spine and follows the upper arm by only 1.3%. The 290 helpers inherit from two parent frames, making their response at the chest boundary much sharper than their successful static fit. [Animated diagnostic GLB](../../../outputs/hand-capabilities/dec9-axilla-swivel/swivel.glb) · [Expanded shell and grip measurements](../../../outputs/hand-capabilities/dec9-axilla-swivel/swivel.json)

The full loop comprised 129 decoded samples at 64 Hz, including between-key frames. Its return reproduced the outward matrices exactly, giving 58 distinct matrix sets. Across 7,989 incident faces and 12,096 hinges the scan found zero proper or shared-corner piercings and zero opposed shader corners. All six patches retained their original face IDs throughout. The elbow moved 6.255 mm. The maximum wrist-origin error was 0.0121 µm, and the dumbbell stayed fixed. The sealed-joint fold limit failed in 105 samples beginning at 0.1875 s. The expanded edge limit failed in 31 beginning at 0.765625 s. The narrower historical 7,536-edge test passed throughout. The accepted moving interval remains empty. [Sample summary](../../../work/astra-dec9-axilla/arc-summary.json) · [960 px rejected peak](../../../outputs/hand-capabilities/dec9-axilla-swivel/capture/swivel-1000ms-context-960.png)

The [material-driven alternative](../../../studio/hand_swivel_peak.py) fits one swivel fraction per helper against the original moving-bone weight at 2,904 welded rest points. It uses the same peak joint pose, rotates each helper by its fitted fraction, and exports the resulting endpoint. At the troublesome chest boundary, helper 112 receives effectively zero swivel. The worst of 13,259 edge ratios falls to 1.947×, and all proper and shared-corner crossing screens stay clear. Faces 62370/62357 still add **12.315°**. Blender and Chromium reproduce this rejected endpoint within 1.263 µm. Two exports reproduced SHA-256 `41c9cd982c45842bf189cf998d834ea1f82f29176a958a906095de3bd65707f8`. [Endpoint GLB](../../../outputs/hand-capabilities/dec9-axilla-material-peak/peak.glb) · [Endpoint verdict](../../../outputs/hand-capabilities/dec9-axilla-material-peak/peak.json)

There is a separate limit on preserving the historical distal skin collar during this arc. Vertex 29670 uses 95.895% proximal forearm and 4.105% distal forearm, with zero helper influence. Its rotating contribution lies 76.362 mm from the chord. These weights and the chord predict 3.833761 mm vertex travel at 3°, against 3.833750 mm decoded on both peak exports. Nominal travel reaches 10 µm at approximately 0.00782°. At the first moving 64 Hz sample the observed travel is already 26.55 µm. Helper transform changes alone cannot hold this vertex fixed under this chord. The wrist and equipment frame checks are separate. [Independent five-time readback](../../../work/astra-dec9-axilla/independent/arc-review/readback.json) · [Repeated endpoint and analytic bound](../../../outputs/hand-capabilities/dec9-axilla-peak-repeat/peak.json)

## Local Studio recovery

Reopening an expired four-second Counterbalance request on a restarted server used to reset the builder to three-second Low Arm. The recipe ID now restores both controls before the status request. An actual retry rebuilt the four-second Counterbalance GLB, and a second server used the verified cache. The original contact-study download also identified itself as a review ZIP that the timed reader told the user to download again. The button now names that package. The reader identifies the original model and directs the user to build a timed rep. Damaged timed packages still report missing members. [Before](../../../work/astra-dec9-cycle3-product-probe/before.json) · [Recovered build](../../../work/astra-dec9-cycle3-product-probe/verified.json) · [Verified cache retry](../../../work/astra-dec9-cycle3-product-probe/warm.json)

At 320 px, Chromium reopened eight camera exports for four recipes. The four models and eight recordings matched Cycle 2 byte for byte. Each model passed glTF validation with one inherited warning. Native maximum error was 2.011 µm. The side receiver displayed the four-second Counterbalance bottom frame at 2.000 seconds. [Artifact identities](../../../work/astra-dec9-cycle3-product-probe/asset-comparison.json) · [320 px reopened recording](../../../work/astra-dec9-cycle3-product-probe/warm-reopened.png)

## Verification and reproduction

Blender 4.5.11 LTS build `4db51e9d1e1e` and Chromium 145.0.7632.6 / Three.js 0.170.0 read all 70,959 surface vertices, 453 joint origins and the dumbbell. Maximum native surface error was 1.257 µm held, 0.956 µm at bind and 1.289 µm over nine arc times. Chromium measured at most 0.287 µm. Blender uses symmetric surface distance and Chromium uses exported vertex order. The arm GLBs had zero errors and five inherited warnings in Khronos validator 2.0.0-dev.3.10. Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0 and Node 22.19.0 were used. The sealed joint derives from OpenGym3D `ea3a601` and MPFB 2.0.16 tooling `f47e9a1`. Each study carries its original notices. [Held readback](../../../outputs/hand-capabilities/dec9-axilla-final/held-readback.json) · [Arc native readback](../../../outputs/hand-capabilities/dec9-axilla-swivel/blender-parity.json) · [Arc browser readback](../../../outputs/hand-capabilities/dec9-axilla-swivel/capture/browser.json) · [Attribution](../../../outputs/hand-capabilities/dec9-axilla-final/ATTRIBUTION.md)

Run from the prepared checkout with the sealed joint and pinned `astra3-arm-proof` control available. Use fresh run names. The two motion-study builders return **2** for these measured rejections. The final viewer-record command records the measured failure after consumer checks.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
$held='local-axillary-hold'
$arc='local-axillary-swivel'
$peak='local-axillary-peak'
$blender='work/toolchain/blender-4.5.11-windows-x64/blender.exe'
function Test-ArmConsumers($run,$models) {
    foreach ($model in $models) {
        node studio/validate_gltf.mjs "outputs/hand-capabilities/$run/$model.glb"
        if ($LASTEXITCODE) { throw "glTF validation failed for $model" }
    }
    & $blender --background --factory-startup -t 2 --python-exit-code 1 --python studio/hand_grip_motion_native.py -- $run
    if ($LASTEXITCODE) { throw 'Native readback failed' }
    node studio/hand_grip_motion_capture.mjs $run
    if ($LASTEXITCODE) { throw 'Chromium readback failed' }
}
python studio/hand_arm_lattice_build.py --axillary --run $held
Test-ArmConsumers $held @('source-bind','bind','held')
python studio/hand_axillary_check.py $held
python studio/hand_arm_swivel.py $held $arc
if ($LASTEXITCODE -ne 2) { throw 'Expected rejected swivel' }
python studio/hand_swivel_peak.py $held $peak
if ($LASTEXITCODE -ne 2) { throw 'Expected rejected material-driven peak' }
Test-ArmConsumers $arc @('held','swivel')
Test-ArmConsumers $peak @('held','peak')
python studio/hand_axillary_check.py $arc --record-rejection
python studio/hand_axillary_check.py $peak --record-rejection
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
```

The prepared checkout passed 354 Python and 11 Node tests. Chromium presented the held PASS and both diagnostic failures in the local hand viewer. The one-control fit returned 2 on the expanded static readback. Asking the arc builder to use it returned 1 before creating a motion directory. All six owner hashes, 49 historical reviewer fingerprints and the pelvis and abdominal controls matched. The first sparse least-squares implementation of the peak alternative reached its iteration cap in double precision. The final bounded dense solve converged and reproduced its export. [Viewer checks](../../../work/astra-dec9-axilla/hand-viewer.json) · [Python](../../../work/astra-dec9-axilla/python-final.log) · [Node](../../../work/astra-dec9-axilla/node-final.log) · [Preservation and three held builds](../../../work/astra-dec9-axilla/preservation.json)

## Next work

1. Test independent posterior thigh and calf support on the squat against all incident faces through flexion and return. Preserve the 237 cleared hip crossings and the abdominal correction. Seven near-knee bottom pairs and the 54 mm pelvis tissue change remain for review. [Squat controls](ASTRA-SQUAT-RESIDUALS.md)
2. Keep the held GLB as the static arm control. Before another motion fit, establish a feasible distal skin boundary for a fixed-wrist path using the two original forearm influences at 29670. Constrain the chest helper response at the spine-weighted boundary and recheck face pair 62370/62357. Named anatomy and movement review remain open.

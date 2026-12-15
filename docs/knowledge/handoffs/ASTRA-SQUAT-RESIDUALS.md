# Air squat · abdominal edge correction and rejected posterior knee support

**PARTIAL, 8 December 2026.** On the pelvis control from `4c20451f9aa3f6c602ac43f4dd4e4d561bc8741a`, the retained derivative clears the five targeted short edges and preserves all 237 previously cleared bottom hip crossings. Seven proper crossings and four shared-corner crossings remain behind the knees at bottom. The four Studio recipes continue to use their low-arm and counterbalance parents. [Retained GLB](../../../outputs/bodyweight-residuals/abdominal-boundary/squat-technical.glb) · [Decision and artifact fingerprints](../../../outputs/bodyweight-residuals/abdominal-boundary/cycle-result.json)

## What changed on the retained body

The five longitudinal edges sit across a 7.9 mm strip on the anterior midline, where the previous pelvis fit meets the original lumbar skin. A transfer between existing upper and lower lumbar influences changes 37 rows at 25 welded positions. The GLB document and every byte outside the weight stream match the pelvis control. Two builds produced `24abf1389335753906928507ccbd14063c9c23da99a1c87f3e4e5506222d615a`. [Weight correction](../../../studio/squat_residual_edges.py) · [Repeated build and source fingerprints](../../../outputs/bodyweight-residuals/repeat-boundary/provenance.json)

| Exported measurement | Pelvis control | Retained derivative |
| --- | ---: | ---: |
| Five bottom edge lengths as a fraction of bind length | 0.45741–0.49411 | 0.50999–0.51001 |
| Bottom edges below 0.5×, previous 6,718-edge region | 5 | 0 |
| Bottom edges below 0.5×, expanded 6,775-edge region | 13 | 8 |
| Proper / additional shared-corner pairs at bottom, fixed proximal mask | 7 / 4 | 7 / 4 |
| Proper pair observations across 183 poses, same mask | 285 | 285 |

All five target edges stayed above 0.50998× through 365 poses. Of the eight inherited short edges in the expanded region, three shortened slightly. The lowest ratio went from 0.24413 to 0.24332. The 68 edited faces had zero proper or shared-corner crossings against the entire body at 183 poses. The local audit found zero incoming length, area or corner-normal failures against either control. The original-to-final 6,775-hinge audit found zero added-fold breaches across 365 poses and 3,600 bracketed flattenings. Its largest increase at a flattening was 9.927° against 10°. An earlier fit cleared the edges but produced seven newly opposed corners on four faces and exited 2. [Dual-control shape audit](../../../outputs/bodyweight-residuals/abdominal-boundary/boundary-shape.json) · [Original-to-final audit](../../../outputs/bodyweight-residuals/abdominal-boundary/shape-original.json) · [Rejected shading fixture](../../../work/astra-dec9-edges/negative-exit2.json)

The largest extra displacement from the pelvis control was 0.562 mm. The local change is visible in the enlarged mesh projection. It falls below the eight-level RGB difference threshold on the 320 px bottom renders. The earlier pelvis correction itself moved tissue up to **54.038 mm** at depth. A movement and anatomy reviewer should inspect that volume through both complete loops. [960 px edge detail](../../../outputs/bodyweight-residuals/abdominal-boundary/consumers/abdominal-edge-projection-960.png) · [320 px front](../../../outputs/bodyweight-residuals/abdominal-boundary/consumers/front-bottom-context-320.png) · [960 px side](../../../outputs/bodyweight-residuals/abdominal-boundary/consumers/side-bottom-context-960.png) · [Front loop](../../../outputs/bodyweight-residuals/abdominal-boundary/consumers/abdominal-boundary-front-loop.mp4) · [Side loop](../../../outputs/bodyweight-residuals/abdominal-boundary/consumers/abdominal-boundary-side-loop.mp4)

## Why the knee trial was rejected

The right bottom pairs are (33498, 33699), (33499, 33699), (33500, 33699) and (33529, 33728). The left pairs are (86471, 86697), (86496, 86697) and (86664, 86697). Their corners carry 28.6–55.6% proximal shin influence and the balance on the distal thigh. Across the full clip there are 12 distinct proper pairs near the knees and 12 near the clavicles. The first clavicle observations occur at 1.083 s, with four joint influences spanning the chest and clavicle. The reference photos show heel contact and changing arm position from the side, while the oblique sequence shows clasped hands. They provide no calibrated posterior knee or abdominal skin contour. [Exact face IDs, phases, vertices and joint weights](../../../work/astra-dec9-knee/witnesses.json) · [Air-squat reference](../../../reference-library/exercises/squat/air-squat.md)

The bilateral trial spread the tibial weight gradient over the posterior crease while keeping the original skeleton and joint motion. At depth it cleared all seven proper and four shared-corner witnesses in the frozen mask. Of its 1,106 incident faces, 392 extend outside that mask. Against the entire mesh their bottom proper pairs went **276 → 122**, including **97 incoming pairs**. Over the clip the audit counted 2,637 incoming proper pair observations. At bottom the trial introduced 114 short edges, 52 long edges, one collapsed face and 38 newly opposed shading faces. Peak displacement was 39.435 mm. A bounded, localized fit constrained by length, area and fold kept displacement below 0.1 mm at bottom but retained all seven proper pairs and introduced six proper pairs in one other pose. Both collision audits exited 2. The two tested weight distributions were rejected. Feasibility with other supports remains open. [Broad trial audit](../../../outputs/bodyweight-residuals/posterior-trial/crossings/audit.json) · [Localized trial audit](../../../work/astra-dec9-knee/guarded-full/audit.json) · [Matched right-knee section](../../../outputs/bodyweight-residuals/posterior-trial/consumers/right-knee-bottom-section-960.png) · [Rejected trial side loop](../../../outputs/bodyweight-residuals/posterior-trial/consumers/knee-side-loop.mp4)

For the retained export, peak knee speed was 0.449 m/s, standing reversal 0.00992 m/s and hip drop 395.22 mm. Heel and forefoot gaps peaked at 0.002 and 0.019 mm. The skin loop closed exactly. Both wrist trajectories matched their respective controls and the minimum distal-arm clearance bound was 14.640 mm. OpenGym passed 46 samples. glTF Validator 2.0.0-dev.3.10 reported zero errors and one inherited warning. Blender 4.5.11 LTS `4db51e9d1e1e`, Chromium 145.0.7632.6 and Three.js r170 agreed within 1.991 µm at 11 poses over all 70,325 vertices. Both camera recordings decoded all 92 frames including the leading hold and final key. [Motion and glTF checks](../../../outputs/bodyweight-residuals/abdominal-boundary/motion-checks.json) · [Render and parity report](../../../outputs/bodyweight-residuals/abdominal-boundary/consumers/consumer-comparison.json)

## Studio recovery

The 21-second walkthrough follows the library through a four-second Counterbalance build, a complete side recording, ZIP download and reopening the same file. It identifies the verified cache hit and the shortened wait. The independent rebuild below exercised the missing-model path. [Walkthrough](../../../work/astra-dec9-journey/studio-air-squat-journey.mp4) · [Frame and ZIP identities](../../../work/astra-dec9-journey/journey.json)

Opening a known timed link with its GLB missing previously left the builder hidden. Studio now offers the generating recipe on that page. An actual noncached four-second counterbalance rebuild restored the same ID and model, then downloaded a front-camera ZIP that reopened independently. A one-byte change to the three-second low-arm GLB kept the asset and ZIP controls hidden and offered the correct rebuild. An unknown ID exposed no builder. The portable reader now accepts uppercase SHA-256 from PowerShell and identifies missing or damaged recordings. A Chromium retry reopened the intact side recording on the same page. All eight prepared camera ZIPs reopened across four distinct recipe and GLB identities. [Before and after recovery](../../../work/astra-dec9-portable/deep-link/recover.json) · [Rebuilt ZIP fingerprint](../../../work/astra-dec9-portable/deep-link/verified-download.json) · [Damaged recording and retry](../../../work/astra-dec9-portable/browser-recovery.json) · [Independent package readback](../../../work/astra-dec9-knee/integration-readback.json)

A fresh checkout started with zero outputs, a private copy of the installed Node dependencies and the prepared Blender/MPFB toolchain. It regenerated all three parents. Both arm paths built at 3 and 4 seconds, and Chromium reopened all eight actual front/side downloads. The four GLBs, their normalized sources and all eight MP4s matched the previous prepared checkout byte for byte. All eight ZIP revisions changed with the updated build provenance. The source-only regression stage skipped 75 tests requiring prepared fixtures. [Zero-output Counterbalance build](../../../work/astra-dec9-portable/source-final/site/work/squat-build-smoke/run-YFMB8e/report.json) · [Low-arm builds](../../../work/astra-dec9-portable/source-final/site/work/squat-build-smoke/run-1Gii35/report.json) · [Eight browser reopenings](../../../work/astra-dec9-portable/source-final/browser-reopened.json) · [Independent byte comparison](../../../work/astra-dec9-knee/recipe-reproduction.json)

## Reproduce on the prepared checkout

Choose a fresh run name under the ignored outputs directory. Use `knee` in the generator and `--knee` in the consumer to reproduce the rejected broad trial. Its collision audit returns 2. The commands below check the retained abdominal derivative.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
python studio/squat_residuals.py abdomen --run review-boundary
$dir = 'outputs/bodyweight-residuals/review-boundary'
$model = "$dir/squat-technical.glb"
$sha = (Get-FileHash $model -Algorithm SHA256).Hash.ToLowerInvariant()
python studio/squat_residual_audit.py $model "$dir/crossings"
python studio/squat_residual_shape.py $model $sha "$dir/boundary-shape.json"
python studio/squat_pelvis_shape.py $model $sha "$dir/shape-original.json"
python studio/squat_pelvis_verify.py motion $dir
python studio/squat_pelvis_consumers.py $model "$dir/consumers" --abdominal-boundary
~~~

The prepared checkout passed 352 Python tests and 11 Node tests with zero skips. The original pelvis consumer entry reproduced its historical 91-frame MP4 and all eight captured stills byte for byte. [Python transcript](../../../work/astra-dec9-knee/python-full.log) · [Node transcript](../../../work/astra-dec9-knee/node-final.log) · [Original entry replay](../../../work/astra-dec9-knee-views/legacy-consumer/consumer-comparison.json)

For the next knee design, evaluate independent posterior thigh and calf support with the complete incident-face collision screen. A matched lateral view at depth and during return would help a reviewer judge the contour. The next independent rig task is chest-side and arm-side support for the 14 held axillary folds. Movement, appearance and redistribution await named review. [Held-arm witnesses](ASTRA-ARM-LATTICE.md)

# Cycle 1 · MPFB air-squat pelvis support and two authoring recipes

8 December 2026, Arizona. Base `bb6495a90a675c88d243ddb09ac8a57f1613477b` on `codex/astra-continuous-20261208-165957`.

## Pelvis skin

The corrected GLB is `94e86226d6aa26f339242e4ac6a42dd8c7dc694a03f422cd3d2afaddea9428a3`. Two independent fits produced identical bytes. At bottom, the 237 proper hip crossings cleared. Seven inherited near-knee pairs remain. The fixed-plane sections show the previously crossing skin sheets and the new rounded contour. [GLB](../../../outputs/bodyweight-pelvis/crease/squat-technical.glb) · [91-frame comparison](../../../outputs/bodyweight-pelvis/crease/consumers/pelvis-loop.mp4) · [Medial thigh at onset](../../../outputs/bodyweight-pelvis/crease/consumers/medial-onset-section-960.png) · [Lower abdomen at bottom](../../../outputs/bodyweight-pelvis/crease/consumers/abdominal-bottom-section-960.png)

The WIP Blender export reproduced the counterbalance GLB, normalized motion and recipe byte for byte. Its 33 provenance inputs and 48 stills matched. Both 91-frame camera recordings passed decoded comparison. The four ACE side photos support the changing arm path. The StrengthLog oblique sequence shows clasped hands. Neither establishes a calibrated internal hip crease. The new contour is an engineering choice. [WIP reproduction](../../../work/astra-dec9-audit/repeat-export/reproduction.json) · [Delivery audit](../../../work/astra-dec9-audit/wip-delivery.json) · [Reference packet](../../../reference-library/exercises/squat/air-squat.md)

In the parent, the three abdominal triangle corners at witness 84439 carry 10–13% femoral weight. The approaching thigh triangle 85287 carries 86–88%. The fit redistributes that flexion across both surfaces, bringing the ranges to 21–28% and 63–65%. It changes two skin streams over 2,784 vertex rows, representing 2,065 welds. The positions, binds, normals, painted regions, topology, 163-joint rig and original animation channels are preserved. The normalized motion and recipe are copied from the verified counterbalance export. [Generator](../../../studio/squat_pelvis_skin.py) · [Fit and constraints](../../../studio/squat_pelvis_fit.py) · [Input hashes and attribution](../../../outputs/bodyweight-pelvis/crease/provenance.json)

| Exported measurement | Counterbalance parent | Pelvis derivative |
| --- | ---: | ---: |
| Bottom proper pairs, frozen proximal mask | 244 | 7 |
| Additional bottom shared-corner pairs | 16 | 4 |
| Medial pair at 0.733 s, piercing margin / nearest triangle gap | 0.182 / 0 mm | 0 / 2.347 mm |
| Abdominal pair at 1.533 s, piercing margin / nearest triangle gap | 3.493 / 0 mm | 0 / 43.122 mm |
| Bottom affected edges below 0.5× / above 2× bind length | 167 / 69 | 5 / 0 |
| Bottom affected triangles below 0.1× bind area | 4 | 0 |
| Bottom affected faces with an opposed shading corner | 166 | 0 |

The two distances in each witness row describe those specific triangles. Across 183 poses, proper pair observations fell from 14,434 to 285, with zero incoming pairs across the frozen mask, shared-corner screen or changed faces against the excluded surface. All surviving pairs lie outside the edited skin. The first residuals appear near the shoulder and clavicle at 1.083 s. All bottom residuals lie near the knees. Coplanar overlap, containment and unsampled poses remain outside this claim. [Full crossing evidence](../../../outputs/bodyweight-pelvis/crease/crossings/audit.json) · [Residual face IDs and joint distances](../../../work/astra-dec9-audit/crease-residuals.json)

The shape audit covers 6,718 edges, 4,391 faces and 6,718 hinges including the boundary. It found zero new strain or collapse failures in 365 poses. The largest sampled fold increase was 9.798°. At 3,566 numerically solved parent flattenings the maximum was 9.927° against 10°. The first broad skin trial had seven new collapsed triangles at bottom. A later fit passed the 183 ordinary samples but failed at fourteen parent flattenings. The delivered fit accounts for changes in bend direction between samples. [Shape audit](../../../outputs/bodyweight-pelvis/crease/shape-120hz.json) · [Rejected intermediate](../../../work/astra-dec9-audit/support-root-shape.json)

At 183 samples the hip drop was 395.22 mm, maximum heel and forefoot gaps were 0.002 and 0.019 mm, and the maximum sole-witness travel was 0.181 mm. Deepest floor penetration was 0.234 mm. Peak knee speed was 0.449 m/s, standing reversal was 0.010 m/s and the skinned loop closed exactly. The wrist trajectories matched their parent. Left and right distal-arm clearance lower bounds were 14.640 and 14.652 mm. OpenGym had zero failures over 46 samples. glTF validation reported zero errors and one inherited warning. [Motion and clearance](../../../outputs/bodyweight-pelvis/crease/motion-checks.json)

Blender 4.5.11 LTS `4db51e9d1e1e`, Chromium 145.0.7632.6 and Three.js r170 read the exact GLBs. At 11 poses the 70,325 index-matched vertices agreed within 1.991 µm across all comparisons at a 10 µm limit. At bottom 2,067 vertices moved more than 1 mm, with a 54.038 mm maximum. At standing, peak displacement was 9.582 mm. Human review should address that tissue volume as well as the remaining knee contacts. Movement, appearance and redistribution are unapproved. [Matched 320 px detail](../../../outputs/bodyweight-pelvis/crease/consumers/abdominal-bottom-close-320.png) · [Consumer report](../../../outputs/bodyweight-pelvis/crease/consumers/consumer-comparison.json)

## Studio authoring

In the local library choose **Build a timed air squat**, choose **Low arm** or **Counterbalance**, select **3 seconds** or **4 seconds**, and build. After preview, select a camera and download its ZIP. **Open a timed review ZIP** reopens the actual package. The four timed recipes use the two original qualified motion parents. The new pelvis study has its own review artifact above. [Matched views of the two arm paths](../../../work/astra-continue-variants/arm-paths-320.png)

At 0.967 s in the 3-second clips, changing arm path displaced each wrist by 146.97 mm while the sampled root and legs matched. All eight camera packages passed independent readback. A zero-output run regenerated all three parents, survived refresh, downloaded six ZIPs and reopened the 4-second side recording on a 320 px receiver. The first build took 805 s, the second duration took 166 s and two cache hits took 5.5 and 4.3 s. A missing counterbalance evidence file blocked cached delivery and a real retry succeeded after restoration. An interim browser smoke timed out after the builds completed. The final cold and warm runs passed. [Cold build, duration and receiver](../../../work/astra-continue-variants/source-final/work/squat-build-smoke/run-oUqK1R/report.json) · [Warm browser and receiver](../../../work/astra-continue-variants/qualified/work/squat-build-smoke/run-PX8qAb/report.json) · [Retry](../../../work/astra-continue-variants/retry.json) · [Independent identities and recordings](../../../work/astra-continue-variants/reproduction.json)

## Reproduce on the prepared checkout

Use a fresh run name to retain earlier evidence. The example uses PowerShell.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
python studio/squat_pelvis_skin.py --run review
$dir = 'outputs/bodyweight-pelvis/review'
$model = "$dir/squat-technical.glb"
$sha = (Get-FileHash -Algorithm SHA256 $model).Hash.ToLowerInvariant()
python studio/squat_pelvis_audit.py $model "$dir/crossings"
python studio/squat_pelvis_shape.py $model $sha "$dir/shape-120hz.json"
python studio/squat_pelvis_consumers.py $model "$dir/consumers"
python studio/squat_pelvis_verify.py motion $dir
python studio/squat_pelvis_verify.py decision $dir
python studio/serve.py
~~~

The prepared checkout passed all 351 Python tests and all 10 Studio Node tests. Six protected owner files and 49 historical reviewer fingerprints matched. No Git staging or commit occurred. [Engineering decision](../../../outputs/bodyweight-pelvis/crease/decision.json) · [Python transcript](../../../work/astra-dec9-pelvis/python-full.log) · [Node transcript](../../../work/astra-dec9-pelvis/node-full.log) · [Custody](../../../work/astra-dec9-audit/final-custody.json)

The next geometry task is to locate the residual near-knee crossings and the five inherited short edges in the pelvic patch. Keep the current pelvis derivative as the control. The independent held-arm task remains the fourteen axillary fold witnesses on the 290-joint lattice. [Held-arm evidence](ASTRA-ARM-LATTICE.md)

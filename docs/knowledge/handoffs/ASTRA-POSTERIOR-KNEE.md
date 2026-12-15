# Air squat · posterior knee support and Studio camera recovery

**Geometry PARTIAL. Studio recovery PASS.** Cycle 6 used continuation HEAD `16e5af0`, with pelvis checkpoint `4c20451` and the retained abdominal GLB `24abf138…615a`. The abdominal derivative remains the geometry control. The four Studio recipes retain their existing motion parents. [Decision and fingerprints](../../../outputs/bodyweight-residuals/cycle6-posterior/cycle-result.json)

## Posterior knee

The bottom witnesses carried 28.6–55.6% proximal shin weight. The trial used two free slots to give the back of the thigh and calf independent support from the existing proximal femur and distal tibia. The original thigh and shin totals were preserved to float32 precision. The lateral patch tapered away from the patella. Three builds produced `75e9fb03…69e1`. Only the two skin streams changed, across 173 rows at 149 welded positions. [Generator](../../../studio/squat_knee_support.py) · [Provenance and input revisions](../../../outputs/bodyweight-residuals/cycle6-posterior/provenance.json)

| Exported measurement | Abdominal control | Rejected trial |
| --- | ---: | ---: |
| Seven named proper pairs still crossing at bottom | 7 | 0 |
| Proper / shared-corner pairs at bottom in the fixed proximal mask | 7 / 4 | 2 / 3 |
| Proper pairs at bottom touching the edited patch, against the full body | 97 | 78 |
| Proper pair observations in that neighborhood across 183 poses | 6,171 | 6,324 |
| Right posterior section length inside the matched 35 mm disk at bottom | 77.795 mm | 74.957 mm |

At bottom, 50 incident proper pairs cleared and 31 appeared. Two new pairs lay inside the proximal mask, (33501, 33702) and (86470, 86665). An independent test compared all 377 incident face boxes with all 105,776 faces and confirmed the exact four crossing lists. It also checked the original 244 pair IDs individually. All **237 cleared hip pairs stayed clear**. The 12 inherited chest/clavicle pair IDs first appear at 1.083 s and involve untouched skin. [All 183 poses](../../../outputs/bodyweight-residuals/cycle6-posterior/crossings/audit.json) · [Independent face census and witness IDs](../../../work/astra-cycle6-visuals/bottom_readback.json)

The five abdominal edges stayed at or above 0.509989× bind length in 365 poses. At the knee, maximum added fold reached 142.13° against a 10° limit. Up to 20 new short edges, five new faces below the area limit and 17 newly opposed shading faces occurred. The maximum added tissue displacement was 3.185 mm. Heel and forefoot gaps peaked at 0.002 and 0.019 mm, peak knee speed was 0.449 m/s, both wrist paths matched their controls and the skin loop closed exactly. [Dense shape audit](../../../outputs/bodyweight-residuals/cycle6-posterior/shape.json) · [Motion, 46 OpenGym samples and glTF](../../../outputs/bodyweight-residuals/cycle6-posterior/motion-checks.json)

**Stop this family.** At bottom, every combination of the two strengths from 0 to 100% retains a named crossing or creates a proper pair absent in the control. Each of 31 cells has a specific piercing edge throughout its closed interval, including float32 weight error. An independent rational calculation rechecked all 31 cells and their tiling. All 527 packed-weight checks agreed. This result applies to the two specified bilateral field shapes. [Certificate](../../../outputs/bodyweight-residuals/cycle6-posterior/family-bound.json) · [Independent calculation and negative controls](../../../work/astra-cycle6-visuals/verify_final.json)

The full-body renders show little visible difference. The lateral section shows a 2.436 mm maximum sampled control-to-trial contour distance at depth, with up to 0.1 mm sampling uncertainty. Both 92-frame recordings decoded. Blender 4.5.11 LTS `4db51e9d1e1e`, Chromium 145.0.7632.6 and Three.js r170 agreed within 1.991 µm over 70,325 vertices at 11 poses. glTF Validator 2.0.0-dev.3.10 reported zero errors and one inherited warning. The ACE side stills show changing arm position and the oblique StrengthLog samples show clasped hands. Posterior tissue shape lacks a calibrated reference. The **54.038 mm** tissue change in the retained pelvis correction still requires human anatomy and movement review. [Reference packet](../../../reference-library/exercises/squat/air-squat.md) · [960 px section](../../../outputs/bodyweight-residuals/cycle6-posterior/consumers/right-lateral-bottom-section-960.png) · [320 px front](../../../outputs/bodyweight-residuals/cycle6-posterior/consumers/front-bottom-context-320.png) · [960 px side](../../../outputs/bodyweight-residuals/cycle6-posterior/consumers/side-bottom-context-960.png) · [Front loop](../../../outputs/bodyweight-residuals/cycle6-posterior/consumers/posterior-support-front-loop.mp4) · [Side loop](../../../outputs/bodyweight-residuals/cycle6-posterior/consumers/posterior-support-side-loop.mp4)

## Studio camera recovery

A missing recording previously triggered a full timed GLB build even when its verified ZIP contained the exact bytes. The builder now stages repairs and verifies the complete delivery against the receipt and provenance. A catalog click recovered a missing side recording and a truncated front ZIP. All 33 file hashes matched the pristine delivery and only the two damaged files were replaced. A repeat took 1.387 s. A wrong-camera archive, failed validation and a substituted validator revision all failed the repair checks. [Before](../../../work/astra-dec9-cycle6-camera/before.json) · [Repair and negative controls](../../../work/astra-dec9-cycle6-camera/camera-recovery.json)

Four builds reproduced four distinct GLBs and eight recordings byte for byte. All eight ZIPs reopened at 320 px. The independent root build reproduced the four-second Counterbalance GLB with its own parent evidence revision. The recorded journey shows the repair, camera switch, ZIP download and reopening of the exact side frame. [Four-recipe evidence](../../../work/astra-dec9-cycle6-camera/delivery.json) · [Root build](../../../work/astra-cycle6-knee/root-counterbalance-build.log) · [18.92-second walkthrough](../../../work/astra-cycle6-knee/journey/video/run-oON11d/squat-pose-review.mp4)

## Reproduction

Run on a prepared checkout with a fresh run name. The collision, dense-shape and family-bound commands each returned **2**. The motion and consumer checks returned **0**.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$dir = 'outputs/bodyweight-residuals/review-independent-knee'
$model = "$dir/squat-technical.glb"
python studio/squat_knee_support.py --run review-independent-knee --thigh .075 --calf .65
$sha = (Get-FileHash $model).Hash.ToLowerInvariant()
python studio/squat_residual_audit.py $model "$dir/crossings" --abdominal-control
python studio/squat_residual_shape.py $model $sha "$dir/shape.json"
python studio/squat_knee_bound.py $dir "$dir/family-bound.json"
python studio/squat_pelvis_verify.py motion $dir
python studio/squat_pelvis_consumers.py $model "$dir/consumers" --posterior-support --rejected
python studio/squat_timed_build.py --seconds 4 --arm-path counterbalance
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
~~~

The prepared checkout passed 357 Python and 11 Node tests. The six owner files, 49 historical review fingerprints and all 741 GLBs inventoried in Cycle 5 matched. [Python](../../../work/astra-cycle6-knee/python-full.log) · [Node](../../../work/astra-cycle6-knee/node.log) · [Custody](../../../work/astra-cycle6-knee/custody.json)

Next, address the distal forearm collar and chest hinge using the qualified static hold. For Studio, the remaining recovery case is loss of both a camera recording and its matching ZIP. Test regeneration of that camera from the verified timed GLB while preserving the other camera and its review revision. Movement, anatomy and public use await named review.

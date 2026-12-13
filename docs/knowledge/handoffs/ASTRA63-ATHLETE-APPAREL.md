# Astra 6.3 · MPFB athlete and apparel

**PARTIAL · Private air-squat preview only · 13 Dec 2026**

[Open Studio at depth](http://127.0.0.1:8765/studio/exercise_studio.html?athlete=rear&frame=48#air-squat) · [Compare poses](../../../work/overnight/astra63-apparel-20261212/independent-final-4dab98a-0600/review.html) · [Watch the rep](../../../work/overnight/astra63-apparel-20261212/independent-final-4dab98a-0600/Quick-Peek-v11.mp4) · [Measurements](../../../work/overnight/astra63-apparel-20261212/independent-final-4dab98a-0600/review.json) · [Earlier cycles](ASTRA63-ATHLETE-APPAREL-CYCLES.md)

Studio selects v11 `1d862733`. **The unanimated A-pose intersects the clothing on v11 and candidate v12 `e9444872`.** The four-second Counterbalance squat starts in a different pose. Hips and crotch stayed covered during sampled playback. Carry, gait and curl remain **BLOCKED** for apparel.

| Check | Status | Independent finding |
| --- | --- | --- |
| Grayscale | PASS | Equal RGB channels throughout the skin map. Original roughness texture unchanged. |
| Tee geometry | PARTIAL | Separate skinned mesh, 21,118 triangles. [Neutral crossings](../../../work/overnight/astra63-apparel-20261212/independent-final-4dab98a-0600/strict.json) include 410 tee/body and 86 tee self-pairs around the sleeves, collar and chest. |
| Shorts geometry | PARTIAL | Separate skinned mesh, 11,597 triangles. 228 shorts/body pairs near the neutral leg openings. Stiff cuffs at depth. |
| Branded UVs | PASS | Orange badge on the physical left chest, at least 40.3 mm off center. Cream/orange mountain and cross with **FORGED & SENT** reading left to right from behind. All 1,552 projections upright. |
| Animation | PASS | Original 163 joints and 489 wrist-control channels plus two garment tracks. All 5,988 sole vertices matched the timed source at 241 instants. |
| 960/320 px visuals | PARTIAL | Inspected front and rear at neutral, standing, descent, depth and rise in Chromium and Blender. No detachment or severe playback clipping. [V11 chest flecks in Blender](../../../work/overnight/astra63-apparel-20261212/independent-final-4dab98a-0600/shading/imported-chest-0.png) and small full-body lettering at 320 px. |
| Source integrity | PASS | All 8,414,336 wrist-control binary bytes preserved. Six owner files and backups, 2,886 historical GLBs, 575 MP4s and 205 ZIPs matched twice. |
| Commercial rights | BLOCKED | Owner-provided alpha-masked screenshot crops, all rights reserved. [Notices](../../../outputs/realistic-athlete/apparel-v11/ATTRIBUTION.md) exclude both from MIT and CC0. Commercial artwork check pending. |
| Human approval | BLOCKED | Appearance, anatomy, movement and release await human review. |

## Verification limits

Both opaque fabrics have roughness 0.82, normalized weights and matching Blender UVs. Zero garment crossings at 193 independent browser samples and 433 distinct Blender times. All 13,847 paired views cleared the marked bands. Edges stretched up to 1.97×. Unsampled times, other openings, containment and hip/knee deformation remain unresolved.

Three.js r170 and Chromium 145 matched Blender 4.5.11 within 2 µm at 97 instants. [Missing or stale proof](../../../work/overnight/astra63-apparel-20261212/independent-final-4dab98a-0600/live/journey.json) blocked the clothed default. Five Graphite round trips per width left zero tracked resources after teardown. Two legacy v1 files returned 404 on port 8765. A fresh server offered all three modes.

Python 3.13.7 reproduced v11 with `268abef`. Checkpoint `4dab98a` reserves v11 and builds v12. GLBs and six MP4s matched. [Two ZIP rebuilds](../../../work/overnight/astra63-apparel-20261212/independent-final-4dab98a-0600/archives.json) used the same eight reports. Four pixels in one rear still differed by one level, changing its manifest hash. Khronos found zero errors and one inherited warning per GLB.

[Node](../../../work/overnight/astra63-apparel-20261212/independent-final-4dab98a-0600/node.log) passed 42/42. [Python](../../../work/overnight/astra63-apparel-20261212/independent-final-4dab98a-0600/python.log) passed 544/545. [Line 145](../../../tests/test_athlete_apparel.py#L145) calls the removed `surface_frame` helper. No commit, push, merge, deployment or Flutter change by this review.

**Next** — Keep v11 selected. V12 fixed reversed normals during playback. Refit the collar, chest, sleeves and leg openings on a new derivative, update the normal test and rerun both pose checks.

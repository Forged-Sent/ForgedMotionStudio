# Natural hand closure and thumb opposition

2026-12-02 · FMS-11 · `codex/natural-hand-opposition`, based on `c59dc01`.

**Technical PASS for the tested bare-hand cycle. Visual PARTIAL. Human review
pending.** The closer thumb pose makes the whole hand read more like a relaxed
fist, especially in the palm and three-quarter views. In side profile, an open
pocket remains beside the index where the thumb settles. Keep this as a
bare-hand review candidate. Handhold, equipment grip optimization and bilateral
work remain blocked.

[Interactive comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-opposition-close-cycle-02) ·
[Five-phase matched renders](http://127.0.0.1:8765/outputs/hand-opposition/final-comparison/review.html) ·
[320-pixel video-only Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-opposition-close-cycle-02/capture-complete/preview.html) ·
[Animated candidate GLB](../outputs/hand-capabilities/deform-opposition-close-cycle-02/cycle-native.glb).

[Matched closed-hand views](../outputs/hand-opposition/final-comparison/sheet-closed.png) ·
[Open and half-closed views](../outputs/hand-opposition/final-comparison/sheet-open-half.png) ·
[Quarter and three-quarter views](../outputs/hand-opposition/final-comparison/sheet-quarter-threequarter.png) ·
[Palm MP4 frames](../outputs/hand-opposition/quick-peek-frames/palm-loop-frames.png) ·
[Side MP4 frames](../outputs/hand-opposition/quick-peek-frames/side-loop-frames.png) ·
[Full character context](../outputs/hand-capabilities/deform-opposition-close-cycle-02/capture-complete/cycle-context.png).

## Baseline and visual references

The control is `deform-knuckle-redistribution-02/cycle-native.glb`, SHA-256
`b2de25df841acc280d5a1ee8cf24a4c76222ca747025980f40a6e92a7cc19003`.
The selected cycle is `deform-opposition-close-cycle-02/cycle-native.glb`,
SHA-256 `2942b3d395bce596edfc784894841725c5ce7301017f3d43619122631537ce31`.
Before changing the rig motion, the actual browser export was examined from
the palm, back, side and three-quarter cameras at open, quarter, half,
three-quarter and full closure. The open thumb stays extended as the four
fingers curl. The wrist-to-forearm silhouette stays steady. The bare-hand
shape problem begins with thumb pose. The closed side view also exposes a
gap inside the curl. [Original five-phase contact sheet](../outputs/hand-opposition/baseline/sheet-open-quarter-half-threequarter-closed.png).

The previously cached North Tees photograph shows a full curl with the thumb
outside. The Sherwood Forest leaflet shows both the open hand and the thumb
over the curled fingers. The LibHand renders offer a separate view of relaxed
and closed silhouettes. They were used privately for qualitative comparison.
None supplies the hidden joint angles or exact contact distances for this hand.
[North Tees visual reference](https://www.nth.nhs.uk/resources/hand-therapy-tendon-gliding-exercises/) ·
[Sherwood Forest photographs, leaflet pages 4–5](https://www.sfh-tr.nhs.uk/media/stkjvbfk/pil202607-05-ule-upper-limb-exercises.pdf#page=4) ·
[Pinned LibHand reference images](https://github.com/libhand/libhand/tree/d4e85aea22cd4e591e97befb3a24ab37dcd05664/docs/images).

## Rig and three approaches

The exported hierarchy is `wrist.L → finger1-1.L → finger1-2.L → finger1-3.L`.
These form the CMC, MCP and IP proxies for this experiment. `metacarpal1.L`
is on the separate index chain. The thumb joints accept local 3D rotations.
This recipe uses a compound root rotation and one geometric flexion axis on
each distal joint. The axes come from the exported bone segments and the
neutral pad proxy. The existing bind matrices, segment lengths and wrist
track are retained. A fixed pivot cannot reproduce all living CMC mechanics.
Human imaging studies support coupled flexion and axial rotation during
opposition. The authored MPFB rotations are engineering coordinates.
[In-vivo CMC kinematics](https://pubmed.ncbi.nlm.nih.gov/28888568/) ·
[Coordinated thumb joint motion](https://pubmed.ncbi.nlm.nih.gov/16643926/) ·
[Exported axes, inverse binds and neutral joint positions](../outputs/hand-opposition/thumb-rig.json).

1. **Skeletal opposition.** Three thumb rotations bring the distal pad toward
   the radial side of the index. The isolated end pose has no detected proper
   crossings. The raw selected pose displaces nine wrist-boundary vertices
   by up to 0.241 mm because they carry small existing thumb weights. It fails
   the retained 0.01 mm isolation limit despite the good joint placement.
2. **Local skin-space correction.** Sparse pre-skin position and normal
   targets restore those nine vertices without changing their weights.
   The first wrist-corrected combined pose still compressed the edge
   `16774–43232` and its welded mate to 0.456× during approach and release.
   The edge mixes the thumb MCP and index metacarpal influences, with about
   16% and 35% index-metacarpal weight at its endpoints. The local web trial
   moves four exported positions by at most 0.113 mm over a smooth closure
   window. It passes the 361-sample screen and retains the same joint and
   final contact poses. [Web-corrected trial](../outputs/hand-capabilities/deform-opposition-cycle-03/opposition-validation.json).
3. **Surface-guided thumb placement.** A bounded search changed only thumb
   angles and ranked placements by actual exported pad-to-index triangle
   distance. The selected pose brings the thumb closer and passes the
   isolated and combined screens with the nine-vertex wrist correction.
   The selected export uses no web target. Its CMC sweep, lift, axial rotation,
   MCP flexion and IP flexion inputs are −9°, 30.643°, 23.835°, 27.015° and
   30.735°. The smooth thumb curve follows the four-finger timing after the
   initial curl. [Bounded pose search](../outputs/hand-opposition/closer-thumb-probe.json) ·
   [Separate isolated pose comparison](../outputs/hand-opposition/isolated-close-01/candidate-opposed-three.png).

## Whole-hand and contact assessment

| Closed pose measurement | Rounded-knuckle control | Selected candidate |
| --- | ---: | ---: |
| Thumb pad to index, closest sample | 39.04 mm | 2.00 mm |
| Thumb pad to index, median | 44.51 mm | 5.41 mm |
| Thumb pad to middle finger, median | 74.21 mm | 28.03 mm |
| Index pad to palm, median | 2.56 mm | 2.66 mm |
| Middle, ring and pinky pad to palm, medians | 2.74 / 2.67 / 2.76 mm | 2.74 / 2.67 / 2.76 mm |

The thumb metrics use a fixed distal pad patch. Earlier reports measured the
closest point over a larger distal thumb surface. The pad normals tend to
face the index in the selected pose. The fingertip witnesses retain exactly
the same decoded positions at every geometry check. The index clearance changes
slightly because the adjacent palm surface moves with the thumb. In the matched
renders the pads sit close to the palm. At quarter closure the thumb stays
open as the fingertips start to curl. By three-quarter closure it turns in
toward the index, with a gap still visible in side profile. The reference
views support evaluating the visible shape and reporting the measured pad
clearance. [Detailed contact evidence](../outputs/hand-capabilities/deform-opposition-close-cycle-02/opposition-validation.json).

The wrist joint transforms are exact. Within 10 mm of the wrist along the
hand axis, blended skin moves by up to 1.06 mm at closure. The larger
8.81 mm movement in the broadly weight-defined wrist mask is at the thumb
base, 23.4 mm distal to the wrist joint. The forearm view shows where the
thumb-base silhouette moves. [Wrist witness](../outputs/hand-opposition/wrist-witness.json) ·
[Before](../outputs/hand-opposition/final-comparison/control-closed-forearm.png) ·
[After](../outputs/hand-opposition/final-comparison/candidate-closed-forearm.png).

## Technical evidence

- The selected export passes 361 deformation phases and 121 collision phases.
  The hand edge range is 0.503644–1.949514. Outside-hand error stays below
  0.31 µm with no added seam separation. The open pose and loop are exact.
  Old nonthumb channels, original morph coefficients, base mesh, topology,
  weights and binds compare byte-for-byte or exactly after decoding. The PIP
  and PIP/DIP controls are byte copies of the validated files. The largest
  adjacent thumb key step is 0.731°. No newly reversed normal witnesses were
  detected in the CPU sample. The seven GLBs reproduce byte-for-byte across
  two builds. [Sampled numerical report](../outputs/hand-capabilities/deform-opposition-close-cycle-02/opposition-validation.json) ·
  [Rebuild comparison](../outputs/hand-opposition/rebuild-and-wrist.json).
- The dense screen passed 5,761 deformation and collision phases with the
  original limits and 49 cross-checks against the original collision scan.
  Overall edge ratios ranged from 0.503644 to 1.949514, with the thumb web
  ranging from 0.506076 to 1.801515. The largest outside-hand shift was
  0.311 µm with zero added seam separation. Both crossing counts were zero
  and the loop endpoints matched exactly. Continuous collision, coplanar
  overlap and containment require separate checks.
  [Dense report](../outputs/hand-capabilities/deform-opposition-close-cycle-02/opposition-dense.json).
- Blender 4.5.11 passes 32 sampled checks across six files, including the prior
  compression region. Maximum vertex and joint errors are 1.358 and 1.009 µm.
  The browser passes all six cases with up to 0.204 µm position error. Rotation,
  play, pause, stepping, resource checks and the video-only preview pass. The
  four MP4s are six seconds at 320×320. Khronos validation on those six files
  and the raw skeletal derivative reports zero errors with five inherited
  hierarchy and zero-weight warnings per file. [Blender report](../outputs/hand-capabilities/deform-opposition-close-cycle-02/web-native.json) ·
  [Browser report](../outputs/hand-capabilities/deform-opposition-close-cycle-02/capture-verified/report.json).
- All 272 unit tests and eight viewer loading regressions pass. The viewer's
  Quick Peek link plays four looping videos with preview-page requests limited
  to the page and its media. The final preservation audit verifies 21,639
  prior files and the separate 1,139-file equipment baseline.
  [Tests](../outputs/hand-opposition/tests-final.log) ·
  [Viewer regressions](../outputs/hand-opposition/viewer-regression-final.log) ·
  [Quick Peek navigation](../outputs/hand-opposition/quick-peek-navigation.log) ·
  [Matched capture check](../outputs/hand-opposition/final-viewer-check/report.json) ·
  [Hash audit](../outputs/hand-opposition/preservation-final.json).

The first isolated packaging attempt exposed a held STEP track. The first
animated build exposed a floating-point overshoot at the easing boundary.
Both were corrected and rebuilt under fresh run names. The earlier wrist-only
animation with failed web strain remains available as comparison evidence.

## Decision

Keep the MPFB candidate for review as a relaxed closure. The measured web
compression and wrist drift are tied to mixed skin influences. The rig provides
three usable thumb rotation joints. Joint placement, topology and proportions
remain unisolated as causes of the residual side opening. For a tighter full
fist, compare one better-rigged hand in isolation before further MPFB correction.

| Path | What is established | What would justify further work |
| --- | --- | --- |
| Continue MPFB | The calibrated three-joint thumb works for the selected gentle closure. Native and browser export reuse the existing anatomy and motion. | A measured pose or skinning change closes the remaining index-side pocket while preserving the wrist, finger tracks, pad seating and technical gates. |
| Compare an independently rigged hand | The existing LibHand renders and loaded model provide a qualitative comparison. Wrist attachment, deformation and clearance for a Studio integration still need verification. | An independently fitted hand improves the complete fist at the same scale and camera angles, passes the same web, pad and parity checks, and can attach to the wrist with preserved anatomy. |

Start with neutral, half-closed and fully closed frames. Keep the two models
independently selectable for that comparison. A hand replacement requires
separate architecture, rights and human review.

## Reproduce locally

Use the pinned rounded-knuckle output and fresh run names.

```powershell
$angles = @(-9, 30.643, 23.835, 27.015, 30.735)
python studio/hand_opposition_experiment.py --isolate --run deform-opposition-isolated-repro --angles @angles
python studio/hand_opposition_experiment.py --run deform-opposition-cycle-repro --from-isolation deform-opposition-isolated-repro --angles @angles
python studio/hand_opposition_experiment.py --run deform-opposition-cycle-repro --dense
python studio/hand_mcp_web_native.py --run deform-opposition-cycle-repro --extra-phase 1.881127670420705 --extra-phase 1.916666666666667 --extra-phase 4.083333333333333
Get-ChildItem outputs/hand-capabilities/deform-opposition-cycle-repro/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python -m unittest discover -s tests -v
python -m http.server 8765 --bind 127.0.0.1
# In a second terminal:
node studio/hand_opposition_capture.mjs deform-opposition-cycle-repro opposition-repro
node studio/hand_mcp_web_capture.mjs deform-opposition-cycle-repro capture-complete
node studio/hand_viewer_reliability_check.mjs
```

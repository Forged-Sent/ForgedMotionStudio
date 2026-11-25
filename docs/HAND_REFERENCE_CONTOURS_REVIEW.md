# Exact-reference finger contours

2026-11-25 · continuation of `884ad57` · `codex/hand-reference-contours`.

**Scoped deformation PASS; overall capability PARTIAL; natural fist and human
approval pending.** The original mixed PIP/DIP compression is resolved in the
exact reference for the unchanged full-fist clip. Finger contours change modestly;
this is not an anatomically approved fist. Handhold and bilateral work remain
blocked. The passing PIP fixture and compact corrective libraries are unchanged.

## Inspect

- [Exact-reference comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-contours-04).
- [Four 320 px looping previews](http://127.0.0.1:8765/outputs/hand-capabilities/deform-contours-04/capture-complete/preview.html).
- [Matched palm comparison](../outputs/hand-capabilities/deform-contours-04/capture-complete/palm-comparison.png),
  [side comparison](../outputs/hand-capabilities/deform-contours-04/capture-complete/side-comparison.png),
  [three-quarter comparison](../outputs/hand-capabilities/deform-contours-04/capture-complete/three-comparison.png).

The left model is the previous exact reference; the right uses the new profile.
Both use the same mesh, pivots, angles, lighting and cameras. The camera metadata
now comes from the actual `thumb-plane-m20` input, rather than the first unrelated
manifest entry. Some views still include the other hand/body; rotation is available.

This is the existing development CPU reference path. The two skeleton GLBs supply
rig/animation, **not the corrected surface by themselves**. Hashed eight-influence
sidecars provide the authoring weights; no new compact corrective basis was fitted
and no production skinning engine was introduced. Live arbitrary poses explicitly
lose the sampled clip's PASS label.

## Cause and bounded correction

The original witness, edge 51739–66031, fails with only middle PIP84° + DIP49°:
ratio **0.472414**. Either joint alone passes; MCP motion is unnecessary. This is
within one finger's proximal/middle/distal chain, distinct from the previous
compact library's cross-digit approximation error.

Controlled tests kept the endpoint pose and pivots fixed. Removing support overlap
fixed this witness but caused a full-hand minimum of 0.3168. Smoothstep transitions
also failed. Symmetric widening passed the target clip but introduced a pinky
palm regression at MCP60°/PIP90°: maximum edge ratio **2.0271**, exceeding 2.0.
That regression became a failing test before refinement.

The retained profile widens only the **distal PIP half-support and proximal DIP
half-support**. Their thickness-derived scale is 2.1; the other half-supports and
MCP remain 1.8. The proximal PIP boundary entering the palm is preserved. This
reduces gradients where the original two-joint failure occurs without recruiting
the new pinky/palm influences. The piecewise-linear profile is continuous, with
a slope change at the joint centre; it is not a claim of anatomically measured
weight distribution. Geometry, topology, bind transforms, thumb articulation and
all target angles are unchanged. Original scalar calibration behavior reproduces
the frozen reference exactly.

Implementation: [profile/build](../studio/hand_reference_contours.py),
[calibration](../studio/hand_rig_calibration.py),
[actual-sidecar validator](../studio/hand_reference_contours_validate.py),
[held-out screen](../studio/hand_reference_contours_screen.py), and
[regressions](../tests/test_hand_reference_contours.py).

## Evidence and limits

| Check | Result |
| --- | --- |
| Unchanged full-fist clip, 361 samples | Baseline 101 failed samples, min **0.472402**; candidate **0 failed**, min **0.573750**, max **1.801515** |
| Independently timed clip, 361 samples | Candidate **0 failed**, min **0.586904** |
| Five collision checkpoints per clip | Zero proper crossings for candidate; not a continuous collision guarantee |
| Loop | Within existing 10 µm tolerance |
| Held-out screen, 36 poses | No previously passing pose regressed; three candidate poses still fail |
| Native Blender, seven poses | Geometry PASS: worst hand **2.78743 µm**, weights exact; overall **PARTIAL** due existing rest-matrix component error **1.68085e-5** |
| Browser correspondence | PASS, 9,987 vertices × 11 phases × four cases; maximum **1.59621 µm**, within 10 µm |
| Automated tests | **222 PASS**, including mixed-joint, unchanged geometry/palm ownership and pinky regression tests |
| Preserved PIP browser regression | PASS, including original scoped PIP result; stale/mismatched status checks PASS |
| Preservation | **12,960 files unchanged**, including all 1,139 original baselines and six pre-existing user edits |

Detailed results: [trajectory validation](../outputs/hand-capabilities/deform-contours-04/reference-validation.json),
[held-out screen](../outputs/hand-contours/heldout.json),
[native report](../outputs/hand-reusable/native-contours-final/report.json),
[browser capture](../outputs/hand-capabilities/deform-contours-04/capture-complete/report.json),
[tests](../outputs/hand-contours/tests-final.log),
[preservation](../outputs/hand-contours/preservation-final.json).

The final capture verifies four recovered MP4s (320×320, 180 frames, six seconds),
video-only playback, frame stepping, live-pose status isolation and bounded reload
resources. Sampled CPU reference updates were 21.7–34.1 ms on this desktop; no
mobile/GPU performance claim is made. Skeleton playback has zero morph-array
storage, but it relies on the separate CPU reference rather than standard glTF
surface deformation. A Windows process interruption and stopped server interrupted
the first capture; `capture-complete` contains the completed checks. Earlier
interrupted/failed reports remain intact.

The final default scalar calibration is bit-identical to the frozen reference.
The captured baseline reconstruction predates that compatibility fix and differs
in weight components by at most 1.1921e-7; the actual sidecar was independently
validated. The candidate sidecar matches the final profile exactly. See
[provenance](../outputs/hand-contours/final-provenance.json). This rounding correction
does not alter the new profile or any protected PIP artifact.

The held-out failures reduce to **middle MCP60° alone**, edge 38395–47559, ratio
approximately **0.496346**. Those vertices mix index/middle palm-web influences.
This existed before the new profile and remains unresolved; the slider range is
not a safe anatomical domain. Exact-reference improvement also does not repair
the previous compact approximation automatically.

The geometric gates retain 0.5–2.0 ordinary-edge ratios and the existing area and
collision rules. Smaller nonzero edges are separately reported; unsigned area
ratios do not prove absence of local inversion, natural volume or skin folds.
The validator measures the actual hybrid surface: DQS8 in the selected core and
unchanged runtime4 LBS elsewhere. Tests no longer substitute recalibrated four-slot
weights for that runtime boundary.

Agent inspection of palm, dorsal, side and three-quarter renders finds less local
kinking but only a modest contour improvement. Thick rounded fingers, weak joint
landmarks and the unchanged thumb placement remain. A qualitative
[official fist photograph](https://www.nth.nhs.uk/resources/hand-therapy-tendon-gliding-exercises/)
was inspected privately; it supplies no joint angles, timing, medical instruction
or redistribution grant. Visual quality remains **PARTIAL**, human approval pending.
The [visual review record](../outputs/hand-contours/visual-review.json) hashes the
inspected comparison images and decoded MP4 frames.

## Reproduce and continue

Use fresh run names to preserve evidence. Existing Python, Blender and local
Three/Playwright dependencies suffice; no packages were installed.

```powershell
python studio/hand_reference_contours.py --run deform-contours-new
python studio/hand_reference_contours_validate.py --run deform-contours-new
python studio/hand_reusable_native_reference.py --run native-contours-new --candidate
# Native exit 2 is PARTIAL, not success.
python -m http.server 8765 --bind 127.0.0.1
# Another shell:
node studio/hand_reference_contours_capture.mjs deform-contours-new capture-complete
python -m unittest discover -s tests -v
```

Next, isolate the index–middle MCP/web ownership defect while preserving this
new two-joint regression fixture. Then refine natural joint contour and thumb
closure with explicit visual review. Do not resume Handhold, cylinder fitting,
bilateral optimization or exercise promotion yet.

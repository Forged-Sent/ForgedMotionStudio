# Second MPFB knuckle and crease pass

2026-11-28 · branch `codex/hand-contour-refinement` · parent `0561ad2`.

**Sampled technical PASS. Visual PARTIAL. Human approval pending.**

The [first contour correction](HAND_KNUCKLE_CREASES_REVIEW.md) is the control.
The balanced second pass gives the PIP crown a broader crest and clearer
transitions into the finger shafts in close-up. The palm-side fold follows a
shallow curve. It remains difficult to see at full closure. The whole-hand
difference is small and the silhouette still reads as rounded. **Visual PARTIAL.**
Human approval is pending. Handhold and bilateral work remain blocked.

## What changed

The cached oblique fist photograph and actual previous captures were reviewed.
The photograph guides the qualitative goal of a compact silhouette and subtle
folds. The shape dimensions come from the engineering fixture and its neutral
joint coordinates.

The candidate adds one sparse position and normal morph on top of the previous
passing clip. A broad dorsal PIP crown is paired with shallower regions on its
proximal and distal sides. A low palmar groove and smaller lip follow a curve
scaled by each finger's fixed neutral width. Joint angles, the original corrective
tracks and their coefficients are carried through. The residual uses the same
late-closure activation as the first pass. The shared exporter is reused for the
pilot and the final comparison.

Both the balanced and pronounced variants passed the static screens. The
pronounced variant made the outer outline more segmented in the close-up.
Its maximum edge ratio was 1.987620, compared with 1.965072 for the balanced
variant under the same 2.0 gate. Its maximum static displacement was 0.863 mm,
compared with 0.552 mm for the balanced variant. The balanced variant was chosen
for the animated test. The final report keeps the
signed authored offsets for the crown, each shoulder and the fold in separately
defined neutral bands. They describe the input scalar field before weld averaging,
not anatomical crease depths. Bone-local deformation and dihedral witnesses
describe the decoded surface. Visible quality is judged in matched renders.

## Preserved behavior

- Source geometry, binds, repaired skin weights, original joint tracks and all
  previous morph coefficients are preserved. The two PIP and PIP/DIP comparison
  pairs are exact copies of the passing controls.
- The thumb, outside-hand surface, pad and tip proxies, palm and contact
  neighborhoods retain their positions. The pad statistics and facing scores
  are compared directly at the same times. Approximate closed pad medians remain
  2.56, 2.74, 2.67 and 2.76 mm for index through pinky.
- Existing deformation, collision, isolation and correspondence limits apply.
  The motion is sampled. The intersection screen excludes coplanar overlaps and
  containment. Engine parity measures positions and joints. The separate normal
  and seam audit measures the decoded contour support and its boundary.

The decoded candidate passes 361 deformation samples with edge ratios from
0.571569 to 1.965072. Maximum correspondence error to the intended additive
field is 0.066 µm. Zero proper or margin crossings are detected at 133
checkpoints, and no affected face reverses at the deformation samples. The loop
closes exactly. Protected positions are exactly equal at 462 sampled times,
and all eight pad contact comparisons match. The separate CPU normal check spans
1,790 halo vertices at seven times and gives minimum geometric agreement of
0.99977 by normal dot product. No added seam separation is measured in 159
moved split-position groups.

The eight-phase cumulative comparison measures up to 0.555 mm added motion from
this pass and 1.090 mm from both contour passes together. These maxima come from
the sampled animated surfaces, with the pre-crease pad-seating clip retained as
the common reference. The unit suite passes all 257 tests. The preservation
audit found no changes in 18,259 existing files or the original 1,139-file
baseline.

Blender 4.5.11 passes 28 sampled checks across eight GLBs. Maximum surface
correspondence error is 1.358 µm. glTF validation reports zero errors per file
with the same five hierarchy and zero-weight-index warnings.
Three.js passes all eight files with maximum position discrepancy of 0.204 µm.
Playback, stepping, rotation, asset reloading and video-only Quick Peek checks
pass. The browser run provides 33 screenshots and four 320-pixel videos. The
decoded closed preview confirms that the visual difference remains subtle at
that size.

## Review and reproduce

- [Interactive comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-contour-refine-01). Click **Load comparison** and select **PIP close-up** to inspect the joint.
- [Balanced close-up](../outputs/hand-contour-refinement/pilot-full-joint.png), [pronounced close-up](../outputs/hand-contour-refinement/pilot-pronounced-joint.png) and [looping Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-contour-refine-01/capture-complete/preview.html).
- Animated matched close-ups [during closure at 2.1 s](../outputs/hand-contour-refinement/closing-joint.png) and [at full closure](../outputs/hand-contour-refinement/closed-joint.png).
- [Animated GLB](../outputs/hand-capabilities/deform-contour-refine-01/cycle-native.glb), [pilot measurements](../outputs/hand-capabilities/deform-contour-refine-pilot/crease-validation.json) and [cycle validation](../outputs/hand-capabilities/deform-contour-refine-01/crease-validation.json).
- [Normal and seam audit](../outputs/hand-capabilities/deform-contour-refine-01/crease-boundary-audit.json) and [cumulative displacement](../outputs/hand-contour-refinement/cumulative.json).
- [Unit test output](../outputs/hand-contour-refinement/tests.log) and [preservation audit](../outputs/hand-contour-refinement/preservation.json).
- [Blender import report](../outputs/hand-capabilities/deform-contour-refine-01/flexion-native.json).
- [Browser report](../outputs/hand-capabilities/deform-contour-refine-01/capture-complete/report.json), [screenshot gallery](http://127.0.0.1:8765/outputs/hand-capabilities/deform-contour-refine-01/capture-complete/review.html) and [decoded 320-pixel frame](../outputs/hand-contour-refinement/closed-preview.png).

Use a fresh output name. The source is the pinned `deform-knuckle-crease-01` run.

```powershell
python studio/hand_contour_refinement.py --run deform-contour-refine-new
python studio/hand_knuckle_creases.py --audit-run deform-contour-refine-new
python studio/hand_mcp_web_native.py --run deform-contour-refine-new --report flexion-native.json
Get-ChildItem outputs/hand-capabilities/deform-contour-refine-new/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python -m http.server 8765 --bind 127.0.0.1
# In another shell:
node studio/hand_mcp_web_capture.mjs deform-contour-refine-new capture-complete
python -m unittest discover -s tests -v
```

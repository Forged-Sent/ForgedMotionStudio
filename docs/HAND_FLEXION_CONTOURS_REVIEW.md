# Middle-finger flexion plane and fuller closure

2026-11-26 · branch `codex/hand-flexion-contours` · parent `a96ef24`.

**Sampled technical PASS; agent visual PARTIAL; human/anatomical approval PENDING.**
The selected experiment aligns middle-MCP flexion to a neutral-geometry plane
and adds 15° of MCP closure to the four fingers. The hand closes more compactly,
but is not yet a convincing natural full fist. Passing PIP/DIP behavior, mesh,
weights, thumb, equipment and tolerances are preserved. Handhold and bilateral
work remain blocked. Nothing is promoted into an approved animation baseline.

## Plane review and bounded decisions

The [previous native-X experiment](HAND_MCP_WEB_REVIEW.md) improved web compression,
but its trajectory needed review. The new diagnostic frame uses calibrated
middle MCP→PIP as longitudinal direction and the index→ring root separation,
orthogonalized against wrist→middle MCP and the longitudinal direction, as its
transverse axis. Its sign follows native +X. This is a geometric proxy using
inherited estimated pivots, not a measured anatomical axis.

The resulting local middle-MCP axis is `[0.994124089, 0.056913303, 0.092076988]`.
At isolated MCP60, proximal lateral displacement is **+3.911 mm** for the original
inferred axis, **−2.428 mm** for native X and approximately **0.000017 mm** for
the geometric plane. Corresponding out-of-plane angles are +6.117°, −3.792°
and approximately 0°. This confirms native X reverses lateral drift rather than
establishing anatomical alignment. Zero drift in a constructed plane is not
independent anatomical validation.

Three bounded strategies were tested:

1. Middle-MCP plane correction: retained as an experimental pose convention.
2. Fuller closure: retain **MCP +15° only** in the coupled path. Index/middle/ring/
   pinky targets `(MCP, PIP, DIP)` are `(69,78,42)`, `(74,84,49)`, `(71,81,47)`
   and `(66,76,43)` degrees. PIP/DIP targets and thumb tracks are unchanged.
3. Narrower PIP/DIP weight-transition contour: **not adopted**. Its small visual
   benefit reduced minimum edge margin from approximately 0.574 to 0.535.
   It remains a separately labeled comparison, not the selected profile.

Adding another 5° at PIP and DIP alongside MCP +15° passes edge deformation but
produces **161 margin crossings**. It is rejected and covered by a regression.
The selected coupled path has no crossings at its five sampled checkpoints.
**Isolated middle MCP74 still fails** (minimum edge ratio 0.443988); the coupled
path's PASS must not be applied to arbitrary poses, independent sliders or solvers.

Reference context: the previously cached [NHS tendon-gliding imagery](https://www.nth.nhs.uk/resources/hand-therapy-tendon-gliding-exercises/)
was inspected qualitatively. Its oblique view cannot establish the MCP plane or
angles. The pictured thumb is extended upward; a wrapped thumb is not inferred
as mandatory from that image. This clarifies the previous report's description
of the reference thumb. No third-party photograph is redistributed.

## Technical evidence and its scope

| Check | Observed result |
| --- | --- |
| Exact hybrid profiles | 12 trajectories × 361 samples PASS; five collision checkpoints each, zero crossings |
| Preserved isolated PIP / PIP-DIP | Minimum ordinary-edge ratios 0.586904 / 0.573777; selected surfaces bit-identical |
| Decoded six-second cycles | 361 samples each PASS; candidate edge range 0.573762–1.883342; zero loop displacement |
| Fixed-path approximation | Candidate maximum 2.878 µm; baseline 2.564 µm over declared probes |
| Blender 4.5.11 | 16 cases / 52 time checks; maximum surface 1.383 µm and joint-head 1.009 µm |
| Three.js | 16 cases; 9,987 vertices, three static/11 animated phases; maximum 0.204 µm |
| glTF validator | All 16 files: zero errors, one existing non-root-skinned-mesh warning each |
| Unit suite | **238 tests PASS**, 68.052 seconds |
| Preservation | **14,012 existing files unchanged**, including six user edits; original **1,139 unchanged** |

Original limits remain: ordinary-edge ratio 0.5–2.0, area ratio 0.1, crossing
margin 0.1 mm and correspondence 10 µm. Collision checks do not prove continuous
clearance, coplanar-overlap safety or containment. Native surface comparison uses
symmetric nearest vertices. Normal-vector parity is not independently certified.
The inherited strict native-reference rest-matrix **PARTIAL** remains unchanged;
the imported-GLB check (maximum component 8.73208e−6) does not supersede it.

The cycles have **721 keys at 120 Hz** and 65 pre-skin morph targets. The 361 decoded
deformation samples are every other key, **not half-key samples**. An additional 37
half-key probes check approximation only. The original cycle report's sampling
description predates the 120 Hz export; the [guarded recheck and scope correction](../outputs/hand-capabilities/deform-flexion-03/guarded-reference-recheck.json)
rechecks those probes on the immutable exports, records source revisions and
rejects nonfinite errors. A 30 Hz trial had 41–46 µm between-key error and was not
selected. No continuous-time proof is claimed.

Evidence: [exact profiles, run01](../outputs/hand-capabilities/deform-flexion-01/flexion-validation.json),
[plane/closure/palm audit](../outputs/hand-capabilities/deform-flexion-03/flexion-audit.json),
[decoded cycles](../outputs/hand-capabilities/deform-flexion-03/cycle-validation.json),
[native](../outputs/hand-capabilities/deform-flexion-03/flexion-native.json),
[browser](../outputs/hand-capabilities/deform-flexion-03/capture-complete/report.json),
[tests](../outputs/hand-flexion/tests-final.log),
[export provenance](../outputs/hand-flexion/provenance.json),
[preservation](../outputs/hand-flexion/preservation-final.json).

## Visual assessment and performance

Matched palm, dorsal, side and three-quarter views,320-pixel silhouettes and
decoded MP4 frames were inspected. Closure is visibly more compact; middle-root
alignment improves in the chosen geometric frame. Rounded knuckles, weak creases,
remaining palm gaps and the unchanged extended thumb still prevent a convincing
natural fist. The narrower contour trial did not justify its reduced margin.
The [visual record](../outputs/hand-flexion/visual-review.json) identifies inspected
images by hash; the 71-image gallery does not imply 71 independent approvals.

Sampled terminal-finger→palm minimum distances decreased as follows:

| Finger | Baseline | Candidate |
| --- | ---: | ---: |
| Index | 12.15 mm | 0.90 mm |
| Middle | 15.41 mm | 4.93 mm |
| Ring | 12.16 mm | 2.06 mm |
| Pinky | 10.58 mm | 2.64 mm |

These are unsigned distances from terminal 5% majority-distal vertices to
majority-palm triangles, not pad-contact coverage or acceptance. They expose the
remaining floating appearance rather than certify contact. Thumb tracks and the
majority-thumb surface remain unchanged (zero measured displacement).

Each cycle GLB is approximately 20.23 MB; morph arrays occupy 110,696,040 bytes per
viewer slot. Build plus decoded validation took 105.88 / 91.41 seconds for baseline/
candidate. This fixed-path bake is not a compact runtime library. Resource reload
checks retained one geometry, two textures and two shader programs per slot.
Four 320×320, 180-frame, six-second MP4s are 52–60 KB each. Video-only Quick Peek
requests no GLB or Three.js. No mobile performance claim is made.

## Review and reproduce

- [Interactive before/after viewer](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-flexion-03): playback, pause, scrub, step and orbit; static controls disable time playback.
- [Lightweight looping Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-flexion-03/capture-complete/preview.html) · [71-image gallery](http://127.0.0.1:8765/outputs/hand-capabilities/deform-flexion-03/capture-complete/review.html).
- Matched [palm](../outputs/hand-capabilities/deform-flexion-03/capture-complete/full-palm.png), [side](../outputs/hand-capabilities/deform-flexion-03/capture-complete/full-side.png), [three-quarter](../outputs/hand-capabilities/deform-flexion-03/capture-complete/full-three.png) screenshots.
- Animated [baseline GLB](../outputs/hand-capabilities/deform-flexion-03/cycle-original.glb) / [candidate GLB](../outputs/hand-capabilities/deform-flexion-03/cycle-native.glb).
- Candidate MP4: [palm](../outputs/hand-capabilities/deform-flexion-03/capture-complete/cycle-candidate-palm.mp4) / [side](../outputs/hand-capabilities/deform-flexion-03/capture-complete/cycle-candidate-side.mp4).

The inherited `-native` filename suffix denotes the right comparison slot; in
this run it contains the **geometric-plane candidate**, not the native-X baseline.
Shared skeleton/export and native/browser validation code is reused. The frozen
arbitrary-pose corrective library and production defaults are not refitted.
Use a fresh run name; generated evidence is ignored by Git:

```powershell
python studio/hand_flexion_contours.py --run deform-flexion-new
python studio/hand_flexion_contours.py --run deform-flexion-new --audit
python studio/hand_flexion_contours.py --run deform-flexion-new --validate
python studio/hand_flexion_contours.py --run deform-flexion-new --cycles
python studio/hand_mcp_web_native.py --run deform-flexion-new --report flexion-native.json
Get-ChildItem outputs/hand-capabilities/deform-flexion-new/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python -m http.server 8765 --bind 127.0.0.1
# In another shell, with the local server running:
node studio/hand_mcp_web_capture.mjs deform-flexion-new capture-complete
python -m unittest discover -s tests -v
```

Next: obtain a named visual review of the plane and closure, then investigate
finger-specific palm approach and natural joint contours without broadening the
passing PIP/DIP correction. Thumb closure remains a separate task. Preserve the
isolated-MCP failure as a diagnostic; do not resume Handhold, equipment fitting
or bilateral optimization on the strength of this coupled-path PASS.

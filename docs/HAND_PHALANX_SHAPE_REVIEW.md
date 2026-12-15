# MPFB finger-shaft silhouette experiment

2026-12-01 · local overnight comparison from `7bcb320`.

The [second contour pass](HAND_CONTOUR_REFINEMENT_REVIEW.md) is the control.
Tapering the exposed shafts makes the outline a little less bulbous in side and
joint close-ups. The palm-side fold remains subtle and the full-fist silhouette
still needs visual review. **Sampled technical PASS. Visual PARTIAL.** Human
approval remains pending, with Handhold and bilateral work blocked.

The closed-pose residual focuses on both phalanx shafts, where earlier tests
focused on building a crown. Length and radius come from the original calibrated
joint frames. Distance along the welded skin tapers the field over 4 mm where it
approaches a protected neighborhood. This keeps the fade on the same surface even
where different fingers nearly touch. A separate palmar fold is scaled by fixed
neutral finger width. The moderate preset combines both corrections.

The shaft-only, moderate and stronger variants all pass the static geometry and
crossing checks. The stronger version removes more volume and turns the steepest
affected face farther away from the prior surface. The moderate preset had the
cleaner outline in matched side and PIP views. The measured closed-surface change
is 0.680 mm at most in the moderate preset and 1.005 mm in the stronger trial.
The reference photograph supports qualitative contour review. It cannot resolve
the internal crease geometry or supply numerical targets.

The new sparse POSITION/NORMAL target preserves the prior GLB binary, repaired
skin, joint tracks and existing morph coefficients. Both isolated PIP and
PIP/DIP pairs are byte copies of the passing controls. Contact proxies and their
adjacent faces, the thumb and the unaffected body remain frozen.

- The selected cycle has zero detected crossings at 133 checkpoints. It passes
  361 deformation samples with a 0.571569–1.956669 edge range and 462 sampled
  checks of fixed geometry. The loop closes exactly, the eight contact
  comparisons match, and maximum additive-field error is 0.078 µm.
- The separate CPU normal and seam audit passed. The scope is sampled fixed-path
  geometry with an existing position/parity limit of 10 µm. Coplanar overlap,
  containment and continuous clearance remain outside the intersection screen.
- Blender passes the eight files, and browser parity, playback, reloading and
  Quick Peek were exercised. glTF validation reports zero errors per file with
  the inherited hierarchy/zero-weight-index warnings.
- Higher density checks are separate evidence. The shaft candidate and earlier
  control each have an immutable 721-key source and a sweep over its keys and
  midpoints. Neither sweep changes the authored files.

[Interactive comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-shafts-01) ·
[Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-shafts-01/capture-complete/preview.html) ·
[Animated candidate GLB](../outputs/hand-capabilities/deform-shafts-01/cycle-native.glb)

[Closed side comparison](../outputs/hand-reliability/shafts-full-side.png) ·
[Joint comparison](../outputs/hand-reliability/shafts-full-joint.png) ·
[Pilot measurements](../outputs/hand-capabilities/deform-shafts-pilot/crease-validation.json) ·
[Cycle validation](../outputs/hand-capabilities/deform-shafts-01/crease-validation.json) ·
[Normal and seam audit](../outputs/hand-capabilities/deform-shafts-01/crease-boundary-audit.json) ·
[Browser report](../outputs/hand-capabilities/deform-shafts-01/capture-complete/report.json) ·
[Blender report](../outputs/hand-capabilities/deform-shafts-01/flexion-native.json)

```powershell
python studio/hand_phalanx_shape.py --run deform-shafts-new
python studio/hand_knuckle_creases.py --audit-run deform-shafts-new
python studio/hand_cycle_reliability.py --run deform-shafts-new --name shaft-key-audit-new
python studio/hand_mcp_web_native.py --run deform-shafts-new --report flexion-native.json
# With the project served on 127.0.0.1:8765:
node studio/hand_mcp_web_capture.mjs deform-shafts-new capture-complete
```

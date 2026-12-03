# MPFB late thumb opposition and side clearance

2026-12-02 · FMS-11 · `codex/mpfb-fist-opposition-refinement` from `01a2379`.

**Technical PASS for the sampled bare-hand cycle. Visual PARTIAL. Human review
pending.** The refined thumb pad sits closer to the index and the closed side
opening narrows. The thumb still settles beside the index and a visible pocket
remains. The original bare-hand cycle remains the passing checkpoint. Handhold,
equipment gripping and bilateral fitting remain blocked.

[Interactive comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-opposition-refinement-01) ·
[Five-phase matched views](http://127.0.0.1:8765/outputs/hand-opposition/refined-01/review.html) ·
[320-pixel video-only Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-opposition-refinement-01/capture-complete/preview.html) ·
[Animated GLB](../outputs/hand-capabilities/deform-opposition-refinement-01/cycle-native.glb).

[Closed comparison](../outputs/hand-opposition-refinement/closed-comparison.png) ·
[Closed frames decoded from the 320-pixel MP4s](../outputs/hand-opposition-refinement/closed-320-comparison.png).

## What controls the remaining opening

The control is a byte copy of `deform-opposition-close-cycle-02/cycle-native.glb`
with SHA-256 `2942b3d395bce596edfc784894841725c5ce7301017f3d43619122631537ce31`.
The refinement SHA-256 is `7571364327e8d53d9b1a29e6d6c357256f588637c22c0b61f4228eef9f084b55`.
The same side camera shows the pocket under the curled index. Rays along the
edge identify an inner rim with mostly low thumb influence and an opposite
rim with sections carrying zero thumb influence. This constrains how much a
thumb rotation can change the visible opening with the four fingers held.
[Passing MPFB review](HAND_THUMB_OPPOSITION_REVIEW.md) ·
[Independent rig comparison](HAND_INDEPENDENT_FIST_REVIEW.md).

The Sherwood Forest photographs show a closed hand with the thumb curling
over its fingers. They supplied a visual comparison for silhouette and thumb
direction. Joint values were selected on the exported MPFB surface.
[Photographic reference, leaflet pages 4–5](https://www.sfh-tr.nhs.uk/media/stkjvbfk/pil202607-05-ule-upper-limb-exercises.pdf#page=4).

## Isolated pose and skin adjustments

- The first bounded five-axis search at full closure screened 1,034 thumb
  placements. Three alternatives with suitable clearances passed the first
  movement spot checks. Their visible aperture remained close to the control.
  [Five-axis screen](../outputs/hand-opposition-refinement/five-axis-screen.json).
- The selected motion settles only the three thumb rotation channels between
  2.02 and 2.48 seconds and mirrors the change through release. It uses −6.454°,
  32.193°, 24.446°, 24.834° and 28.314° in the existing CMC sweep, lift, axial,
  MCP flexion and IP flexion coordinates. The preceding keys and the other
  finger channels remain exact. A sparse residual rebalances the nine
  wrist-boundary vertices against the passing surface.
  [Paired pose and web fit](../outputs/hand-opposition-refinement/joint-web-fit.json).
- A pose-driven contour target moves the mixed-influence thumb-side web toward
  the pocket. It reaches **0.954 mm** at 106 exported positions with an
  area-weighted normal update. It stays inside the previous 1 mm local
  authoring bound. The compact falloff uses a welded mask and preserves
  the pad and tip witnesses. The original rest mesh, bone lengths, bind
  matrices, skin weights and old morph targets remain in the export.
  [Web trials](../outputs/hand-opposition-refinement/web-patch-screen.json) ·
  [Selected export evidence](../outputs/hand-capabilities/deform-opposition-refinement-01/opposition-validation.json).

## Matched visual review

| Closed measurement | Passing checkpoint | Refined cycle |
| --- | ---: | ---: |
| Thumb pad to index, closest sample | 2.00 mm | 0.81 mm |
| Thumb pad to index, median | 5.41 mm | 4.23 mm |
| Thumb pad to middle, median | 28.03 mm | 27.26 mm |
| Index pad to palm, median | 2.66 mm | 2.11 mm |
| Middle, ring and little pad to palm, medians | 2.74 / 2.67 / 2.76 mm | 2.74 / 2.67 / 2.76 mm |
| Projected side opening in the fixed window | 321.6 px² | 289.6 px² |
| Background pixels in the same rendered window | 291 | 257 |

The selected thumb rotation by itself gives 322.3 px² in the fixed window.
The smaller aperture comes from the controlled web contour, with about a
10% reduction in the projection and 12% fewer exact-background pixels in
the matched 640-pixel render. The thumb shift improves proximity. Its median
pad-normal dot product changes from −0.691 to −0.615, so the pad faces the index
a little less directly. The comparison remains a study of the visible shape
and sampled surface clearance. [Closed side render counts](../outputs/hand-opposition-refinement/closed-side-raster.json) ·
[Pose and pad data](../outputs/hand-capabilities/deform-opposition-refinement-01/opposition-validation.json).

The side opening is still visible in the rendered geometry and in the decoded
320-pixel preview. The thumb-to-index improvement is easier to see in close-up.
The index pad sits closer to the palm with the same underlying pad positions,
and the other fingertip pad medians remain stable. Open and earlier closure are
held. The remaining pocket touches preserved finger and palm surfaces, so
further reduction will need an identified local contact or deformation change.

## Technical validation

- The normal 361-sample deformation and 121-sample crossing screen passed.
  The finger pad and tip positions, other joint channels, earlier pose
  samples and loop endpoints are exact. The export-axis reference check hit
  a maximum error of **0.644 µm**. There were zero new reversed normal witnesses.
  [Technical report](../outputs/hand-capabilities/deform-opposition-refinement-01/opposition-validation.json).
- All **5,761** dense phases passed the same deformation and proper crossing
  checks, with zero proper or margin crossings, exact loop closure and zero
  added seam separation. The edge band was **0.501885–1.949514×**, against the
  retained **0.5–2.0×** limits. The maximum outside-hand change was **0.0033 µm**.
  The web target stayed below 1 mm across its 117 active phases in the regular
  screen. The dense scan ran in nine chunks across six workers and completed
  in about 7 minutes 39 seconds. [Dense report](../outputs/hand-capabilities/deform-opposition-refinement-01/opposition-dense.json) ·
  [Web-displacement check](../outputs/hand-opposition-refinement/web-displacement.json).
- Blender 4.5.11 passed 32 sampled comparisons across six assets. Maximum
  vertex and joint errors were **1.358 µm** and **1.009 µm**. Chromium matched
  vertex positions within **0.204 µm** and verified camera rotation, playback,
  frame stepping and the four 320×320 video loops. All eight GLBs passed
  Khronos validation with five inherited warnings per file.
  [Blender parity](../outputs/hand-capabilities/deform-opposition-refinement-01/web-native.json) ·
  [Browser checks](../outputs/hand-capabilities/deform-opposition-refinement-01/capture-complete/report.json) ·
  [GLB checks](../outputs/hand-capabilities/deform-opposition-refinement-01/cycle-native.glb.gltf.json).
- All 279 unit tests and eight viewer loading regressions passed. Hash verification found zero changes to 1,593
  current checkpoint files, 21,639 earlier protected files and the separate
  1,139-file equipment baseline. [Unit tests](../outputs/hand-opposition-refinement/tests.log) ·
  [Viewer loading regressions](../outputs/hand-opposition-refinement/viewer-regressions.log) ·
  [Preservation audit](../outputs/hand-opposition-refinement/preservation.json).

## Reproduce locally

Use the pinned passing MPFB checkpoint and a fresh run name.

```powershell
python studio/hand_thumb_refinement.py --run deform-opposition-refinement-repro
python studio/hand_opposition_experiment.py --run deform-opposition-refinement-repro --dense
python studio/hand_mcp_web_native.py --run deform-opposition-refinement-repro --extra-phase 1.916666666667 --extra-phase 2.16 --extra-phase 2.3 --extra-phase 2.48 --extra-phase 3.7
Get-ChildItem outputs/hand-capabilities/deform-opposition-refinement-repro/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python -m unittest discover -s tests -v
python -m http.server 8765 --bind 127.0.0.1
# In a second terminal:
node studio/hand_opposition_capture.mjs deform-opposition-refinement-repro refined-repro
node studio/hand_mcp_web_capture.mjs deform-opposition-refinement-repro capture-complete
```

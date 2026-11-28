# Four-weight MPFB isolation repair

2026-11-27 · branch `codex/hand-cross-weight-repair` · parent `c910ee4`.

**Sampled technical PASS. Visual PARTIAL. Human approval pending.**

The same four right index vertices that moved during left middle-finger flexion
now follow the right index only. This derivative uses the existing finger-specific
closing motion. PIP/DIP behavior, thumb, source mesh, calibration, animation
and validation limits are preserved. Handhold and bilateral work remain blocked.

## Authorized change

The pinned input is `deform-palm-02`, documented in the
[finger-specific closure review](HAND_PALM_CLOSURE_REVIEW.md). The builder verifies
the source manifest, each GLB hash, the weight byte layout and the exact four
weight rows. For each listed vertex it transfers the stray influence from
`finger3-1.L` into the existing dominant `finger2-1.R` slot. This choice preserves
both smaller right-hand shares and requires no joint-index edits.

| Vertex | Transferred left-side share |
| --- | ---: |
| 3247 | 0.0006000600 |
| 27129 | 0.0003000300 |
| 27150 | 0.0003000300 |
| 59399 | 0.0001500150 |

Exactly eight float32 values change in each GLB. The original joint index in
the cleared slot has zero weight. Transfer rounding changes row sums by at most
2.01e−8. All geometry, topology, normals, binds, animation tracks, morphs and
metadata retain the source bytes. The original files remain available.

## Isolation and preservation

Both sides of the new comparison use the same repaired skin. This keeps the
motion isolation measurement independent of the authorized change in the skin.
The old candidate reproduces 53.006 µm maximum component motion outside the
left hand. The unchanged gate requires less than 10 µm. The repaired candidate
measures **0 µm** against the repaired control at all 425 cycle samples. Each
repaired cycle also measures 0 µm outside the left hand relative to its open pose.

The repair itself changes the four affected posed positions by up to 0.672 mm
componentwise and 0.954 mm in Euclidean distance relative to the old skin. Every other
decoded vertex is exactly equal at the sampled phases, including the entire left
hand and thumb. The left-hand deformation and collision results carry over from
the hash-matched input clips. The repair checks the right-index patch including
the complete incident triangles. Ordinary edge ratios range from 0.999974 to
1.000027, and no right-hand crossings are detected. The repaired right-hand
surface is exactly constant across the sampled phases of each cycle.
These are finite sampled checks. The intersection validator excludes coplanar
overlap and containment.

The fixed skin repair leaves visible left-hand anatomy at the prior **PARTIAL**
status. Rounded joint contours, weak creases and uneven finger-pad seating
remain. Human approval is pending. The earlier isolated middle-MCP failure and
strict native-reference rest-matrix result are separate open issues.

All 248 unit tests pass. The glTF validator reports zero errors for all ten
exports. Each has the inherited skinned-mesh hierarchy warning plus four warnings
for nonzero joint indices in zero-weight slots. Those slots have no influence.
Keeping their indices preserves the byte scope of the repair.

Blender 4.5.11 passes 34 sampled import checks across the ten GLBs. Maximum
surface correspondence error is 1.383 µm. This uses the existing 10 µm limit.
See the [native import report](../outputs/hand-capabilities/deform-cross-weight-01/flexion-native.json).

Three.js checks 9,991 vertices per file, including the four repaired vertices.
The maximum error is 0.204 µm. Playback, frame stepping, orbit, repeated loading
and video-only Quick Peek pass. The capture contains 45 screenshots and four
320-pixel looping videos. The closed palm screenshot and a decoded video frame
were inspected. See the [browser report](../outputs/hand-capabilities/deform-cross-weight-01/capture-complete/report.json).

The [preservation audit](../outputs/hand-cross-weight/preservation.json) confirms
15,779 existing files and the original 1,139-file baseline are unchanged. The
[source evidence hashes](../outputs/hand-cross-weight/source-evidence-hashes.json)
identify the previous reports used for the carried-forward checks.
The [binary audit](../outputs/hand-cross-weight/byte-audit.json) verifies the eight
weight values are the sole payload changes in every export.

## Review and reproduce

- [Interactive comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-cross-weight-01). Select a mode and click **Load comparison**.
- [Screenshot gallery](http://127.0.0.1:8765/outputs/hand-capabilities/deform-cross-weight-01/capture-complete/review.html) and [looping Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-cross-weight-01/capture-complete/preview.html).
- [Repaired candidate GLB](../outputs/hand-capabilities/deform-cross-weight-01/cycle-native.glb) and [weight and deformation measurements](../outputs/hand-capabilities/deform-cross-weight-01/cross-weight-validation.json).

Use a fresh output name. The build reads the preserved `deform-palm-02` run.

```powershell
python studio/hand_cross_weight.py --run deform-cross-weight-new
python studio/hand_mcp_web_native.py --run deform-cross-weight-new --report flexion-native.json
Get-ChildItem outputs/hand-capabilities/deform-cross-weight-new/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python -m http.server 8765 --bind 127.0.0.1
# In another shell:
node studio/hand_mcp_web_capture.mjs deform-cross-weight-new capture-complete
python -m unittest discover -s tests -v
```

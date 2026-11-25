# MPFB opening and closing diagnostic

**2026-11-24 — Limited curl technical PASS; natural full-fist objective PARTIAL.
Larger closure technical/visual FAIL. Human approval pending; bilateral blocked.**

Continues `c2742b0` without changing the previous contact-alignment evidence.
The user selected a bare-hand cycle before more equipment work. The subsequent
[open-source investigation](HAND_INTERACTION_RESEARCH.md) preserves these results.

## Method and observed result

`hand_cycle.py` appends rotation tracks to the reviewed `thumb-plane-m20.glb`.
The existing binary prefix, mesh, weights, binds, node definitions, thumb and
nonselected channels remain unchanged. Fourteen non-thumb finger/palm rotations
use the reviewed `close-composite` endpoint. Tiny endpoint translation/scale
drift is recorded and discarded; only rotations are taken from that endpoint.

Both loops last six seconds: open hold, closing, closed hold, reopening, open
hold. There are 181 quaternion keys at 30 fps. An independent decoder checks
361 keys/half-steps at 60 Hz. Sampling a smootherstep curve does not make glTF's
piecewise quaternion interpolation continuously C2.

The coordinator inspected the actual photographs in
[North Tees' tendon-gliding reference](https://www.nth.nhs.uk/resources/hand-therapy-tendon-gliding-exercises/)
before construction: straight fingers, bent fingers and folded fingertips, with
the thumb outside. These are qualitative shape observations only. No clinical
routine, measured joint angles or reference timing is imported.

| Case | Technical | Agent visual assessment | Important limit |
| --- | --- | --- | --- |
| `reviewed-cycle` | PASS at all 361 samples | PASS for modest contour change | Fingers remain open; this is not a full fist |
| `closure-cycle` | FAIL | FAIL | Pinched finger joints and finger/palm crossings |

The second case is one deliberately larger diagnostic, not an angle sweep:
relative-to-open MCP/PIP/DIP changes are about 60/75/45 degrees, with reviewed
palm-ray motion and the thumb fixed. It fails deformation at 207 samples, first
at 1.283333 s around the middle PIP; crossings begin at 1.683333 s and fail at
159 samples. The worst screened edge ratio is 0.013482 at 4.05 s; the maximum is
2.264097. Up to 35 triangles fall below 10% of rest area. Original thresholds
remain 0.5–2.0 for edges and at least 0.1 for triangle area.

`limiting-influences.json` identifies the first failing edge, vertices
14660/56182: rest length 1.280374 mm becomes 0.622508 mm. Their middle MCP/PIP
weights differ by about 0.17565. An exact LBS decomposition exposes a cancelling
weight-gradient term. This identifies a local skin-blending limitation under
these rotations; it does **not** uniquely distinguish weight errors, unsuitable
axes, joint placement or topology without a controlled intervention.

## Verification and evidence

- Both GLBs reproduce byte-for-byte. glTF validation: zero errors, one inherited
  non-root skinned-node warning each.
- Blender 4.5.11 LTS correspondence passes five times per loop; maximum joint
  error 1.089 µm and symmetric nearest-vertex error 1.429 µm, below 10 µm.
- Independent full-mesh prediction errors are below 6 nm. Exact loop return and
  frozen thumb checks pass even for the rejected larger cycle.
- Browser capture `capture/verified-02/report.json` passes play/pause, scrub,
  orbit, loop endpoints, static-viewer regression, disposal and video-only
  loading. Six 320×320 MP4s have 180 frames at 30 fps, omitting the repeated end
  frame. The first capture exposed a scrub-order bug; the failed report is kept.
- Detailed 960-pixel and 320-pixel frames, including an actual decoded MP4 frame
  at three seconds, were inspected. The full closure looks less defective from
  some compact views, so those views cannot overrule the numerical rejection.
- The inherited whole-forearm ratio of 0.331573 remains disclosed and non-gating.
  Regional crossing masks omit mixed faces, coplanar overlap and containment;
  sampled evidence is not continuous-time collision proof.

[Video-only review](http://127.0.0.1:8765/outputs/hand-capabilities/hand-cycle/review.html)
and [interactive viewer](http://127.0.0.1:8765/studio/hand-capabilities.html?run=hand-cycle).
GLBs: `outputs/hand-capabilities/hand-cycle/{reviewed-cycle,closure-cycle}.glb`.
MP4s: `outputs/hand-capabilities/hand-cycle/capture/verified-02/`, with palm, side
and three-quarter files for each case. Validation, native correspondence,
influence diagnosis and hash-bound visual review remain beside the GLBs.

```powershell
python studio/hand_cycle.py --run hand-cycle-new
python studio/hand_cycle_validate.py outputs/hand-capabilities/hand-cycle-new/manifest.json
# Expected aggregate exit 2: the larger closure fails acceptance.
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_cycle_blender.py -- outputs/hand-capabilities/hand-cycle-new/manifest.json
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_cycle_capture.mjs --run hand-cycle-new
```

Human anatomy/movement approval remains pending. There is no new equipment
interaction or bilateral approval in this diagnostic.

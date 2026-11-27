# Finger-specific palm closure with fixed skin

2026-11-26 Â· branch `codex/finger-palm-closure` Â· parent `76bff88`.

**Overall PARTIAL: candidate isolation FAIL, local closure geometry PASS;
visual PARTIAL; human/anatomical approval PENDING.** The additional finger closure
improves seating but exposes inherited cross-hand skin influences. The candidate
is retained as diagnostic evidence, not promoted. Passing PIP/DIP results, thumb,
mesh, weights, pivots, equipment and tolerances remain unchanged. Handhold and
bilateral work remain blocked.

## What was tested

The [previous geometric-plane candidate](HAND_FLEXION_CONTOURS_REVIEW.md) is the
baseline. Its actual palm/side renders and cached qualitative NHS fist photograph
were inspected before changing poses. The photo is oblique with an extended thumb;
it does not establish joint angles, contact geometry or anatomical approval.
This remains bare-hand research, not a catalogued equipment variation.

Only MCP endpoint angles change: index **+0Â°**, middle **+6Â°**, ring **+2Â°**, pinky
**+2.5Â°** relative to the prior candidate. Final MCP targets are 69Â°,80Â°,73Â°,68.5Â°.
All PIP/DIP coordinates and the geometric middle-MCP axis are unchanged. Each
finger retains its own endpoint in the existing six-second open/close path.
There is no new solver, palm displacement, smoothing, weight edit or crease shape.

Independent MCP probes at 0,1,2,3,4,5,6,8 additional degrees distinguish reach from
collision. The index already has a near-touching pad: +1Â° creates 26 proper / 20
margin crossings despite passing deformation and reducing terminal minimum gap
to 0.135 mm. Middle+8Â°, ring+3Â° and pinky+4Â° also intersect. A more aggressive
combined endpoint is rejected. This prevents a small minimum distance from being
mistaken for successful closure. Regressions retain that counterexample.

## Better contact evidence, still incomplete seating

The new diagnostics preserve the old terminal 5% metric for continuity and add
fixed, deduplicated distal-pad proxies: majority distal ownership>0.99,
longitudinal 35â€“90%, neutral outward normal aligned with the flexion-side direction.
The palm proxy similarly excludes faces pointing away from that direction. These
are geometric masks, not anatomical segmentation. Counts are 29/18/35/28 pad
samples and 663 palm faces. Selection is independent of the tested endpoint.

| Finger | Terminal minimum, before â†’ candidate | Pad median, before â†’ candidate | Candidate pad p90 |
| --- | ---: | ---: | ---: |
| Index | 0.90 â†’ 0.90 mm | 2.72 â†’ 2.72 mm | 4.39 mm |
| Middle | 4.93 â†’ 0.33 mm | 7.54 â†’ 3.42 mm | 5.14 mm |
| Ring | 2.06 â†’ 0.68 mm | 4.37 â†’ 3.15 mm | 5.83 mm |
| Pinky | 2.64 â†’ 1.28 mm | 4.21 â†’ 3.07 mm | 4.66 mm |

Nearest triangle IDs, minimum/median/p90/maximum gaps, opposing-normal dots and
signed nearest-face-plane distances are recorded. Signed planes are diagnostic,
not penetration proof; proximity within the existing 5 mm equipment threshold is
not natural-fist completion. Broader pad distributions expose remaining floating
areas even when a single fingertip point nearly touches.

## Unexpected isolation failure and its cause

Four vertices on the **right index finger** carry tiny source runtime influences
from **left `finger3-1.L`**. The additional left MCP rotation therefore moves the
opposite hand. Maximum displacement from the prior same-phase pose is
**53.006 Âµm componentwise / 55.951 Âµm Euclidean**. The existing unaffected-region
gate in `hand_lab_validate.py` requires maximum absolute component **<10 Âµm**.
It fails; the limit has not changed.

| Vertex | Inherited left-middle influence |
| --- | ---: |
| 3247 | 0.0006000600 |
| 27129 | 0.0003000300 |
| 27150 | 0.0003000300 |
| 59399 | 0.0001500150 |

`hand_mcp_web.setup` copies the source runtime4 skin and changes only calibrated
binds. The authoring reference remaps these tiny influences to `metacarpal2.L`,
but the existing hybrid applies that reference only within the left nonthumb
core; the opposite hand retains runtime4 behavior. This explains the leak without
blaming the new axis or finger-pad measurements. No corrective masking or weight
repair was applied. Majority-thumb displacement remains exactly zero.

The new **full-native and cycle-native viewer records both show Technical FAIL**.
Their local deformation/bake reports retain their narrower PASS. An additional
manifest/hash-bound isolation report prevents the narrow result from becoming an
overall acceptance claim. Older reports are untouched: their recorded passing
deformation/parity checks did not test this newly measured isolation difference.

## Validation, preservation and practical limits

- The full suite passes **244 tests**; all **7 targeted palm tests** pass after
  adding the strict 10 Âµm boundary and nonfinite-input regression. The tests
  require the candidate's isolation rejection, not a false green result.
- Eight static and two animated GLBs preserve all decoded base attributes,
  topology, calibrated binds, skin joint identities and thumb tracks relative to
  the previous export. Open/PIP/PIP-DIP/full baseline static surfaces are exactly
  identical to their previous selected counterparts.
- Both actual decoded cycles pass 361 deformation samples plus 37 half-key
  approximation probes. Candidate edge range is **0.572351â€“1.902178**; maximum
  reference approximation is **3.000 Âµm**. Loop error is zero. The original
  0.5â€“2.0 edge, 0.1 area, 0.1 mm crossing-margin and 10 Âµm correspondence gates remain.
- The denser decoded sweep checks **133 times per cycle**, including 0.01-second
  intervals from 2.0â€“2.8 seconds near closure. Both have zero proper and margin
  crossings and no deformation failures. Candidate isolation still fails.
- Blender 4.5.11 passes 10 files / 34 sampled checks of all 70,959 vertices: maximum
  symmetric surface discrepancy **1.383 Âµm**, joint-head **1.009 Âµm**. Three.js
  passes 10 files at three static / 11 animated phases, maximum **0.204 Âµm**.
  Playback, stepping, rotation, repeated loading and video-only preview pass.
  Finite sampling excludes
  continuous collision, coplanar overlap and containment guarantees. The earlier
  strict native-reference rest-matrix PARTIAL remains independent and unchanged.
- All 10 GLBs have zero glTF errors and one existing non-root-skinned-mesh warning
  each. The local build and decoded checks take 103.88 / 125.48 seconds for baseline/
  candidate. Each cycle is approximately 20.23 MB with 65 morph targets and 721 keys
  at 120 Hz; this is a fixed-path diagnostic bake, not a compact arbitrary-pose rig.
- **14,936 existing files** and the original **1,139-file baseline** are unchanged,
  including six preexisting user edits. Generated artifacts remain ignored by Git.

Browser resource checks retain one geometry, two textures and two programs per
slot, with 110,696,040 bytes of morph arrays per cycle. Four 320Ã—320, 180-frame,
six-second MP4s are 52â€“60 KB each; Quick Peek requests no GLB or Three.js. The
gallery contains 45 screenshots. No mobile runtime performance claim is made.

Actual detailed palm, side, dorsal and three-quarter renders and 320-pixel views
show modestly improved seating. Rounded joint contours and weak creases remain;
pose changes did not create missing skin folds. Pad contact is uneven and the
preserved thumb remains extended. There is no convincing natural-fist or human
approval claim. The opposite-hand leak is visually tiny but still fails the
unchanged numerical gate.
The [agent visual record](../outputs/hand-palm-closure/visual-review.json) hashes
the actually inspected images; gallery generation does not grant visual approval.

## Review and reproduce

- [Interactive comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-palm-02): select a mode and **Load comparison**, then play/scrub/orbit the cycle.
- [Video-only Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-palm-02/capture-complete/preview.html) Â· [matched screenshot gallery](http://127.0.0.1:8765/outputs/hand-capabilities/deform-palm-02/capture-complete/review.html).
- [Before/after palm](../outputs/hand-capabilities/deform-palm-02/capture-complete/full-palm.png) Â· [side](../outputs/hand-capabilities/deform-palm-02/capture-complete/full-side.png).
- [Candidate animated GLB](../outputs/hand-capabilities/deform-palm-02/cycle-native.glb) Â· [palm MP4](../outputs/hand-capabilities/deform-palm-02/capture-complete/cycle-candidate-palm.mp4) Â· [side MP4](../outputs/hand-capabilities/deform-palm-02/capture-complete/cycle-candidate-side.mp4).
- [Endpoint probes and fixed regions](../outputs/hand-capabilities/deform-palm-02/palm-probe.json), [isolation gate](../outputs/hand-capabilities/deform-palm-02/isolation-validation.json), [dense decoded validation](../outputs/hand-capabilities/deform-palm-02/palm-validation.json), [narrow cycle checks](../outputs/hand-capabilities/deform-palm-02/cycle-validation.json).
- [Native parity](../outputs/hand-capabilities/deform-palm-02/flexion-native.json), [browser capture](../outputs/hand-capabilities/deform-palm-02/capture-complete/report.json), [export preservation and source weights](../outputs/hand-palm-closure/provenance.json), [protected audit](../outputs/hand-palm-closure/preservation-final.json), [original baseline](../outputs/hand-palm-closure/original-baseline.json).
- [Full tests](../outputs/hand-palm-closure/tests-final.log) Â· [targeted boundary tests](../outputs/hand-palm-closure/tests-boundary.log).

The inherited `-native` suffix means the right comparison slot, not native-X axes.
Use a fresh run name; the final overall result is expected to remain PARTIAL:

```powershell
python studio/hand_palm_closure.py --run deform-palm-new
python studio/hand_palm_closure.py --run deform-palm-new --probe
python studio/hand_palm_closure.py --run deform-palm-new --cycles
python studio/hand_palm_closure.py --run deform-palm-new --validate
python studio/hand_mcp_web_native.py --run deform-palm-new --report flexion-native.json
Get-ChildItem outputs/hand-capabilities/deform-palm-new/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
python -m http.server 8765 --bind 127.0.0.1
# In another shell:
node studio/hand_mcp_web_capture.mjs deform-palm-new capture-complete
python -m unittest discover -s tests -v
```

Next milestone: independently scope the four inherited cross-side influences and
obtain authorization for a minimal derivative skin correction before adopting
the additional middle-finger closure. That would change the current no-weight-edit
constraint. Keep broader pad seating and missing joint creases as distinct visual
problems; correcting the leak alone will not produce a natural fist. Handhold,
equipment fitting and bilateral work remain blocked.

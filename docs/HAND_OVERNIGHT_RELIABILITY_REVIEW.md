# MPFB hand reliability checkpoint

2026-12-01 · FMS-11 · started from `7bcb320`.

**The contour cycle is experimental.** The hand closes and reopens on a single
baked motion. The contour refinements help the outer shape slightly. A natural
fist remains visually incomplete, particularly with the validated thumb held
in the open position. At closure its sampled distal surface remains 23.1 mm
from the closest sampled index surface. The median pad distances to the palm
are 2.56–2.76 mm. [Clearance measurements](../outputs/hand-reliability/closed-hand-clearance.json).
Human approval is pending. Handhold, equipment-grasp
promotion and bilateral fitting stay blocked.

## 8:00 a.m. Arizona handoff

All three playback tests ran through the cutoff. The shaft comparison passed
203 rounds. The rounded-knuckle comparison passed 125 shorter loop-boundary
rounds and another 122 complete closing and opening cycles at 1×, 0.5× and
0.25×. The full-loop rate error stayed below 0.12%. Maximum sampled browser
position error across all three runs was 0.117 µm. Renderer counts stayed at
one geometry, two textures and one program per slot. [Completed playback summary](../outputs/hand-reliability/overnight-soak-summary.json).

The preferred visual comparison is the rounded-knuckle cycle. Its smoother
outline is easiest to see in close-up. The protected thumb and remaining palm
gaps still limit the full-fist appearance. The next anatomical question is
whether independent thumb opposition and palm contact can improve the closure
in a separate derivative while retaining the validated controls. Human review
is pending. All branches and artifacts remain local.

## Review locally

- [Interactive shaft comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-shafts-01)
  pairs the earlier contour and the shaft refinement. Choose the joint close-up
  for the knuckle, or step through the open and closed positions on the timeline.
- [Video-only 320-pixel Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-shafts-01/capture-complete/preview.html)
  pairs palm and side videos. [Closed palm frame](../outputs/hand-reliability/shaft-palm-320.png) ·
  [closed side frame](../outputs/hand-reliability/shaft-side-320.png) ·
  [animated GLB](../outputs/hand-capabilities/deform-shafts-01/cycle-native.glb).
- [Rounded-knuckle comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-knuckle-redistribution-02)
  and its [320-pixel Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-knuckle-redistribution-02/capture-complete/preview.html)
  show the alternate outer contour. The visible difference is clearest in the joint close-up.

## Reversible approaches

| Approach | Local branch | Decision |
|---|---|---|
| [Phalanx shaft taper](HAND_PHALANX_SHAPE_REVIEW.md) | `codex/hand-overnight-reliability` | Slightly cleaner side contour, retained for the overnight playback test |
| [Compression-guided palmar fold](HAND_COMPRESSION_FOLD_REVIEW.md) | `codex/hand-compression-fold` | Both static trials passed. Inner PIP change is slight and whole-hand appearance is essentially unchanged |
| [Dorsal knuckle redistribution](HAND_KNUCKLE_REDISTRIBUTION_REVIEW.md) | `codex/hand-knuckle-redistribution` | Exported cycle passed standard geometry and engine checks. Smoother dorsal transition is visible in close-up. Visual PARTIAL |
| [Finger-closing order](HAND_CLOSURE_TIMING_REVIEW.md) | `codex/hand-closure-timing` | All four authoring-space sweeps passed. A slight change during closure leaves the finished silhouette unchanged. Retained as static comparison |
| [Isolated middle MCP correction](HAND_MCP_ISOLATION_CYCLE_REVIEW.md) | `codex/hand-mcp-isolated-reliability` | Corrected candidate passed 1,441 samples and both engines. Deliberate failing control retained |
| [Held-out neighboring MCP poses](HAND_MCP_NEIGHBOR_ENVELOPE_REVIEW.md) | `codex/hand-mcp-neighbor-envelope` | 429 corrected static samples pass. The untreated control fails 51 configurations. The sampled slices give no motion or visual approval |

The protected mesh and equipment were preserved. The four repaired weights,
validated thumb, palm/pad witnesses and isolated PIP/DIP controls remain fixed
in all the contour experiments. The [final hash audit](../outputs/hand-reliability/preservation-review-final.json)
passed 19,081 pre-existing local paths and the separate 1,139-file equipment
baseline. The contour report described as complete should include its
manifest, exact GLB hashes and the independent validation files.

## Technical findings

- Comparison loading now fails visibly if a slot or metadata request fails,
  clears stale statuses and cancels a load during page disposal. The explicit
  historical comparison URLs still load. The dedicated browser regression
  [log](../outputs/hand-reliability/viewer-regressions.log) reports eight passing
  checks.
- The prior contour cycle and the shaft cycle each pass over 721 stored keys
  and 720 midpoints with the original deformation, fixed-surface, intersection
  and loop gates. Their edge ranges are 0.571569–1.965072 and 0.571569–1.956669.
  The [prior audit](../outputs/hand-reliability/second-pass-keys-and-midpoints.json)
  and [shaft audit](../outputs/hand-reliability/shaft-candidate-keys-and-midpoints.json)
  apply to their baked paths. Coplanar overlap, containment, unseen timing and
  arbitrary pose validity remain outside the screen.
- The denser audits sample eight subdivisions of each key interval. Both the
  [shaft](../outputs/hand-reliability/shaft-8x-interval-audit.json) and
  [rounded-knuckle](../outputs/hand-reliability/redistribution-8x-interval-audit.json)
  cycles pass all 5,761 phases. Their edge ranges are 0.571569–1.956669 and
  0.571569–1.949514. Both retain exact protected positions and 25 unchanged
  pad/palm comparisons. The grouped prefilter matched the original
  narrow-phase counts at 49 phases per cycle. It also reproduced all proper
  and margin intersection counts on four known failing historical poses. On
  those four cases it ran about five times faster. [Positive controls](../outputs/hand-reliability/collision-positive-controls.json).
- A 74° middle MCP pose is sensitive to its neighbors. The isolated control
  reaches 0.443988 on its shortest edge. The same middle angle in the coupled
  control reaches 0.573762. Resetting only the index MCP in that coupled pose
  produces 0.418281. The first passing integer index angle in this particular
  sweep is 23°. [Coupling measurements](../outputs/hand-reliability/middle-mcp-coupling.json).
- Browser playback at 1×, 0.5× and 0.25× crosses the loop, pauses, reloads the
  isolated control and returns to the cycle. The three measured rates differ
  from the requested rates by less than 0.3%. The local
  [timing report](../outputs/hand-reliability/shaft-playback-rates.jsonl) pins the
  viewer and GLBs. The [shaft soak](../outputs/hand-reliability/shaft-until-0800.jsonl),
  [rounded-knuckle soak](../outputs/hand-reliability/redistribution-until-0800.jsonl)
  and [full closing and opening soak](../outputs/hand-reliability/redistribution-full-loops-until-0800.jsonl)
  each report their own completion event. The full-loop run plays from one
  closed phase to the next before pausing and checking the exported hand.
- The contour packager makes its comparison manifest visible after all reports
  and source hashes are complete. The build interruption is covered by a test
  that changes the builder mid-run. A complete pilot reproduced all six GLB
  hashes. [Main checkpoint unit suite](../outputs/hand-reliability/overnight-main-suite.log)
  passed all 267 tests.
- The rounded-knuckle browser comparison passes 48 consecutive load, play,
  pause and control-switch rounds at three playback speeds. After garbage
  collection, the measured backing storage stayed at roughly 633 MB and the
  JavaScript heap stayed between 9.1 and 10.0 MB. The worst rate error was
  0.33%. The [heap trial](../outputs/hand-reliability/redistribution-heap-trial.jsonl)
  records renderer counts, page heap and parity. It does not measure the
  entire browser's process or GPU memory.

The remote is public. These experiments remain on local branches.

```powershell
python -m http.server 8765 --bind 127.0.0.1
# In a second terminal:
node studio/hand_viewer_reliability_check.mjs
python studio/hand_cycle_reliability.py --run deform-shafts-01 --name shaft-audit-reproduction --subdivisions 8 --grouped
node studio/hand_playback_soak.mjs --run deform-knuckle-redistribution-02 --name whole-loop-reproduction --rounds 3 --vary-speed --full-cycle
```

# MPFB dorsal knuckle contour redistribution

2026-12-01 · local branch `codex/hand-knuckle-redistribution`.

This comparison starts from the [second contour pass](HAND_CONTOUR_REFINEMENT_REVIEW.md).
It checks whether smoothing the existing finger surface can soften the crest
and shoulders without adding another prescribed crown. The separate
[compression-guided inner fold](HAND_COMPRESSION_FOLD_REVIEW.md) showed no
clear visual advantage. That fold is not part of this comparison.

The original joint frames define eight dorsal MCP/PIP bands. A screened
surface solve on welded edges repositions samples toward their immediate
neighbors. Only the normal component contributes to the correction. Removing
the area-weighted mean offset per joint limits the tendency to shrink the
crown uniformly. A distance taper protects the frozen palm, pads, fingertips
and thumb. Inverse skinning produces one additional sparse target for positions
and normals. It leaves topology, repaired skin, original tracks and passing
isolated PIP/DIP controls intact.

The two static trials pass. The balanced trial moves vertices by up to
0.471 mm with an edge range of 0.571569–1.958525. The pronounced trial moves
vertices by up to 0.795 mm with a range of 0.571569–1.949514. Each moves 1,171
vertices. In the close-up, the pronounced trial smooths the curve into the
outer shaft. The whole hand still reads as four fingers closing beside an
extended thumb. Human review is pending. Handhold and bilateral work remain
blocked.

The fresh `deform-knuckle-redistribution-02` cycle passes the standard sampled
geometry checks. It records 361 deformation samples with an edge range of
0.571569–1.949514, no crossings at 133 checkpoints, exact positions at all 462
protected-surface checks, unchanged pad measurements and exact loop closure.
Maximum displacement is 0.809 mm and maximum position correspondence error is
0.097 µm. The CPU normal and seam audit and Blender parity pass. Blender's
maximum vertex correspondence error is 1.358 µm. The browser passes all eight
files with at most 0.204 µm position error. Rotation, playback, frame stepping
and video-only Quick Peek work in the capture. The 320-pixel frames show the
overall appearance remains close to the original. The longer playback soak has
its own evidence file.

The first animated export directory is marked incomplete. A branch switch
removed the builder source before its final provenance hash could be written.
The complete report was rebuilt with the source available on this branch.

[Static comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-knuckle-redistribution-pilot) ·
[Knuckle close-up](../outputs/hand-reliability/redistribution-pronounced-joint.png) ·
[Three-quarter comparison](../outputs/hand-reliability/redistribution-pronounced-three.png) ·
[Static measurements](../outputs/hand-capabilities/deform-knuckle-redistribution-pilot/crease-validation.json) ·
[Animated comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-knuckle-redistribution-02) ·
[320-pixel Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-knuckle-redistribution-02/capture-complete/preview.html) ·
[Decoded palm frame](../outputs/hand-reliability/redistribution-palm-320.png) ·
[Animated measurements](../outputs/hand-capabilities/deform-knuckle-redistribution-02/crease-validation.json) ·
[Native parity](../outputs/hand-capabilities/deform-knuckle-redistribution-02/flexion-native.json) ·
[Browser evidence](../outputs/hand-capabilities/deform-knuckle-redistribution-02/capture-complete/report.json)

```powershell
python studio/hand_knuckle_redistribution.py --run deform-knuckle-redistribution-new --pilot
python studio/hand_knuckle_redistribution.py --run deform-knuckle-redistribution-cycle-new --preset pronounced
python studio/hand_knuckle_creases.py --audit-run deform-knuckle-redistribution-cycle-new
```

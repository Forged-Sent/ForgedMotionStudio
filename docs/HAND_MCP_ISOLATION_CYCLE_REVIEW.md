# Isolated middle MCP motion checkpoint

2026-12-01 · local branch `codex/hand-mcp-isolated-reliability`.

**Sampled technical PASS for the corrected 0–74–0° path.** The failing control
remains visible in the comparison. The candidate remains experimental and human
review is pending. This path only articulates the middle finger at the MCP.
Handhold, equipment-grasp promotion and bilateral fitting stay blocked.

The isolated control reproduces the known compressed edge at 0.443988. The
broader [coupling screen](../outputs/hand-reliability/middle-mcp-coupling.json)
shows that index coflexion changes this result even when middle MCP remains at
74°. A single fixed unsafe angle would misclassify the adjacent configurations.

The correction projects the failing closed-pose edge neighborhood once and
stores a small inverse-skinned position and normal target. Its quintic late
activation drives the baked clip. The runtime uses the same joint tracks and
skin as the failing control. The target changes 17 positions and 36 normals.
Maximum surface displacement is 0.428 mm. PIP, DIP, thumb, source topology, repaired weights and frozen
pad/palm samples are unchanged. The contact proxy comparisons, open position,
loop and added seam component remain exact. The edge range is
0.558923–1.801515 across 1,441 actual export samples, with zero detected proper
crossings. The matched uncorrected control fails deformation at 471 samples.

This is evidence for one fixed path. The same late residual may behave
differently in a neighboring combined pose. Continuous collision, coplanar
overlap, containment and arbitrary joint combinations remain outside the
screen. Khronos validation passes both files with five inherited warnings
each. The normal/seam check is CPU geometry evidence. In Blender, the
maximum vertex error is 1.358 µm. The browser checks 9,987 vertices at nine
phases per clip, with up to 0.204 µm difference from the CPU reference. Both
engines pass. The resource, playback, stepping, rotation and video-only
checks pass as well. In the actual captures the change is subtle and mostly
visible around the web at the base of the middle finger.

[Interactive comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-mcp-isolated-01) ·
[320-pixel Quick Peek](http://127.0.0.1:8765/outputs/hand-capabilities/deform-mcp-isolated-01/capture-reviewed/preview.html) ·
[Detailed audit](../outputs/hand-capabilities/deform-mcp-isolated-01/isolation-cycle.json) ·
[Browser report](../outputs/hand-capabilities/deform-mcp-isolated-01/capture-reviewed/report.json) ·
[Blender report](../outputs/hand-capabilities/deform-mcp-isolated-01/web-native.json) ·
[Corrected GLB](../outputs/hand-capabilities/deform-mcp-isolated-01/cycle-native.glb) ·
[Original control GLB](../outputs/hand-capabilities/deform-mcp-isolated-01/cycle-original.glb)

```powershell
python -m unittest discover -s tests -p test_hand_mcp_isolation_cycle.py -v
python studio/hand_mcp_isolation_cycle.py --run deform-mcp-isolated-new --dense
python studio/hand_mcp_web_native.py --run deform-mcp-isolated-new --report web-native.json
node studio/hand_mcp_web_capture.mjs deform-mcp-isolated-new capture-reviewed
```

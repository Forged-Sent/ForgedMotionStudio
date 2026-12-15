# Held-out neighboring MCP poses

2026-12-01 · local branch `codex/hand-mcp-neighbor-envelope`.

The [isolated middle MCP corrective](HAND_MCP_ISOLATION_CYCLE_REVIEW.md) was
authored for one 0–74–0° path. This test applies its existing position residual
to three independent static slices: MCP-only, three-quarter background curl
and closed background curl. Each slice samples 11 middle MCP angles from 54°
to 74° and 13 index MCP angles from 0° to 69°. For each pose, the actual runtime
skin transports the source residual at its existing smooth closure weight.
There is no weight or topology edit, equipment object or new animation.

| Reference slice | Failing untreated poses | Failing corrected poses | Shortest corrected edge ratio |
|---|---:|---:|---:|
| MCP-only | 12 | 0 | 0.559015 |
| Three-quarter neighbors | 19 | 0 | 0.538391 |
| Closed neighbors | 20 | 0 | 0.531865 |

All 429 corrected poses pass the original edge, area, isolation and proper
intersection screens. Frozen geometry is exact. Both versions report zero
proper crossings in these slices. The correction restores the failed
compressed edges without introducing new sampled failures. This experiment
does not establish validity between the sampled poses or test combined-pose
normals, runtime GLB parity, transition motion or visual quality. It offers
no approval for a reusable corrective, Handhold or bilateral fitting.

[Reference slice data](../outputs/hand-reliability/middle-mcp-heldout.json) ·
[Isolated animation report](../outputs/hand-capabilities/deform-mcp-isolated-01/isolation-cycle.json)

```powershell
python studio/hand_mcp_coupling_envelope.py --run deform-mcp-isolated-01
```

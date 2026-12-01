# MPFB finger-closing order experiment

2026-12-01 · local branch `codex/hand-closure-timing`.

**Reference geometry PASS in the tested schedules. Visual improvement limited.**
The [overnight checkpoint](HAND_OVERNIGHT_RELIABILITY_REVIEW.md) retains the
original timing for the reviewed playback path. Handhold and bilateral work
stay blocked.

This study compares synchronous closure with three small, monotone shifts of
the finger MCP progress. It tries earlier and later MCP flexion and a stagger
where ring and pinky lead slightly. PIP, DIP and cupping angles remain exactly
the same at every compared fraction. Both endpoints, skin weights, thumb and
mesh are carried through. The static reference photograph provides no timing
evidence. The schedules are engineering comparisons.

All four exact authoring-space paths pass at 65 closure fractions under the
same deformation and proper-intersection checks. The edge range is
0.571569–1.906381. Chrome shows the expected small difference in finger spacing
at 50% and 75% closure. It leaves the finished hand unchanged. These are
matched static GLB snapshots. A separate animated export, continuous collision
validation and an observed timing reference would be needed to evaluate motion
quality. The fixed-path contour animation remains the playback checkpoint.

[Timing geometry report](../outputs/hand-reliability/closure-timing-probe.json) ·
[Interactive snapshots](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-closure-timing-ulnar) ·
[Half-closure palm view](../outputs/hand-capabilities/deform-closure-timing-ulnar/capture-reviewed/phase-50-palm.png)

```powershell
python studio/hand_closure_timing_probe.py
python studio/hand_closure_timing_probe.py --run deform-closure-timing-new --mode ulnar-leading
python -m unittest discover -s tests -p test_hand_closure_timing_probe.py -v
```

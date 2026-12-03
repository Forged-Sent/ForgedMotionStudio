# MPFB hand readiness and next decision

2026-12-02 · FMS-11 · assessed `d5e00bd` on the local `codex/mpfb-hand-readiness` branch.

**Decision A. Retain MPFB for one static, one-hand shaft-contact feasibility test.**
The existing rig can establish a palm-up frame, articulate individual fingers and
place the palm and thumb near the shaft with zero measured penetration in the
preserved support fixture. It can support a test of one new finger contact.
A visually convincing full fist remains **PARTIAL**. Secure equipment contact
and motion stability for one hand remain **UNVERIFIED**. Human approval is pending.
Handhold and bilateral fitting remain blocked.

[Annotated pocket](../outputs/hand-readiness-d5e00bd/pocket-annotated.png) ·
[Detailed side](../outputs/hand-readiness-d5e00bd/matched-side-640.png) ·
[Detailed palm](../outputs/hand-readiness-d5e00bd/matched-palm-640.png) ·
[320-pixel side](../outputs/hand-readiness-d5e00bd/matched-side-320.png) ·
[320-pixel palm](../outputs/hand-readiness-d5e00bd/matched-palm-320.png) ·
[Face, skin and transform evidence](../outputs/hand-readiness-d5e00bd/geometry-audit.json).

## Appearance at the matched phases

The top and bottom rows of each plate show the passing opposition control
and the late refinement with the same camera and framing. The detailed plates
use the original 640-pixel captures. The 320-pixel plates use decoded frames
at the same times from the preserved MP4s. This review also inspected the
existing dorsal and three-quarter renders. [Full matched render gallery](../outputs/hand-opposition/refined-01/review.html).

| Phase | Observed hand shape |
| --- | --- |
| Open, 0.00 s | The forearm tapers into a broad, continuous palm. The thumb opens clear of the fingers. Index and middle roots are distinct, with little visible joint or surface detail. The control and refinement have the same pose. |
| Half-closed, 1.60 s | The wrist contour stays steady and the fingers arc toward the palm. The index and middle root folds appear deeper from three quarters. The tips remain separated from the palm and the thumb is still open. This reads as the approach to a relaxed closure. |
| Closed, 3.00 s | The curled fingers and rounded knuckle line read as a relaxed fist. The thumb settles beside the index with a visible side opening. The index and middle roots still show steep folds in oblique lighting, and the interior of the curl is easy to see from the side. The thumb coverage and side silhouette fall short of the tighter fist shown in the photographic reference. |

The palm-side view shows preserved seating. Median gaps are 2.11 mm at the index
pad, 2.74 mm at the middle, 2.67 mm at the ring and 2.76 mm at the little finger.
The thumb-to-index pad gap is 0.81 mm at its closest sample and 4.23 mm at the
median. Its pad-normal dot product median is −0.615. The hand and forearm
remain continuous in the inspected views. These are surface measurements and
appearance observations. [Late-thumb validation](HAND_THUMB_REFINEMENT_REVIEW.md).

The Sherwood Forest photographs provide a qualitative open-hand and
thumb-over-fingers closure reference. The cached wrist-curl frames show a
palm-up horizontal implement in a supported-forearm setup. Distance and
occlusion leave individual contacts unresolved. The inspected goblet close-up
shows palms supporting the corners of the upper head. The vertical two-hand
shaft packet has no matched photo, and the single-hand fixture uses a different
equipment frame. These sources establish visible orientation and context.
[Fist photographs, leaflet pages 4–5](https://www.sfh-tr.nhs.uk/media/stkjvbfk/pil202607-05-ule-upper-limb-exercises.pdf#page=4) ·
[Wrist-curl source](https://www.strengthlog.com/dumbbell-wrist-curl/) ·
[Goblet comparison packets](../reference-library/packets/README.md) ·
[Packet integrity check](../outputs/hand-readiness-d5e00bd/reference-packets.log).

## What forms the pocket

The local audit traces 34 horizontal scanlines through the visible opening on
the exported closed surface. It uses the recorded 35° perspective and capture
depth range. Each boundary is the projected edge of an actual GLB triangle.
The JSON retains triangle and vertex IDs, interpolated edge influences, per-vertex
weights, world positions and joint matrices. The positions of the same witnesses
are compared across the checkpoint, its thumb-key-only stage and the web
derivative. [Trace and transforms](../outputs/hand-readiness-d5e00bd/geometry-audit.json).

| Screen boundary | Surface influence | Observed displacement at the rim |
| --- | --- | --- |
| Image left | `metacarpal1.L` dominates all 34 scanlines. Mixed thumb mass ranges from 0.37% to 21.22%. `metacarpal2.L` supports part of the adjoining palm. | Thumb rotation moved the measured points by 0.005–0.343 mm. The added web contour moved them by up to 0.952 mm. |
| Image right, upper and widest part | The opposite silhouette includes the far little finger. At y = 331.5, face `69658`, edge `29457–15258`, has 78.86% interpolated `finger5-2.L` influence. | The rim has zero thumb influence and zero motion from both changes. |
| Image right, lower part | At y = 347.5, face `64946`, edge `14366–51659`, has 99.91% `finger2-3.L` influence. The paired left edge belongs to face `77629`, vertices `67440–16150`, with 82.53% `metacarpal1.L` and 13.61% combined thumb influence. | The index rim stays exact. At that row the left rim moves 0.215 mm with thumb articulation and another 0.827 mm with the contour. |

All 68 rim samples lie on edges with two incident faces after welding coincident
rest vertices. At the widest row the two projected witnesses are 15.82 pixels apart
and 66.88 mm apart in 3D, largely along the camera depth. The lower row is 3.71
pixels wide with 2.58 mm between its 3D witnesses. The opening combines the palm
and curled-finger silhouettes at different depths. Local seam incidence and
the preserved surface checks support treating it as a feature of this relaxed
pose. The photographed tighter closure still exposes an appearance limitation.
This audit found no specific topology or skinning defect on either traced rim.
[Annotated side view](../outputs/hand-readiness-d5e00bd/pocket-annotated.png).

| Relevant joints | Established role and available control | Limit that matters for a hold |
| --- | --- | --- |
| `lowerarm01.L`, `lowerarm02.L`, `wrist.L` | The three assessment phases keep the wrist frame fixed. A separate palm-up test distributed about 92° of roll and passed the wrist boundary, with a separate 20° wrist bend also passing. | The wrist-only roll compressed the boundary to 0.319× and stretched it to 2.081×. Seven forearm edges below 0.5× remained outside the distributed-roll wrist gate. |
| `finger1-1.L` to `finger1-3.L` | Thumb CMC, MCP and IP proxies. The refined closed local rotations differ from the passing control by 2.99°, 2.18° and 2.42°, respectively. | They can bring the pad toward the index. The fixed finger-side rim lies outside their direct influence. |
| `metacarpal1.L`, `metacarpal2.L` | Index and middle rays support the palm and finger roots. Their transforms match the control at open, half and closed. | Their skin blends with thumb and wrist weights across the web, coupling the pose to a local strain limit. |
| `finger2-1/2/3.L`, `finger3-1/2/3.L`, `finger5-1/2/3.L` | Actual MCP, PIP and DIP proxies of the index, middle and little fingers. Individual small increments have independent passing controls. Curl moves the finger silhouette while the late thumb edit holds those channels fixed. | A passing bare path or isolated joint increment gives limited evidence for combined finger seating under an object constraint. |

Across the 361 measured phases, the left and right rim neighborhoods reach
minima of **0.73718×** and **0.63580×**. The limiting edge for the whole hand is
the mixed thumb CMC/index-ray web edge `25532–38938`. It reaches **0.501885×**
at 2.5167 s and stays at that ratio at the closed plateau. It shrinks from
7.564 mm to 3.796 mm, about **0.014 mm** above the allowed half-rest length.
The repaired web already moves up to 0.954 mm under its 1 mm bound. The observed
margin belongs to this pose and motion. There is no demonstrated corrective
with adequate headroom to reach the remaining rim surfaces. [Wrist controls](MPFB_HAND_CAPABILITIES_REVIEW.md) ·
[Individual finger controls](MPFB_FINGER_CUPPING_REVIEW.md) ·
[Deformation controls](HAND_DEFORMATION_REVIEW.md).

## Practical equipment readiness

| Requirement | Assessment and evidence |
| --- | --- |
| Set the forearm, wrist and palm | **SUFFICIENT FOR STATIC FEASIBILITY.** The preserved distributed roll and palm-up support fixture establish an available frame. Changing the wrist and forearm of the existing hold drove the equipment into the skin in the rejected alignment trials. |
| Palm and thumb near the intended surface | **SCOPED PASS.** On the fixed horizontal shaft, the preserved static support reaches 2.035 mm at the palm and 0.518 mm at the thumb, with zero vertex penetration and zero proper crossings in the baseline audit. The arm-context render shows the shaft over the palm heel. |
| Seat an independently articulated finger pad | **UNVERIFIED.** The whole-digit shaft gaps are 59.10 mm index, 54.83 mm middle, 49.85 mm ring and 40.34 mm little. The closer PIP-alignment alternative recorded 81 proper body/equipment crossings with a 0.1 mm margin, despite 1.655 mm vertex penetration. Gap, depth and crossings all matter. |
| Reach without destabilizing the hand | **PARTIAL.** The measured index MCP is 69.91 mm from the shaft surface. The index bone chain plus distal-pad radius gives a loose upper reach bound of 81.08 mm. The current distal pad is still 93.55 mm from the same lateral shaft. The positive 11.17 mm length margin warrants testing one pad target. Joint limits, neighboring skin, the approach path and collision determine whether the target is usable. |
| Maintain contact through exercise | **UNVERIFIED for one hand.** The existing moving two-hand goblet fixture passed its own 181-sample analytic-envelope test, with a 0.0363 mm maximum shaft gap and 2.392 mm maximum vertex penetration after refinement. That is scoped evidence for its vertical shaft and attachment. The upper-head fixture remains static and rejected. |

[Preserved static support](MPFB_COMBINED_SUPPORT_REVIEW.md) ·
[Failed alignment trials](MPFB_CONTACT_ALIGNMENT_REVIEW.md) ·
[Moving fixture scope](EQUIPMENT_LIBRARY_REVIEW.md) ·
[Static support arm context](../outputs/hand-capabilities/combined-support/capture/reviewed/one-hand-support-context-960.png) ·
[Reach audit](../outputs/hand-readiness-d5e00bd/geometry-audit.json).

## Architecture decision

| Path | Evidence and disposition |
| --- | --- |
| **A. MPFB isolated grip feasibility** | **Recommended.** Technical wrist and individual articulation controls, a scoped palm/thumb support and a measured index length margin give a concrete, bounded test. Keep the MPFB rig and its current artifacts as the control lane. |
| **B. Local palm/index corrective** | The sampled boundaries are intact and the largest visual opening crosses markedly different depths. The current web already approaches both the displacement and strain limits. Evidence for a specific defect with a safe corrective target is missing. |
| **C. More capable hand representation** | The existing LibHand study found a 0.032× minimum closed edge and 1,378 proper crossings under the same test limits. A candidate representation would need calibrated thumb and individual finger control, compound-pose skinning, preservation at the wrist attachment and a documented static object contact pass. The present evidence supports retaining the MPFB body pipeline. |

[Matched LibHand evidence](HAND_INDEPENDENT_FIST_REVIEW.md) ·
[Hand interaction architecture](architecture/HAND-INTERACTION.md) ·
[Equipment attachment architecture](architecture/EQUIPMENT-USE.md).

The **next implementation milestone** is a single left index-pad engagement on
the lateral surface of the preserved horizontal dumbbell shaft, with palm and
thumb support retained. Use the existing static fixture as the control and
define explicit, separate targets for the palm, thumb and index pad on the actual
exported triangles. Keep hand size, equipment geometry and arm frame fixed for
the feasibility test. Require less than 5 mm of measured surface clearance at
each target, less than 3 mm vertex penetration, zero crossings under the
existing proper-crossing screen and the retained hand and wrist deformation
limits. Report the unassigned digits' clearances, check
Blender and browser parity and inspect matched palm, side and contextual views.
The result is a static engineering verdict with separate visual and human
review. The architecture retains distinct equipment, pose and presentation
ownership.

## Verification and reproduction

The branch records a decision and read-only diagnostics. The audit reused the
pinned refinement GLB and its passing 5,761-phase report, independently
reproduced the limiting edge on the 361-phase schedule, checked the exact pad
positions at the three displayed phases and retained the original renders and
MP4s. The geometry report reproduced byte-for-byte. All 279 unit tests passed
on this branch. The preservation check found zero changes across 1,391 active
checkpoint, contact, reference and user files, 21,639 earlier protected files,
and the separate 1,139-file equipment baseline.
[Audit replay](../outputs/hand-readiness-d5e00bd/geometry-replay.json) ·
[Unit tests](../outputs/hand-readiness-d5e00bd/tests.log) ·
[Preservation audit](../outputs/hand-readiness-d5e00bd/preservation.json).

```powershell
python work/mpfb-hand-readiness-audit.py
python work/mpfb-hand-readiness-plates.py
python reference-library/tools/prepare_goblet.py --check
python -m unittest discover -s tests -v
```

The local scripts create evidence exclusively in
`outputs/hand-readiness-d5e00bd`, which must exist before the first run. Keep
the existing evidence when preparing a fresh run. The recorded replay used
`--report-name geometry-replay.json` to write its measurements beside the first
report for a byte comparison.

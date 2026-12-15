# MPFB elbow deformation recovery

## Decision

| Gate | Result |
| --- | --- |
| Six-region grip contact | **PASS** on the frozen hold and both experimental exports. |
| Held arm deformation and self-crossings | **BLOCKED.** Neither candidate passes Gate A. |
| Engineering visual review | **FAIL for elbow acceptance.** The inside crease remains pinched and the localized morph adds a ridge. |
| Small articulation and useful movement | **BLOCKED at Gate A.** The accepted elbow movement range is empty. |
| Human approval | **Pending.** Exercise use, Handhold and bilateral fitting remain blocked. |

The comparison starts at `6e82b87`. The six-region static export is byte-identical to SHA-256 `8840193fb0a0e6f7cfb07029d136f64c332154145ef82f4633a4a8dd859aac70`. The complete sealed static evidence, the earlier pose hashes and both calibrated palm attachment transforms reproduce. The local StrengthLog packet `ref.fff8fe1c93a7` establishes underhand equipment orientation. Its supported-forearm pose supplies no elbow correction or motion calibration.

## Root cause and exact witnesses

The raw bind mesh and the bind mesh with the four existing grip correctives both have **zero proper crossings** in the inherited elbow scope. All **98** held-pose crossing pairs beyond the 0.1 mm margin are absent at bind. The same raw vertex and face IDs connect through the welded elbow surface. In those 98 pairs the shortest measured face-to-face surface paths are 4.83–194.89 mm, within the 211.07 mm neighborhood derived from the bind elbow. They classify as pose-induced local folds. The pair scan also identifies **113** proper held crossings before the margin test.

Each endpoint of the **21** compressed transition edges blends only `upperarm02.L` and `lowerarm01.L`. Neither bone's individual held skin operator shortens these edges by more than 2.38 parts per million. The blended surface reaches **0.331573×** at edge `16418–67170`. The inverse-bind skin reconstructs the source within **0.294 µm**, and the previous grip correctives have **zero displacement** on the diagnosed witnesses. The measured compression and crossings arise from the posed two-bone blend at the elbow.

The reproduced, previously rejected +20° GLB reaches **0.242041×** and has 39 compressed transition edges and 131 crossing pairs. Compared with the held pose, **26 compressed edges and 92 crossing pairs are new**, while eight edges and 59 pairs clear their gates. The diagnostic records each pair's raw face and vertex IDs, neutral and posed positions, topology classification and all nonzero skin influences. Its joint audit records bind, local and world matrices for the arm chain, including `lowerarm02.L` and the wrist. [Exact diagnosis and witnesses](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/diagnosis.json)

## One coordinated pose and one localized corrective

The first experiment reduces the held proximal forearm roll relative to its bind swing. It distributes a bounded 30° change as −15° about the `upperarm02.L` segment and +15° about the `lowerarm01.L` segment. `lowerarm02.L` compensates to hold the distal target. Only those three local rotations change. The 90° elbow hinge, all original joint translations and scales, the wrist orientation, the digit poses and the equipment relationship remain fixed to the measured tolerance. The wrist pivot moves **0.064 µm**. The calibrated `wrist_from_palm` and `palm_from_equipment` transforms remain in force.

Coordination reduces the inherited crossing count from 98 to 72. Compression worsens to 44 edges, two collapsed faces, and a minimum edge ratio of 0.095062×. The supplemental scan covers relative geometry between the separately rolled bones. It finds 86 extra pairs on the coordinated pose and 82 on the original hold. Keep these counts separate from the earlier 98-pair scope.

The second experiment uses the original held pose as its seed because coordination worsened compression. It creates one dual-quaternion deformation reference on welded vertices influenced only by the two elbow bones. The reference is baked back through the original skinning operators as one versioned, portable sparse glTF POSITION/NORMAL morph. It moves **493 position vertices** by at most **7.773 mm**, updates **603 normals**, and decodes within **0.00028 µm** of the reference. Shape and topology data, colors and region identity, bind matrices, skin weights, equipment, all original transforms and the prior four morphs are preserved. Its wrist and grip vertices remain exact. It adds an elbow ridge, worsens compression and increases proper crossings to 118 in the original scope. [Candidate gate results](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/gate-a.json) · [Candidate vertex, face and weight records](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/comparison-witnesses.json)

| Held export | Elbow min edge ratio | Elbow edges below 0.5× | Elbow faces below 0.1× area | Forearm min edge ratio | Crossing pairs in original scope |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 0.331573× | 21 | 0 | 0.331573× | 98 |
| Coordinated | 0.095062× | 44 | 2 | 0.318181× | 72 |
| Local morph | 0.193234× | 46 | 1 | 0.193234× | 118 |

## Grip margin and visual evidence

| Region | Retained connected faces | Smallest remaining contact-band margin across the three holds |
| --- | ---: | ---: |
| Palm | 99 | 0.032242 mm |
| Thumb | 7 | 0.306058 mm |
| Index | 4 | 0.200000 mm |
| Middle | 5 | 0.460862 mm |
| Ring | 11 | 0.109581 mm |
| Little finger | 11 | 0.065877 mm |

Minimum shaft clearance is **0.073820 mm**. The little-finger head clears by at least **0.500065 mm**. The opposite head clears by at least **1.018983 mm**. Measured body-equipment penetration, proper equipment crossings and proper hand self-crossings are zero in each held case. Wrist-boundary edge ratios still pass. The largest position change across the 127 retained grip vertices is **0.067 µm**.

The held silhouettes and hand-to-dumbbell alignment are similar at 320 pixels. At 960 pixels the inner crease remains visibly pinched. The local morph adds an uneven ridge across the elbow transition. Raw frames remain available beside the projected failure overlays. The failed Gate A makes early and maximum accepted motion views ineligible. [Review gallery](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/review.html) · [Elbow comparison, 320 px per case](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/held-side-320.png) · [Elbow comparison, 960 px per case](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/held-side-960.png) · [Wrist, hand and dumbbell](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/held-fingers-960.png)

## Reproduction and verification

All **319 unit tests** pass, including four targeted witness and preservation tests. The three static GLBs reproduce byte-for-byte on a second build. Khronos validation finds zero errors and the five inherited warnings in each. Blender 4.5.11 and Chromium 145 reproduce all three skinned surfaces within the existing 10 µm tolerance. Maximum body correspondence errors are **1.254 µm** in Blender and **0.278 µm** in Chromium. Both consumers also check the actual dumbbell. The preservation audit checks **24,016 files**, including the six pre-existing working-tree edits and the entire prior transport output. [Native correspondence](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/blender-parity.json) · [Chromium correspondence and captures](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/capture/browser.json) · [Preservation audit](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/preservation.json)

Run from the repository root with the pinned grip archives, Blender and Playwright Chromium available. Use a fresh run name.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$run='mpfb-elbow-recovery-repro'
python studio/hand_elbow_diagnostics.py --run $run
python studio/hand_elbow_recovery.py --run $run
Get-ChildItem "outputs/hand-capabilities/$run" -Filter '*.glb' | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background -t 2 --python-exit-code 1 --python studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
python studio/hand_elbow_review.py render --run $run
python -m unittest discover -s tests -v
```

Use `python studio/hand_elbow_review.py seal` with the run name, the checked preservation audit and the notes from inspection to create the review sidecars. [Original GLB](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/control.glb) · [Coordinated GLB](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/coordinated.glb) · [Local morph GLB](../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/corrective.glb)

## Architectural decision

| Path | Evidence and cost |
| --- | --- |
| Refine MPFB's elbow skinning or rig | The source shell is clear at bind and all failing edges trace to the two bending bones. A localized pivot and weight-transition calibration can target the measured fold while reusing the existing hand and equipment contract. It requires unchanged-gate validation on the held pose. |
| Reusable arm-specific corrective system | The portable morph path reproduces deformation reliably. The tested dual-quaternion target worsens the fold. A reusable system would need a target that passes compression and collision checks, then verified pose coverage. |
| Different upper-limb rig or character | A clean candidate can provide a useful comparison if MPFB's local transition remains blocked. It would require new hand and palm calibration, region preservation and consumer parity. This study provides no replacement evidence. |

**Next milestone.** Run one isolated, collision-constrained MPFB elbow pivot and weight-transition calibration against the exact held grip. Use the recorded crossing and compression witnesses as the acceptance targets and require Gate A before testing motion.

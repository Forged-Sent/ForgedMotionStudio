# MPFB elbow calibration handoff

## Diagnosis at the held grip

The 98 original crossing pairs form four connected groups of 35, 31, 24 and 8. A group joins faces through an actual crossing or a shared welded edge on the implicated surface. The groups of 35 and 8 involve spine-weighted torso faces against upper-arm skin. All six corners of each of those 43 pairs lie outside the exclusive two-bone elbow blend. A weight change confined to that blend therefore leaves all 43 crossings exactly in place. Sharing the same connected body shell did not identify which anatomical surfaces crossed in the earlier report.

The other two groups involve the folding arm. For every one of the 21 compressed edges, applying the mean endpoint weight uniformly predicts a length of 0.859–0.906× rest. Adding the measured spatial weight change reconstructs the actual compressed edge. This distinguishes contraction from the blend matrix itself from cancellation introduced by the weight gradient. The worst actual ratio is 0.331573×. The earlier sampled arm results go from 98 pairs at 90° to 131 at 110° with nonmonotonic pair counts. These are archived rejected poses.

The [diagnostic map](../../../outputs/hand-capabilities/elbow-calibration-reviewed/diagnosis.json) records crossing-pair membership, bind and held operators, node IDs, singular values, per-edge gradients, and the full angle series. The [source witness map](../../../outputs/hand-capabilities/mpfb-elbow-recovery-reviewed/diagnosis.json) supplies exact triangle corners and source skin weights. Crossing depth in this study means the smaller endpoint-to-plane distance for an actual piercing edge, maximized over hits in both directions. It reproduces the existing 0.1 mm margin and is a fold-severity measure.

## Fixed-endpoint placement

The lateral separation deficit of the 43 torso pairs predicts a 6.693° swivel about the shoulder-to-distal-forearm chord. Two rotations at existing joints implement that swivel and restore the distal world frame. The elbow moves 13.948 mm while the wrist and equipment stay at the held target. All 43 original torso pairs clear, though different faces intersect. The inherited crossing count falls from 98 to 74 and the separate supplemental count from 82 to 50. All 21 compressed elbow edges remain, as predicted for this common rigid rotation of their two skin operators. [Pivot-only export measurements](../../../outputs/hand-capabilities/elbow-calibration-reviewed/pivot-measurement.json)

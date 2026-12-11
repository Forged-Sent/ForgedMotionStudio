# Knowledge index

This is the lightweight counterpart of Forged & Sent's Git-and-Obsidian project notes. All essential pages are plain Markdown and work on GitHub without plugins.

## Reading order
1. [HOME](../HOME.md): what to focus on.
2. [WORK](WORK.md): the one task board.
3. [SYSTEM](../architecture/SYSTEM.md): actual code boundaries and future seams.
4. [ADRs](../architecture/DECISIONS.md): accepted versus proposed choices.
5. The single [next-slice plan](../plans/NEXT-SLICE.md) or the milestone report relevant to your task.

For the MPFB athlete lane, start with the [Sol Max recovery](handoffs/SOL-MAX-HAND-SYSTEM-MORNING.md#independent-recovery) and its [production milestones](../plans/ROADMAP.md#mpfb-production-milestones).

## Sources and authority

**Implementation:** source code and tests. **Measured evidence:** build-specific reports and generated artifacts, with source SHA and commands. **Approved intent:** accepted ADRs. **Plans:** WORK and roadmap. Never treat a proposed feature or an agent's claim as implemented.

Useful historical evidence:
- [MPFB bodyweight baseline](../MILESTONE_REVIEW.md)
- [Static Heatsy import and anatomy](../HEATSY_COMPATIBILITY_REVIEW.md)
- [Animated Heatsy squat investigation](../HEATSY_BODYWEIGHT_REVIEW.md)
- [Skin-weight deformation repair](../HEATSY_DEFORMATION_REPAIR.md)
- [Equipment library and MPFB grip refinement](../EQUIPMENT_LIBRARY_REVIEW.md)
- [Individual MPFB hand capabilities and blocked bilateral gate](../MPFB_HAND_CAPABILITIES_REVIEW.md)
- [Isolated thumb articulation and remaining one-hand support limit](../MPFB_THUMB_ARTICULATION_REVIEW.md)
- [Isolated finger/palm cupping and distinct one-hand contact fixtures](../MPFB_FINGER_CUPPING_REVIEW.md)
- [Palm influence diagnosis and isolated ring/distal closure](../MPFB_FINGER_CLOSURE_REVIEW.md)
- [Combined one-hand support and actual equipment contact](../MPFB_COMBINED_SUPPORT_REVIEW.md)
- [Bounded one-hand contact alignment and rejected equipment/arm fits](../MPFB_CONTACT_ALIGNMENT_REVIEW.md)
- [Bare-hand opening/closing diagnostic and local deformation witnesses](../MPFB_HAND_CYCLE_REVIEW.md)
- [Controlled hand deformation derivatives, corrected PIP and failed full-hand transfer](../HAND_DEFORMATION_REVIEW.md)
- [Reusable fixed corrective library, held-out poses and remaining full-fist failure](../HAND_REUSABLE_REVIEW.md); [bounded methods and licensing research](../HAND_REUSABLE_METHODS.md)
- [Exact-reference PIP/DIP correction, preserved PIP and remaining MCP/web limit](../HAND_REFERENCE_CONTOURS_REVIEW.md)
- [MCP/web axis isolation, portable static comparisons and preserved PIP/DIP checks](../HAND_MCP_WEB_REVIEW.md)
- [Middle-finger plane review, fuller closure and portable comparison cycles](../HAND_FLEXION_CONTOURS_REVIEW.md)
- [Finger-specific palm closure, fixed pad diagnostics and inherited cross-hand influence failure](../HAND_PALM_CLOSURE_REVIEW.md)
- [Isolated four-weight correction for cross-hand influence](../HAND_CROSS_WEIGHT_REVIEW.md)
- [Finger-pad seating with repaired skin and joint-local contour measurements](../HAND_PAD_SEATING_REVIEW.md)
- [Isolated knuckle and crease correction on the repaired closure cycle](../HAND_KNUCKLE_CREASES_REVIEW.md)
- [Second contour pass for knuckle shoulders and curved palm-side folds](../HAND_CONTOUR_REFINEMENT_REVIEW.md)
- [Open-source hand research and executed comparison](../HAND_INTERACTION_RESEARCH.md), [rights ledger](../HAND_INTERACTION_LICENSES.md) and [offline architecture proposal](../architecture/HAND-INTERACTION.md)
- [Hand reliability checkpoint, contour comparisons and playback evidence](../HAND_OVERNIGHT_RELIABILITY_REVIEW.md)
- [Bare-hand thumb opposition, wrist isolation and whole-fist visual review](../HAND_THUMB_OPPOSITION_REVIEW.md)
- [Matched MPFB and LibHand fist comparison with authored poses](../HAND_INDEPENDENT_FIST_REVIEW.md)
- [Late MPFB thumb opposition and localized side-opening refinement](../HAND_THUMB_REFINEMENT_REVIEW.md)
- [MPFB hand readiness, measured pocket boundaries and the static contact decision](../MPFB_HAND_READINESS_DECISION.md)
- [Single-index shaft feasibility, unchanged GLB and measured reach limit](../MPFB_INDEX_CONTACT_REVIEW.md)
- [Rigid shaft placement, three-region contact and fixed-skin crossing evidence](../MPFB_RIGID_PLACEMENT_REVIEW.md)
- [Reference-driven transverse grip, measured contacts and finger deformation limits](../MPFB_TRANSVERSE_GRIP_REVIEW.md)
- [Deformation-aware coupled grip IK and remaining fixed-shaft pad limits](../MPFB_COUPLED_GRIP_IK_REVIEW.md)
- [Isolated little-finger reach with fixed shaft and measured head clearance](../MPFB_LITTLE_FINGER_REACH_REVIEW.md)
- [Fixed-shaft index pad face diagnostics and the collision-free two-face near-miss](../MPFB_FINAL_INDEX_CONTACT_REVIEW.md)
- [Localized index pad corrective, six-region static pass and sensitivity limits](../MPFB_LOCALIZED_INDEX_PAD_REVIEW.md)
- [Static grip movement envelope, exported trajectory and rigid-motion control](../MPFB_GRIP_MOVEMENT_FEASIBILITY_REVIEW.md)
- [Articulated palm attachment, preserved contact and measured elbow deformation limits](../MPFB_ARTICULATED_GRIP_TRANSPORT_REVIEW.md)
- [Exact elbow fold witnesses and rejected held-pose recovery comparisons](../MPFB_ELBOW_RECOVERY_REVIEW.md)
- [Overnight elbow calibration, restored strain margins and remaining collisions](handoffs/ELBOW-RECOVERY-OVERNIGHT.md)
- [Full-surface elbow recovery, cleared torso interface and corrective decision](handoffs/ELBOW-FULL-SURFACE-RECOVERY.md)
- [Internal visual exercise reference library](../../reference-library/INDEX.md): partial source evidence, equipment/grip catalog and continuation queue; not executable motion or human approval.
- [Exact reference lookup and goblet comparison](../../reference-library/packets/README.md): three separate packets, verified local media and explicit view/phase mismatches. [Integration evidence](../REFERENCE_INTEGRATION_REVIEW.md).

## Working practice

For each small change, start with the current WORK row; verify the source and constraints, keep the change isolated, attach output evidence, then update that row and affected architecture note **in the same PR**. Use [a handoff note](handoffs/TEMPLATE.md) only when pausing before a PR.

This vault intentionally has **no generated dashboards, database, documentation CI or automatically synchronized boards**. Keep the index and links honest by hand.

## Model and subagent selection

See [Cost-aware agent delegation](AGENT-DELEGATION.md) for when to assign routine independent work to a lower-cost model with generous capability headroom, and when to keep work with the stronger coordinator. The policy does not create subagents or configure models automatically.

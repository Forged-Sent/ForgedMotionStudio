# Work | Single work board

**Source of truth for task priority and next action.** Use [GitHub](https://github.com/Forged-Sent/ForgedMotionStudio/pulls) for actual PR/CI state. Update a row in the same PR that changes the related work. No derived Kanban file to regenerate.

## Next

| ID | Task | State | Done when | Next action |
| --- | --- | --- | --- | --- |
| FMS-01 | Attachment-aware deformation / volume feasibility | **PARTIAL. One-sided sartorius pelvic pin rejected** | Improved regional strain and collision outcomes with separate human appearance review | Identify the opposing tensor fasciae latae attachment and inspect the deep-flexion clearance to rectus femoris and adductor longus. The [fixed-cap proof](handoffs/ASTRA-SARTORIUS-AND-BOOTSTRAP.md) rules out a bridge-only revision under the measured constraints. |
| FMS-02 | Native Blender parity diagnosis | **PASS on the isolated two-thigh derivative. Parent FAIL reproduced** | Position correspondence passes at 10 µm with the same animation and anatomical mesh | Use the [verified basis derivative](handoffs/ASTRA-ARM-LATTICE.md#heatsy-native-parity) as a precision control for FMS-01. The historical repair remains PARTIAL |
| FMS-08 | Reusable equipment library and MPFB grip | **Technical PASS; visual PARTIAL; movement/human unapproved** | Three standalone catalog items, lazy loading, bounded resources, goblet interaction and preview pass; improved finger contour has separate visual evidence | [Source-only dumbbell inspection](handoffs/ASTRA-SQUAT-COUNTERBALANCE.md#independent-studio-and-validator-changes) now serves the reviewed geometry. For grip work, consult the [library and grip review](../EQUIPMENT_LIBRARY_REVIEW.md) and the [separate grip packets](../../reference-library/packets/README.md) before a new correction. Scope head-support as a distinct variation; retain shaft fixture and unresolved thumb-web evidence |
| FMS-09 | Internal visual reference integration | **Workflow PASS; research PARTIAL; human unreviewed** | Exact lookup, verified local paths/hashes, explicit missing/conflicting evidence and three private goblet comparison packets; no animation changes | [Integration review](../REFERENCE_INTEGRATION_REVIEW.md) and [packet workflow](../../reference-library/packets/README.md). Resolve selected grip close-ups and matched views for the next implementation; breadth expansion remains in the [continuation backlog](../../reference-library/research-gaps/continuation.md), not this milestone |
| FMS-10 | Reference-driven upper-head support grip | **PARTIAL: static candidates rejected; bilateral work blocked** | Natural standing grip with actual upper-head contact, no unacceptable intersections, then separate full-cycle validation | Retain [head-support evidence](../GOBLET_HEAD_SUPPORT_REVIEW.md). First complete FMS-11 individual hand capabilities and visual review; do not resume a coupled bilateral fit yet |
| FMS-11 | MPFB individual hand capabilities | **Bind, six-region grip, collision and wider strain PASS on the lattice. Held Gate A and articulation BLOCKED** | Natural open/close motion and one-hand equipment support pass technical and visual review | The [exported arm lattice](handoffs/ASTRA-ARM-LATTICE.md) isolates 14 excess folds near the axilla. Obtain a reviewed shoulder-to-chest surface and evaluate independent support for the two sides before motion |
| FMS-12 | Open-source hand interaction feasibility | **Research/prototype complete; MPFB grasp rejected; capability PARTIAL** | Object-aware reusable one-hand motion passes exact skin contact, deformation and visual review with cleared rights | [Research and comparison](../HAND_INTERACTION_RESEARCH.md), [rights ledger](../HAND_INTERACTION_LICENSES.md), [offline seam](../architecture/HAND-INTERACTION.md). Handhold control solves multiple geometries; MPFB endpoint remains rejected. Reusable deformation is implemented experimentally, but FMS-11 still blocks solver-generated cylinder poses, trajectories and bilateral fitting |

## Waiting for review or input

| ID | Task | State | Done when | Next action |
| --- | --- | --- | --- | --- |
| FMS-03 | Anatomical and movement acceptance | **Waiting** | Named reviewer approves representative poses and complete playback, with recorded caveats | Review actual exported front/side videos; bring appearance references |
| FMS-04 | Rights-cleared squat motion | **Waiting** | Reusable input has source, performer consent and redistribution/derivative grant | Prepare controlled capture or suitable licensed skeletal motion |

FMS-03 has a [phase-shaped counterbalance study](handoffs/ASTRA-SQUAT-COUNTERBALANCE.md) beside the [low-arm control](handoffs/ASTRA-SQUAT-CONTACT.md). Review the shallow backswing, faster forward reach and bottom reversal in both cameras. The medial hip crease first crosses at 0.733 s. Test an attachment or deformation change against those exact pairs and the abdominal contact at depth before accepting further pose changes.

## Later, gated by accepted bodyweight proof

| ID | Task | State | Done when | Next action |
| --- | --- | --- | --- | --- |
| FMS-05 | Goblet and dual-dumbbell variations | **Later** | Three distinct technique/equipment variants export and pass separate movement/grip review | Reuse one approved lower-body base; define grip/contact presets |
| FMS-06 | Portable versioned release bundle | **Later** | GLB, MP4/WebP, poster and manifest agree on timing, rights, IDs, hashes and approvals | Define small consumer contract without Flutter coupling |
| FMS-07 | Minimal nontechnical authoring UI | **Source-to-review timed air squat** | Person can select a supported exercise, configure its generated animation, preview and export a review asset | Run the [source-only build and browser ZIP workflow](handoffs/ASTRA-SOURCE-TO-REVIEW.md). Have a named reviewer inspect the exported repetition by GLB hash and time. Further technique controls need variation-specific evidence. |

## Completed engineering proofs (not product approvals)

- **FMS-13 · Morning integration PASS.** The 1280px and 320px browser checks cover packet downloads, saved views and recovery from a failed equipment switch. Next, observe a first-time reviewer explain the downloaded verdict on a physical phone. Held arm Gate A remains blocked under FMS-11. [Morning demo, evidence and decisions](handoffs/STUDIO-NEXT-MORNING.md)

- **FMS-13 · Internal reviewer workflow.** Five examples support direct equipment selection, return to the selected evidence and a downloadable list of changed or missing files. Next, observe a first-time reviewer using a physical phone. [Stage 1 demo and verification](handoffs/STUDIO-NEXT-PRODUCT.md)

- **FMS-13 · Saved review setup.** Both recorded squat proofs support front/side preview, playback speed and a reproducible local manifest with checked evidence and licenses. Next, have a first-time reviewer reopen a saved view and identify the outstanding human gate. [Stage 2 walkthrough and evidence](handoffs/STUDIO-NEXT-AUTHORING.md)

- **MPFB squat:** local synthetic GLB, MP4 and viewer path; [milestone review](../MILESTONE_REVIEW.md).
- **Static Heatsy:** loss-tested geometry and muscle attributes; [compatibility evidence](../HEATSY_COMPATIBILITY_REVIEW.md).
- **Animated Heatsy diagnostic:** technical loop and comparisons; **deformation PARTIAL**. [Report](../HEATSY_BODYWEIGHT_REVIEW.md).
- **Deterministic weight correction:** tearing reduced but remaining severe compression; expected exit code 2. [Repair report](../HEATSY_DEFORMATION_REPAIR.md).

One person/agent owns each active code change. If a task spans sessions before it has a PR, create one [handoff](handoffs/TEMPLATE.md).

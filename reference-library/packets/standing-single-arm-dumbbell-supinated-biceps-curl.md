# Standing single-arm dumbbell supinated biceps curl

**RESEARCH / PENDING** · Packet v1 · 2026-12-09
Variation ID `standing-single-arm-dumbbell-supinated-biceps-curl` · Family `biceps-curl`

| Record | Evidence or open decision |
| --- | --- |
| Rig and implement | Original MPFB geometry and rig control. First prototype uses the anatomical right hand, one free dumbbell and an unloaded left hand. The side choice is an authoring decision. A left-hand version needs its own contact readback. |
| Equipment identity | Studio `equipment-catalog/1` item `dumbbell`, one straight handle and two heads. Local inspection GLB SHA-256 `eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d`. Its authoring generator records MIT for the geometry. Mass is unspecified. [Catalog definition](../../studio/equipment_catalog.py) |
| Phase boundaries | Standing with working arm lowered → onset of elbow flexion → reversal at peak flexion → elbow extension → return to standing start pose. These are event labels. Times, angles and the moving path of the handle remain unmeasured. |
| Contact and stabilization | The right palm and fingers engage the handle. Track forearm supination and wrist orientation relative to the handle from start to finish. Review elbow travel, upper arm, torso rotation and sway, both planted feet, unloaded hand clearance and both dumbbell heads against the body. Thumb placement and wrist angles need close views. |

**Source and rights.** The MedBridge program hosted by Upswing Health names this exact variation and describes a standing, one-hand, palm-forward curl with a return. Only the document text was checked. Continuous footage, synchronized views, measured hand contacts and a reusable skeletal take are missing. Rights to copy the illustrations, derive animation from them or distribute performer motion have not been established. No source media accompanies the packet. [MedBridge exercise sheet, “Standing Single Arm Bicep Curls Supinated with Dumbbell”](https://upswinghealth.com/wp-content/uploads/2020/09/Elbow-Strain.pdf)

**Conflicting fixtures.** The seated Precor RSL0204 has an arm pad and linked handles. The existing wrist-curl research addresses wrist motion. Studio's six-region transverse hold and 3° swivel keep the equipment fixed. None measures a traveling dumbbell through an elbow-flexion repetition. [Seated Precor](../exercises/biceps-curl/precor-rsl0204-biceps-curl.md) · [Wrist curl](../exercises/wrist-curl/dumbbell-wrist-curl.md) · [Swivel measurements](../../docs/knowledge/handoffs/ASTRA-FOREARM-COLLAR.md)

**Review record.** Technical playback **NOT VERIFIED**. Appearance **PENDING**. Movement **PENDING**. Human movement/anatomy review **UNREVIEWED**. Source-motion grant, performer consent, executable recipe, generated clip, review notes from a named reviewer and output hashes are absent.

**First non-squat proof after visual benchmark review.** Obtain one rights-cleared right-arm take including descent and return, documented performer consent, and front and side views with a usable view of the hand. Record source digest, grant scope and phase locators. Use the existing normalized-motion and MPFB export path to produce one full-rep GLB. Compare the moving shaft against the same hand surfaces through both reversals, record elbow and wrist trajectories and body collisions, and replay the entire loop in Blender and Chromium. Attach rig, recipe, GLB and camera hashes before submitting the movement and appearance for separate review. [Studio pipeline](../../docs/architecture/SYSTEM.md)

# MPFB little-finger reach | Fixed transverse dumbbell

December 3, 2026 · Static technical study · Input checkpoint `1da8b12`

| Check | Result |
| --- | --- |
| Isolated little-finger reach | **PASS.** Eleven connected pad faces qualify on the shaft. The adjacent head clears the skin by 0.500 mm. |
| Whole grasp | **BLOCKED.** The preserved index still has zero qualifying faces. |
| Engineering visual | **PARTIAL.** The little finger wraps beside the ring finger, with a tight distal crease at detailed size. |
| Movement and grip stability | **NOT EVALUATED.** One static contact pose. |
| Human approval | **PENDING.** Handhold and bilateral work remain **BLOCKED**. |

[Matched 960 and 320 px views](../outputs/hand-capabilities/little-finger-reach-proof/review.html) · [Static GLB](../outputs/hand-capabilities/little-finger-reach-proof/little-finger.glb) · [Measured contacts and collisions](../outputs/hand-capabilities/little-finger-reach-proof/validation.json) · [Search and preservation evidence](../outputs/hand-capabilities/little-finger-reach-proof/reachability.json)

## Fixed fixture and method

The exact `dumbbell-wrist-curl` reference packet and local StrengthLog preview `ref.fff8fe1c93a7`, frames 26 and 39, show an underhand transverse hold. The head partly occludes the little-finger pad, so the study uses the fixed tissue and shaft surfaces from the archived coupled solve. See the [coupled grip checkpoint](MPFB_COUPLED_GRIP_IK_REVIEW.md).

The test permits rotations only at `finger5-1.L`, `finger5-2.L` and `finger5-3.L`. Nine evenly spaced samples per joint cover the prior individual flexion ranges. The fourth parameter steers the little finger toward the ring around the existing MCP pivot in 1° increments. Its axis is perpendicular to the neutral proximal segment and the shaft direction. The total MCP turn stays inside the prior flexion magnitude. The steering range is an engineering choice and anatomical range remains unassessed.

The search evaluated **2,917 poses in 32.75 s**, including the frozen control. On the original hinge plane, 33 of 730 samples had a qualifying pad patch. Four of those samples had vertices inside the adjacent head while clearing the shaft and opposite head in the screening proxy. No sample through 2° of steering combined a qualifying patch with the conservative solid-clearance proxy. At 3°, three samples met both. The highest-margin sample passed the full exported-mesh check on its first evaluation. The grid establishes an example of reach at the fixed station. It gives neither a continuous feasibility bound nor a minimum steering angle.

Each trial evaluates the existing pose-dependent hybrid surface on the little-finger influence region. The export adds one sparse static corrective on top of the checkpoint corrective. The original binary buffer remains an exact prefix, with the same rest geometry, skin weights, inverse binds, equipment and source corrective. Exactly 164 other world node transforms and 69,171 body vertices match the checkpoint, including the wrist, forearm and all four established patch surfaces. The palm, thumb, middle and ring patch counts remain 99, 7, 5 and 11, respectively. The index witness is still 0.281 mm with zero qualifying faces.

## Matched contact and clearance

| Static pose | MCP / PIP / DIP flexion | MCP steering | Nearest pad–shaft gap | Connected pad faces | Adjacent head gap | Head crossings |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Preserved checkpoint | 0° / 11.79° / 43° | 0° | 25.694 mm | 0 | 0.200 mm | 0 |
| Original hinge at matched flexion | 0° / 66.50° / 32.25° | 0° | 0.280 mm | 15 | 0 mm | 30 |
| Isolated reach | 0° / 66.50° / 32.25° | 3° inward | 0.735 mm | 11 | 0.500 mm | 0 |

At identical flexion angles, the original hinge enters the head to a measured depth of 0.482 mm and produces 30 proper crossing pairs at the original 0.1 mm margin. The steered pose keeps 26.44 mm² of qualifying pad surface and clears the opposite head by 1.019 mm. Its farthest contact sample is 1.934 mm. Both measured equipment penetration and proper hand self-crossings are zero. The hinge-only comparison is rejected by the existing head and equipment crossing gates. [Annotated hinge-only comparison](../outputs/hand-capabilities/little-finger-reach-proof/hinge-only-frame-960.png)

The 2 mm pad band, three edge-connected faces, opposed normals at dot ≤ −0.5, 5 mm palm and thumb bands, <3 mm vertex penetration rule, 0.1 mm crossing margin, and existing 0.5–2× edge and 0.1× triangle-area limits all remain in force. The steered hand measures 0.578209–1.609711× for eligible edges, with zero screened area collapses. The forearm measurement retains its inherited 0.331573× minimum outside the scoped deformation gate. The 0.2 mm isolated-search proxy is the same conservative optimizer clearance used at the coupled checkpoint. The unchanged exact surface checks decide acceptance after export.

## Validation and visual review

- **Python:** 298 tests pass. The added tests cover the admitted influence region and independently gate the slice without masking the unresolved index contact.
- **Reproduction:** Two separate runs reproduce the three GLBs, manifest, frame and validation byte for byte. The reachability data match apart from wall time.
- **Consumers:** glTF validation reports zero errors and the same five inherited warnings in all three GLBs. The corrected pose's maximum Blender 4.5.11 symmetric surface error is 1.254 µm. Chromium 145 compares all 70,959 skinned vertices with 0.2774 µm maximum error. The existing threshold is 10 µm. Both Chromium capture profiles pass the applicable camera and resource lifecycle checks.
- **Preservation:** 23,181 protected files match their hashes, including the checkpoint and the six user edits. [Audit](../outputs/hand-capabilities/little-finger-reach-proof/preservation.json)
- **Visual review:** The palm view at 960 px shows the little finger curled into the open space just inside the head. The fold near its tip remains sharper than those on the neighboring digits. The silhouette improvement is readable at 320 px. The original hinge and steered pose can look similar when the head hides the exact clearance. Human review remains pending.

## Reproduce

Run from the repository root with the existing pinned fixtures, Blender and Playwright Chromium. Use a fresh run name.

```powershell
$reachRun = 'little-finger-reach-new'
$env:OPENBLAS_NUM_THREADS = '1'
python studio/hand_little_finger_reach.py --run $reachRun
foreach ($reachCase in 'control', 'hinge-only', 'little-finger') {
    node studio/validate_gltf.mjs "outputs/hand-capabilities/$reachRun/$reachCase.glb"
}
& 'work/toolchain/blender-4.5.11-windows-x64/blender.exe' --background --factory-startup -P studio/hand_contact_blender.py -- $reachRun
node studio/hand_contact_capture.mjs --run $reachRun --capture-label contact --surface-parity
node studio/hand_capabilities_capture.mjs --run $reachRun --capture-label context
python studio/hand_transverse_grip_review.py --run $reachRun
python -m unittest discover -s tests -v
```

The isolated result is `LITTLE_FINGER_STATIC_PASS`. The full-grip check remains blocked by the index pad. The comparison can be rotated through `studio/hand-capabilities.html?run=little-finger-reach-proof&case=little-finger` when the checkout is served over loopback. The [static gallery](../outputs/hand-capabilities/little-finger-reach-proof/review.html) opens from disk.

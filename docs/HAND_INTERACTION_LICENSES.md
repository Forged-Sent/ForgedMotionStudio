# Hand interaction: rights and dependency ledger

**2026-11-24 — Integration screening, not public-release approval.** Inspected
versions are in the [source lock](research/hand-interaction-sources.json).
See the [experiments](HAND_INTERACTION_RESEARCH.md). A permissive code license
does not grant rights to separately licensed meshes, data or weights. No
restricted model, trained weight or dataset was imported into the product.

## Priority candidates

| Candidate | Code | Models, weights and datasets | Equipment, outputs and dependencies | Decision / attribution |
| --- | --- | --- | --- | --- |
| Handhold | [MIT](https://github.com/Ozbrett/handhold/blob/270b74ee4d5c64f8e7d7ac19aea760115d3aba59/LICENSE) | Procedural control from source; solver requires no learned weights/data. WebXR test assets have their own MIT notice | Three.js/BVH MIT; unused font packages OFL. Existing FMS equipment/MPFB notices still apply. Arbitrary imported assets are not cleared by a solver license | Permissive core candidate. Retain [full MIT notice](research/HANDHOLD-MIT.txt), copyright 2026 Handhold contributors, with copied code/control assets. External library remains in ignored research checkout |
| MyoSuite / MyoSim | [MyoSuite Apache 2.0](https://github.com/MyoHub/myosuite/blob/d914c4aa1eea568dd45bcc3d760a83dc9362c093/LICENSE), [MyoSim Apache 2.0](https://github.com/MyoHub/myo_sim/blob/5cd36ee4d823bced6cbd7c02424458ed0fefb2b2/LICENSE) | XML definitions inspected. Anatomical mesh origins/per-asset grants not fully audited. No policy weights/training data fetched | MuJoCo and optional backend/training dependencies need version-specific distribution audit. No simulation motion generated here | Constraint research candidate; root license alone does not clear every anatomical mesh. Retain license/notices/change notices for copied code |
| LibHand | [BSD-derived terms with academic citation condition](https://github.com/libhand/libhand/blob/d4e85aea22cd4e591e97befb3a24ab37dcd05664/license.txt), not plain BSD-2 | [Hand model CC BY 3.0](https://github.com/libhand/libhand/blob/d4e85aea22cd4e591e97befb3a24ab37dcd05664/hand_model/hand_model_license.txt); original Blender file loaded read-only. No learned data/weights used | OGRE/OpenCV/Boost stack not installed or audited for distribution. Model-derived exports retain model attribution | Reference only. Credit Marin Šarić / LibHand, link license and mark model changes; academic publication must cite LibHand |
| GraspXL | [Mixed license file](https://github.com/zdchan/GraspXL/blob/53ab112d05c55712030af58c10a6055e6f3da36a/LICENSE.md) includes RaiSim and separate components; [README](https://github.com/zdchan/GraspXL/tree/53ab112d05c55712030af58c10a6055e6f3da36a) applies CC BY-NC 4.0 to work | [Dataset card](https://huggingface.co/datasets/ethHuiZhang/GraspXL) NC; MANO separately restricted. No weights/data executed or downloaded | RaiSim activation, object-specific Objaverse rights and MANO remain separate gates. MIT subdirectories do not clear all generated artifacts | Research inspection only; no distributable integration |
| GrabNet | [License](https://github.com/otaheri/GrabNet/blob/c90ce891952e251bed5fd37bf054d2272bad59ee/LICENSE) limits software, data and output to noncommercial scientific research | Weights/data and MANO not cleared for commercial-capable distribution | Input object rights remain separate; outputs expressly within restriction | BLOCKED for product integration; source inspection only |
| ContactPose | [MIT](https://github.com/facebookresearch/ContactPose/blob/89cec790f2c7bdb3c81f4d9e98b337387ce6dda8/LICENSE.txt) | [README split](https://github.com/facebookresearch/ContactPose/tree/89cec790f2c7bdb3c81f4d9e98b337387ce6dda8): code/other data MIT, object meshes separately licensed. MANO fits do not grant model rights. No dataset sample downloaded | Each downloaded object has separate license metadata. Contact observations and model-derived geometry must not be conflated | Potential reference source. Preserve MIT notice; inspect every object and representation before use |
| HOGraspNet | No top-level code LICENSE found in inspected revision; absence is not permission | [Repository terms](https://github.com/kaist-uvr-lab/HOGraspNet/tree/2555f359deb40e8a58379e986e10c06fea939ae2): academic/noncommercial data with redistribution/modification restrictions; MANO/HALO separate | [Website](https://hograspnet2024.github.io/) CC BY-SA notice does not license the dataset/all code. Object/output grants not cleared | Research reference only; no code/data copied into product |
| Human Universal Grasping | [MIT source](https://github.com/KevinyWu/hug/blob/8d1c52d4c24bfae5a369e32e3f134f5601a02630/LICENSE) | [Weights MIT card](https://huggingface.co/kevinywu/hug), [1M-HUGs CC BY 4.0 card](https://huggingface.co/datasets/kevinywu/1m-hugs), but requires MANO. Cards are claims, not complete upstream rights audits | RGB-D/object inputs and MANO-derived outputs need separate analysis. No inference/weights/data execution | MIT pieces may be useful independently; current MANO workflow BLOCKED for product integration pending rights or an independent model path |

The official [MANO license](https://mano.is.tue.mpg.de/license.html) limits use to
noncommercial scientific research and addresses commercial artifacts/training.
MIT code around MANO or a permissive dataset card does not override that grant.
Commercial permission is separate. The same independence principle applies to
SMPL-X; no SMPL-X assets were used.

## Additional alternatives

| Project | Inspected terms and unresolved dependencies | Use here |
| --- | --- | --- |
| [ContactOpt](https://github.com/facebookresearch/ContactOpt/blob/9eeb59a1cdddf4a5e94fec39d77808ddd5ed512c/LICENSE) | MIT code; optimizer instantiates MANO. Weights/data/model-derived outputs separate | Source research only |
| [Kinematic retargeting](https://github.com/lakshmipathyarjun6/kinematic-motion-retargeting/blob/d5f5a3d227cc3d7b17bfc8704b0716e150f460b7/LICENSE.txt) | Clear BSD, no patent grant. Maya SDK, Eigen and downloaded assets separately licensed | No plugins/assets installed |
| [dex-retargeting](https://github.com/dexsuite/dex-retargeting/blob/3f56141bc8bd2760d5e452e382937269554ebb21/LICENSE) | MIT; robot meshes/dependencies separate | Source screening, not human-hand integration |
| [Ultraleap UnityPlugin](https://github.com/ultraleap/UnityPlugin/blob/develop/LICENSE.md) | Apache 2.0 plugin; Unity/tracking service/hardware separate. Unpinned web screening | No execution |
| [Rigify](https://github.com/blender/blender-addons/blob/main/rigify/rigs/limbs/super_finger.py) | Archived GPL 2-or-later source; inspect actual generated-rig/output terms before distribution | No source copied |
| [GraspIt!](https://github.com/graspit-simulator/graspit) | GPL 3; Qt/Coin/object libraries separate | Screening only |
| [WebXR assets](https://github.com/immersive-web/webxr-input-profiles) | Installed asset LICENSE.md MIT, copyright 2019 Amazon | Upstream tests only; not embedded in FMS viewer |

## Executed dependency boundary

Handhold's lockfile was installed only in ignored `work/hand-research/handhold`
using `npm ci --ignore-scripts --no-audit --no-fund`, with Node 22.19.0. Package
declarations include Three `^0.170.0`, three-mesh-bvh `^0.8.3`, Vite `^8.3.8`,
Vitest `^5.1.0`, TypeScript `^5.6.3`; the pinned lockfile defines exact transitive
versions. This is not a vulnerability audit or full release SBOM. FMS still
uses its existing Three.js dependency; no runtime package/lockfile changed.

Local procedural control assets derive from Handhold and carry its MIT notice.
MPFB exports retain existing asset notices beside their GLBs. Heatsy and its
CC BY-SA notices remain untouched. No equipment mesh was substituted. No
medical/exercise or anatomical approval follows from any license.

Before publication: audit the exact distributed dependency/model closure,
include required notices, resolve unknown asset grants and obtain separate
human approval. These are future release gates, not reasons to suppress
permitted local source inspection and isolated tests.

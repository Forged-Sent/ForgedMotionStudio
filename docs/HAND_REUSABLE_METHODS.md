# Reusable hand corrective methods

**2026-11-25 — research PASS; implementation and anatomical acceptance NOT VERIFIED.**
This is the pre-implementation research snapshot. Subsequent execution and its
separate limitations are recorded in the [implementation review](HAND_REUSABLE_REVIEW.md).
Bounded continuation of [the deformation laboratory](HAND_DEFORMATION_REVIEW.md),
not another grasp-model search. Repository baseline:
`386a6dc22d666f902d4b9a780fbc5cb66e4b8399`, branch
`codex/reusable-hand-deformation`. This note does not promote the failed full-hand
transfer or change the isolated middle-PIP result's scope.

## Recommendation and alternatives

Start with **local joint-angle corrective bases**, then add small coupled-pose
correctives only where held-out articulation demonstrates a residual problem.
Keep evaluation offline and deliver ordinary glTF weights. Sparse storage is
an independent optimization; it cannot make an unsuitable deformation reusable.
These are engineering recommendations, not observed improvements.

| Approach | Reuse mechanism and fit here | Dependencies, rights and limits |
| --- | --- | --- |
| Joint-angle shape-key basis | Replace closure-time activation with a function of each calibrated local joint angle. Piecewise-linear neighboring-sample weights give a transparent first experiment. Native Blender drivers can drive relative shape-key values; the existing repository exporter already writes sampled corrective targets and weight channels. Most suitable starting point for isolated PIP/MCP/DIP sweeps. | Existing Python/NumPy and Blender only; no new runtime dependency. Repository implementation is under the [root MIT license](../LICENSE); Blender's bundled notice is GPL-2.0-or-later, and the inspected glTF exporter has Apache-2.0 headers. Independent-joint addition is only a hypothesis: overlapping influence regions and contact can invalidate it. |
| Multidimensional pose-space/RBF activation | Fit corrective coefficients against a small vector of normalized local joint coordinates, e.g. MCP/PIP together, rather than time. SciPy's `RBFInterpolator` is a directly inspectable offline implementation. Use only after separate angle bases expose a coupled residual; retain exact neutral behavior and explicit supported pose bounds. | SciPy 1.17.0 was already present in the laboratory; its [license](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt) is BSD-3-Clause. No added runtime solver is needed if coefficients are sampled into clips. Kernel choice, conditioning, pose coverage, overshoot and full-hand benefit remain untested. |
| Blender RBF Drivers add-on | A relevant open-source authoring reference for pose-driven properties. Its first-party FAQ describes a workflow whose evaluated setup uses native Blender drivers/custom properties. This supports an authoring pattern, not proof that our model will deform well. | Inspected public source declares add-on 2.0.0, Blender 3.0.0 and imports `nodeitems_utils`; source header is GPL-3.0-or-later. No installation was performed. Blender 4.5.11 compatibility and the complete dependency closure are **NOT VERIFIED**. Do not equate the FAQ's released product with this source snapshot without testing. |

Native-driver documentation was retrieved through Context7; its export-specific
search returned generic driver examples, so export conclusions below come from
the installed exporter source. RBF behavior was cross-checked against the
[SciPy 1.17.0 manual](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.interpolate.RBFInterpolator.html)
and Context7's SciPy source results. In particular, zero-smoothing fits require
distinct inputs, and polynomial terms impose rank requirements. **Inference:**
the current synchronized closure samples lie on a one-dimensional path; treating
them as a complete MCP/PIP/DIP training set can be rank-deficient and cannot
demonstrate off-path coverage. Independently varied poses and held-out combinations
are required before claiming reuse.

RBF Drivers evidence: [source and version header](https://github.com/gr4ym4n/bl_rbf_drivers/blob/29785eed54982966965e3d2575b0b4f6ea573dd6/rbf_drivers/__init__.py),
[license](https://github.com/gr4ym4n/bl_rbf_drivers/blob/29785eed54982966965e3d2575b0b4f6ea573dd6/LICENSE),
[first-party FAQ](https://rbfdrivers.readthedocs.io/en/latest/user-guide/faq/).
The repository's visible history identifies `29785eed54982966965e3d2575b0b4f6ea573dd6`
(2022-10-14); source contents were inspected through its current `main` view.
The old IngoClemens RBF Nodes repository now contains a
[maintenance/removal notice](https://github.com/IngoClemens/blender), so it is
not treated as an inspected current implementation. No commercial package,
restricted model, learned weights or third-party pose dataset was downloaded.
Software licenses do not replace the separate model/motion rights in the
[existing ledger](HAND_INTERACTION_LICENSES.md).

## Blender authoring to portable clips

The installed Blender **4.5.11** includes `io_scene_gltf2` **4.5.51**. Its
`blender/exp/animation/drivers.py::get_sk_drivers` discovers shape-key drivers on
armature children and bone children. Invalid drivers are rejected by discovery.
`sampled/shapekeys/keyframes.py` obtains evaluated values;
`sampled/shapekeys/channel_target.py` emits `path='weights'`. This is stronger
evidence for the pinned build than assuming all driver expressions serialize.
The [upstream sampled-channel source](https://github.com/KhronosGroup/glTF-Blender-IO/blob/blender-v4.5-release/addons/io_scene_gltf2/blender/exp/animation/sampled/shapekeys/channels.py)
shows the same channel-gathering design, but its online branch is mutable.

Proposed export contract:

1. Keep the driver/RBF, joint convention, training poses, target ordering and
   support bounds in an offline authoring artifact. Bake evaluated values on
   the same timeline as joint transforms, with shape-key animation enabled.
2. Export pre-skin shape deltas and one ordinary `weights` channel per affected
   node. Inspect that channel and target count rather than assuming the presence
   of an armature action caused driver export. Pin sampling/optimization settings.
3. Compare decoded exported positions and normals with native evaluation at
   keys **and between keys**. Different clip timing is useful evidence that
   activation depends on pose rather than the old closure parameter.
4. If a consumer later changes bones arbitrarily, the baked weights do not
   recompute themselves. Either generate another offline clip through the same
   corrective function or explicitly design and verify a runtime evaluator.
   A reusable authoring rule is not a glTF-embedded procedural rig.

## Morph order and storage caveats

glTF applies morph deltas before skinning. For a desired posed displacement
`d`, the laboratory solves `A * delta = d`, where `A` is the vertex's blended
linear skin map. Reuse that convention; a posed/world displacement cannot be
copied directly into a morph target. Reject singular or badly conditioned
inversions instead of hiding them with large deltas. Normals need their own
verification. See [Khronos morph targets](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#morph-targets)
and the actual [producer](../studio/hand_lab_export.py).

Sparse accessors replace selected elements of a logical full-length accessor;
an absent base buffer implies zeros. Indices must increase strictly and remain
in range; sparse index/value views cannot carry stride or target. Sparse count
cannot be zero. POSITION bounds must describe reconstructed data. Keep a valid
empty-target representation and preserve target order across primitives and
animation weights. [Khronos sparse-accessor specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#sparse-accessors).

The pinned exporter's `blender/exp/accessors.py` already selects sparse shape
data when its estimated size wins. It uses exact nonzero rows, not an epsilon,
and conservatively stores one zero row for empty data unless omission is enabled.
`export_try_sparse_sk` defaults true; `export_try_omit_sparse_sk` defaults false.
Our custom [lab exporter](../studio/hand_lab_export.py) writes dense arrays and
does not automatically inherit those Blender options. The laboratory's recorded
size cost remains in its report; no reduction was measured in this research.

[Three.js r170 GLTFLoader](https://github.com/mrdoob/three.js/blob/r170/examples/jsm/loaders/GLTFLoader.js)
`loadAccessor` allocates a full array then applies sparse replacements. Thus
smaller encoded data does not establish lower resident/GPU memory or morph cost.
Reducing target count is a separate approximation requiring error measurements.
Try lossless sparsification first; if later dropping small deltas, measure posed
error after skinning, boundary continuity, normals and the unchanged deformation
gates. Sparse storage does not guarantee support for a large target count in
every consumer.

## Verification and next experiment

**PASS:** source/license inspection and consistency with the existing producer;
relative Markdown links checked. **NOT VERIFIED:** any new driver/RBF execution,
sparse export round trip, performance improvement, full-hand deformation or
anatomical acceptance. No code/assets changed and no test/build claim is made.

Freeze the current successful PIP derivative as a regression. Compare its dense
reference with losslessly sparse output and a pose-driven basis on held-out
angles, mixed joint combinations and altered timing. Keep existing parity and
deformation thresholds. Record neutral restoration, outside-region deltas,
native/export parity, proper crossings, intermediate interpolation, target
count, file size and actual runtime memory separately. Only then assess whether
an RBF residual adds value. Hook/cup/opposition/pinch and human visual review
remain prerequisites for general hand claims; this research supplies no poses.

Installed source provenance (SHA256, paths relative to
`work/toolchain/blender-4.5.11-windows-x64/4.5/scripts/addons_core/io_scene_gltf2/`):

| File | SHA256 |
| --- | --- |
| `__init__.py` | `ec64056ad551a5b54801aacd48e7f60fb769a653f97b1e1ade2d146a341898a4` |
| `blender/exp/animation/drivers.py` | `3627e396708423c7d98d65554c6662d33316664ca6aca6c50f3ce02e93520b30` |
| `blender/exp/accessors.py` | `5e0e34fbb566f02ce74ce89e37e89c7f7b6681e06c849554bf95dc92b1120c87` |

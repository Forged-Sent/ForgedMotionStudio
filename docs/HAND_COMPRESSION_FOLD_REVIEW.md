# MPFB compression-guided crease experiment

2026-12-01 · local branch `codex/hand-compression-fold`.

**Static technical PASS. No clear visual advantage.** Keep the
[shaft contour cycle](HAND_PHALANX_SHAPE_REVIEW.md) for playback review.
Handhold, bilateral work and human approval remain gated.

This experiment checks whether compressed surface edges locate a more credible
palmar PIP fold than a rule tied to the bone centre. It measures length change
on welded edges from the decoded neutral skin to the closed pad-seating export,
before the contour corrections. A fit across five transverse bands emphasizes
edges along the bone and limits unsupported curvature. The generated residual
partly cancels the old inward fold on the inner knuckle. A compact new groove
and adjacent lip follow the fitted centre. The reference photo supports visual
comparison of a natural fist. The fitted centre is a property of this mesh.

The fitted centres at mid-width range from 0.20 to 1.18 mm along the middle
phalanx from its joint origin. Both static trials pass under the unchanged
deformation and intersection screen, with edge ratios of 0.571569–1.956669.
They preserve the thumb, frozen contact neighborhoods, pad measurements,
weights, source topology, animation channels and inherited binary. Actual
surface movement reaches 0.591 mm in the shallow trial and 0.488 mm in the
defined trial. Subtracting part of the inherited inner fold means the deeper
authored groove can yield a smaller net surface displacement.

The palm, dorsal, three-quarter, side and close-up captures show a slight
change inside the curved index PIP. The palm-facing appearance and outer
silhouette look essentially the same. The closed four-finger shape and its
extended, protected thumb remain obvious at preview size on the animated
shaft control. Retain the two static trials as evidence. Full-cycle parity
and playback validation apply to the shaft candidate only.

[Interactive static comparison](http://127.0.0.1:8765/studio/hand-deformation.html?run=deform-compression-fold-pilot) ·
[PIP close-up](../outputs/hand-reliability/compression-defined-joint.png) ·
[Palm](../outputs/hand-reliability/compression-full-palm.png) ·
[Static measurements](../outputs/hand-capabilities/deform-compression-fold-pilot/crease-validation.json)

```powershell
python studio/hand_compression_fold.py --run deform-compression-fold-new --pilot
python -m unittest discover -s tests -p test_hand_compression_fold.py -v
```

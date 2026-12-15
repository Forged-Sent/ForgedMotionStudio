# Timed squat camera and model recovery

Cycle 7 continued from `c2663c7`. A four-second Counterbalance delivery used to start GLB generation when either the model disappeared or one camera lost its MP4 and ZIP. The surviving camera still held the exact model and evidence. [Camera loss](../../../work/astra-cycle7-camera/before.json) · [Model loss](../../../work/astra-cycle7-camera/before-model-loss.json)

## Recovery in Studio

**Build and preview** now checks the surviving camera ZIP, restores a missing or damaged timed model, and renders only the camera that needs new pixels. [Capture](../../../studio/capture.mjs) and [encoding](../../../studio/build.py) use the same viewer, 30 fps clock and encoder as the original build. The [builder](../../../studio/squat_timed_build.py) checks both regenerated hashes, the entire staged delivery and the live input revision before installing files. Existing one-copy repairs still use the original bytes.

In the catalog test, the side MP4 and ZIP were removed and the local GLB was truncated. Exactly three files were restored. All 35 original hashes matched, including two earlier ZIPs, and the other 32 modification times stayed fixed. The recovered side ZIP was `a2d26bf84b412a27df16293ba63e3ef1aff55e5535c5f839a2ac5d69134b25b5`. Side frame 37 (1.233 s) reopened pixel-identically in both rendering modes. The model-only case took 2.35 s. [Delivery comparison](../../../work/astra-cycle7-camera/final-catalog-result.json) · [320 px receiver](../../../work/astra-cycle7-camera/final-catalog/run-gDHU0w/reopened-320.png)

A second catalog run used a checkout with the prepared parents and no local Blender toolchain. The 20.72-second edited screen recording shows the camera repair, live 3D, front and side inspection, download, and reopening and orbiting the model at side frame 40. All 518 video frames decoded. [Watch the repair](../../../work/astra-cycle7-camera/demo/run-osHRfd/timed-squat-camera-recovery.mp4) · [Recorded actions and fingerprints](../../../work/astra-cycle7-camera/demo/run-osHRfd/journey.json)

A source edit during rendering previously returned a stale ready result. That edit and a deliberately different FFmpeg encode now stop installation. An interrupted second replacement left an incomplete delivery. The next build recovered it in 1.71 s using the first restored file. Failed validation, a wrong sibling ZIP, stale inputs and a changed model pin refused repair. [Before](../../../work/astra-cycle7-camera/catalog-repair-and-source-race.json) · [Eight controls and exact errors](../../../work/astra-cycle7-camera/negative-final.json)

## Saved links and portable review

Without Three.js, a saved link formerly hid a valid recording and suggested rebuilding. The [viewer](../../../studio/viewer.js) now opens the verified recording and evidence. The [archive controls](../../../studio/squat_archive.js) check the model against the selected arm path and duration. On a 320 px receiver, eight camera packages for the four existing recipes downloaded and reopened at the same bottom frame. Wrong-arm and wrong-duration models with matching edited build records were rejected, as was failed validation with a matching receipt. With Three.js installed, all eight 3D views matched the explicit camera and time. [Before and after](../../../work/astra-cycle7-ui/README.md) · [17.56-second walkthrough](../../../work/astra-cycle7-ui/journey/run-zVXH8O/source-only-review.mp4)

## Reproduction and scope

The isolated checkout started with zero outputs and regenerated the original MPFB, Low Arm and Counterbalance parents. All four catalog requests missed the cache and eight ZIPs reopened in 1,283.99 s. After the first three-second Counterbalance delivery, the source changed for the concurrent-edit fix. That recipe was built again on the final source. All four final receipts identify builder `38bdad3b…53ef`. Their four distinct GLBs and eight distinct MP4s match Cycle 6 byte for byte. FFprobe decoded 840 frames. Each model had zero glTF errors and one inherited skinned-root warning. Blender's maximum error was 2.011 µm against the 10 µm limit. [Cold inventory and source transition](../../../work/astra-cycle7-cold/README.md) · [Final hashes, tools and receipts](../../../work/astra-cycle7-cold/acceptance.json)

For each of those eight final camera packages, a separate copy lost its recording and ZIP. All eight repairs took the single-camera path and recovered the original bytes in 16.58–42.82 s each on this machine. Only the two missing files were installed in each case. At the descent pose, all eight final ZIPs matched the author's 163 joint positions and 280 × 280 canvas pixels on a 320 px viewport. [Per-camera repairs](../../../work/astra-cycle7-camera/matrix.json) · [3D readback and screenshots](../../../work/astra-cycle7-cold/views/report.json) · [Exact source revisions](../../../work/astra-cycle7-camera/source-revisions.json)

On a disposable source checkout with the local Blender/MPFB, Chromium, Node, Python and FFmpeg prerequisites installed, run the first command with zero outputs. The second drives a catalog build and compares decoded frames, 3D and reopened ZIPs. For a loss rehearsal, use a private copy of the qualified delivery. [Exact loss setup](../../../work/astra-cycle7-camera/final-loss.py) · [Post-repair checks](../../../work/astra-cycle7-camera/final-check.py)

~~~powershell
node studio/squat_recording_smoke.mjs --expect-source
node studio/squat_pose_review_smoke.mjs
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
~~~

The prepared checkout passed 359 Python and 11 Node tests. The six owner files, 49 review fingerprints and 745 historical GLBs matched. [Python](../../../work/astra-cycle7-camera/final-python.log) · [Node](../../../work/astra-cycle7-camera/node-full.log) · [Custody](../../../work/astra-cycle7-camera/custody.json)

The recipes continue to use the Low Arm and Counterbalance parents. Both retain the known hip and knee intersections at depth. The separate pelvis correction and its 54.038 mm tissue change remain under review. Movement, anatomy and redistribution await named reviewers.

## Next work

1. Preserve the raw tool reports locally and test checkout-relative asset names in fresh portable evidence. The current ZIP includes the build machine's staging path in `media.json` and the glTF validator's `uri`. Existing review links identify their original ZIP bytes.
2. Use the qualified static hold to investigate the distal forearm collar and chest hinge before another fixed-wrist swivel. [Held proof and motion limits](ASTRA-AXILLARY-SUPPORT.md)

# Stage 1 · Local Studio review

**PASS for the internal software workflow.** Start with the [kettlebell evidence page](http://127.0.0.1:8765/studio/review/?item=kettlebell). Choose **Open 3D gallery**. The kettlebell is already selected. Use **Front** or **Side**, or drag the model. **Evidence library** returns to that equipment's evidence. **All equipment** opens the picker and puts keyboard focus on the current implement.

| What to try | What was measured |
| --- | --- |
| Inspect equipment on a narrow screen | Before this change, the kettlebell link opened a gallery and the canvas started 1,081 CSS pixels down after a second click. At 320 × 800, it now opens at y = 227.5 with a 294 × 294 canvas. Each of the three equipment selections loaded one model. [Before](../../../output/playwright/studio-review/before-t7ajve/gallery.png) · [After](../../../output/playwright/studio-review/run-7Vv0gJ/kettlebell-inspection-320.png) |
| Follow a squat from video to 3D and back | In [goblet evidence](http://127.0.0.1:8765/studio/review/?item=goblet-squat-experimental), choose **Quick Peek → Side → Open interactive view**. The 3D view opens from the side. Browser Back returns to the side video. Either page links to the selected evidence. Equipment stills and the bodyweight video also link from their preview dialogs to the corresponding 3D view when available. [Side video](../../../output/playwright/studio-review/run-7Vv0gJ/quick-peek-side.png) · [3D view](../../../output/playwright/studio-review/run-7Vv0gJ/interactive.png) |
| Explain a packet after a file changes | **Save packet** rechecks the selected proof. The JSON carries its local review route, source kind, fingerprint manifest, expected and observed SHA-256 values, and affected paths. Both the download and the page distinguish changed bytes, missing files and missing fingerprints. Restoring the reviewed bytes and saving again cleared the changed-model finding. [Matched packet](../../../output/playwright/studio-review/run-7Vv0gJ/sample-packet.json) · [Changed packet](../../../output/playwright/studio-review/run-7Vv0gJ/changed-packet.json) · [Changed-file screen](../../../output/playwright/studio-review/run-7Vv0gJ/changed-file-320.png) |

## Evidence and scope

Base commit `d6fba4a7effdb399bc5c04af03b8f0c577eed146` on `codex/studio-product-20261207-to-11am`. Changes are in the working tree. The smoke report identifies the tested viewer and review sources by SHA-256. Generated captures and reports are local to this checkout. [Smoke report](../../../output/playwright/studio-review/run-7Vv0gJ/smoke.json) · [Desktop evidence](../../../output/playwright/studio-review/run-7Vv0gJ/desktop.png) · [320px evidence](../../../output/playwright/studio-review/run-7Vv0gJ/mobile.png) · [Walkthrough](../../../output/playwright/studio-review/run-7Vv0gJ/walkthrough.webm)

The two squat fixtures use `motions/synthetic/squat.json` and the existing MPFB 2.0.16 character. The packet checks nine local files for the goblet proof, seven for bodyweight and six for each implement. These include the generated catalog and variation records consumed by the equipment viewer. The five downloads matched their selected files on disk. Reference notes are represented by local document paths. The packet contains metadata only. Technical, visual, movement and human statuses remain separate. Rights for public use are unreviewed. [Reviewed file fingerprints](../../../studio/review/reviewed-files.json) · [Prior model and build evidence](STUDIO-OVERNIGHT-SUMMARY.md)

## Reproduce

From the repository root, run `python -m http.server 8765 --bind 127.0.0.1` if the local Studio server is stopped. In a second terminal run the following commands. The smoke runner creates a fresh directory under `output/playwright/studio-review/`. Without `--demo-server` it starts its own loopback server.

```powershell
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs
node studio/review_smoke.mjs --demo-server
```

| Check | Observed result |
| --- | --- |
| Automated tests | **PASS** · 333 Python tests and six packet tests. Fixtures cover missing generated viewer metadata, stale records, partial restoration and repeatable downloads. [Python log](../../../output/playwright/studio-review/stage1-python-20261207.log) · [Packet tests](../../../tests/studio_review.test.mjs) |
| Browser | **PASS** · Chromium 145.0.7632.6, Playwright 1.58.2, Three.js 0.170.0, Node 22.19.0. The runner exercised keyboard activation, dialog focus return, history, reload, orbit, video playback, direct entry with a missing model and both older equipment variants. Zero unexpected browser errors. Missing and changed files were simulated with local request interception. [Browser checks](../../../studio/review_smoke.mjs) · [Missing-file screen](../../../output/playwright/studio-review/run-7Vv0gJ/missing-mobile.png) |
| Legacy viewer | **PASS** · Ran `node studio/equipment_catalog_check.mjs` and `node studio/equipment_capture.mjs --preview-only` from a fresh local copy of the viewer, installed Three.js and equipment fixtures. The commands write reports in their working tree. Four cache cycles, delayed selection, orbit and disposal passed against the revised viewer source. Historical reports stay tied to their original source hashes. [Fresh catalog report](../../../output/playwright/studio-review/legacy-xzz88xpz/outputs/equipment-library/catalog-check.json) · [Fresh preview report](../../../output/playwright/studio-review/legacy-xzz88xpz/outputs/equipment-library/quick-peek-check.json) |
| glTF | **PASS** · Ran `node studio/validate_gltf.mjs <copied-glb>` on byte copies of the five selected models. Validator 2.0.0-dev.3.10 reported zero errors, one warning on each animated GLB and zero warnings on the implements. [Validation reports](../../../output/playwright/studio-review/checks-ufy7mrfn/) |
| Preservation | **PASS** · SHA-256 matched all 24,847 archived output paths, 120 additional evidence paths, 1,139 protected entries, 243 checkpoint entries, 23 review fingerprints and all six pre-existing owner edits. The sets overlap. [Hash results](../../../output/playwright/studio-review/checks-ufy7mrfn/preservation.json) |

## Next human check

Watch a first-time reviewer on a physical phone open a selected implement, return to its evidence and explain an affected file and the human approval state. Physical-device, assistive-technology and human usability testing are **NOT VERIFIED** in this slice. Both squat proofs remain experimental. Movement, anatomy and public-use approval require named human review.

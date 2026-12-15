# Studio evidence library

**Product workflow PASS. Local commit BLOCKED.** The launcher branch is `codex/overnight-studio-20261207-001412` at `825298b57fc8486f7c4ec48430856e1d4456576c`. The implementation is in its working tree. Git denied creation of `.git/index.lock` in this read-only Git session. The index is empty of staged changes. All five examples are internal. Exercise instruction and public use remain unapproved.

## Open the demo

From the repository root, use the existing local server or run `python -m http.server 8765 --bind 127.0.0.1`. The root opens the [evidence library](http://127.0.0.1:8765/studio/review/).

1. Choose **Dumbbell goblet squat**. Compare the front and side stills at the bottom of the synthetic repetition. **Quick Peek** opens the existing 320px video. Choose **Side**, then **Open interactive view**. Drag to rotate and choose **Grip detail**.
2. Go Back twice. Open **Reference notes** for the limitations of the vertical shaft hold. **Technical notes** explains what the recorded contact check measured. Each summary expands to the complete local source text.
3. Choose **Save packet**. The JSON identifies the exact variation, equipment, source, model and reviewed files. It records observed and expected SHA-256 hashes and separate technical, visual, movement and human states. Missing or changed bytes yield **NOT VERIFIED**. [Sample download](../../../output/playwright/studio-review/run-0X22EJ/sample-packet.json)
4. Try **Bodyweight squat** for the existing 512px video and MPFB viewer. For **Dumbbell**, **Kettlebell** or **Barbell**, Quick Peek shows the standalone still. Open **3D gallery**, select the named implement and drag to rotate.

## What the start page connects

The old Studio entry opened the bodyweight viewer immediately. The equipment gallery already owned model selection, orbit and disposal. Goblet Quick Peek already owned front/side video. The reference lookup already distinguished shaft-grip research from upper-head support. The new page connects those paths and saved posters without loading a model on entry. Heatsy retains its separate synchronized deformation comparison. The held elbow gate is still blocked. [Catalog](../../../studio/review/catalog.js) · [Reference workflow](../../../reference-library/integration-guide.md) · [Elbow handoff](ELBOW-FULL-SURFACE-RECOVERY.md)

Both exercise proofs use the existing MPFB 2.0.16 character and synthetic squat source. The equipment proof was built with Blender 4.5.11. The browser uses Three.js 0.170.0 and Playwright 1.58.2. The source and output fingerprints used by this slice are recorded together. [Build findings](../../EQUIPMENT_LIBRARY_REVIEW.md) · [Fingerprints](../../../studio/review/reviewed-files.json)

## Verification

| Check | Observed result |
| --- | --- |
| `python -m unittest discover -s tests -v` | 329 passed |
| `node --test tests/studio_review.test.mjs` | 3 passed, including missing bytes, changed fingerprints, invalid reports and wrong equipment identity |
| `node studio/review_smoke.mjs` | Chromium 145.0.7632.6 passed on all five examples with zero unexpected browser errors. Missing outputs, missing model with usable video, stale report and unknown selection were exercised |
| Resource ownership | Library and goblet Quick Peek made zero model or Three.js body downloads. Detailed viewer disposal released all cached models, mixers, geometries, textures and programs |
| Read-only glTF validation | Zero errors across five files. Each animated GLB retained one warning. Static equipment had zero warnings |
| Existing routes | Bodyweight and shaft playback views loaded. The checkpoint demo loaded, upper-head support opened as a static prototype and Heatsy before/after opened with two three-second intervals |

The matched captures show the same selected proof at 1280×900 and 320×800 viewports. Both camera labels, preview actions and status rows were readable without horizontal scrolling. The missing-output screen retained the notes and packet action. Captures are full-page and local to this checkout. The smoke command creates a fresh evidence folder on each run. [Desktop](../../../output/playwright/studio-review/run-0X22EJ/desktop.png) · [320px mobile](../../../output/playwright/studio-review/run-0X22EJ/mobile.png) · [Missing files](../../../output/playwright/studio-review/run-0X22EJ/missing-mobile.png) · [12-second walkthrough](../../../output/playwright/studio-review/run-0X22EJ/walkthrough.webm) · [Smoke report](../../../output/playwright/studio-review/run-0X22EJ/smoke.json)

## Limits and next actions

1. Commit the product files locally when Git metadata is writable. Keep the six pre-existing user edits out of the commit.
2. Observe a nontechnical reviewer selecting a model, explaining its four statuses and finding a missing file. Browser automation covered a narrow viewport. Physical-phone and human usability checks are pending.
3. Equipment inspection currently takes a second selection in the existing gallery. If reviewers struggle here, add direct selection together with a fresh validation record for that viewer.

The shaft fixture still has a pinched thumb web and lacks matched shaft-grip photographs. The packet carries metadata only. New builds with different fingerprints require their own technical evidence before they can inherit a recorded pass.

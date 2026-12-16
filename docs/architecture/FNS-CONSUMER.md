# Private exercise film contract

A developer can look up one exact workout slot, export a verified camera and play it without Studio or a server. This is a development format. Production selection and Flutter integration remain blocked. See the [verified examples, commands and failure cases](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md).

## Identity and gates

The [FNS crosswalk](../../studio/fns_crosswalk.py) reads a caller-supplied `movements.json` in binary mode. It pins the complete source SHA-256, rejects duplicate JSON keys and requires all 218 IDs and both four-setup maps. An upstream change requires an explicit revision review, including changes to names, weight modes and equipment alternatives. Never copy this inventory into the Studio repository.

- The key is the ordered pair `(movementId, equipment)`. Use unmodified strings from the plan. Display names, research aliases and weight modes cannot select media. Unknown IDs, missing equipment and alternative setups fail closed.
- `fms-fns-crosswalk/1` contains the source hash, sorted IDs, all pairs with their exact display names and weight modes, counts, and the profiles referenced by variation ID. `unmapped` carries a null variation. `candidate` denotes a proposed association. `confirmed` is reserved for a separately reviewed association. V1 issues no confirmations.
- Studio equipment is the actual implement count on the request. The FNS equipment string describes the member's available setup. A bodyweight substitution can have an empty Studio equipment map even when the original movement ID names a load.
- Consumers must distinguish `TECHNICAL_PREVIEW`, `DIAGNOSTIC`, `REVIEW_ONLY`, `PLANNED` and `APPROVED`. Only an explicit private preview candidate can export here. Diagnostic footage, a planned variation, a review-only recipe and a research record have no route to playback through this format. `APPROVED` is reserved. No combination of technical flags can enable it.

## Files and verification

The [exporter and receiver](../../studio/consumer_bundle.py) use compact, sorted ASCII-escaped JSON encoded as UTF-8, without a BOM, nonfinite numbers, trailing whitespace or duplicate keys. The byte representation is the one produced by [`encoded`](../../studio/squat_portable.py). Distribute a trusted catalog digest independently. Hash the original bytes before parsing on another platform. Do not assume a different language formats floating-point literals identically.

| Object | Required contents and meaning |
| --- | --- |
| `catalog.json` · `fms-consumer-catalog/1` | A source revision and exactly one entry in `films`. The entry binds the FNS pair, variation request, film ID, presentation, status, manifest SHA-256 and content-addressed bundle record. The media location is a sibling `<sha256>.zip`. No remote lookup is performed. |
| `manifest.json` · `fms-consumer-bundle/1` | Inside the ZIP. Contains the binding, source hash, film ID, source record, ordered files, technical status and explicit negative review flags. `development_only` is true and `public_ready` is false. The manifest cannot hash itself. Its digest belongs in the external catalog. |
| `source` · `fms-consumer-source/1` | Contains the existing versioned Studio request, capability and rig, review ZIP hash, source and build revisions, normalized motion format and SHA, parent GLB SHA, tool and renderer identities, provenance, limitations, per-notice and evidence hashes, contact profile, playback metadata and payload pins. The original reports and motion remain in the private source review. |
| `files` | Each record has a fixed POSIX relative path, role, MIME type, byte count and SHA-256. The video is first. `preview.mp4` and `poster.png` are required. `model.glb` is optional. The original attribution and all five component notices retain their names and bytes. |
| `presentation` | One camera, dimensions, H.264, frames, fps, duration in seconds, zero-based poster frame and `play_once`. The packaging probe checks every presentation timestamp and frame duration as rational values. The registered videos run at 30 fps. The clock checker also handles 25 fps, which grants no carry eligibility. |
| Offline page | A separate trusted `preview.html` includes the verified member ranges and digests, [media checks](../../studio/consumer_media.js) and [Studio frame controls](../../studio/exercise_recording.js). ZIP data supplies no executable code. There is no default model display or autoplay. |

The film ID hashes the ordered triple of FNS revision, binding and source-record digest. Omitting the model leaves the film ID intact. The source always retains the original model identity. The manifest and catalog change when the delivered file set changes. Each camera or timing has its own film and catalog.

The receiver admits only the canonical stored ZIP, at most 32 MiB. Directory and local names, file set, encoding, payload sizes, CRC, member bytes, manifest and catalog must agree. Before constructing ZIP entries, it requires a single-disk directory of at most 4,096 bytes with nine or ten members and rejects ZIP64 locators that could override those bounds. The reader never extracts files or follows an archive path. Unknown versions, extra fields and reissued approvals fail reconstruction. A pinned source digest also protects the selected camera still, evidence and notices against a rehashed manifest.

Use `verify --player` before opening supplied HTML or `verify --write-player` to produce a new page using trusted local code. Without either flag, `player_sha256` is null. Verify the page separately because an untrusted executable can claim any verdict. A disconnected page cannot learn about a later revocation. Repeat verification with current code before reuse. Updating the reader changes the page digest even when the film, ZIP and catalog are unchanged.

## Offline player

The [player](../../studio/consumer_player.html) opens one local ZIP. Its trusted plan supplies the movement, setup, presentation, review flags and byte ranges. The [media reader](../../studio/consumer_media.js) checks size before reading, then hashes the entire archive and each member from one snapshot. The poster and recording get temporary URLs only after all checks pass. Including the model adds a verified member and never starts a renderer.

- **Checking.** Cancel, replacement and page exit abort the file read. A digest already in progress may finish. A cancelled selection cannot advance to another digest, publish a result or clear a newer film. File checks and poster decode share a 20 s deadline. Video loading has the existing separate 20 s limit.
- **Verified.** The paused video starts on frame one at zero. The PNG is a separate button because the registered still depicts a later frame. It seeks to the zero-based `poster_frame` through the same control as the slider. Visible frame labels count from one. During a seek, the player withholds the timestamp until the shared transport reports the presented frame on browsers with frame callbacks. Hiding the document pauses playback. Returning requires an explicit Play.
- **Closed or failed.** Cancel, close, page exit, a bad replacement, timeout and decoder failure detach both media sources, revoke URLs and clear the frame and member results. The user can select the same file again. No URL, cache, session history or network request can supply a replacement.

The [Chromium check](../../studio/consumer_smoke.mjs) compares screenshots of the visible video on open and after stepping back to zero. Checking the decoded pixels alone can miss a poster covering the first frame. It also compares every frame across widths and checks touch rotation, off-grid seeks and continuous playback. The [recovery checks](../../studio/consumer_recovery.mjs) run after a fresh page load and inject delays, cancellations and decoder failures separately from ordinary playback.

## Proving a new camera

The [source adapter](../../studio/consumer_source.py) separates three decisions.

1. **Measure the run.** Supply `audit-run` with the Studio worker's run ID, independent receipt digest and exact arm path and duration. The [Generate receiver](../../studio/exercise_variations.py) verifies the live inputs, loose outputs, camera index and both reviews. The audit reruns aggregate QA and strict motion on the timed GLB. It checks the numbered PNG boundaries, the encoder's whole capture sequence digest and byte equality of the exact midpoint with the loose still. This requires the original local run and build dependencies. An audit can pass with `registered: false`. It writes no package and changes no permissions.
2. **Register a specific review.** After independent inspection, record the exact review ZIP SHA-256 and its projected source SHA-256 together in `STUDIES`. A sibling camera, another receipt or a new validator timestamp can require a different registration. `pack` checks the review digest before opening its ZIP and the complete projection before media decoding. Neither a matching GLB nor resubmission of new envelope hashes can select a film. All human gates stay closed.
3. **Check playback.** Packing uses FFprobe to check every integer presentation timestamp and duration against the rational frame clock. FFmpeg decodes the selected frame and poster to RGB24. They must match exactly or exceed 35 dB PSNR. This similarity check alone cannot distinguish adjacent phases. The capture index and source digest establish identity. Use `verify --probe` to repeat those measurements directly on the verified ZIP ranges used by the page. Ordinary `verify` stays offline with standard Python and reports `probe: null`. Probe results are separate from the immutable v1 catalog and manifest.

For private GLB deliveries, the [manual Blender check](../../tests/consumer_native.py) copies only the verified model range into a temporary file under the evidence directory. It compares the native surface and joint heads with the CPU pose for every frame, half-frame and the endpoint. The measure is symmetric nearest-vertex distance with a strict 10 µm limit. It does not establish indexed vertex correspondence, deformation quality or technique.

## Extending coverage

1. Inspect the exact variation reference and resolve conflicts. Add an explicit source pair, exact equipment-specific name and weight mode only after reviewing the FNS revision. Add a regression rejecting adjacent substitutions.
2. Use a versioned Studio request and the existing builder and evidence receiver. Keep the capability, source and rights identities, rig, equipment and family-specific contacts intact. A missing adapter or blocked profile must stay blocked.
3. The squat adapter requires `fms-squat-review/2` with `fms-recorded-body/6` and the checks above. Other source formats need their own validated projection into these fields. Reuse the same file layout, archive verification, player and negative controls. Retain all failures and unsigned human gates.
4. Run [source checks](../../tests/source_gate.py), the [real archive controls](../../tests/test_consumer_bundle.py) and [offline Chromium checks](../../studio/consumer_smoke.mjs) on the exact artifact. A successful test authorizes no movement instruction, artwork or distribution.

## Future Flutter boundary

The app currently uses `WorkoutLibrary.nameFor` for labels. A future adapter should retain `PlannedExercise.movementId` and `WorkoutPlan.equipment` together when constructing the planned row and starting a session. Preserve the session's equipment context if the plan changes. The current name fallback remains valid for text only.

Use a separate production catalog with a trusted embedded digest or verified signature, explicit revocation policy and per-film decisions for technique, anatomy, appearance, exercise safety, artwork and legal redistribution. Require a confirmed setup match **and** all approvals. Never ship this engineering catalog or its development HTML. Prefer a bundled MP4 and poster for offline use. If downloads are introduced, fetch only from a configured origin, bound sizes, verify before atomically caching by content hash, and evict invalid or revoked bytes. Keep the existing text and logging flow available for missing, stale, unapproved, ambiguous or undecodable media. Do not silently substitute another exercise.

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

The receiver admits only the canonical stored ZIP, at most 32 MiB. Directory and local names, file set, encoding, payload sizes, CRC, member bytes, manifest and catalog must agree. The directory is bounded before reading members. The reader never extracts files or follows an archive path. Unknown versions, extra fields and reissued approvals fail reconstruction. A pinned source digest also protects the selected camera still, evidence and notices against a rehashed manifest.

Use `verify --player` before opening supplied HTML or `verify --write-player` to produce a new page using trusted local code. Without either flag, `player_sha256` is null. Verify the page separately because an untrusted executable can claim any verdict. The playback page checks the exact file size and full ZIP digest, then hashes every stored range from a single in-memory snapshot before creating the two media URLs. Replacement and close invalidate outstanding reads and revoke those URLs. A disconnected page cannot learn about a later revocation. Repeat verification with current code before reuse.

## Extending coverage

1. Inspect the exact variation reference and resolve conflicts. Add an explicit source pair, exact equipment-specific name and weight mode only after reviewing the FNS revision. Add a regression rejecting adjacent substitutions.
2. Use a versioned Studio request and the existing builder and evidence receiver. Keep the capability, source and rights identities, rig, equipment and family-specific contacts intact. A missing adapter or blocked profile must stay blocked.
3. For the current [source adapter](../../studio/consumer_source.py), a verified `fms-squat-review/2` with `fms-recorded-body/6` is required. Check the camera still against the build receipt and the same decoded frame. Compare the selected model, video and notices with the original review. Independently reproduce the numerical and visual gates. A new review ZIP changes the projected source digest, even if the output film appears identical.
4. Review the projection and add its fingerprint to `STUDIES` only after independent evidence checks. There is no trust-on-first-use flag. Other source formats need their own validated projection into these fields. Reuse the same file layout, archive verification, player and negative controls. Retain all failures and unsigned human gates.
5. Run [source checks](../../tests/source_gate.py), the [real archive controls](../../tests/test_consumer_bundle.py) and [offline Chromium checks](../../studio/consumer_smoke.mjs) on the exact artifact. A successful test authorizes no movement instruction, artwork or distribution.

## Future Flutter boundary

The app currently uses `WorkoutLibrary.nameFor` for labels. A future adapter should retain `PlannedExercise.movementId` and `WorkoutPlan.equipment` together when constructing the planned row and starting a session. Preserve the session's equipment context if the plan changes. The current name fallback remains valid for text only.

Use a separate production catalog with a trusted embedded digest or verified signature, explicit revocation policy and per-film decisions for technique, anatomy, appearance, exercise safety, artwork and legal redistribution. Require a confirmed setup match **and** all approvals. Never ship this engineering catalog or its development HTML. Prefer a bundled MP4 and poster for offline use. If downloads are introduced, fetch only from a configured origin, bound sizes, verify before atomically caching by content hash, and evict invalid or revoked bytes. Keep the existing text and logging flow available for missing, stale, unapproved, ambiguous or undecodable media. Do not silently substitute another exercise.

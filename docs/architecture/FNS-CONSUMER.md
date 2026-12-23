# Private exercise film contract

A developer can look up one exact workout slot, export a verified camera and play it without Studio or a server. This is a development format. Production selection and Flutter integration remain blocked. See the [verified examples, commands and failure cases](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md).

## Identity and gates

The [FNS crosswalk](../../studio/fns_crosswalk.py) reads a caller-supplied `movements.json` in binary mode. It pins the complete source SHA-256, rejects duplicate JSON keys and requires all 218 IDs and both four-setup maps. An upstream change requires an explicit revision review, including changes to names, weight modes and equipment alternatives. Never copy this inventory into the Studio repository.

- The key is the ordered pair `(movementId, equipment)`. Use unmodified strings from the plan. Display names, research aliases and weight modes cannot select media. Unknown IDs, missing equipment and alternative setups fail closed.
- `fms-fns-crosswalk/1` contains the source hash, sorted IDs, all pairs with their exact display names and weight modes, counts, and the profiles referenced by variation ID. `unmapped` carries a null variation. `candidate` denotes a proposed association. `confirmed` is reserved for a separately reviewed association. V1 issues no confirmations.
- Studio equipment is the actual implement count on the request. The FNS equipment string describes the member's available setup. A bodyweight substitution can have an empty Studio equipment map even when the original movement ID names a load.
- Consumers must distinguish `TECHNICAL_PREVIEW`, `DIAGNOSTIC`, `REVIEW_ONLY`, `PLANNED` and `APPROVED`. Only an explicit private preview candidate can export here. Diagnostic footage, a planned variation, a review-only recipe and a research record have no route to playback through this format. `APPROVED` is reserved. No combination of technical flags can enable it.

## Authoring and exact film selection

Use the [worked example](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-4--recipe-catalog) from the Studio root. The [CLI](../../studio/consumer_bundle.py) separates installed evidence, a set of selectable recipes and the files actually delivered. All reports are private. A new report or pack requires an unused destination in `work/` or `outputs/`.

| Command | What it checks | Result |
| --- | --- | --- |
| `inventory` | The pinned movement revision, exact bindings, current capabilities, family contacts and available source and rights evidence. Optional `--diagnostic VARIATION ZIP SHA256` arguments use the existing carry or curl receiver. | `fms-consumer-inventory/1` describes each variation's evidence scope and blocker. Missing local dependencies can leave individual rows `NOT VERIFIED`. A registered review still needs verification. |
| `recipes` | Supply one `--film MOVEMENT SETUP VARIATION REVIEW SHA256 POSTER` per camera. The whole batch must pass exact binding, capability, adapter, contact policy, registration and uniqueness checks before opening the first ZIP. Then each review, poster and decoded clock must verify. | `fms-consumer-recipes/1` contains 1–100 films, at most 2 MiB, ordered by film ID. It counts distinct variations separately. No partial catalog on a rejected input. |
| `coverage` | Check the exact read-only workout revision, movement revision and separately trusted recipe digest. Count only the exercise rows consumed by `WorkoutLibrary`. | `fms-consumer-coverage/1` includes one-based day and slot positions for candidate pairs. Counts are per equipment setup. Multiple film choices cover one slot once. A title, warm-up or prescription cannot select a film. |
| `pack` and `verify` | `--selection RECIPES SHA256 FILM_ID` requires a complete film ID and the same explicit movement and setup. It supplies the Studio review fingerprint for packing. During verification it adds a constraint to the delivery catalog and ZIP checks. | The existing single-film bundle, catalog and offline page stay byte-compatible. Selection receipts include `recipes_sha256`. Direct packing with an independent `--review-sha256` remains available. |
| `receive` | Supply the unopened Studio download, an independent `--download-sha256` and the original movement and setup. Optional `--selection` adds the same recipe check. | [Check the download](#receive-a-studio-download) offline. Add `--probe` to decode or `--out` to create the complete playback folder. |

The [recipe reader](../../studio/consumer_recipes.py) reconstructs every `fms-consumer-recipe/1` from the current source registration and policy, including unselected rows. Each binds the full source projection, Studio request, exact FNS pair, family, required surfaces, rights digest, review flags and pending technique decision. The projection includes the pinned review, motion, evidence, notices, model, movie and still hashes. The catalog cannot supply local filenames to open, choose an adapter or start a job. Only the explicit command line supplies the Studio ZIP and PNG paths. Repeated single-value options are errors. Supplying a second camera for one key never creates a default selection.

The [inventory](../../studio/consumer_inventory.py) retains distinct evidence scopes. Planted squat requires both heels and forefeet. Loaded carry requires alternating soles and six pads per neutral grip. The right supinated curl has six pads and a separate elbow veto. High-bar has prospective upper-back, hand and sole requirements with no motion. Jump and Pushup use the exact [source intake](../../studio/add_exercise.py) profiles for stance and flight or stationary palms and toes. Their normalization does not verify a retarget. The inventory contains no executable action. Exercise Studio still derives its two Generate controls from its own capability and local source checks.

For a new variation, register an exact mapping only after reviewing the source revision. Supply its verified Studio request and source projector, declare the implement counts and surfaces, and implement the matching evidence verifier. Register a specific review and projection only after measuring them. A missing verifier, a changed surface set or a blocked capability refuses export. An existing compatible projector and contact verifier can serve multiple reviewed sources. If a source needs additional license files, extend the file contract and receiver before admitting it. Never drop notices to fit the current layout.

The [source projector](../../studio/consumer_source.py) accepts exactly the five technical and review fields of the private source approval record. A source cannot append human decisions to the separate review flags. For squat it checks both the measured sole patches and the [strict joint report](../../pipeline/validate_squat.py). All four joint measurements must be finite, nonnegative and within the original limits, with the original model hash and one sample per 30 Hz tick including the endpoint. A PASS label or a changed limit cannot substitute for a measurement. The 20 mm foot-joint drift limit and 5 mm root closure limit are distinct from the tighter 1 mm skin-patch limits and 0.1 mm mesh seam limit.

## Browse variations and choose a private batch

The [authoring compiler](../../studio/consumer_authoring.py) writes a local
`fms-authoring-catalog/1` and a self-contained [catalog page](../../studio/consumer_authoring.html).
See the [worked selection](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-18--exercise-catalog-and-batch-selection).
Keep both files private. They contain the equipment lookup and evidence fingerprints.
Neither file is an app asset or a release authorization.

1. **Build a snapshot.** Use the normal Studio Python environment. `build` requires the pinned movements and workout sources. An optional `--recipes FILE SHA256` adds registered films. Repeated `--run ID` options specify additional producer folders. Optional `--diagnostic VARIATION ZIP SHA256` arguments attach verified carry or curl observations. The latter cannot supply films. No source filename comes from research metadata or a selection.
2. **Inspect one variation.** The union preserves records present only in research or only in Studio. Exact ID matches retain separate reference and motion families, source identities and rights. Shared Studio IDs must agree on family and equipment types. The clip solver checks its own reference family and constraint. Research equipment does not imply a quantity, a verified implement or a motion. The catalog stores observed diagnostic results separately from required contact surfaces. Missing local inputs leave the veto in place. When the scientific module itself is absent, its clip requirements can be unavailable too.
3. **Choose settings or media.** A checked combination of Studio parameters offers a standard `fms-exercise-request/1` file. A cold parent needs preparation in Studio. The page cannot start a job. Only the separate workout lookup can choose films. It requires the exact movement and setup. Counts use the same active-day rule as the library. Missing or changed ZIPs, posters or decoders block their own choices. A revoked registration or invalid policy rejects the entire supplied recipe book, including unselected entries.
4. **Review the selection.** A `fms-authoring-selection/1` of at most 64 KiB binds the catalog SHA-256 to 1–100 distinct films in full ID order. Each entry names `movementId`, `equipment`, `variation_id`, `film_id` and a boolean `include_model`. Review the list of exact keys and model choices before saving. Keep its checksum independently. The page has no media or path access. It cannot discover later withdrawals.
5. **Recheck and export.** `verify` and `export` reconstruct the canonical snapshot (maximum 4 MiB) from current inputs, compare the independent catalog pin and reproduce both files byte for byte. Any changed source, setting, review set or availability requires a fresh snapshot. The page also checks its embedded catalog at load time. A changed page cannot authenticate itself. Use the CLI before opening a transferred copy. Export requires the selection's own pin, recomputes each choice and passes the exact subset to the existing [batch exporter](../../studio/consumer_batch.py). It checks the files again, decodes, packages and probes the reopened result. Only a completed fresh directory is exposed.

## Studio workout exports

The [loopback service](../../studio/consumer_studio_batch.py) is opt-in.
`--authoring WORKOUTS FOLDER SHA256` accompanies one `--film-library`. Supply
the original `--film-run` and `--authoring-diagnostic VARIATION ZIP SHA256`
entries used to compile the catalog. See the [checked invocation](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-19--studio-workout-exports).

- **Browse and restore.** GET or HEAD on `/api/exercise-batch` checks the
  independently pinned snapshot and its companion page. This lets authors
  see saved choices while originals are disconnected. The [editor](../../studio/exercise_export.js)
  checks the saved selection against its separate digest and reconstructs
  canonical bytes before replacing any choices. Opening a file sends no job.
- **Prepare.** A same-origin POST accepts only that selection and
  `X-Selection-SHA256`. The service shares the single-film export lock.
  It recompiles and compares the entire catalog, including unselected
  sources, before packaging and again after readback. It calls the same
  [selection exporter](../../studio/consumer_authoring.py) as the CLI in a
  temporary directory under `work/`. A failed check returns a fixed problem
  code and, when available, a film ID for the local label. No partial download
  survives. Cancelling in the browser can leave the current decode finishing.
- **Deliver.** The browser route supports one part, up to 32 MiB of library ZIP
  and 33 MiB of total transfer. Larger selections use the batch CLI. The
  deterministic outer ZIP holds the two batch JSON files and the three original
  part files. Recheck each digest, ordered film and model decision against the
  measured result. No request field supplies a local path or a destination.
- **Watch.** The response binds the request and catalog digests, counts, batch,
  length and whole download SHA-256. The host reopens the library and reproduces
  the player before identifying two hashed byte ranges for the plan and media.
  The [preview reader](../../studio/exercise_export_preview.js) checks those
  ranges, the selected settings, component notices, media hashes, review flags,
  and all bundle members before creating player blobs. It never executes a
  downloaded page or reads offsets from a user file. Copy comparison only
  checks size and SHA-256 against the current response. Repeat checks last
  for the current visit. The loopback host remains the trust boundary.
  A disconnected download cannot learn of a later withdrawal.

## Export a complete recipe catalog

The [batch CLI](../../studio/consumer_batch.py) accepts the same pinned recipe catalog as Studio. It resolves each registered original review and still, creates the inner bundles and writes one or more [offline plan libraries](#offline-plan-library). See the [reproduction commands](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-11--batch-export). A batch does not run the motion generator or grant a new source registration.

1. Supply the two pinned FNS files and `--recipes FILE SHA256`. For installed squat reviews, the [shared locator](../../studio/consumer_studio.py) checks the producer folder and only the additional run IDs named by repeated `--run ID` arguments. Alternatively, supply one `--source REVIEW_SHA256 ZIP POSTER` per distinct source. This exact set replaces installed lookup. Recipes never provide a local path. Every row, decoded timeline registration and input digest must pass before the first decode. The exporter checks the bytes again as it consumes them.
2. Video and poster are the default. Use repeated `--model FILM_ID` or `--all-models` to include GLBs. The exporter fills each library in ascending film ID order and starts a new one before exceeding `--limit-bytes` (default and maximum 33,554,432). The stored ZIP costs 22 bytes plus each inner ZIP and 212 bytes per filename and header pair. A film must fit whole. Earlier parts cannot become the requested output after a later failure.
3. The new directory contains the unchanged `recipes.json`, a canonical `batch.json` (`fms-consumer-batch/1`, at most 512 KiB) and `part-001` through the last numbered part. Each part has its own standard library, player and media ZIP. The batch pins their digests, the ordered films, model choices, subset recipe hashes, decoded timelines and closed review gates. Its coverage counts a position once across all parts. The exporter reopens the complete temporary copy and compares every media probe with its source before renaming the directory to a fresh destination.
4. Keep the batch digest independently. `verify` and `select` check the exact directory contents, all source registrations, deterministic partition, every inner bundle and each generated player before using any part. Additional files and redirected members fail verification. `--probe` rechecks the archive bytes and measures all recordings after this offline pass. Ordinary readback needs neither application files nor an installed decoder.
5. `select` resolves the full film ID to its part and reuses the exact day, slot, fourth-day switch, movement and equipment checks. A requested single page belongs outside the batch. Its selection carries the part's library digest. The command receipt keeps both that selection and the complete batch digest. A standalone part can still be opened with the library reader, which verifies that part alone.

## Installed workout files

Use [consumer_cache.py](../../studio/consumer_cache.py) to turn a trusted batch into a directory of ordinary video files. The [worked example](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-15--installed-workout-files) includes a real row and the independent pins. This is a private development format. Every recording is unapproved.

1. `install` checks the batch pin, every part, player, manifest, model and notice, then reopens each pinned library as it reads it. It uses the existing `fms-consumer-bundle/1` video projection and retains model hashes. One-part and multipart delivery of the same recipe set give the same installed bytes. A fresh directory is published by rename after readback. Keep the returned `cache_sha256` outside the installed folder.
2. `fms-consumer-cache/1` has exactly `cache.json` and one directory per lowercase SHA-256 film ID. Each contains `preview.mp4`, `poster.png`, `manifest.json`, `ATTRIBUTION.md` and five `licenses/` notices. Paths in the index are relative to the root. Manifest paths are relative to the film. A film binds the exact setup, variation, parameters, presentation, source, rights, decoded timeline and file roles, lengths, MIME types and digests. The index binds the complete lookup and review state. Its `library_sha256` identifies the canonical video-only library index, independent of the incoming parts.
3. `verify` accepts the independent pin and rebuilds that library in memory from a closed set of filenames. It checks the registered sources, lookup and reconstructed canonical index. `--probe` also checks presentation and decoded frame hashes with local media tools. Limit the index to 2 MiB, the row to 2,048 bytes and the video-only library to 100 films and 32 MiB including ZIP headers. Larger deliveries need a separate design. No ZIP, model, HTML file or app checkout is needed at playback.
4. `resolve` accepts an exact `fms-fns-row/1` with `program` set to `Forged`, both original content hashes (`movements_sha256` and `workouts_sha256`), one-based `day`, zero-based `position`, boolean `fourthDay`, `movementId` and original `equipment`. The ordinal sent to the existing plan selector is `position + 1`. Preserve the original plan order. Reject stale, inactive, unknown or contradictory rows. Never derive equipment from a label or recover it from today's preferences.

| `fms-consumer-match/1` decision | Client action |
| --- | --- |
| `TEXT_ONLY` | Keep the prescription. The pair is unmapped, its variation is blocked, or this delivery has no film for it. |
| `CHOOSE_FILM` | Show the returned parameters and camera choices, even for a single recording. |
| `TECHNICAL_PREVIEW` | The reviewer explicitly chose an eligible full film ID. Use the verified bytes and keep notices available. |

For Python, `OfflineCache(folder, pin).open_film(row, film_id)` returns the match and a dictionary of bytes. For an offline web client, [openFilmCache](../../studio/consumer_cache.js) takes an iterable of relative path and Blob pairs, the independently verified cache pin and an optional abort signal. It checks all members before offering choices. Call `resolve(row)`, then `openFilm(row, filmId)` for the match and a map of checked Blobs. Play those snapshots. Reopening a filename later can read different bytes. Revoke object URLs on changes, discard the selection on context changes and reopen with a fresh trusted pin on updates.

Errors and aborted reads must clear playback and preserve text and logging. The CLI exits nonzero for invalid input. The web reader depends on the trusted verifier for registration, plan revision and rights evidence. A local digest supplied by an untrusted sender cannot establish those facts. The cache cannot authenticate the caller's original equipment choice, revoke itself or confer release approval.

## Resuming a private workout

The [session CLI](../../studio/consumer_session.py) models the boundary between an app that owns a workout and an optional recording. See the [Day 145 example](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-17--resuming-a-private-workout). This is separate from a Studio author's saved camera position.

1. At session creation, `begin` requires the verified cache, independent cache SHA-256, a complete `fms-fns-row/1`, an explicit film ID and the original workout source. It checks the actual plan digest and copies only the prescription at that exact position after film selection. Save the canonical `fms-consumer-session/1` record and retain its SHA-256 separately in trusted host state. The record has a 4,096-byte limit. It contains the original row, display name, weight mode, prescription, film ID, cache digest and development restrictions. It contains no workout history, personal identifiers, file locations or media.
2. On return, `resume` verifies the independent session digest, schema, types and canonical bytes. Never reconstruct a missing setup from a label, the latest plan or the mode of a weight field. A session without verified original context cannot supply this page. The app must continue using its own text and logging.
3. The host supplies `--current FOLDER CACHE_SHA256` only while it independently trusts that installation. Never copy the saved cache hash into this flag as evidence of current trust. A matching pin prompts a new check of every installed file, the complete recipe set and current source and timeline registrations. Reopen the selected video-only ZIP through the ordinary receiver. Even an identical film in a changed installation needs a fresh selection.

| Host decision | Media | Result |
| --- | --- | --- |
| Exact current installation and session | One video, poster, manifest and six notices | `TECHNICAL_PREVIEW`, exit 0. No model bytes or alternative films. |
| Omitted current trust, changed pin or failed cache checks | None | `TEXT_ONLY`, exit 1, with `WITHDRAWN`, `CHANGED_CACHE` or `NOT_VERIFIED`. A verified session can still render its original plan line. |
| Bad session, page comparison or output failure | None delivered | Exit 1 with an error. Do not open a stale file. |

Use `--write-page` for a fresh HTML file or `--page` to compare all bytes against the current decision. The result names a page digest only on successful write or comparison, including the deliberately text-only case. Without either switch the command reports the decision. Publication uses a checked temporary file and a non-replacing hard link in the same directory. Keep outputs outside installed caches. The destination filesystem must support hard links. This does not guarantee power-loss durability.

### Within a visit

The [recording controller](../../studio/consumer_session.js) exports `sessionAccess(identity, current, clear)`. An embedding host returns its current trusted `session_sha256`, `cache_sha256` and a live `AbortSignal` synchronously from `current()`. Abort that signal immediately on withdrawal or replacement. Each open checks both pins and returns a new cancellation signal for the read, or null on refusal. A close aborts the pending load. Withdrawal also invalidates the suspended session. A new grant cannot revive a withdrawn controller. Keep the draft and planned line outside the media cleanup callback.

The [standalone page](../../studio/consumer_session.html) uses the decision verified when it was built and offers a local withdrawal control. It cannot observe external changes, invalidate other copies, erase already delivered bytes or enforce a withdrawal after reload. Recheck through the trusted host before opening any persisted page. Production revocation, signatures and persistent logging remain outside this proof.

On hide, close or failure the reader detaches the video and poster, revokes their object URLs, cancels timing checks and removes the notices and frame label. Reopening requires explicit action. The ZIP and all nine members get fresh checks before any new media URL. Wait for the selected frame's callback within the strict 10 µs tolerance and a settled seek when required. The three-second restore window starts at loaded data. Missing callback support leaves the row usable without a film. A seek just inside a frame is a decoder request. Only the observed frame index selects its authored timestamp. The scratch field belongs to the page and is never included in the session or media receipt.

The [browser proof](../../tests/consumer_session_browser.mjs) compares the native planes to an independent decoded timeline and tests navigation. The [recovery proof](../../tests/consumer_session_recovery.mjs) reopens every frame and injects failures separately. Preserve playback, decoder drop counters and per-frame comparison results as distinct measurements.

## Persistent local withdrawal

Use [the local host](../../studio/consumer_host.py) when a recording has to stay closed across restarts. The [Day 145 example](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-22--persistent-workout-withdrawal) shows how. This host serves one exercise on IPv4 loopback. Neither the authoring server nor the app is needed at playback time.

### Creating one review

`prepare` takes a verified installation, its independent digest, an exact `fms-fns-row/1`, a full film ID and the original plan. It uses the session writer and reopens the selection before publishing a **new** folder under `work/` or `outputs/`. Keep the returned `host_sha256` separately. No later command creates or repairs a grant.

| Local file | Meaning |
| --- | --- |
| `host.json` | Canonical `fms-consumer-host/1`, bounded to 4,608 bytes. Contains the session and its digest, the separately supplied cache digest, the marker digest, `development_only` set to true and `public_ready` set to false. No paths, media, draft or positive review decisions. |
| `access` | A random 16-byte value specific to this review. Withdrawal replaces it with the nine ASCII bytes `withdrawn`. Only the original pinned value enables verification. |

Each review has a different host pin even with identical inputs. The media, catalog and session formats remain deterministic. Keep the host folder private and separate from the portable files.

### Workout day view

Pass `--include-day` to `prepare` to keep the [exercise list around one film](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-24--preview-from-a-workout-day).
Keep this review under `work/`, outside the ordinary Studio server's static file roots.

The [day projection](../../studio/consumer_day.py) reads one resolved program day.
The cache supplies the original movement IDs, equipment names and weight modes in order.
The pinned workout file supplies prescriptions, week, session type and minutes.
Warmups, other days, account details, dates and saved notes stay out of the record.
`fms-consumer-day-host/1` extends the host record with one `day` object capped at
16 KiB of canonical JSON. The whole record is capped at 20,992 bytes. The separate
host fingerprint covers the text, including prescriptions. The marker and
`fms-consumer-session/1` still refer to one position and one exact film.
On every media request the [cache reader](../../studio/consumer_cache.py)
rechecks the ordered text bindings as well as the selected film.

The [list](../../studio/consumer_day.js) monitors withdrawal before the first tap.
Only the session's zero-based position gets a launcher, even with duplicate
movement IDs or display names. Opening the dialog requests that recording
and moves the selected note field into the player. Back, Escape, a direct
dialog close or hiding the page releases media and returns the same field
to its row. No note is sent to the host. Reload clears the drafts. A failed
or withdrawn cold start with a trusted day leaves an editable text list
with no player. An untrusted host record cannot provide fallback text.

The day view also reads the browser drop counter at Play, during playback
and at the end. A positive difference appears above the set log. Missing,
decreasing or stalled counters leave the count unavailable. Paused checks
cannot clear a reported drop. This display describes the most recent play
and grants no timing approval. The [inspection page](#inspect-decoded-frames-on-the-playback-device)
records per-submission evidence for diagnosis.

### Reopening and withdrawing

- `serve` and `status` take the folder, the retained host pin and the installed cache location. Both check the original record and marker, repeat the complete session and cache checks, then recheck the marker. A bad host record cannot supply trusted text. An unavailable marker, changed cache or withdrawn review leaves a verified row text-only. A text-only `status` exits 1.
- The HTML contains **no recording bytes**. [The browser](../../studio/consumer_host.js) requests the ZIP on each open and resume. The host rechecks the installation and serializes final delivery with local withdrawal. The player checks the same bounded base64, ZIP, nine members and review flags as the standalone page. It confirms current access again before attaching media. A fresh presented frame must complete resume.
- The server accepts its fixed local address and port, serves no directories and disables response caching. The three empty POST requests require the matching origin and a per-process visit value. The page polls the marker after each 500 ms delay. Other tabs and processes observe a withdrawal on their next check. The check timeout is 2.5 s. Scheduling and suspension can delay observation. Hiding the page already detaches media.
- **Withdraw preview** closes the local player immediately. The browser reports a saved withdrawal only after confirmation. On an uncertain result use `status` or retry the idempotent `withdraw` command with the original host pin. The command works without the cache. It stages a terminal value beside the host folder, replaces the active marker and reads the decision back. No prior marker is retained by this operation. A successful `withdraw` exits 0 with `TEXT_ONLY`.

This proof assumes a trusted local operator and filesystem. It covers normal process restarts. It cannot recall delivered bytes or independent reviews, resist restoring a prior backup of the active state, or guarantee survival of a power loss. The app would need its own trusted policy store and a way to reject stale policy revisions. All release gates remain closed.

The [manual Chromium check](../../tests/consumer_host_browser.mjs) creates disposable reviews and tests host loss, a permitted cold start, frame timing, a second process, reload and a withdrawn cold start at both widths. Animation callbacks help diagnose timing. Missing video callbacks still fail the continuous check.

## Offline plan library

The [library CLI](../../studio/consumer_library.py) takes a complete registered recipe catalog, its independent digest, the two pinned FNS content files and one **inner** consumer ZIP per film. See the [worked example](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-8--offline-plan-library). Do not supply a Studio download wrapper. Choose either the model or video-only ZIP for each film. A missing, repeated, unregistered or extra film fails the entire batch. Build rechecks the individual reader's evidence, including every notice and review flag, then probes the video clock and poster of each film before writing.

The three files are private development artifacts. The lookup includes FNS content. Keep all three in ignored storage and verify the catalog digest independently before running supplied HTML.

| File | Purpose |
| --- | --- |
| `library.json` | `fms-consumer-library/1` binds the plan and movement source revisions, a hash-pinned lookup, exact candidate pairs, current profiles, closed review gates, the canonical recipe catalog digest, all single-film records and the outer ZIP identity. |
| `<sha256>.zip` | A canonical stored ZIP containing only unchanged, content-addressed v1 media ZIPs. Up to 100 distinct films and **32 MiB total**, including headers. Use [batch export](#export-a-complete-recipe-catalog) for larger deliveries within the 100-film recipe limit. |
| `preview.html` | One self-contained [player](../../studio/consumer_library.html) generated with the verified plan, byte ranges and film identities. No ZIP supplies instructions, URLs or filenames to open. |

The offline receiver bounds the index and data, checks the independent pin and derives the inner byte ranges from the expected fixed stored headers. It never extracts or trusts offsets from the outer directory. It reopens every nested film through the [v1 reader](../../studio/consumer_bundle.py), reconstructs the registered recipe set, and requires byte equality of the whole ZIP and catalog. Rechecking the page compares the entire HTML with local code. The [browser](../../studio/consumer_library.js) hashes one snapshot of the selected outer ZIP and checks each selected ZIP and its members before decoding. Changes to the effective setup, optional day, day, slot or film cancel pending checks and release the old media. Closing also discards the library snapshot.

### Which planned rows can play

The pinned lookup contains equipment-specific names and weight modes for each exact ID. Each day carries only `templateDay`, `sessionType` and the ordered exercise IDs. Prescriptions, titles, dates, identities, workout history and prayer text are absent. The selector accepts the **resolved one-based program day and one-based exercise slot**. The app's own calendar logic remains responsible for resolving the date. Future adapters must add one to a zero-based position when using this interface.

The [selector](../../studio/consumer_lookup.js) excludes `Rest` sessions and template day 6 when the optional fourth day is off. It requires the exact movement ID at that position, the original equipment setup and a full, explicitly selected film ID. Matching names or an earlier session's weight field cannot reconstruct a missing setup. The CLI emits `fms-consumer-selection/1` with program, day, slot, fourth-day switch, exact binding, film and library digest. It conveys no new rights or confirmation. The source `coverage` report continues to count **all** exercise rows. The library reports active rows and preview positions separately for both fourth-day settings.

## One offline workout

For a reviewer who needs one exercise, use [the single-page commands](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-10--one-offline-workout). The library selector takes the same complete key as before. Add `--write-preview NEW.html` to save the selected film or `--preview EXISTING.html` to verify the whole page. Both operations first reopen the **entire** pinned library and check the active day, exercise position, fourth-day setting, movement ID, equipment and full film ID. An optional probe still checks every film before writing.

The selector rebuilds and reopens the ordinary video-only v1 ZIP, even if the selected source included a GLB. Its manifest retains the original source, including the model digest. The ZIP includes the MP4, poster, attribution and all five license files. The page carries only this film and its `fms-consumer-selection/1` context. It omits the plan lookup, prescriptions, other recordings and model bytes. The ZIP limit is 1 MiB and the complete HTML limit is 2 MiB. Use the full library for larger bundles.

The `preview` field of the CLI response is an `fms-consumer-preview/1` receipt. It binds the selection to the video-only catalog digest, ZIP record, member ranges, HTML length and SHA-256. Use the original library pin and `--preview` or compare the entire HTML to an independently trusted page digest **before opening**. The script and style hashes in the page policy cover those blocks only. A replaced page can also replace its own policy. A different slot, even for identical media, produces a different page.

The [reader](../../studio/consumer_preview.js) bounds and decodes one canonical base64 data block. It checks the selection against the compiled film and hands the ZIP to the same media verifier as the file picker. There is no selection by URL or display name. A verified page opens paused. **Attribution and licenses** displays the verified text without interpreting markup. Closing releases all local URLs, removes the notices and clears the playback results. **Open film** repeats the checks on the embedded bytes.

## Studio download and recovery

Start the [authoring server](../../studio/serve.py) with one `--film-library MOVEMENTS RECIPES SHA256` and optional repeatable `--film-run ID` arguments. The [walkthrough](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#connect-the-private-library) uses the existing private archives. Read-only ZIP servers cannot enable the library. No browser request supplies a path, starts a job or registers a review.

- `GET /api/exercise-films` reloads the movement revision and the complete pinned catalog. `fms-studio-films/1` lists identities, including the exact pair, camera, request, recipe catalog, film, review and three media digests. This identifies choices. Opening and packing still require their respective files. There is no automatic selection.
- A same-origin loopback `POST` accepts at most 2,048 bytes of JSON with `action`, `selection` and a boolean `include_model`. The [library](../../studio/consumer_studio.py) compares the entire selection with one newly reconstructed catalog row. It derives the build directory and exact review filename under `outputs/squat-builds/` and the explicitly connected run directories. Missing, ambiguous, linked or changed files fail closed. A single check runs at a time.
- `check` with `include_model=false` hashes one selected camera ZIP, checks its still, looks for FFmpeg and ffprobe and checks the installed motion and notices. A missing or changed review returns 422. A usable ZIP with an export dependency missing returns a bounded problem code in `fms-film-inputs/1`. The response binds the exact request bytes. It grants no verdict on playback, export or approval. Selecting a different camera cancels the previous check. Opening and preparing always recheck their own inputs.
- `review` returns the registered camera ZIP for the ordinary Studio receiver. The generic build poster stays a separate download so the video shows its actual first frame. A missing camera still does not invalidate the recording. A mismatch between archived and current generator inputs still disables rebuild.
- `export` rereads the review and the matching `<camera>-bottom.png`, checks their hashes, live motion, rights, contact evidence, frame clock and decoded midpoint. Both Studio and CLI use `delivery_files` to reopen the result and check the selected recipe. Studio wraps the three CLI files in one deterministic stored ZIP. The 32 MiB media ZIP limit remains in force. The browser allows at most 33 MiB for the entire transfer.

The [browser controls](../../studio/exercise_films.js) verify the request digest, response length and SHA-256 before offering the download. A local file check covers the whole saved copy, including the HTML, without uploading it. This assumes a trusted local server. Retain the full **Download SHA-256** separately for offline verification. A checksum that came with a file cannot authenticate its sender.

Changing a film, camera or model option revokes the prepared download. Cancel discards pending responses, including late hashes. A server check already running can finish. Source failures leave the recording and frame available for retry. During a list failure the displayed choice is disabled. Only the same full identity can be restored on refresh. A new run needs its own evidence check even when its media matches an older film.

### Returning to a paused film

**Save my place** uses a paused, presented frame. The browser writes a compact `fms-studio-place/1` JSON file. The reader admits only the exact ASCII serialization including the final LF, up to 1,024 bytes. It contains the recipe catalog, film and review digests, camera, zero-based frame, model option and an optional SHA-256 of the entire prepared download. The interface numbers frames from one. A place contains no paths, media or approval. It selects a view, and anyone could author one. It cannot authenticate files.

Loading a place reopens the pinned catalog. The film, camera and review must match and the frame must be inside that recording. The user explicitly opens the frame after the source check. The file itself stays in the browser. When the model option matches, a stored download digest can veto a changed repeat only after normal verification. Changing the option makes a different delivery. Clearing the saved place begins a separate check.

If the selected review is missing or changed, Studio can read an author's saved review ZIP up to 32 MiB. It first reloads the selection, snapshots the bytes and checks their digest before sending the matching snapshot to the ordinary loopback review receiver. A different camera fails before upload. This route writes no files and cannot supply bytes to the exporter. Restoring the originals and retrying goes through the normal export checks.

## Receive a Studio download

Use [the single-film command](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-16--unopened-studio-downloads) before opening any supplied HTML. `receive` hashes a single snapshot of the entire transfer before ZIP parsing. It checks the explicit workout pair and allows exactly three stored files. The catalog and player are each limited to 64 KiB. The inner ZIP is limited to 32 MiB and its name must be the full lowercase SHA-256 of its bytes plus `.zip`. The outer limit is 33 MiB including overhead.

The trusted whole-file digest covers the embedded catalog. The reader reopens the media with that catalog, reconstructs the current recipe and manifest, and compares every byte of the submitted player with a fresh page built from installed code and the verified plan. A changed player fails even when the caller supplies a new download digest. A changed reader can also invalidate an earlier page. Keep old evidence closed and use a new verified delivery.

The `fms-consumer-receipt/1` result reports the outer, catalog, player, manifest and media identities, source, review ZIP, motion, rights and decoded timeline digests, file records and pending decisions. The recipe reader requires a current decoded timeline registration even offline. `probe` stays null unless explicitly requested. A registration check does not decode the movie. A disconnected HTML page cannot discover a withdrawn registration.

With no `--out`, the command only reports. With a fresh destination, `receive` writes the verified media, canonical catalog and locally generated player. It never extracts archive paths. Both `receive` and `pack` write to a temporary sibling, read back the complete set and rename the directory only on success. A rejected input, failed probe or interrupted write cannot leave a partially published destination. This is local publication by rename. It gives no power-loss durability guarantee.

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

Before the first payload read at each level, the [reader](../../studio/consumer_bundle.py) walks all allowed names in lexical order. It reconstructs both headers for every member, including creator and extractor versions, DOS clock, repeated sizes and CRC, attributes, disk and offset. The final payload must end at the directory and the final directory entry must end at the footer. Both levels still undergo CRC validation on read and byte comparison against a complete canonical rebuild.

Use `verify --player` before opening supplied HTML or `verify --write-player` to produce a new page using trusted local code. Without either flag, `player_sha256` is null. Verify the page separately because an untrusted executable can claim any verdict. A disconnected page cannot learn about a later revocation. Repeat verification with current code before reuse. Updating the reader changes the page digest even when the film, ZIP and catalog are unchanged.

## Offline player

The [player](../../studio/consumer_player.html) opens one local ZIP. Its trusted plan supplies the movement, setup, presentation, review flags and byte ranges. The [media reader](../../studio/consumer_media.js) checks size before reading, then hashes the entire archive and each member from one snapshot. The poster and recording get temporary URLs only after all checks pass. Including the model adds a verified member and never starts a renderer.

- **Checking.** Cancel, replacement and page exit abort the file read. A digest already in progress may finish. A cancelled selection cannot advance to another digest, publish a result or clear a newer film. File checks and poster decode share a 20 s deadline. Video loading has the existing separate 20 s limit.
- **Verified.** The paused video starts on frame one at zero. The PNG is a separate button because the registered still depicts a later frame. It seeks to the zero-based `poster_frame` through the same control as the slider. Visible frame labels count from one. During a seek, the player withholds the timestamp until the shared transport reports the presented frame on browsers with frame callbacks. Hiding the document pauses playback. Returning requires an explicit Play.
- **Closed or failed.** Cancel, close, page exit, a bad replacement, timeout and decoder failure detach both media sources, revoke URLs and clear the frame and member results. The user can select the same file again. No URL, cache, session history or network request can supply a replacement.

The [Chromium check](../../studio/consumer_smoke.mjs) compares screenshots of the visible video on open and after stepping back to zero. Checking the decoded pixels alone can miss a poster covering the first frame. It also compares every frame across widths and checks touch rotation, off-grid seeks and continuous playback. The [recovery checks](../../studio/consumer_recovery.mjs) run after a fresh page load and inject delays, cancellations and decoder failures separately from ordinary playback.

### Three timing checks

1. **Decoded frames.** Packing, recipe compilation and explicit probes verify the integer FFprobe clock, the camera poster and a [decoded timeline](../../studio/consumer_decode.py). FFmpeg passes the original timestamps and demuxer time base through to raw YUV420p frame hashes. Each packet must have the exact stream index, raw DTS and PTS, duration and byte count. The canonical `fms-decoded-timeline/1` record contains the video SHA-256, dimensions, pixel format, time base and ordered `[pts, duration, frame_sha256]` entries. The digest must match the independent pin for that MP4. The receipt includes the full table. No frame table is accepted from the ZIP.
2. **Continuous playback.** Both offline readers use the same [timing controls](../../studio/consumer_clock.js). Start at frame 1 at normal speed. A complete run needs the actual zero observation and every subsequent callback in order, each less than 10 µs from its target. A single resubmission of zero is allowed. If the browser fires `ended` before the last callback, the reader waits up to 200 ms for that observation. A missing callback remains a failure. Pause, seek and rate changes interrupt the run. On hide the player re-seeks the displayed frame to avoid showing a later image under the paused timestamp.
3. **Check every frame.** This separate, interruptible review seeks while paused. Each step needs both a settled seek and a fresh presentation callback for that exact frame within three seconds. The same strict timestamp limit applies. Starting on zero first moves away from it. The visible result retains the continuous verdict. Stop, hide, close and film replacement cannot complete an unfinished check. Browsers without presentation callbacks report verification unavailable.

At the last frame, pressing Play first requests a fresh paused zero. The seek must settle and the callback must confirm zero within the same three-second limit before playback can start. A moving frame can arrive **between the click and the queued play event**. The reader keeps the confirmed start and these callbacks, then requires the play event at 1× within the first frame interval. An intervening seek, pause or rate change discards the pending run.

On the single workout page, **Save playback timing** records the completed continuous check, including failures. The local `fms-consumer-timing/1` JSON lists the selected slot, media digests, CSS viewport at completion, frame rate, tolerance, initial media time and callback observations. Media times use seconds. Presentation and expected display times use milliseconds on the browser clock. The callback list is bounded to the frame count plus one. A new play or close removes the old download. The [browser check](../../studio/consumer_preview_smoke.mjs) compares downloaded times and submission counters with an independent observer. This diagnostic has no authority to admit a film or approve a movement.

The [manual Chromium check](../../studio/consumer_smoke.mjs) can also take a probed receipt and an independent timeline SHA-256. The [plane comparison](../../studio/consumer_planes.mjs) reconstructs that exact table, checks its rational clock and binds the actual video Blob. For each paused seek and fractional witness it reads a fresh native `VideoFrame`. I420 already stores Y, U and V separately. For NV12, the [shared reader](../../studio/consumer_pixels.mjs) separates the interleaved U and V bytes without scaling or color conversion. Both the frame timestamp and the compositor callback must be within the strict 10 µs limit. The packed YUV420p SHA-256 must match the expected frame exactly. Unsupported formats or inaccessible planes fail this additional check.

Decoded YUV hashes, browser RGBA pixels, compositor submissions, callbacks and physical display output are distinct observations. A successful paused check supplies no missing playback frames. See the [timing evidence and remaining limits](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-10--one-offline-workout).

### Inspect decoded frames on the playback device

Use the [single ZIP example](../knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-23--decoded-frames-on-the-playback-device) to create a private companion page. Both `verify --write-inspection PATH` and `verify --inspection PATH` require FFprobe and FFmpeg at preparation time. The receiver reopens the archive with the independent catalog pin, checks the exact movement and equipment, then reprobes the verified MP4 and poster slices. It binds the actual video SHA-256 and the canonical decoded table to the current timeline registration. It builds the executable page from trusted local sources and checks the complete bytes on readback. A changed script with a newly computed content security policy still fails this comparison.

The page is a separate local file of at most 80 KiB. It embeds the hashes and timestamps, carries no video and uses the original ZIP picker. The ordinary player, catalog and bundle keep their existing bytes and limits. Open a verified page offline, select the matching media ZIP, then use the [inspection controls](../../studio/consumer_inspection.mjs).

- **Play** from frame 1 measures continuous playback. The device report retains the original timestamp verdict, the initial paused submission, subsequent callback metadata, animation callback times and decoder counters. A playback PASS also requires strictly ordered timestamps within the exclusive 10 µs bounds, sequential submission counters and zero additional reported drops. A missing, decreasing or contradictory counter series cannot establish a pass. Buffered decoder totals need not equal callback counts.
- **Check every frame** keeps the original paused timestamp test. **Compare decoded frames** does a separate paused sweep. Each step needs a fresh submission, a settled seek, an exact native YUV hash and both time checks in under three seconds. The comparison stops at the first mismatch and identifies the one-based frame. A stopped, hidden or replaced comparison releases its current frame. Late results cannot advance a subsequent sweep.
- **Save inspection report** downloads local `fms-consumer-inspection/1` JSON. It identifies the binding, review flags, manifest, bundle, member hashes and timeline. Sample indices are zero-based. Media time uses seconds, native timestamps use microseconds and animation, submission, observation and expected display times use browser milliseconds. The latest playback and comparison have separate results and viewport sizes. An absent run is null. Closing revokes the download link and media URLs. A saved file is an unsigned diagnostic. No selection, trust or approval decision consumes it.

The [browser regression](../../tests/consumer_inspection_browser.mjs) independently observes submissions, checks the downloaded samples against the registered timeline and injects faults after verification. A device without native plane access can still run the ordinary player. Physical display timing and human review remain separate.

## Proving a new camera

The [source adapter](../../studio/consumer_source.py) separates three decisions.

1. **Measure the run.** Supply `audit-run` with the Studio worker's run ID, independent receipt digest and exact arm path and duration. The [Generate receiver](../../studio/exercise_variations.py) verifies the live inputs, loose outputs, camera index and both reviews. The audit reruns aggregate QA and strict motion on the timed GLB. It checks the numbered PNG boundaries, the encoder's whole capture sequence digest and byte equality of the exact midpoint with the loose still. This requires the original local run and build dependencies. An audit can pass with `registered: false`. It writes no package and changes no permissions.
2. **Register a specific review.** After independent inspection, record the exact review ZIP SHA-256 and its projected source SHA-256 together in `STUDIES`. Independently reproduce the complete decoded table from raw video bytes and record its digest under the MP4 SHA-256 in `TIMELINES`. A local audit may report an unregistered measurement. It cannot replace an existing pin. A sibling camera, another receipt or a new validator timestamp can require a different registration. `pack` checks the review digest before opening its ZIP and the complete projection before media decoding. Neither a matching GLB nor resubmission of new envelope hashes can select a film. All human gates stay closed.
3. **Check playback.** Packing uses FFprobe to check every integer presentation timestamp and duration against the rational frame clock. FFmpeg decodes the selected frame and poster to RGB24. They must match exactly or exceed 35 dB PSNR. This similarity check alone cannot distinguish adjacent phases. The capture index and source digest establish identity. Use `verify --probe` to repeat those measurements directly on the verified ZIP ranges used by the page. Ordinary `verify` stays offline with standard Python and reports `probe: null`. Probe results are separate from the immutable v1 catalog and manifest.

For private GLB deliveries, the [manual Blender check](../../tests/consumer_native.py) copies only the verified model range into a temporary file under the evidence directory. The clock unites video frames, half-frames, the endpoint, actual packed transform times and 36 irregular witnesses. It retains the symmetric nearest-vertex and 17-head checks and adds rest correspondence, exact evaluated triangle indices, indexed vertex distances and all 163 heads. Every maximum must be strictly below 10 µm. Correct playback of a surface cannot clear an intersection in that surface or establish technique.

For a model download with retained Studio frames, [replay the camera](../../tests/consumer_projection.py) against the delivered geometry. Supply the matching `frames-front` or `frames-side` directory in a Studio run. The local camera report must match the registered report digest. The replay checks complete PNG boundaries, the ordered input hash and byte equality at the poster index before sending the private snapshot to the existing encoder. Its MP4 must exactly match the download. The [recorded-body checks](../../studio/squat_recorded_body.py) then compare every decoded frame with projected joint landmarks and the triangle silhouette at that time, including local motion and both one-frame phase shifts. This optional evidence requires the original toolchain. Ordinary `receive` has no capture-directory dependency.

## Extending coverage

1. Inspect the exact variation reference and resolve conflicts. Add an explicit source pair, exact equipment-specific name and weight mode only after reviewing the FNS revision. Add a regression rejecting adjacent substitutions.
2. Use the [recipe and selection checks](#authoring-and-exact-film-selection) with the existing builder and evidence receiver. Keep the capability, source and rights identities, rig, equipment and family-specific contacts intact. A missing adapter or blocked profile must stay blocked.
3. The squat adapter requires `fms-squat-review/2` with `fms-recorded-body/6` and the checks above. Other source formats need their own validated projection into these fields. Reuse the same file layout, archive verification, player and negative controls. Retain all failures and unsigned human gates.
4. Run [source checks](../../tests/source_gate.py), the [real archive controls](../../tests/test_consumer_bundle.py) and [offline Chromium checks](../../studio/consumer_smoke.mjs) on the exact artifact. A successful test authorizes no movement instruction, artwork or distribution.

## Future Flutter boundary

The app currently uses `WorkoutLibrary.nameFor` for labels. The planned line contains a name and prescription. A started session can reopen without the current plan and stores the movement ID, shown name and logging fields. Neither display names nor weight modes prove the original equipment setup. A future adapter should retain `PlannedExercise.movementId`, `WorkoutPlan.equipment`, the resolved slot and the plan revision together when constructing the planned row and starting a session. Keep earlier sessions without that context text-only. The current name fallback remains valid for text only.

Use a separate production catalog with a trusted embedded digest or verified signature, explicit revocation policy and per-film decisions for technique, anatomy, appearance, exercise safety, artwork and legal redistribution. Require a confirmed setup match **and** all approvals. Never ship this engineering catalog or its development HTML. Prefer a bundled MP4 and poster for offline use. If downloads are introduced, fetch only from a configured origin, bound sizes, verify before atomically caching by content hash, and evict invalid or revoked bytes. Keep the existing text and logging flow available for missing, stale, unapproved, ambiguous or undecodable media. Do not silently substitute another exercise.

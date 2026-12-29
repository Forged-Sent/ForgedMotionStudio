# Bodyweight milestone

This local slice reuses OpenGym3D's normalized motion, MPFB character, retargeter,
GLB exporter, QA, skeleton sheet and Three.js playback approach. The input is an
explicitly synthetic MIT engineering fixture. It is not a captured squat or an
approved exercise demonstration. No private repository or MOCAP_TOKEN is needed.

## Windows commands

The tested Windows build uses Python 3.13 with NumPy 2.3.5, SciPy 1.17.0 and
Pillow 11.3.0, plus Node/npm, FFmpeg and ffprobe on PATH. The tested FFmpeg
build is recorded in each provenance.json; identical encoded bytes across other
FFmpeg/GPU versions are not promised. Setup downloads ~400 MB Blender plus MPFB
and Chromium. After setup, building and viewing use local files only.

```powershell
Set-Location C:\ws_c\ForgedMotionStudio
python -m pip install -r studio/requirements-repair.txt Pillow==11.3.0
python studio/setup.py
python studio/serve.py --port 8765
```

Open http://127.0.0.1:8765/ for the Studio library. Stop the server with Ctrl+C.
To prepare the original control alone in a fresh workspace, run `python studio/build.py` and open
http://127.0.0.1:8765/studio/ on the running server. The viewer offers
orbit, front/side/rear/three-quarter views, pause, speed and synchronized scrubbing.
MP4 looping is a player setting (`loop` is enabled in the viewer), not an MP4 flag.

## Exercise Studio

Start `python studio/serve.py --port 8765`, then open
[Exercise Studio](http://127.0.0.1:8765/studio/exercise_studio.html) directly or
follow **Exercise Studio** from the [library](http://127.0.0.1:8765/studio/).
Each selection is one exercise variation. Sets, reps and rest are outside this workflow.

**Open one private workout offline**

Use [the verified Day 145 example](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-10--one-offline-workout).
For an exact slot in a trusted plan library, add `--write-preview NEW.html`
to `consumer_library.py select`. Verify it with the same selection and
`--preview NEW.html` before opening. The single file includes one video,
poster and notices. It opens paused without the plan library, ZIP picker,
Blender, network or app checkout.

Press **Play** for one run. Press it again at the end to replay from a fresh
first frame. **Save playback timing** keeps a local diagnostic for that run.
**Check every frame** performs a separate paused check. Missing callbacks
remain visible even if all paused seeks succeed. This technical film is
unapproved and private.

**Save a private offline preview from Studio**

For the five saved air-squat films, start Studio with the
[private library command](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#connect-the-private-library).
Ordinary Generate and review ZIPs still work without a library.

1. Select **Air squat** and expand **Open a film for offline preview**.
   Pick an arm path, time and camera. Studio checks the files for that recording.
   Choose **Open film** to watch it without running the builder.
   The candidate is **Bodyweight Squat** for **Goblet Squat** with **Bodyweight Only**.
2. Choose **Offline preview options**. Leave **Include the 3D model (GLB)**
   unchecked for a smaller download. Choose **Prepare preview**, then
   **Download preview**. A ZIP opened from your computer offers **Check and prepare**
   and requires the exact registered camera review.
3. Choose the saved ZIP under **Check a saved copy before unzipping**.
   Studio checks it locally. If it differs, leave it closed and download again.
   Unzip a matching download **once**. Open `preview.html` and select the ZIP
   beside it. Keep `catalog.json` with both files. All three work offline.
4. To return later, pause the video and choose **Save my place** under
   **Offline preview options**. Keep the small `place-…json` file and the
   original recording. If a download is prepared, the place also records its
   checksum. You can save your place while export is blocked.
5. After reopening Studio, go back to the film list and choose **Load a saved
   place**. Check the camera, frame and model option, then choose **Open saved
   frame**. The recording opens paused. Choose **Prepare preview** to repeat
   the checks. A different download for the same option is withheld. To inspect
   a new version separately, choose **Clear saved place** and reopen the film.
   This leaves the file on your computer intact.

**When a film is unavailable**

| What happened | What to do |
| --- | --- |
| Library disconnected | Reconnect the original library and choose **Refresh list**. An ordinary review ZIP can still open with its own trusted checksum under **Reopen a review ZIP**. |
| Camera ZIP missing or changed | Use **Watch a saved review ZIP instead** with your earlier Studio review ZIP. A matching copy restores the saved frame for review. To export, restore the originals on the Studio computer. Expand **Which files do I need?** for their names and checksums. |
| Camera still missing or changed | You can watch the recording. Restore its original camera picture beside the ZIP. The build poster can show a different angle. |
| Export interrupted | Keep the film open. Choose **Try again** after correcting the problem. The frame and model option stay in place. |
| Recording unregistered | A fresh build has a new identity even if its video looks identical. Use **Find a saved film** to choose a registered recording. |

The ordinary **Download review ZIP** is for returning to Studio. Its recording
can still play when the original build inputs are unavailable. **Local match
NOT VERIFIED** keeps rebuild disabled. A private preview grants no movement,
appearance or distribution approval.

### Browse the authoring catalog

Use [the catalog commands](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-18--exercise-catalog-and-batch-selection)
to build or verify a private, searchable snapshot. Open its `index.html` locally.
**Variations** finds a reference, a diagnostic or a checked setting. To try a
setting, save its JSON, then open **Save or load build settings** in Exercise
Studio with a supported builder selected. Studio checks the file and installed
inputs. Loading it never starts a job.

For a recording, use **Workout lookup**. Choose the exact movement ID and
equipment setup. Select the cameras and any GLBs, review the list and choose
**Save selection**. Keep the displayed SHA-256 separately. Use the
[Studio export page](#export-workout-previews) or `consumer_authoring.py export`.
Keep the original catalog digest and supply
the same recipe book, reviewed run IDs and diagnostic inputs. A changed
installation needs a fresh catalog and selection. Unmapped rows and blocked
profiles have no selectable media. See the [contract](../docs/architecture/FNS-CONSUMER.md#browse-variations-and-choose-a-private-batch).

### Export workout previews

Have the Studio operator [connect the catalog and reviewed films](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-19--studio-workout-exports).
Open **Export workout previews** from Exercise Studio. This page prepares
private recordings for review. It never starts a build.

1. Choose recordings and tick **+ 3D** only for the models you want. Or use
   **Load a saved selection** with its JSON and the checksum you kept separately.
   **Save selection** lets you return after a reload. Build settings belong in
   Exercise Studio and open a different kind of file.
2. Review the list, then choose **Prepare ZIP**. If an original is missing,
   reconnect the named build and choose **Try again**. Your choices stay on
   the page. A new render cannot stand in for a missing original.
3. Choose a film under **Watch before downloading**. Use the poster button,
   single-frame controls or **Check every frame**. The player opens paused.
   These are technical recordings with visible joint defects.
4. **Download ZIP** and keep its SHA-256. Use **Check an unopened copy**
   before extracting it. If it differs, leave it closed. **Prepare again**
   checks for an exact repeat in the same visit. Changing a choice removes
   the old download and preview.
5. Unzip the checked download once. In `part-001`, open `preview.html` and
   select the ZIP beside it. For the checked example, choose **Bodyweight Only**,
   **Day 145**, **2 · Bodyweight Squat**, then a camera. Keep the files private.

### Other private review tools

For private offline review, use [the consumer export commands](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md)
to list exact FNS equipment mappings, audit a completed squat run or package a
registered Counterbalance or Low Arm camera ZIP with its matching still.
`inventory` shows source, rights and contact requirements for each variation.
Use `recipes` to check several cameras, then `coverage` to inspect actual plan
slots by equipment. Pass `--selection RECIPES SHA256 FILM_ID` with the exact
workout key to pack a specific film or check it on reopen.
[Recipe workflow and limits](../docs/architecture/FNS-CONSUMER.md#authoring-and-exact-film-selection)

For a single **Studio download**, save the full Download SHA-256 separately.
Use [`receive` on the unopened ZIP](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-16--unopened-studio-downloads)
with the original movement ID and setup. Add `--out` with an unused folder in
`work/` or `outputs/` to get the verified player, catalog and media ZIP. Open
the new `preview.html` and choose the ZIP next to it. Use `--probe` for an
additional FFmpeg decode. Without `--out`, the command only reports.

`verify --probe` checks the video clock, every decoded YUV frame digest and the
poster with FFprobe and FFmpeg. See the [current verified player and commands](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-10--one-offline-workout).
Check a supplied page with `verify --player` or regenerate it with `verify --write-player`
when the reader changes. Open that page locally and select the matching consumer
ZIP. The video starts paused at zero. **Go to poster frame** jumps to the exact
still time. **Cancel** stops verification and **Close** releases playback.
Start **Play** at frame 1 for a continuous check. **Check every frame** pauses
and verifies each timestamp separately. A missed callback remains visible
after a successful paused check. Both controls are available in the plan library.
Neither the offline player nor ordinary verification needs Blender.
The [development contract](../docs/architecture/FNS-CONSUMER.md) keeps movement,
appearance, safety and redistribution approvals separate.

To [open the day 145 workout](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-24--preview-from-a-workout-day),
start the private host and open its loopback address. Each exercise has its own
**Set note**. Only **Bodyweight Squat** has a **Preview film** button. The
recording opens paused after you choose it. **Back to workout** or Escape
releases it. Open it again to check the same frame. Hiding the tab also
returns to the list. Reloading clears all set notes. **Preview access** can
withdraw the film without opening it. The workout stays readable.
**Frame timing** separates timestamp counts from browser-reported drops.
A positive drop count also appears above the set log. A complete sequence
of timestamps can still have a reported drop.

To check the actual decoded image on the playback device, use
[`verify --write-inspection`](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-23--decoded-frames-on-the-playback-device).
Check a received companion with `verify --inspection` before opening it. Both
commands use FFprobe and FFmpeg. The resulting page works offline with the
same media ZIP. **Compare decoded frames** checks each paused image and
timestamp. **Save inspection report** keeps that result separate from
continuous playback, missed submissions and reported drops.

For a workout that has already started, use the
[saved session commands](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-17--resuming-a-private-workout).
Keep the session fingerprint at creation and supply the current library
fingerprint separately on return. The page shows the original exercise,
equipment and prescription. **Close** or hiding the page releases the movie.
**Resume preview** checks it again and returns paused at the last observed
frame. **Preview access → Withdraw preview** ends access for this visit.
The set log is a local draft. It survives these actions and clears on reload.
If access has changed, reopen through the host with current trust. An old
HTML file cannot learn that a library was withdrawn.

To keep a preview withdrawn after a restart, use the
[local workout host](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-22--persistent-workout-withdrawal).
Prepare a private review once and keep the host fingerprint separately.
Use `serve` with the same folder and fingerprint when returning.
**Close** keeps the preview available. **Preview access → Withdraw preview**
ends access for that review across launches. The prescription stays visible.
Separate copies and restored backups are outside this control. The
[host contract](../docs/architecture/FNS-CONSUMER.md#persistent-local-withdrawal)
explains how to check the decision without opening the film.

**Review several films by plan day**

To export a whole catalog directly from registered camera reviews, follow
the [batch example](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-11--batch-export).
`python -S studio/consumer_batch.py export` creates video libraries by default.
Use `--model FILM_ID` for specific GLBs or `--all-models` for every film.
The exporter starts another part when the next ZIP would exceed the size
limit. Keep the batch directory intact. Check it with `verify` and the
independent batch SHA-256. Use `select` with a full film ID and the exact
workout slot to find its part or save a single page outside the batch.
[Input choices and limits](../docs/architecture/FNS-CONSUMER.md#export-a-complete-recipe-catalog)

Use the [offline plan library](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-8--offline-plan-library)
to check an entire recipe catalog with one ZIP. Verify the supplied player and
library against the independent digest. Open the HTML, choose the unopened
library ZIP, then choose **Bodyweight Only**, **Day 145**, **2 · Bodyweight
Squat** and a recording. The fourth day is optional. Turning it off hides the
corresponding workouts. A changed setup or slot clears the current film.
These private files include plan data and unapproved technical recordings.

For ordinary MP4s, posters and notices, [install a verified batch](../docs/knowledge/handoffs/ASTRA63-FNS-CONSUMER-READY.md#cycle-15--installed-workout-files).
Keep the cache digest separately. Select a recording using the original
equipment and zero-based exercise position. The [offline reader](../docs/architecture/FNS-CONSUMER.md#installed-workout-files)
keeps unavailable exercises text-only.

Choose **Browse exercise research**. Search by name, alias, variation ID, publisher,
reference ID, asset or contact profile. Combine the family and equipment filters
with **Evidence → CC0 candidates** to see only explicit motion matches. For example,
`StrengthLog` plus that filter returns `push-up`. Adding **Bench** removes it.
Open a row for the remaining evidence gaps, conflicts and inspection depth.
The source notice covers the local animation. External reference media retain
their own rights. **Developer recipe and hashes** shows the exact intake command.
The research view cannot start a build or change the selected exercise.

For a local appearance review, choose **Air squat → Preview athlete** or
[inspect the back print at depth](http://127.0.0.1:8765/studio/exercise_studio.html?athlete=back-print&frame=48#air-squat).
The four-second squat opens with **Clothed grayscale athlete** when the
installed v11 model, measurements, notices and render pass. On a prepared
owner workstation, `python studio/athlete_proof.py` verifies the existing
private Cycle 008 archive and installs its manifest and eight reports once. Missing or
changed files withhold the outfit. Use **Recheck files** after restoring them
or deliberately choose **Show skin for debugging** if a measured skin is available.

**Debug · muscle overlay** uses the verified Graphite-v3 skin's original color
data as a visual aid. Redisplaying clothing restores the printed shirt cameras.
On the prepared workstation, `python studio/athlete_proof.py --fit v16 --replay outputs/check-v16.zip`
rebuilds the pinned archive from installed evidence and loose media into a
new file. Use an unused path. Any member or archive hash mismatch stops replay.
See the [still comparison commands](../docs/knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md#cycle-005)
for separate software captures and optional media verification.

For the [shorts fit study](../docs/knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md),
`python studio/athlete_proof.py --fit v14` verifies the private ZIP and installs
twelve reports. [Open the v14 comparison](http://127.0.0.1:8765/studio/exercise_studio.html?athlete&fit=v14#air-squat)
and switch between **Shorts fit study · v14** and **Clothed grayscale athlete** (v11).
The earlier [v13 comparison](http://127.0.0.1:8765/studio/exercise_studio.html?athlete&fit=v13#air-squat)
still uses `python studio/athlete_proof.py --fit` and its ten reports. All studies
keep a separate neutral cut before playback. The four-second rep starts with the
arms lowered. Ordinary Studio links still use v11. The studies remain private,
with visual and movement review pending.

For the [v15 front panel study](http://127.0.0.1:8765/studio/exercise_studio.html?athlete&fit=v15&frame=48#air-squat),
run `python studio/athlete_proof.py --fit v15` on the prepared workstation.
**Cuff strain study · v15** reduces compression but shows a larger step on
the front thigh in side view. Switch to **Clothed grayscale athlete** to
compare with v11 at the same instant. The private
[cycle 003 comparison](../docs/knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md#cycle-003)
also includes the unanimated A-pose.

For [Sliding cuff study · v16](http://127.0.0.1:8765/studio/exercise_studio.html?athlete&fit=v16&frame=48#air-squat),
run `python studio/athlete_proof.py --fit v16` on the prepared workstation.
The installer checks the private archive and all twelve reports. Choose
**Side** at depth to inspect the front edge above the knee. The
[comparison and shirt pilot](../docs/knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md#cycle-004)
show the remaining cuff stiffness and collar fold. The shirt pilot stays
outside the selector. To capture both garments from three directions on
all six pinned exports, run
`node studio/athlete_fit_views.mjs outputs/realistic-athlete/fit-views-review-01`
with an unused output directory.

**Left chest** and **Back print** follow the moving shirt. **Zoom to print**
tracks the center of the embedded design. **Unlit shirt** removes scene
lighting from the tee so you can compare the fabric and ink with the median
sRGB swatches. Dimensions describe the standing projection of the full
mockup rectangle, including transparent margins. Open the
[left badge](http://127.0.0.1:8765/studio/exercise_studio.html?athlete=chest&detail=1#air-squat)
or [rear lettering](http://127.0.0.1:8765/studio/exercise_studio.html?athlete=back-print&detail=1&frame=48#air-squat)
at review scale. **Back** returns to the full athlete with normal shading.

The matching four-second Counterbalance review also offers **Preview athlete
at this frame**. It pauses the recording. **Back to recording** returns to
the original ZIP and pose. The [review model](../docs/knowledge/handoffs/ASTRA63-ATHLETE-APPAREL.md)
has separate wrist corrections and owner-reserved prototype artwork. Building
or downloading a workout never adds the outfit. Appearance, movement and
public use await review.

| Selection | Available action | Review limit |
| --- | --- | --- |
| Air squat | Generate Low arm or Counterbalance at 3 or 4 seconds per rep | Synthetic MPFB. Hip and knee appearance and movement review remain open. |
| Farmer’s carry with two dumbbells | Generate a diagnostic at 1.6 or 2 seconds per stride | **Engineering BLOCKED**. In motion, index and middle pads miss both shafts. Hip and knee deformation and gait quality remain unresolved. |
| Standing single-arm dumbbell supinated biceps curl | Open an existing sealed ZIP with its expected SHA-256 | **Generation BLOCKED**. A deep inner elbow pocket and outer bulge remain at peak flexion. |
| High-bar barbell back squat | Read the pending requirements | **PENDING**. No complete motion, builder or preview. |

1. Select an exercise and choose its settings. Wait for the local input check,
   then press **Generate review**. Studio can prepare a missing squat parent.
   If you see **Local inputs NOT VERIFIED** or **Missing build tools**, expand
   **How to restore this build**. Restore the named group and choose **Check again**.
   Your choices stay in place. If only Counterbalance failed, **Use Low arm**
   keeps the rep duration. **Open a ZIP instead** lets you review a sealed delivery
   with its checksum. See [recovery steps](#recover-a-local-build).
   The worker builds a new delivery in an isolated run. A carry needs the prepared
   planted stride and neutral grips described [below](#generate-or-reopen-a-farmers-carry-diagnostic).
   Keep the server running. The counter shows installed base models, comparison poses or camera frames
   for the current stage. Other checks can continue after it reaches its total.
   To reconnect after a refresh or switch, select the same
   exercise and **Return to last run**. You can also open **Recent builds** under the
   exercise list. It keeps the last completed run for each setting in this tab,
   even if a retry fails. Opening a run rechecks the server job and its downloads
   without submitting another build. A server restart expires job IDs.
2. Choose **Side** or **Front** above the recording. Changing cameras keeps the
   current frame, playback speed and 3D orbit. **Left hand** and **Right hand**
   follow the athlete's hand. Drag to orbit or choose **Full body** to reset.
   Use **Play**, the slider or **Previous frame** and **Next frame** to inspect a pose.
   On narrow screens these controls sit between the model and the MP4.
   In portrait view, tap **Fit both** to see the model, frame controls,
   recording and camera choices together. Tap again to return to full width.
   The MP4 link follows the recording camera. Hand close-ups affect only the 3D view.
   On a receiver without WebGL or the local Three.js module the verified recording
   and downloads remain available. Capturing new media requires Chromium and WebGL.
3. Choose **Download review ZIP**. Each squat ZIP contains the selected recording.
   Switch cameras and save again to keep both. The carry ZIP includes both recordings
   and the poster. The squat poster is a separate build download.
4. Choose **Save ZIP checksum** to save the matching `.sha256` file separately.
   To reopen, select the exercise, expand **Reopen a review ZIP**, choose the ZIP
   and load your saved checksum or paste the expected SHA-256. Press **Open package**.
   A checksum supplied alongside an unfamiliar ZIP does not identify its sender.
   Confirm the digest through a trusted channel. The browser checks the archive
   and the exact media and evidence bytes identified by the local receiver.
   It also compares the ZIP's input records with those on this computer.
   **Local match NOT VERIFIED** can mean an older generator was used or a
   source is missing. The ZIP can still play if it passed the archive checks.
   **Checks and file hashes** includes the recorded build input digest.
5. To return to a specific frame, pause there before downloading. In browsers
   that report presented frames, a **Reopen** link appears below the review title.
   Bookmark it or copy the link address. It opens a new tab on the same local
   server and fills in the expected checksum. Select the matching ZIP to restore
   the recording, frame and hand preset. A custom orbit is not saved.
   Keep the original server port if you restart Studio.

### Open a saved squat and carry together

After restarting Studio, open **Open saved reviews** under the exercise list.
Select the ZIPs and their separate `.sha256` files together. You can select
them in any order. Use checksums you saved or verified independently.

| What to reopen | Files to select |
| --- | --- |
| One squat recording | One ZIP and its checksum |
| Both squat cameras | Side and front ZIPs from one build and both checksums |
| Carry, both cameras | One carry ZIP and its checksum |
| Both exercises and all cameras | All three ZIPs and all three checksums |

Press **Check files**. Select a checked exercise to open it. **Switch to**
moves between the two reviews without a new build. If both squat cameras are
present, **Side** and **Front** keep the same frame and hand focus. Each
download still uses the original camera ZIP. If the squat reports differ,
open one camera at a time or choose a pair from the same build.

**Clear files** releases the selection. Refreshing also clears it. A missing
local source can disable generation while a verified package remains playable.
For a single ZIP and a pasted digest use the exercise's **Reopen a review ZIP**.
Curl still requires its own diagnostic receiver.
[Browser evidence and recovery limits](../docs/knowledge/handoffs/ASTRA63-EXERCISE-RECOVERY.md)

To repeat a build after restarting Studio, expand **Save or load build settings**
on either generation form. **Save settings** downloads a small JSON file. Load
it from either form to restore the exercise, arm path when applicable, and
timing. Check the choices and press **Generate review** for a fresh run.
Loading alone starts no work. A stale or edited file that fails validation
leaves the current choices in place. Select the settings again from the
current catalog if a source revision changed.

The settings file is a `fms-exercise-request/1` input. It contains no media,
job ID or approval. **Recipe** under a finished preview still downloads the
original builder's record. Keep the ZIP and its separately saved checksum
to review the exact original bytes. A fresh run can have a different ZIP
hash because the reports include run names and validation times.

### Rebuild and compare

Open a verified review from a local run or a saved ZIP. When its recorded
inputs match this computer and the tools are available, choose **Rebuild and
compare** below the preview. Studio starts a new run with the same settings.
Keep this tab open. Reloading lets you reconnect to the build but loses the
original comparison.

**Identical files** lists the files that match by SHA-256. The comparison
includes the 3D model, each recording available in the original review and
the poster if present. For both squat recordings, open the pair together.
A single front squat ZIP compares only the model and front MP4. **Save
comparison** downloads a JSON record of both sets of hashes, input counts,
settings and review limits. Keep the ZIPs and their checksums separately.
The comparison cannot authorize a build or grant movement or public-use approval.

An older ZIP with different inputs can still play. To make a separate
review with today's inputs, check the settings and use **Generate review**.
For a saved frame link, return to exercise settings and reopen the ZIP
before rebuilding. Curl and high-bar have no rebuild action.

Exercise Studio, the timed viewer and the standalone reader check squat recordings,
geometry, attribution and consumer measurements against the four reviewed exports.
Only recognized earlier builds can omit the frame report. A new renderer or
toolchain can produce different bytes. An unknown study is **NOT VERIFIED** until
its outputs are independently qualified. No download implies technique, anatomical
or public-use approval.

In the [athlete comparison](http://127.0.0.1:8765/studio/?fixture=athlete-appearance),
a failed texture load or first draw keeps the previous model and its download.
If graphics are interrupted during a change, wait for the previous pose to
reappear, then select the new appearance again. Playback resumes if it was
running. A failed evidence recheck removes the affected download.
For browser checks, point `FMS_EVIDENCE_ROOT` at a scratch directory. The
appearance, relaxed hand, recording-only and bodyweight smokes create fresh
subdirectories there. For scripts taking a capture directory, supply an unused
path each time. The direct original and contact build commands also refuse
existing study destinations or camera frame folders. Use **Generate review**
for another timed run and keep earlier evidence in place. See
[graphics recovery, capture safety and first builds](../docs/knowledge/handoffs/ASTRA63-EXERCISE-LIFETIME.md).

The [read-only catalog](http://127.0.0.1:8765/api/exercises) and an
[exact lookup](http://127.0.0.1:8765/api/exercises/air-squat) describe supported
operations. A listed capability does not certify installed dependencies, an existing
output or a movement. The [registry](exercise_variations.py) owns parameter types,
discrete choices, required evidence and review limits. See the
[registry tests](../docs/knowledge/handoffs/ASTRA63-EXERCISE-REGISTRY.md) and
[camera and frame checks](../docs/knowledge/handoffs/ASTRA63-EXERCISE-CAMERAS.md).
The [rebuild handoff](../docs/knowledge/handoffs/ASTRA63-EXERCISE-REBUILDS.md)
records both carry clocks, source notices and compatibility checks.
Read-only [squat input checks](http://127.0.0.1:8765/api/exercises/air-squat/sources)
and [carry input checks](http://127.0.0.1:8765/api/exercises/farmers-carry-two-dumbbells/sources)
report installed source records separately from missing build tools and movement review.
See the [input comparison and refusal tests](../docs/knowledge/handoffs/ASTRA63-EXERCISE-INPUTS.md).

### Recover a local build

Studio names the first input group that failed. A new check may identify another
group. Preserve any incomplete evidence and restore the matching files from a
trusted installation. A portable review contains the delivered files. Generating a
new run also requires the original studies and the tools that produced them.

| Message | What to check |
| --- | --- |
| Synthetic squat motion or source notices | Restore the matching motion and license files from the checkout. Keep their original contents and attribution. |
| Original squat model or planted squat study | Check the original `outputs/bodyweight` and `outputs/bodyweight-contact` studies. A clean first build can generate missing folders. A missing contact model can be recovered from a verified local camera archive with the remaining evidence intact. |
| Counterbalance study | Restore the complete `outputs/bodyweight-counterbalance` study, including the arm path and crossing reports. Low arm uses the planted study directly. |
| Walk, carry athlete, dumbbell, neutral grip studies or planted stride | Restore the [prepared carry inputs](#generate-or-reopen-a-farmers-carry-diagnostic), including their referenced files. Installing Blender alone does not create those studies. |
| Build files, export tools or missing tools | Follow [Windows setup](#windows-commands). Check the server's Python dependencies, Blender installation, MPFB add-on for new squat parents, Node, Three.js, FFmpeg and ffprobe. Restart Studio after changing its environment. |

If a running build stops, match the short run ID on the page to the Studio
server terminal for details. The initial squat build runs the regression suite.
A partially installed optional fixture can fail that step. For example, restoring
the index pad GLB also requires its pinned manifest, measurements and controls.
Restore the complete fixture before retrying. A failed job creates no review.

The tool check looks for the files and programs it names. It cannot certify that
Blender, the video encoders or Chromium will run successfully. Only the worker
and the verified result establish that a build finished.
[Browser checks and limitations](../docs/knowledge/handoffs/ASTRA63-EXERCISE-RECOVERY.md)

### Generate a timed air squat

With the local build dependencies installed, start `python studio/serve.py`,
open the printed address and choose **Build a timed air squat**. Select
**Low arm** or **Counterbalance**, select **3 seconds** or **4 seconds**, then **Build and preview**. A checkout can
start with zero generated outputs. Studio runs regression discovery, reproduces
the original MPFB squat and checks its model, recordings and stills against the
reviewed bytes. It then generates the contact study and, for the counterbalance recipe, the phase-shaped arm study. Parent builds use private
staging directories before their verified files appear under `outputs/`.
Refreshing the page reconnects to the same request while the server is running.
If a contact bundle lacks only its GLB, Studio can restore its exact bytes from
an indexed camera ZIP after checking the surviving evidence. A partial original
directory or a failed gate surfaces a build error and retains the local evidence.

The initial timed build runs native
Blender readback, motion checks and three Chromium recordings. Studio checks the
saved files before reusing a completed build. **Preview speed** affects viewing.
**Arm path** selects the normalized source and Blender parent. **Exported rep duration** changes the timestamps stored in the GLB.

After the build opens, choose a recorded camera and **Download review ZIP**.
The ZIP includes the GLB, parent pose source, timing recipe, license notices,
per-file hashes and the engineering checks for that duration. From the local
Studio library, choose **Open a timed review ZIP**, select the file, then
**Open package**. A receiver with standard Python and the Studio viewer can play the
packaged recording and open its evidence. Interactive 3D also requires the local
Three.js runtime and WebGL 2. To identify the sender's exact revision, paste their
full ZIP SHA-256 under **Match a sender’s SHA-256**. The local reader verifies
the archive in memory. The browser uses the selected file for 3D playback, its
camera recording and the validation and provenance links.

Choose **Descent** in the side recording to see the arm reach at one third of
the rep. Choose **Bottom** to inspect depth. Changing the recorded camera
preserves the frame. Each pose button also parks the interactive model when
3D is available. **Inspect this frame in 3D** lets you orbit an arbitrary
presented frame from the video. New builds show left-side rig measurements at
the four marked poses and include their definitions under **Pose evidence**.

For a closer look at the four-second squat, choose the side recording,
select **Descent**, then select **Next frame** three times. At **1.433 s**
the left knee joint reaches its furthest forward position. Step toward
**Bottom** to inspect the continuing pelvic descent. The 3D scrubber also
steps by recording frame and preserves your orbit. **Recording evidence**
opens the checks carried by this build or ZIP.

To hand off a particular frame on this Studio server, pause the recording,
choose **Download review ZIP**, then use the **Reopen** link beneath the
download. It identifies the exact ZIP and frame. Choose the downloaded file
in the picker. The viewer restores the camera, time and pose after checking
the ZIP fingerprint. Browsers that report presented video frames support
frame links. Earlier timed ZIPs retain their timing evidence.

A browser without WebGL 2 can use the build, recorded playback, evidence and
ZIP controls. Saved timed links can also play their verified recordings when
the local Three.js files are missing. Generating recordings requires a working
Chromium renderer on the build machine.

If a model, camera recording or ZIP is missing or damaged, select its arm path
and duration and choose **Build and preview**. For the current source revision,
Studio can restore the model from an intact camera ZIP. If one camera has lost
both copies, Studio can render that camera and restore the original ZIP when the
recording and archive hashes match. If an encoder produces different bytes, the
error identifies the recording to restore. To create a new review revision,
run the timed build with the same arm path and duration and add `--rebuild`.
**Retry recording** reloads a restored recording on an already open review.
The loopback server checks each timed ZIP against its URL and the open review's
recording and evidence before download.

The command-line reader is `python studio/serve.py --review-zip "path/to/download.zip"`.
Add `--sha256 FULL_DIGEST` to match a supplied fingerprint. The engineering
verdict comes from the recorded build. Movement, appearance and public use await review.

The command-line equivalent of the build button is
`python studio/squat_timed_build.py --seconds 4 --arm-path counterbalance`. Use `--arm-path low-arm` for the original contact study. Add `--rebuild` to repeat the
qualification. Runs and diagnostics are in `work/squat-builds/`. Completed
deliveries are in `outputs/squat-builds/` under their recipe IDs.

After preparing the low-arm contact proof, run `python studio/squat_counterbalance_build.py`
to generate the experimental arm path. In the contact viewer choose **Compare
counterbalance study**. The review contains the animated GLB, synchronized
side comparison and links to validation and provenance. Add `--repeat-export`
to compare a fresh Blender export with the displayed model, motion and recipe.
[Technical evidence and limitations](../docs/knowledge/handoffs/ASTRA-SQUAT-COUNTERBALANCE.md)

For standalone equipment, choose **Dumbbell** in the local library and then
**Prepare and inspect dumbbell**. The Studio can start with no generated
equipment files. The inspection view provides the measured dimensions, nominal
contact markers, source and license, and the verified GLB download.

Validation alone, against the current bundle:

```powershell
python -m unittest discover -s tests -v
node studio/validate_gltf.mjs
python pipeline/validate_squat.py
```

## Add Exercise

This developer workflow prepares a **blocked research candidate**. It has no
approval flags or Studio registration step. Use an exact catalog ID. Names,
aliases and similar techniques are for search only. Here is a local push-up run
with three separate, unused directory names.

~~~powershell
python reference-library/tools/lookup.py --variation push-up
python studio/add_exercise.py prepare candidate-01 push-up
python studio/motion_clip_source_native.py native-01 push-up
python studio/motion_clip_review.py generate review-01 push-up
~~~

Run `python studio/add_exercise.py list` to see registered variation IDs,
source clip names, contact policies, grips and equipment. This selection list
works without loading motion packs. Preparation verifies source availability.

To prepare several registered diagnostic profiles together, run
`python studio/add_exercise.py prepare-batch candidate-batch-01 push-up jumping-jack`.
Use exact variation IDs. The command reports numbered progress on stderr and
writes a JSON manifest to stdout with one result per selection. A failed row
identifies the source or receipt phase. Rerunning the same
command rechecks the current source, rights and normalization before reusing a
byte-identical receipt. If a receipt differs, use a fresh run ID and retain the
earlier receipt. Exit 0 means all recipes were prepared or reused. Exit 1 means
one or more rows failed. Invalid selections exit 2 before preparation.

1. Read the packet and inspect available views before changing motion or contact.
   For a new compatible input, register one exact motion asset and one
   [profile](motion_clips.py) with its variation ID, contact policy and tests.
   After independently reviewing the source and its rights, record the SHA-256
   of the complete asset row serialized with `motion_clips.encoded` as
   `Profile.asset_sha256`. The pack index is pinned separately. Five older
   research assets also have exact row hashes in `RESEARCH_ASSET_HASHES`.
   A research asset without a profile stays ineligible for retargeting.
   Resolve any
   second ID for the same file and clip, including a legacy `file#clip` entry.
   The [shared intake checks](motion_clips.py) pair each supported policy with an
   editorial family, motion family, grip and required surfaces. A different
   support pattern needs separate measurements.
2. `prepare` exits 0 after checking the source and writing
   `outputs/motion-clips/candidate-01/push-up/add-exercise.json`. The recipe
   records the original clip, rig, rights notice, reference evidence and
   normalized motion hashes. The MPFB and review steps are pending. Editing
   the file invalidates it.
3. Both diagnostic commands return **2** on a completed blocked run. Record the
   review ZIP fingerprint printed by the producer. Independently retain the SHA-256
   of `outputs/motion-clips/native-01/push-up/source-native.json` at production.
   Keep both fingerprints outside the run directories. A traceback, missing
   receipt or usage error is a failure. Exit code alone cannot identify success.
4. Substitute those fingerprints below. Never derive the trusted values from a
   package being checked. For the installed examples, use the
   [recorded commands](../docs/knowledge/handoffs/ASTRA63-MOTION-SCALE-20261214.md#cycle-07).

~~~powershell
python studio/add_exercise.py check candidate-01 push-up --review review-01 --sha256 'TRUSTED_ZIP_SHA256' --native native-01 --native-sha256 'TRUSTED_SOURCE_REPORT_SHA256'
~~~

The command replays the selected motion and decoded geometry, rechecks both
archives, and compares the separate original and rotation-control probes with
the same source plan. It writes `assessment.json` beside the recipe or compares
an existing assessment byte for byte. Expect **integrity PASS, exercise BLOCKED**
and exit **2**. The original Blender result, floor contact, source direction,
strain and loop results are separate. Appearance, movement and release stay pending.

After independent review, an explicit run and assessment hash in
[STUDIES](exercise_research_sources.py) can display a historical measurement.
Missing or changed assessments withhold the measurements. Missing source
dependencies leave the reference library searchable. Neither receipt enables
playback or generation. Use the existing direct viewer below for private QA.

### Recheck several reviews together

Run [exercise_review_check.py](exercise_review_check.py) with one argument group
per review. Take each fingerprint from a separate trusted record. For a clip use
the SHA-256 of the completed `assessment.json` printed by `add_exercise.py check`.
It binds both the original Blender result and the diagnostic ZIP. The assessment
replay needs the original checkout, inputs, output folders and encoder.

~~~powershell
python studio/exercise_review_check.py --zip farmers-carry-two-dumbbells outputs/animation-recipes/carry-cycle005-review/review.zip 011f39190f28d1a34ae06ea521ab0a4b043509f94001d5a01c7b5d643b0fa263 --zip standing-single-arm-dumbbell-supinated-biceps-curl $env:FMS_CURL_REVIEW_ZIP $env:FMS_CURL_REVIEW_SHA256
python studio/exercise_review_check.py --assessment push-up candidate-01 'TRUSTED_ASSESSMENT_SHA256'
~~~

Use `--zip air-squat` with either timed camera ZIP and its digest. A diagnostic
clip requires `--assessment`. The generic animation archive command checks the
envelope and cannot establish exercise identity from a caller-supplied label.
The batch reader applies the exercise-specific checks. Its JSON separates
verified records, distinct IDs and blocked records. Two cameras or two clocks
for one variation count as one ID. A failed entry has no engineering verdict.
Exit 1 means at least one entry failed verification. Exit 2 with a complete
report means verified evidence includes a blocked study. Exit 0 covers only
the reported technical checks. None grants approval or enables a builder.

## Add a source clip for internal review

Use a fresh run name each time. The local diagnostics require the qualified
MPFB athlete identified in [motion_clip_rig.py](motion_clip_rig.py), Blender
4.5.11 under `work/toolchain` and the existing Windows preview dependencies.

~~~powershell
python studio/motion_clips.py source-check-01
python studio/motion_clip_build.py source-only-01 jumping-jack --source-only
python studio/motion_clip_build.py source-only-01 push-up --source-only
python studio/motion_clip_source_native.py native-only-01 jumping-jack
python studio/motion_clip_source_native.py native-only-01 push-up
python studio/motion_clip_review.py generate review-01 jumping-jack
python studio/motion_clip_review.py generate review-01 push-up
python studio/motion_clip_review.py verify review-01 jumping-jack --sha256 'TRUSTED_ZIP_SHA256'
~~~

Replace the final argument with the saved ZIP fingerprint from the original run.
The inventory writes `outputs/motion-clips/source-check-01/inventory.json`.
Exit 2 identifies the blocked duplicate-target animation in the base pack.
The inventory binds every matched asset row, the pack index and the
variation-owned reference records. A conflicting registry, publisher,
inspection claim or tracked media identity fails before normalization.
Reference hashes describe research provenance only. Use the exact lookup
packet to verify local media availability separately.
Use `--source-only` to inspect a selected action without loading an athlete or
running the consumers. Read `source.json` for the original clock, joint mapping,
phase ordering, contact windows, displacement and support failures. The raw
24 Hz motion and 192 Hz bake keep the same poses at all original keys.
The 384 Hz audit includes the midpoints. Exit 2 keeps the source diagnostic.
The other commands write or check `outputs/motion-clips/review-01/<variation>/`.
They return **2** after verifying a blocked diagnostic. A traceback is a failed
run. Use the browser receipt's `route` on the local server for single-play review.
The main archive includes the source pack, MPFB input, notices, normalized
motion, GLB, MP4, 320 px screenshots and reports. Keep the paired
`captures.zip` containing the 960 px stills, all frame PNGs and the separate
`preview-320.mp4`. Both widths render directly in Chromium. The receiver
re-encodes both recordings and checks their decoded frames. The ZIP digest
is inside the main recipe. The dedicated verify command checks both files
and the loose recipe. Exact local recheck also needs the original inputs,
tools, screenshots, frame PNGs and sampled vertex buffers on disk.

The optional source-native commands use a fresh source-only run. Compare
`original.status` and `rotation_control.status` in `source-native.json`.
Blender opens the exact selected action and a separate copy with extra
rotation keys. Both use the same original skin and pose plan. Exit 2
means diagnostic evidence was recorded. Inspect the statuses even when
the control passes. Neither copy can authorize an exercise.

Keep the v2 report beside its original and control GLBs, expected poses,
`original-evaluated.f32`, `rotation-control-evaluated.f32` and
`component-linear.f32`. Supply the independently recorded report SHA-256
to `add_exercise.py check`. It replays the measured skin and joint errors
and checks the interpolation prediction against the pinned source. A closer
prediction explains a possible failure mode. The 10 µm comparison against
the authored action still decides source parity. Preserve old reports in
their original runs. [Two-clip readback](../docs/knowledge/handoffs/ASTRA63-MOTION-SCALE-20261214.md#cycle-08)

### Diagnose a subframe discrepancy

For either registered clip, start with a local diagnostic and its recorded
**GLB** digest. The following checks use separate fresh directories. Keep the
stock result for assessment. The curve command saves a private Blender action
whose imported rotation curves follow the source arc, then reopens it. Use
the SHA-256 of its `source-curve.json` together with the diagnostic GLB digest
for dense comparison. The event check only needs the diagnostic.

~~~powershell
python studio/motion_clip_source_curve.py curve-01 jumping-jack --support-clock
python studio/motion_clip_dense.py dense-01 jumping-jack --review review-01 --glb-sha256 'GLB_SHA256' --curve curve-01 --curve-sha256 'CURVE_REPORT_SHA256'
python studio/motion_clip_events.py events-01 jumping-jack --review review-01 --glb-sha256 'GLB_SHA256'
~~~

Allow several GB per clip for raw coordinate buffers. Inspect `stock` and
`reopened` separately in the curve report. In `dense.json`, the source
`native_cpu` measurement refers to the reopened action. Its `reopened.f32`
is in the curve folder. The `stock_cpu` and `stock_browser` measurements
retain the original failure. The MPFB measurements refer to a fresh native
import of the export. Both 320 and 960 px runs seek the full comparison
clock. The peak renders supplement the normal camera checks.

`support-events.json` reports both signed floor boundaries and extra probes
between crossings. Probes are evidence of sampled discrepancies. They cannot
prove continuous contact. All three commands return 2 on completed
diagnostics. Read the individual verdicts and keep approvals blocked.
[Measured results and input hashes](../docs/knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-3--source-playback)

### Open the source in Blender at fractional times

Use the [cycle 9 scenes](../docs/knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-9--source-playback-at-key-boundaries) for inspection. Each opens at frame 0. One second is 192 frames. Play the timeline or seek to `seconds × 192`. Importing the playback GLB into a 24 fps scene can lose motion within a small fraction of a frame. The original source remains independently assessed.

To rebuild, start with the full `--support-clock` curve run above. Supply fresh run names and the SHA-256 of each preceding report. Substitute `push-up` throughout for the other source.

~~~powershell
python studio/motion_clip_playback.py playback-01 jumping-jack --curve curve-01 --curve-sha256 'CURVE_REPORT_SHA256'
python studio/motion_clip_scene.py scene-01 jumping-jack --playback playback-01 --sha256 'PLAYBACK_JSON_SHA256'
~~~

The first command writes `playback.glb` and `playback.json`. In Studio's loopback server open `/studio/motion_clip_view.html?run=playback-01&variation=jumping-jack&playback=1&sha256=PLAYBACK_GLB_SHA256` using the **GLB** hash. The copy is labeled separately and excluded from source and MPFB assessment. In the report, `ordinary` is Blender at 24 fps, `native` is Blender at 192 fps, `original` is the untouched CPU decode and `copy` is the derivative CPU decode. Inspect the separate patch-state disagreements as well as the skin and joint distances.

The second command writes `playback.blend` and `scene.json` under the scene run's variation folder. A successful reopen reproduces the native coordinate digest over all queries. Both commands return **2** on completed diagnostics. Both exercises remain blocked.

### Compare rolling support

The optional `--rolling-fit` diagnostic requires the exact wrist, shoulder and
surface controls. Its horizontal fit regressed within-contact excursion.
Leave it disabled for ordinary comparisons. Original media and calibration
inputs stay unchanged. Use fresh output names.

~~~powershell
python studio/motion_clip_review.py generate rolling-01 jumping-jack --wrist-fit thumb09 --shoulder-fit c1-shoulder-01 --surface-fit c2-surface-02 --rolling-fit
python studio/motion_clip_excursion.py range-01 jumping-jack --review rolling-01 --glb-sha256 'GLB_SHA256'
~~~

Both commands return 2 for completed diagnostics. In `excursion.json`,
`entry` starts at the first in-band sample of that vertex and `diameter`
uses any two samples of the same uninterrupted contact. `translation_bound`
uses the relative displacement of two vertices over their common interval.
It applies only while the shapes, orientations and active sets stay fixed.
Check both rigs, the earlier `supports` and `patch_slip` gates, and the
fractional event probes. Neither video rate nor one passing trace establishes
continuous support. [Observed conflict](../docs/knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-4--two-flight-landing)

### Inspect the diagnostic

The isolated viewer switches between **Show source** and **Show MPFB** at the
same time, view and width. Use the wrist and foot close-ups to check limitations
that a patch minimum can hide. A planted derivative has separate
`direction_error` against the original and `solved_direction_error` against the
recorded constrained targets. A failure against the original remains visible.
The `rolling-sole` policy uses bilateral contact and flight measured on the
source. The `stationary-palm-toe` policy uses separate palm and toe anchors.
Both record toe motion and floor heights by region. Only the unloaded profile
aims individual finger rays. Inspect `finger_ray_error` at the regular 192 Hz
keys and `midpoint_finger_ray_error` separately, including any extra landing key.

In `geometry.json` (`fms-clip-geometry/4`), compare `supports` on the 384 Hz
grid, `holdouts` on both sides of selected intervals and `patch_slip` at
3,072 Hz. Divide `entered_at` and `peaked_at` by `rate_hz` to locate the
worst in-band vertex in seconds. The dense trace samples support vertices
only. In both `source.json` under `evidence` and the target report,
`patch_slip.gaps_m` records signed patch minima. The inclusive tick ranges
in `patch_slip.phases` distinguish floor, penetration, split contact and
clearance. A passage through the 1 mm band alone cannot establish a
landing. Full-skin penetration, incidental contact, stationary projected
triangle areas and strain use the regular and holdout samples. The
original source has floor and pose evidence only. Skin strain is measured
on MPFB. The side-view pelvis residual uses different rig landmarks.
The source and MPFB plans add matching views around measured phase changes.
Verification rebuilds the motion and all geometry evidence in temporary output
and re-encodes the retained frames with the same FFmpeg build. Keep the trusted
ZIP digest separately. Use the producing checkout for historic receipts.

### Reproduce the experimental wrist fit

Use new run names on the qualified local toolchain. The two baseline
commands each exit 2 after writing the unmodified-skin diagnostic.
The offline fit takes both controls and produces one immutable weight field.
It checks the exact resulting bytes. A different numerical result is a failed
reproduction. Keep the failed output and investigate the toolchain.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
python studio/motion_clip_build.py wrist-base jumping-jack
python studio/motion_clip_build.py wrist-base push-up
python studio/motion_clip_wrist_fit.py wrist-base wrist-calibration
python studio/motion_clip_review.py generate wrist-review jumping-jack --wrist-fit wrist-calibration
python studio/motion_clip_review.py generate wrist-review push-up --wrist-fit wrist-calibration
~~~

Both reviews stay **BLOCKED**. The fit is optional and confined to those
two exact control animations. Each review packages `wrist-fit.json` and
checks it on replay. Use the usual `verify` and `add_exercise.py check`
commands without the fit option. Compare loaded folds and full-hand strain
even when the wrist boundary passes. Never transfer this calibration to the
original athlete, clothing, carry or curl.

### Qualify another input

1. Retrieve the exact [reference packet](../reference-library/integration-guide.md#targeted-lookup).
   Inspect available views and record conflicts and missing evidence. Never infer
   the movement or contacts from the animation name.
2. Match the exact file and clip in the [asset library](../assets/ASSET_LIBRARY.json).
   Verify the source, license bytes and skeleton. For an already supported family,
   add one profile in [motion_clips.py](motion_clips.py) with the reference ID,
   source asset, contact policy and tested corrections. Add both positive and
   rejection tests. A new support pattern needs its own measurement policy.
3. Run the commands above with the new ID. Inspect source and decoded trajectories,
   per-side contacts, wrist and body deformation, repeat boundaries, both consumer
   reports and actual frames. Retain failed controls. Only a separate qualification
   decision can add a Studio adapter. Movement, appearance and release require
   independent human review. [Measured limits](../docs/knowledge/handoffs/ASTRA63-MOTION-SCALE-20261214.md).

## Files and gates

All generated files are in `outputs/bodyweight/` (gitignored). Main files:
`squat-technical.glb`, `squat-technical.mp4`, `squat-technical.png`,
`validation.json`, `provenance.json`, `strict-motion.json`, `viewer-parity.json`,
`preview.json`, `media.json`, `squat-technical.glb.qa.json`,
`squat-technical.glb.gltf.json`, and `squat-technical.sheet.png`.
Front/side MP4s, decoded contact strips, bottom-pose images and logs accompany them.

The build marks validation BUILDING before doing work, fails on missing animation
or required checks/reports, and binds reports to the final GLB hash. The selected
gate requires every expected QA result, whole-interval foot drift <=20 mm, root
closure <=5 mm, joint loop error <=2 degrees, and sampled skin-floor penetration
<=5 mm. Browser FK is compared against Python FK. MP4 timing and decoded image
parity are checked. `technical_pass` never changes `public_ready`,
`movement_approved` or `appearance_approved` from false.

The preview frames come directly from the final GLB in the local viewer. This
deliberately uses one render recipe for video and interactive playback; it does
not claim pixel parity with Blender Cycles. The stock character's macro shape
keys are applied at export; a bogus morph animation is disabled for this fixture.
Standing soles receive one automatically measured constant vertical offset.
There is no per-frame floor clamp, manual keyframe correction or foot IK.

## Provenance and boundaries

- Existing repository was clean at OpenGym3D commit
  `ea3a60130fdcfb3c4771e44d09f84ebab4ee9bae`; existing origin is
  `https://github.com/Forged-Sent/ForgedMotionStudio.git`.
- Original README is retained as `docs/UPSTREAM_README.md`; root MIT LICENSE
  remains intact. Upstream deploy workflow is preserved as `.yml.disabled` so
  this local milestone does not trigger private checkout or publication.
  The upstream spike renderer is manual-only for the same reason.
- Blender 4.5.11 and MPFB 2.0.16 archives are hash checked by setup.py. Local
  extension and Blender user files live under work/. Three.js stays at 0.170.0.
- Full notices and asset terms are in `studio/licenses/` and copied into outputs.
  Synthetic provenance survives normalized JSON, export recipe and output hashes.
- No edits were made to ForgedAndSentFitness. Weighted variants, authoring UI,
  workout composition, cloud, Flutter and publication are outside this slice.

## Separate Heatsy probe

The historical `studio/probe_heatsy.py` tested the unmodified model from commit
`6cf6a0ae7c63bcffca1137ddcec14a31b7254a6d` in the same Blender. It is not part of
the normal build. Its original failure report and notices remain in outputs/heatsy-probe.
The source checkout is under work/heatsy.

The subsequent static compatibility milestone is reproduced with
`python studio/heatsy_build.py`. It uses a version/hash-checked process-local
importer patch and verifies values, topology, scale and effective skinning.
Its outputs are isolated in `outputs/heatsy-probe/compatibility/`.
The static comparison is at http://127.0.0.1:8765/studio/heatsy/ when the local
HTTP server is running. See [HEATSY_COMPATIBILITY_REVIEW.md](../docs/HEATSY_COMPATIBILITY_REVIEW.md)
for exact commands, representation changes, evidence and limitations.
This does not establish animated deformation or retargeting compatibility.

## First animated Heatsy diagnostic

The historical diagnostic is retained in `outputs/heatsy-squat/`, with result
`BLOCKED_DEFORMATION`: technical preservation/playback checks passed, but
upper-body stretching was unacceptable. Its prior-revision report is retained as
[HEATSY_SQUAT_REVIEW.md](../docs/HEATSY_SQUAT_REVIEW.md). Current reproduction
commands and the viewer now target the Milestone 3 bundle described below.

## Milestone 3: animated Heatsy bodyweight

Milestone 3 extends the existing animated diagnostic and comparison viewer.
Run `python studio/heatsy_squat_build.py`; current outputs now go separately to
`outputs/heatsy-bodyweight/`, with the historical `outputs/heatsy-squat/` retained.
The viewer remains http://127.0.0.1:8765/studio/heatsy-squat/ . It now synchronizes
the actual keyed motion intervals and adds a 320-pixel Quick Peek mode.
The result is **PARTIAL**, with expected exit code 2 for the documented deformation
obstacle. See [HEATSY_BODYWEIGHT_REVIEW.md](../docs/HEATSY_BODYWEIGHT_REVIEW.md)
for Blender/browser parity, sole measurements, visual limitations and all outputs.

## Autonomous deformation repair

The subsequent autonomous deformation repair is isolated in `outputs/heatsy-repair/`.
Run `python studio/heatsy_repair_build.py` (expected exit 2 while compression and
the documented native Blender precision-gate failure remain).
View `/studio/heatsy-squat/?repair=final` or add `&compare=before` for the preserved
broken Heatsy comparison. See [HEATSY_DEFORMATION_REPAIR.md](../docs/HEATSY_DEFORMATION_REPAIR.md)
for the explicit weight derivative, controlled diagnostics, before/after evidence,
renderer profiling and remaining limitations. Earlier output bundles are retained.

## Generate or reopen a farmer’s carry diagnostic

Run `python studio/serve.py --port 8785` and open
`http://127.0.0.1:8785/studio/animation_authoring.html`. Choose the two-dumbbell
variation and a 1.6- or 2-second stride, then select **Generate review**. The result
shows the decoded sole support, wrist mounts, grip and skin-deformation verdicts.
Use the frame slider or video controls to inspect synchronized 3D in the front or
side camera. **Download verified ZIP** saves the GLB, recordings, poster, recipe,
measurements and notices. **Open a review ZIP** verifies and plays its own members.

The builder uses the prepared planted stride, both pinned MPFB neutral grip
sources, the vendored Mesh2Motion Walk clip, Blender, Node, Chromium and FFmpeg.
The duration changes the exported frame clock. The stride keeps its measured
foot path and now carries the palm, thumb, ring and little-finger patches on
each wrist-mounted shaft. Run the same build from the terminal with a fresh run
name using `python studio/athlete_carry_loaded.py carry-repro --seconds 1.6 --generate`.
Exit 2 with a sealed recipe records blocked engineering gates. The index and
middle fingers still miss each shaft and the lower-body skin fails its strain
limits. Appearance and movement reviews are pending.
[Measured comparisons and commands](../docs/knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-010.md)

## Reopen a sealed right-arm curl diagnostic

From the Studio evidence library, choose **Open a curl diagnostic**, select the
sealed ZIP and enter its SHA-256 from the handoff. To open the same ZIP in a
dedicated read-only session, run the following and open the printed address.

```powershell
python studio/serve.py --curl-review-zip "path/to/review.zip" --sha256 "SHA-256 from the handoff"
```

The read-only session uses the verified ZIP, the viewer and the installed Three.js
modules. Studio synchronizes the GLB with the fixed-camera MP4 and exposes the
manifest, recipe and measurements. For archives with a measured elbow fold
failure, **Inspect nearest recorded frame** seeks both views and selects the 3D
elbow camera. **Download verified ZIP** saves the exact reviewed bytes.

The latest diagnostic passes sampled six-region grip and equipment clearance.
Peak elbow appearance blocks curl generation. Human movement, anatomy and
rights review remain pending. [Exact archive and independent checks](../docs/knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#independent-final-review--december-11-2026)

The receiver checks the complete authored time grid, pad witnesses and shared
faces, model and motion, consumer reports, camera and recording against the
[pinned studies](curl_review.py). A new outer checksum alone cannot extend that
set. Before adding a study, independently decode the exported GLB and compare
all named patches and clearances, replay native and Chromium probes and compare
the sealed frame sequence and MP4. Keep prior packages, record the source hashes
and run the genuine and reissued ZIP controls. Retain the generation veto until
the separate review gates change.

## Input needed after technical review

Supply a controlled full-body squat capture or existing skeletal motion with a
written grant covering footage, performer consent, processing/derivatives and
redistribution of resulting motion, animated GLB and rendered previews (including
commercial reuse if intended). Prefer a clean side view with feet and hands
visible through standing, descent, bottom, ascent and return; a matching front
view helps evaluate knee tracking. A named movement/anatomy reviewer and an
appearance reference are also needed. The next smallest task is one reviewed
bodyweight capture through this same pipeline, with no weighted variation work.

## Planted and crossing diagnostics

The motion review retarget command accepts `--planted-fit` for the pinned Pushup parent and `--crossings-only` for Jumping Jacks. The latter excludes the experimental horizontal adjustment. Both are opt-in. Use a fresh run name and keep the source, fit and inventory hashes. The [recorded commands and evidence](../docs/knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-5--planted-repeat) include a slower comparison of the join, expanded off-grid playback, the isolated forearm test and rejected variants. Diagnostic exit 2 remains PARTIAL. Neither exercise is approved.

### Screen the bundled actions

Run `python studio/motion_clip_screen.py screen-01 --inventory fresh-registry --inventory-sha256 $digest` using a fresh output name and the SHA-256 from your checked inventory. In `screen.json`, inspect exclusions for both policies. A null exclusion means the action still needs exact reference, contact and rights review. The report does not register exercises. It retains below-floor ticks and the invalid action separately.

The optional `--elbow-fit` run ID refers to a frozen weight experiment on the two contact derivatives. **Rejected for general use.** Compare the parent and output using `motion_clip_intersections.py` even when area improves. Use `motion_clip_holdout.py` for unregistered skin stress tests only. [Commands, required parents and measured failures](../docs/knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-6--third-source-screen-and-elbow-transfer)

The [second fit](motion_clip_crease.py) uses Pushup, Jumping Jacks and Sprint. Keep Sprint separate from held-out Swim_Fwd. The [limits report](motion_clip_crease_limits.py) identifies short welded edges where changing only the two endpoints would break a passing neighbor or leave the edge compressed. Use the same frozen contact parents and a fresh run directory for every new report. Both exercises remain **BLOCKED**. [Cycle 7 commands and results](../docs/knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-7--elbow-clearance-across-motions)

The optional [pose corrective](motion_clip_corrective.py) builds a version 3 elbow fit from the second fit. Use its run ID with `--elbow-fit`. The [export reader](motion_clip_shapes.py) reconstructs the sparse position and normal targets, checks the motion controls and reads the weight channel back for geometry tests. Use [the driver check](motion_clip_driver.py) to assess sampling error separately. Swim_Idle is a held-out deformation control only. Keep this fit out of defaults. [Cycle 8 commands and evidence](../docs/knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-8--pose-driven-elbow-correction)

import {savedChecksum} from './exercise_recording.js';
import {sha256} from './review/packet.js';

// A selection can contain a squat (one or both cameras) and a carry.
// Match the actual bytes before sending anything to the loopback receiver.
// Neither file order nor a browser's renamed download identifies a ZIP.
export async function matchDownloads(files, variations) {
  const zips = files.filter(file => /\.zip$/i.test(file.name));
  const pins = files.filter(file => /\.sha256$/i.test(file.name));
  if (!zips.length || zips.length > 3 || pins.length !== zips.length ||
      files.length !== zips.length + pins.length)
    throw Error('Select each ZIP with its .sha256 file. Choose up to three pairs.');
  const expected = new Map(), slots = new Set();
  for (const file of pins) {
    if (!file.size || file.size > 256) throw Error('Choose saved Studio checksums.');
    const pin = savedChecksum(await file.text(),variations);
    const slot = pin.row.variation_id + '/' + pin.camera;
    if (expected.has(pin.sha) || slots.has(slot))
      throw Error('Choose one carry and at most one squat per camera.');
    slots.add(slot);
    expected.set(pin.sha,pin);
  }
  const matches = [];
  for (const file of zips) {
    if (!file.size || file.size > 32 * 1024 * 1024) throw Error('Choose ZIPs up to 32 MiB each.');
    const sha = await sha256(await file.arrayBuffer());
    const pin = expected.get(sha);
    if (!pin) throw Error('Each ZIP needs its own matching checksum. Check the selected files.');
    matches.push({...pin,file});
    expected.delete(sha);
  }
  return matches;
}

// Only verified portable responses may enter this list. Reuse the player's
// existing two-camera delivery, without fabricating a builder job or URL.
export function groupDownloads(checked, variations) {
  const groups = [];
  for (const row of variations) {
    const entries = checked.filter(item => item.row === row);
    if (!entries.length) continue;
    if (row.action !== 'generate' || entries.some(({camera,sha,review}) =>
        review.variation_id !== row.variation_id || review.camera !== camera ||
        review.archive_sha256 !== sha || (row.camera_archives === 'separate' && 'alternate' in review)))
      throw Error('The ZIP differs from the exercise or camera on its checksum.');
    if (entries.length === 1) {
      groups.push(entries[0]);
      continue;
    }
    const side = entries.find(item => item.camera === 'side');
    const front = entries.find(item => item.camera === 'front');
    const a = side?.review, b = front?.review;
    if (row.camera_archives !== 'separate' || entries.length !== 2 || !a || !b ||
        !/^[a-f0-9]{64}$/.test(a.shared_files_sha256) || a.shared_files_sha256 !== b.shared_files_sha256 ||
        a.archive_sha256 === b.archive_sha256 || a.members.video.sha256 === b.members.video.sha256 ||
        Object.keys(row.parameters).some(key => a.parameters[key] !== b.parameters[key]) ||
        ['glb','recipe','provenance','evidence'].some(key => !a.members[key]?.sha256 ||
          a.members[key].sha256 !== b.members[key]?.sha256))
      throw Error('The squat recordings have different evidence. Choose both cameras from one build or open just one ZIP.');
    const alternate = {camera:'front',archive_sha256:b.archive_sha256,video:b.members.video};
    groups.push({row,review:{...a,alternate},file:side.file,alternate:front.file});
  }
  return groups;
}

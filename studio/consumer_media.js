// The plan comes from the trusted offline reader. Never take offsets or a
// verdict from a user-selected ZIP, or borrow another setup's display name.
async function sha256(bytes) {
  const hash = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(hash), n => n.toString(16).padStart(2, '0')).join('');
}

export async function checkedFilm(file, {film, members, review}, movementId, equipment) {
  const {binding, bundle, presentation, request} = film;
  if (binding.movementId !== movementId || binding.equipment !== equipment ||
      binding.mapping !== 'candidate' || binding.variation_id !== request.variation_id ||
      film.status !== 'TECHNICAL_PREVIEW' || film.public_ready !== false ||
      review.technical !== 'PASS' || review.movement !== 'unapproved' ||
      review.anatomy !== 'unapproved' || review.redistribution !== 'unreviewed' ||
      !['public_ready', 'movement_approved', 'appearance_approved', 'anatomy_approved',
        'safety_approved', 'artwork_approved', 'redistribution_approved'].every(key => review[key] === false))
    throw Error('This workout selection is unavailable for private preview.');
  if (![25,30].includes(presentation.fps) || presentation.codec !== 'h264' ||
      presentation.frames !== presentation.fps * request.parameters.duration_s ||
      presentation.duration_s !== request.parameters.duration_s || presentation.loop_policy !== 'play_once')
    throw Error('Unexpected recording clock.');
  if (file.size !== bundle.bytes || file.size > 32 * 1024 * 1024) throw Error('ZIP size differs.');
  // Snapshot exactly once. Playback must use the bytes that passed both checks.
  const bytes = await file.arrayBuffer();
  if (await sha256(bytes) !== bundle.sha256) throw Error('Choose the original, unchanged ZIP.');
  const media = {};
  let manifest = false;
  for (const {role, start, bytes:length, sha256:expected, mime} of members) {
    const part = new Uint8Array(bytes, start, length);
    if (await sha256(part) !== expected) throw Error('A file differs from the catalog.');
    if (role === 'manifest') manifest = expected === film.manifest_sha256;
    if (role === 'video' || role === 'poster') {
      if (media[role] || mime !== (role === 'video' ? 'video/mp4' : 'image/png'))
        throw Error('Unexpected media type.');
      media[role] = new Blob([part], {type:mime});
    }
  }
  if (!manifest || !media.video || !media.poster) throw Error('Incomplete preview.');
  return media;
}

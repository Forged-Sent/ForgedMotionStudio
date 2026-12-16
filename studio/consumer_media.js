// The plan comes from the trusted offline reader. Never take offsets or a
// verdict from a user-selected ZIP, or borrow another setup's display name.
async function sha256(bytes) {
  const hash = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(hash), n => n.toString(16).padStart(2, '0')).join('');
}

// Cancel the browser read itself on replacement. The non-browser reader
// (including the source checks in Node) can still use a plain Blob.
async function snapshot(file, signal) {
  if (!signal || typeof FileReader === 'undefined') return file.arrayBuffer();
  const reader = new FileReader();
  const stop = () => reader.abort();
  signal.addEventListener('abort', stop, {once:true});
  try {
    return await new Promise((resolve, reject) => {
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(Error('Could not read the ZIP. Choose it again.'));
      reader.onabort = () => reject(signal.reason);
      reader.readAsArrayBuffer(file);
    });
  } finally {
    signal.removeEventListener('abort', stop);
  }
}

export async function checkedFilm(file, {film, members, review}, movementId, equipment, signal) {
  signal?.throwIfAborted();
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
      !Number.isInteger(presentation.poster_frame) || presentation.poster_frame < 0 ||
      presentation.poster_frame >= presentation.frames ||
      presentation.duration_s !== request.parameters.duration_s || presentation.loop_policy !== 'play_once')
    throw Error('Unexpected recording clock.');
  if (file.size !== bundle.bytes || file.size > 32 * 1024 * 1024) throw Error('ZIP size differs.');
  // Snapshot exactly once. Playback must use the bytes that passed both checks.
  const bytes = await snapshot(file, signal);
  signal?.throwIfAborted();
  const fingerprint = await sha256(bytes);
  // Web Crypto cannot interrupt a digest already in flight. Never start
  // the next member or create media for a superseded selection.
  signal?.throwIfAborted();
  if (fingerprint !== bundle.sha256) throw Error('Choose the original, unchanged ZIP.');
  const media = {};
  let manifest = false;
  for (const {role, start, bytes:length, sha256:expected, mime} of members) {
    const part = new Uint8Array(bytes, start, length);
    const actual = await sha256(part);
    signal?.throwIfAborted();
    if (actual !== expected) throw Error('A file differs from the catalog.');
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

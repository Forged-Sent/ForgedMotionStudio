import {sha256} from './review/packet.js';
import {readReviewPoint} from './squat_pose_review.js';

const types = {'squat-technical.glb': 'model/gltf-binary', 'front.mp4': 'video/mp4',
  'side.mp4': 'video/mp4', 'validation.json': 'application/json', 'provenance.json': 'application/json',
  'timeline.json': 'application/json', 'media.json': 'application/json'};

async function openFile(file, expected, point) {
  if (!file?.size || file.size > 32 * 1024 * 1024) throw Error('Choose a nonempty ZIP up to 32 MiB.');
  const headers = {'Content-Type': 'application/zip'};
  if (expected) headers['X-Review-SHA256'] = expected;
  const response = await fetch('/api/open-review', {method: 'POST', headers, body: file});
  if (!response.headers.get('content-type')?.includes('application/json')) {
    throw Error('Start python studio/serve.py and open its local address.');
  }
  const review = await response.json();
  if (!response.ok) throw Error(review.error || 'The local reader could not verify this package.');
  const checksum = await sha256(await file.arrayBuffer());
  if (review.session.archive_sha256 !== checksum || (expected && expected !== checksum)) {
    throw Error('ZIP fingerprint differs from the selected revision.');
  }
  if (point && point.frame >= review.manifest.identity.duration_s * 30) {
    throw Error('Saved frame lies outside this recording. Open the ZIP from the library to review it from standing.');
  }
  const names = ['squat-technical.glb', review.manifest.presentation.preview, 'validation.json', 'provenance.json', 'timeline.json', 'media.json'];
  const blobs = {};
  for (const name of names) {
    const member = review.members[name];
    if (!Object.hasOwn(types, name) || !Number.isSafeInteger(member?.start) || member.start < 0 ||
        !Number.isSafeInteger(member.bytes) || member.bytes <= 0 || member.start + member.bytes > file.size) {
      throw Error('Invalid stored member: ' + name);
    }
    const blob = file.slice(member.start, member.start + member.bytes, types[name]);
    if (await sha256(await blob.arrayBuffer()) !== member.sha256) throw Error('Member fingerprint differs: ' + name);
    blobs[name] = blob;
  }
  const urls = Object.fromEntries(names.map(name => [name, URL.createObjectURL(blobs[name])]));
  window.addEventListener('pagehide', event => {
    if (!event.persisted) Object.values(urls).forEach(url => URL.revokeObjectURL(url));
  });
  return {...review, urls, frame:point?.frame};
}

export function chooseReview() {
  const form = document.querySelector('#open-review');
  const layout = document.querySelector('.layout');
  const feedback = document.querySelector('#review-feedback');
  layout.hidden = true;
  form.hidden = false;
  // A second bookmark can point at this same document with another ZIP/frame.
  // Re-enter the picker so the previous archive cannot stand in for it.
  window.addEventListener('hashchange', () => location.reload());
  let point;
  try {
    point = readReviewPoint(location.hash);
  } catch (error) {
    feedback.textContent = error.message;
    form.querySelector('button').disabled = true;
    document.querySelector('#new-zip-review').hidden = false;
    throw error;
  }
  if (point) {
    const hash = form.querySelector('#review-hash');
    hash.value = point.zip;
    hash.readOnly = true;
    form.querySelector('details').open = true;
    document.querySelector('#new-zip-review').hidden = false;
    feedback.textContent = `Select the downloaded ZIP to reopen frame ${point.frame + 1} at ${(point.frame / 30).toFixed(3)} s.`;
  }
  return new Promise(resolve => {
    form.onsubmit = async event => {
      event.preventDefault();
      const source = form.querySelector('#review-file');
      const hash = form.querySelector('#review-hash');
      const submit = form.querySelector('button');
      source.disabled = hash.disabled = submit.disabled = true;
      feedback.textContent = 'Checking the selected package…';
      try {
        const review = await openFile(source.files[0], point?.zip ?? hash.value.trim().toLowerCase(), point);
        form.hidden = true;
        layout.hidden = false;
        resolve(review);
      } catch (error) {
        feedback.textContent = 'Could not open package. ' + error.message;
      } finally {
        source.disabled = hash.disabled = submit.disabled = false;
      }
    };
  });
}

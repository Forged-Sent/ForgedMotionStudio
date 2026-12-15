import {examples, outputPaths, viewerDependencies} from './catalog.js';
import {checkReport, fingerprintManifest, makePacket} from './packet.js';

const $ = selector => document.querySelector(selector);
const local = path => new URL('../../' + path, import.meta.url);
const read = path => fetch(local(path), {cache: 'no-store'});
const element = (tag, text) => Object.assign(document.createElement(tag), {textContent: text});
const params = new URLSearchParams(location.search);
const selected = params.get('item') ?? examples[0].id;
const picker = $('#picker');
const dialog = $('dialog');
const dialogBody = $('#dialog-body');
const linkTo = id => '?item=' + encodeURIComponent(id);

function choose() {
  for (const kind of ['Exercise', 'Equipment']) {
    const label = kind === 'Exercise' ? 'Exercise proofs' : 'Equipment';
    $('#choices').append(element('h2', label));
    const group = document.createElement('optgroup');
    group.label = label;
    for (const item of examples.filter(item => item.kind === kind)) {
      const link = element('a', item.name);
      link.href = linkTo(item.id);
      if (item.id === selected) link.setAttribute('aria-current', 'page');
      $('#choices').append(link);
      group.append(new Option(item.name, item.id));
    }
    picker.append(group);
  }
  picker.value = selected;
  picker.onchange = () => location.assign(linkTo(picker.value));
}

function openDialog(title, content) {
  $('#dialog-title').textContent = title;
  dialogBody.replaceChildren(content);
  dialog.showModal();
}
dialog.addEventListener('close', () => {
  const video = dialogBody.querySelector('video');
  if (video) {
    video.pause();
    video.removeAttribute('src');
    video.load();
  }
  dialogBody.replaceChildren();
});

function note(label, path, summary) {
  const button = element('button', label);
  button.onclick = async () => {
    const content = document.createElement('div');
    const source = document.createElement('details');
    const pre = element('pre', 'Opening local notes…');
    source.append(element('summary', 'Complete source note'), element('code', path), pre);
    content.append(element('p', summary), source);
    openDialog(label, content);
    try {
      const response = await read(path);
      if (!response.ok) throw Error();
      // Keep research links and image embeds inert. Only the tracked text is needed.
      pre.textContent = await response.text();
    } catch { pre.textContent = 'Notes unavailable locally. Expected ' + path; }
  };
  $('#notes').append(button);
}

function action(label, href, callback) {
  const control = element(href ? 'a' : 'button', label);
  control.className = 'action';
  if (!$('#actions').childElementCount) control.classList.add('primary');
  if (href) control.href = local(href);
  else control.onclick = callback;
  $('#actions').append(control);
  return control;
}

function dumbbellInspection() {
  const status = $('#hint');
  status.setAttribute('role', 'status');
  const button = action('Prepare and inspect dumbbell', null, async () => {
    button.disabled = true;
    button.textContent = 'Preparing dumbbell…';
    status.textContent = 'Preparing the fixed dumbbell and checking its geometry and MIT notice…';
    try {
      const response = await fetch('/api/equipment/dumbbell', {method: 'POST'});
      if (!response.headers.get('content-type')?.includes('application/json'))
        throw Error('Start the local authoring server with python studio/serve.py and try again.');
      const result = await response.json();
      if (!response.ok) throw Error(result.error || 'The local equipment build failed.');
      if (![result.id, result.manifest_sha256].every(value => /^[0-9a-f]{64}$/.test(value)))
        throw Error('The local builder returned an incomplete equipment receipt.');
      const viewer = local('studio/equipment/');
      viewer.search = new URLSearchParams({inspection: result.id, manifest: result.manifest_sha256});
      viewer.hash = 'dumbbell';
      location.assign(viewer);
    } catch (error) {
      status.textContent = 'Dumbbell unavailable. ' + error.message;
      button.textContent = 'Retry dumbbell preparation';
      button.disabled = false;
    }
  });
}

async function readPins() {
  try {
    const response = await read(fingerprintManifest);
    if (response.ok) {
      const pins = await response.json();
      if (pins && typeof pins === 'object' && !Array.isArray(pins)) return pins;
    }
  } catch { /* Report an unavailable fingerprint list alongside the affected evidence. */ }
  return null;
}

async function show(item) {
  $('#kind').textContent = item.kind + (item.kind === 'Exercise' ? ' proof' : ' model');
  $('#title').textContent = item.name;
  document.title = item.name + ' | Forged Motion Studio';
  $('#subtitle').textContent = item.subtitle + ' · ' + item.id;
  $('#gap').textContent = item.gap;
  note('Technical notes', item.notes, item.technicalSummary);
  note('Reference notes', item.reference, item.referenceSummary);
  const missing = new Set();
  const pins = await readPins();
  if (!pins) missing.add(fingerprintManifest);
  const required = viewerDependencies(item);
  const evidence = [item.source, ...outputPaths(item)];
  const paths = [...new Set([...evidence, ...required])];
  const reportCheck = checkReport(item, pins ?? {}, read);
  await Promise.all(paths.filter(path => path !== item.report).map(async path => {
    try {
      if ((await fetch(local(path), {method: 'HEAD', cache: 'no-store'})).ok) return;
    } catch { /* Show the path alongside other missing local files. */ }
    missing.add(path);
  }));
  const report = await reportCheck;
  if (report.state === 'unavailable') missing.add(item.report);
  for (const [label, path] of item.frames) {
    const figure = document.createElement('figure');
    const caption = item.kind === 'Exercise' ? label + ' · Bottom pose' : label;
    figure.append(element('figcaption', caption[0].toUpperCase() + caption.slice(1)));
    const fallback = element('p', 'Still unavailable locally');
    fallback.className = 'empty';
    if (missing.has(path)) figure.append(fallback);
    else {
      const img = document.createElement('img');
      img.alt = item.name + ', ' + caption;
      img.onerror = () => img.replaceWith(fallback);
      img.src = local(path);
      figure.append(img);
    }
    $('#frames').append(figure);
  }
  const detailAvailable = required.every(p => !missing.has(p));
  const previewFile = item.previewFiles.find(path => !missing.has(path));
  const canVerify = report.state === 'matched' && evidence.every(path => pins[path] && !missing.has(path));
  if (item.kind === 'Exercise' && canVerify) action('Set up review', 'studio/review/setup.html' + linkTo(item.id));
  if (item.id === 'squat-technical') action('Build a timed squat', 'studio/?fixture=bodyweight-contact#rep-builder');
  if (item.id === 'dumbbell') dumbbellInspection();
  if (previewFile) {
    const fullPreview = detailAvailable && item.previewFiles.every(p => !missing.has(p));
    action('Quick Peek', fullPreview && item.preview, () => {
      const isVideo = item.kind === 'Exercise';
      const media = document.createElement(isVideo ? 'video' : 'img');
      if (isVideo) Object.assign(media, {controls: true, loop: true, playsInline: true, muted: true, autoplay: true});
      else media.alt = item.name + ' standalone equipment preview';
      media.onerror = () => media.replaceWith(element('p', 'Preview could not be decoded. Restore the reviewed local media.'));
      media.src = local(previewFile);
      openDialog(item.name + ' · Quick Peek', media);
      if (detailAvailable) {
        const next = element('a', item.kind === 'Equipment' ? 'Inspect ' + item.name + ' in 3D' : 'Open 3D view');
        next.className = 'action';
        next.href = local(item.detail);
        dialogBody.append(next);
      }
    });
  }
  if (detailAvailable) {
    action(item.kind === 'Equipment' ? 'Open 3D gallery' : 'Open 3D view', item.detail);
    if (item.kind === 'Equipment') $('#hint').textContent = 'Drag to rotate the ' + item.name.toLowerCase() + ' or use the Front and Side buttons.';
  }
  if (!detailAvailable || !previewFile) {
    $('#hint').textContent = [!previewFile && 'Quick Peek is unavailable on this computer.',
      !detailAvailable && (item.id === 'dumbbell' ? 'Prepare the dumbbell for a standalone 3D inspection.'
        : 'The 3D view needs additional local files.')].filter(Boolean).join(' ');
  }
  function showIssues(issues) {
    const box = $('#missing');
    const list = box.querySelector('ul');
    list.replaceChildren();
    const labels = {unavailable: 'Unavailable', changed: 'Changed', unverified: 'Missing fingerprint',
      unverified_record: 'Validation record does not confirm this model'};
    for (const [path, state] of issues) list.append(element('li', labels[state] + ' · ' + path));
    box.hidden = issues.size === 0;
  }
  const issues = new Map([...missing].sort().map(path => [path, 'unavailable']));
  if (report.state !== 'matched') issues.set(item.report, report.state);
  showIssues(issues);
  function showStatus(technical, visual) {
    const status = $('#status');
    status.replaceChildren();
    for (const [label, value] of Object.entries({
      'Technical check': technical, 'Visual review': visual,
      'Movement': item.movement, 'Human approval': 'Unapproved',
    })) status.append(element('dt', label), element('dd', value));
  }
  showStatus(canVerify ? 'Recorded pass · files unchecked' : 'Not verified',
    canVerify ? item.visual + ' (recorded)' : 'Not verified');

  const save = $('#export');
  save.disabled = false;
  save.onclick = async () => {
    save.disabled = true;
    $('#feedback').textContent = 'Checking the selected files…';
    try {
      const packet = await makePacket(item, await readPins(), read);
      showStatus(packet.statuses.technical, packet.statuses.visual);
      // Availability of viewer-only dependencies was checked when this page opened.
      const currentIssues = new Map(issues);
      currentIssues.delete(fingerprintManifest);
      for (const path of evidence) currentIssues.delete(path);
      for (const file of packet.affectedFiles) currentIssues.set(file.path, file.state);
      showIssues(currentIssues);
      const url = URL.createObjectURL(new Blob([JSON.stringify(packet, null, 2) + '\n'], {type: 'application/json'}));
      const link = document.createElement('a');
      link.href = url;
      link.download = item.id + '-internal-review.json';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      $('#feedback').textContent = packet.affectedFiles.length ? 'Packet prepared. See affected files for what needs review.' : 'Packet prepared. All reviewed files match.';
    } catch { $('#feedback').textContent = 'The packet could not be prepared. Reload the local review page and try again.'; }
    finally { save.disabled = false; }
  };
}

choose();
const item = examples.find(entry => entry.id === selected);
if (item) {
  show(item).catch(() => { $('#hint').textContent = 'Library files could not be read. Open this page through the local Studio HTTP server.'; });
} else {
  $('#title').textContent = 'Unknown example';
  $('#subtitle').textContent = 'Choose an example from the library.';
  for (const selector of ['.identity', '.columns', 'footer']) $(selector).hidden = true;
}

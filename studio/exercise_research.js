// This view never reads, selects or submits an exercise capability.
import {sha256} from './review/packet.js';

const element = name => document.getElementById('research-' + name);
const dialog = document.getElementById('research');
const query = element('query'), family = element('family'), equipment = element('equipment');
const evidence = element('evidence'), unavailable = element('unavailable');
const results = element('results'), status = element('status'), clear = element('clear');
const normalize = value => value.toLowerCase().replace(/[^a-z0-9]/g, '');
const fingerprint = /^[a-f0-9]{64}$/;
const motionFilters = ['clip', 'recorded', 'unmapped'];
const claimsApproval = row => ['action','human_approved','appearance_approved','validated_export',
  'approval','engineering','human_review','capability_sha256'].some(key => key in row);
let rows, request;

function text(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  return node;
}

function motionEvidence(motion) {
  const panel = document.createElement('section');
  panel.className = 'research-clip';
  const gates = motion.assessment?.gates;
  if (gates) {
    const failed = [['floor contact', gates.mpfb_contact], ['skin strain', gates.mpfb_strain],
      ['loop closure', gates.mpfb_loop]]
      .filter(([,passed]) => !passed).map(([name]) => name);
    panel.append(text('h3', 'Historical diagnostic assessment'),
      text('p', 'Engineering BLOCKED · Human review pending'),
      text('p', 'These measurements apply only to the historical GLB identified below. The factory receipt checks source inputs.'));
    if (failed.length) panel.append(text('p', 'Failed MPFB checks · ' + failed.join(', ')));
    if (gates.mpfb_contact) panel.append(text('p', 'MPFB contact passed at all ' +
      gates.floor_ticks.toLocaleString('en') + ' sampled times.'));
    panel.append(text('p', 'Wrist strain passes · left ' + gates.wrists.L + '/' + gates.samples +
      ' · right ' + gates.wrists.R + '/' + gates.samples),
      text('p', 'Original clip · Blender ' + gates.source_blender +
        ' · floor ' + (gates.source_contact ? 'PASS' : 'FAIL') + ' · loop ' + (gates.source_loop ? 'PASS' : 'FAIL')),
      text('p', 'Retarget source-direction preservation · ' + (gates.original_directions ? 'PASS' : 'FAIL')));
  } else {
    panel.append(text('p', 'No matching local assessment. Technique and export remain unverified.'));
  }
  panel.append(text('p', 'Review availability · Assessment only when recorded. No playable review in this library.'),
    text('p', 'Bodyweight · Contact profile ' + motion.contact + ' · ' + motion.surfaces.join(', ')),
    text('p', motion.asset + ' · ' + motion.license + ' motion only'));
  const hashes = document.createElement('details');
  hashes.append(text('summary', 'Developer recipe and hashes'),
    text('p', 'Motion family · ' + motion.family + ' · clip ' + motion.index + ' · ' + motion.fps + ' fps · ' +
      motion.duration_ms + ' ms'),
    text('p', 'Choose a run ID to prepare a diagnostic receipt. Repeat it to verify and reuse the same receipt.'));
  const command = text('p', 'python -B studio/exercise_factory_batch.py prepare-batch my-run ' + motion.variation_id);
  command.className = 'research-command';
  hashes.append(command);
  for (const [name, hash] of [['Pack', motion.source_sha256], ['CC0 notice', motion.notice_sha256],
    ['Animation', motion.animation_sha256], ['Assessment', motion.assessment?.sha256],
    ['Historical GLB', motion.assessment?.target_glb_sha256]]) {
    if (!hash) continue;
    const line = text('p', name + ' SHA-256 · ');
    const value = text('span', hash);
    value.className = 'research-hash';
    line.append(value);
    hashes.append(line);
  }
  panel.append(hashes);
  return panel;
}

function entry(row) {
  const detail = document.createElement('details');
  const summary = text('summary', row.name);
  const inspected = row.inspected_references ? 'Limited visual review' : 'No visual review';
  summary.append(text('small', row.group + ' · ' + row.tools), text('code', row.id),
    text('small', inspected + ' · ' + row.missing_evidence.length + ' gaps'));
  detail.append(summary);
  if (row.motion) {
    const tag = text('small', row.motion.clip + ' · CC0 candidate · BLOCKED');
    tag.className = 'research-blocked';
    summary.append(tag);
    detail.append(motionEvidence(row.motion));
  }
  detail.append(text('h3', 'Reference sources'));
  for (const ref of row.refs) {
    const view = ref.visual_inspected ? 'Limited view · ' + ref.view : 'Visuals uninspected';
    detail.append(text('p', ref.organization + ' · ' + ref.type + ' · ' + view + ' · ' + ref.id + ' · ' + ref.source_id));
  }
  detail.append(text('p', (row.reference_status === 'partial' ? 'Partial evidence' : 'Research required') +
    ' · ' + row.inspected_references + ' of ' + row.reference_ids.length +
    ' references visually inspected. External rights retained.'));
  for (const [heading, lines] of [['Missing evidence', row.missing_evidence], ['Source conflicts', row.source_conflicts]]) {
    if (!lines.length) continue;
    const list = document.createElement('ul');
    list.append(...lines.map(value => text('li', value)));
    detail.append(text('h3', heading), list);
  }
  return detail;
}

function filter() {
  const words = query.value.trim().split(/\s+/).map(normalize);
  const matches = rows.filter(row => (!family.value || family.value === row.family) &&
    (!equipment.value || (equipment.value === ':none' ? !row.equipment.length : row.equipment.includes(equipment.value))) &&
    (!evidence.value || row.evidence.includes(evidence.value)) &&
    words.every(word => row.search.includes(word)));
  // Keep the exact ID ahead of related variations, including for a dashless search.
  const exact = matches.findIndex(row => normalize(row.id) === words.join(''));
  if (exact > 0) matches.unshift(...matches.splice(exact, 1));
  results.replaceChildren(...matches.map(entry));
  results.scrollTop = 0;
  status.textContent = matches.length ? matches.length + ' of ' + rows.length + ' variations' : 'No matches';
  clear.hidden = !(query.value || family.value || equipment.value || evidence.value);
}

function checkAssessment(assessment) {
  if (assessment === null) return;
  const g = assessment.gates;
  if (Object.keys(assessment).length !== 3 || claimsApproval(assessment) || claimsApproval(g) ||
      typeof assessment.target_glb_sha256 !== 'string' || !fingerprint.test(assessment.target_glb_sha256) ||
      !fingerprint.test(assessment.sha256) || !['PASS','FAIL'].includes(g.source_blender) ||
      ![g.source_contact, g.source_loop, g.mpfb_contact, g.mpfb_strain, g.mpfb_loop, g.original_directions]
        .every(x => typeof x === 'boolean') ||
      ![g.samples, g.holdouts, g.floor_ticks].every(x => Number.isSafeInteger(x) && x > 0) ||
      ![g.wrists.L, g.wrists.R].every(x => Number.isSafeInteger(x) && x >= 0 && x <= g.samples))
    throw Error('Invalid diagnostic assessment');
}

async function index(data, signal) {
  if (data.schema !== 'fms-exercise-research/1' || !Array.isArray(data.variations) || !data.variations.length)
    throw Error('Unsupported research index');
  const sorted = (_, value) => value && typeof value === 'object' && !Array.isArray(value)
    ? Object.fromEntries(Object.keys(value).sort().map(k => [k, value[k]])) : value;
  const digest = (...parts) => sha256(new TextEncoder().encode(JSON.stringify([data.variations_sha256, ...parts], sorted)));
  if (!fingerprint.test(data.variations_sha256) ||
      await digest(data.references, data.motions) !== data.sources_sha256 ||
      await digest(data.variations, data.families, data.equipment) !== data.projection_sha256)
    throw Error('Mismatched research sources');
  if (signal.aborted) return;
  const seen = new Set(), motions = new Map(), assets = new Set(), clips = new Set(), indices = new Set();
  for (const m of data.motions ?? []) {
    const clip = m.source_sha256 + '#' + m.clip, index = m.source_sha256 + '#' + m.index;
    if (motions.has(m.variation_id) || m.license !== 'CC0-1.0' || m.generation_state !== 'diagnostic' ||
        assets.has(m.asset) || clips.has(clip) || indices.has(index) ||
        m.technique_match !== 'unverified' || m.movement_approved !== false || m.public_ready !== false ||
        claimsApproval(m) || !/^[a-z0-9]+(-[a-z0-9]+)*$/.test(m.variation_id) ||
        !m.clip || !m.asset || !m.family || !m.contact || !Array.isArray(m.surfaces) ||
        !m.surfaces.length || ![m.index, m.duration_ms, m.fps].every(Number.isSafeInteger) ||
        m.index < 0 || m.duration_ms <= 0 || m.fps <= 0 ||
        ![m.source_sha256, m.notice_sha256, m.animation_sha256].every(value => fingerprint.test(value)))
      throw Error('Invalid motion candidate');
    checkAssessment(m.assessment);
    assets.add(m.asset);
    clips.add(clip);
    indices.add(index);
    motions.set(m.variation_id, m);
  }
  const cited = new Set();
  const items = data.variations.map(row => {
    if (seen.has(row.id) || row.review_status !== 'unreviewed' || claimsApproval(row) ||
        'public_ready' in row || 'movement_approved' in row || 'generation_state' in row ||
        !['partial','research_required'].includes(row.reference_status) ||
        !Number.isSafeInteger(row.inspected_references) || row.inspected_references < 0 ||
        !Array.isArray(row.source_conflicts) || !Array.isArray(row.missing_evidence) || !row.missing_evidence.length ||
        !Array.isArray(row.reference_ids) || !row.reference_ids.length || row.inspected_references > row.reference_ids.length)
      throw Error('Invalid research record');
    seen.add(row.id);
    const group = data.families[row.family];
    if (!group || row.equipment.some(id => !data.equipment[id])) throw Error('Unknown research label');
    const tools = row.equipment.map(id => data.equipment[id]).join(', ') || 'No equipment listed';
    const refs = row.reference_ids.map(id => ({id, ...data.references[id]}));
    if (refs.some(r => r.owner_id !== row.id || claimsApproval(r) || !r.organization || typeof r.visual_inspected !== 'boolean' ||
        !fingerprint.test(r.sha256)) || refs.filter(r => r.visual_inspected).length !== row.inspected_references)
      throw Error('Invalid reference owner or inspection');
    for (const id of row.reference_ids) {
      if (cited.has(id)) throw Error('Duplicate reference');
      cited.add(id);
    }
    const motion = motions.get(row.id);
    // Different load paths can share a family and require no equipment.
    if (motion && (motion.reference_family !== row.family || row.equipment.length ||
        Object.keys(motion.reference_evidence ?? {}).length !== refs.length ||
        refs.some(ref => motion.reference_evidence[ref.id] !== ref.sha256)))
      throw Error('Mismatched motion profile');
    const evidence = [row.inspected_references ? 'limited' : 'unseen'];
    if (data.motions) evidence.push(motion ? 'clip' : 'unmapped');
    if (motion?.assessment) evidence.push('recorded');
    const search = [row.id, row.name, ...row.aliases, row.family, group, ...row.equipment, tools,
      ...refs.flatMap(ref => [ref.id, ref.source_id, ref.organization]),
      ...(motion ? [motion.asset, motion.clip, motion.family, motion.contact, motion.license, ...motion.surfaces] : [])]
      .map(normalize).join(' ');
    return {...row, group, tools, search, refs, motion, evidence};
  });
  if (cited.size !== Object.keys(data.references).length ||
      [...motions.keys()].some(key => !seen.has(key))) throw Error('Unknown motion or source reference');
  const missing = data.motions === null;
  unavailable.hidden = !missing;
  for (const option of evidence.options) {
    option.disabled = missing && motionFilters.includes(option.value);
    if (option.disabled && option.selected) evidence.value = '';
  }
  evidence.querySelector('[value="clip"]').textContent = 'CC0 candidates' + (data.motions ? ' (' + motions.size + ')' : '');
  for (const [select, labels] of [[family, data.families], [equipment, data.equipment]]) {
    const selected = select.value;
    select.options.length = select === equipment ? 2 : 1;
    for (const [id, label] of Object.entries(labels).sort((a,b) => a[1].localeCompare(b[1], 'en')))
      select.add(new Option(label, id));
    select.value = Object.hasOwn(labels, selected) || (select === equipment && selected === ':none') ? selected : '';
  }
  return items.sort((a,b) => a.name.localeCompare(b.name, 'en'));
}

async function browse() {
  request?.abort();
  const controller = request = new AbortController();
  results.replaceChildren();
  element('filters').hidden = clear.hidden = unavailable.hidden = true;
  dialog.showModal();
  status.textContent = 'Reading the local reference library…';
  try {
    const response = await fetch('/api/exercise-research', {cache:'no-store', redirect:'error', signal:controller.signal});
    if (!response.ok) throw Error('Research unavailable');
    const data = await response.json();
    const items = await index(data, controller.signal);
    if (controller.signal.aborted) return;
    rows = items;
    element('filters').hidden = false;
    filter();
    if (dialog.open) query.focus();
  } catch {
    if (controller.signal.aborted) return;
    status.textContent = 'Research unavailable. Check the local reference library and reopen this view.';
  }
}

element('filters').oninput = filter;
element('open').onclick = browse;
element('open').hidden = false;
dialog.onclose = () => { if (!dialog.open) request?.abort(); };
element('close').onclick = () => dialog.close();
clear.onclick = () => {
  query.value = family.value = equipment.value = evidence.value = '';
  filter();
  query.focus();
};

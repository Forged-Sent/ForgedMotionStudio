// This view never reads, selects or submits an exercise capability.
const element = name => document.getElementById('research-' + name);
const dialog = document.getElementById('research');
const query = element('query'), family = element('family'), equipment = element('equipment');
const results = element('results'), status = element('status'), clear = element('clear');
const normalize = value => value.toLowerCase().replace(/[^a-z0-9]/g, '');
let rows, loading = false;

function text(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  return node;
}

function entry(row) {
  const detail = document.createElement('details');
  const summary = text('summary', row.name);
  const inspected = row.inspected_references ? 'Limited visual review' : 'No visual review';
  summary.append(text('small', row.group + ' · ' + row.tools), text('code', row.id),
    text('small', inspected + ' · ' + row.missing_evidence.length + ' gaps'));
  detail.append(summary);
  detail.append(text('p', (row.reference_status === 'partial' ? 'Partial evidence' : 'Research required') +
    ' · ' + row.inspected_references + ' of ' + row.reference_ids.length + ' references visually inspected'));
  for (const [heading, lines] of [['Missing evidence', row.missing_evidence], ['Source conflicts', row.source_conflicts]]) {
    if (!lines.length) continue;
    const list = document.createElement('ul');
    list.append(...lines.map(value => text('li', value)));
    detail.append(text('h3', heading), list);
  }
  detail.append(text('p', 'Reference IDs · ' + row.reference_ids.join(', ')));
  return detail;
}

function filter() {
  const words = query.value.trim().split(/\s+/).map(normalize);
  const matches = rows.filter(row => (!family.value || family.value === row.family) &&
    (!equipment.value || (equipment.value === ':none' ? !row.equipment.length : row.equipment.includes(equipment.value))) &&
    words.every(word => row.search.includes(word)));
  // Keep the exact ID ahead of related variations, including for a dashless search.
  const exact = matches.findIndex(row => normalize(row.id) === words.join(''));
  if (exact > 0) matches.unshift(...matches.splice(exact, 1));
  results.replaceChildren(...matches.map(entry));
  results.scrollTop = 0;
  status.textContent = matches.length ? matches.length + ' of ' + rows.length + ' variations' : 'No matches';
  clear.hidden = !(query.value || family.value || equipment.value);
}

function index(data) {
  if (data.schema !== 'fms-exercise-research/1' || !Array.isArray(data.variations) || !data.variations.length)
    throw Error('Unsupported research index');
  const seen = new Set();
  const items = data.variations.map(row => {
    if (seen.has(row.id) || row.review_status !== 'unreviewed' || 'action' in row || 'public_ready' in row ||
        !['partial','research_required'].includes(row.reference_status) ||
        !Number.isSafeInteger(row.inspected_references) || row.inspected_references < 0 ||
        !Array.isArray(row.source_conflicts) || !Array.isArray(row.missing_evidence) || !row.missing_evidence.length ||
        !Array.isArray(row.reference_ids) || !row.reference_ids.length || row.inspected_references > row.reference_ids.length)
      throw Error('Invalid research record');
    seen.add(row.id);
    const group = data.families[row.family];
    const tools = row.equipment.map(id => data.equipment[id]).join(', ') || 'No equipment listed';
    const search = [row.id, row.name, ...row.aliases, row.family, group, ...row.equipment, tools].map(normalize).join(' ');
    return {...row, group, tools, search};
  });
  for (const [select, labels] of [[family, data.families], [equipment, data.equipment]]) {
    for (const [id, label] of Object.entries(labels).sort((a,b) => a[1].localeCompare(b[1], 'en')))
      select.add(new Option(label, id));
  }
  return items.sort((a,b) => a.name.localeCompare(b.name, 'en'));
}

async function browse() {
  dialog.showModal();
  if (rows || loading) return;
  loading = true;
  status.textContent = 'Reading the local reference library…';
  try {
    const response = await fetch('/api/exercise-research', {cache:'no-store', redirect:'error'});
    if (!response.ok) throw Error('Research unavailable');
    rows = index(await response.json());
    element('filters').hidden = false;
    filter();
    if (dialog.open) query.focus();
  } catch {
    status.textContent = 'Research unavailable. Check the local reference library and reopen this view.';
  } finally {
    loading = false;
  }
}

element('filters').oninput = filter;
element('open').onclick = browse;
element('open').hidden = false;
element('close').onclick = () => dialog.close();
clear.onclick = () => {
  query.value = family.value = equipment.value = '';
  filter();
  query.focus();
};

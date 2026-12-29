// Search narrows the variation list only. The workout picker joins the two original keys verbatim.
export function matchingVariations(rows, text, scope) {
  const query = text.trim().toLowerCase();
  // "air-squat" is also a substring of "chair-squat". An exact ID always wins, even
  // if a filter excludes it. Never open a different variation in its place.
  const exact = rows.find(r => r.variation_id === query);
  const matches = exact ? [exact] : rows.filter(r =>
    [r.name, r.variation_id, ...Object.keys(r.profile?.equipment || {}), ...(r.research?.equipment || [])]
      .some(s => s.toLowerCase().includes(query)));
  return matches.filter(r => scope === 'all' || (scope === 'profiles' && r.profile) ||
    (scope === 'settings' && r.settings.some(s => s.request)) || (scope === 'research' && !r.profile));
}

export function pairFor(index, movement, equipment) {
  if (!movement || !equipment) return null;
  const rows = index.pairs.filter(p => p.movementId === movement && p.equipment === equipment);
  if (rows.length !== 1) throw Error('Missing or ambiguous workout lookup.');
  return rows[0];
}

export function filmsFor(index, pair) {
  if (!pair || pair.mapping !== 'candidate' || pair.variation_id === null ||
      index.variations[pair.variation_id]?.status !== 'TECHNICAL_PREVIEW') return [];
  const key = pairFor(index, pair.movementId, pair.equipment);
  if (key?.variation_id !== pair.variation_id || key.mapping !== pair.mapping) return [];
  return index.films.filter(f => f.public_ready === false && f.binding.mapping === 'candidate' &&
    f.binding.variation_id === key.variation_id &&
    f.binding.movementId === key.movementId && f.binding.equipment === key.equipment);
}

function ascii(value) {
  return JSON.stringify(value).replace(/[^\x20-\x7e]/g, ch => '\\u' + ch.charCodeAt(0).toString(16).padStart(4, '0'));
}

export function selectionText(index, pin, chosen) {
  if (!chosen.size || chosen.size > 100) throw Error('Choose 1 to 100 films.');
  const films = Array.from(chosen.keys()).sort().map(id => {
    const rows = index.films.filter(f => f.film_id === id);
    const f = rows[0];
    const model = chosen.get(id);
    if (rows.length !== 1 || f.problem !== null || typeof model !== 'boolean' ||
        !filmsFor(index, f.binding).includes(f)) throw Error('Unavailable selection.');
    const {equipment, movementId, variation_id} = f.binding;
    return {equipment, film_id:id, include_model:model, movementId, variation_id};
  });
  return ascii({catalog_sha256:pin, films, schema:'fms-authoring-selection/1'});
}

const el = id => document.getElementById(id);
const node = (tag, text, style) => {
  const item = document.createElement(tag);
  if (text) item.textContent = text;
  if (style) item.className = style;
  return item;
};
const readable = value => value.replaceAll('_', ' ').toLowerCase();
const settingsLabel = p => [p.arm_path, p.duration_s + ' s'].filter(Boolean).join(' · ');
const filmLabel = f => settingsLabel(f.parameters) + ' · ' + f.presentation.camera;
const jsonLink = text => 'data:application/json;charset=utf-8,' + encodeURIComponent(text);
async function hash(text) {
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return Array.from(new Uint8Array(bytes), x => x.toString(16).padStart(2, '0')).join('');
}

export async function startCatalog(pin) {
  try {
    const raw = atob(el('data').textContent);
    if (await hash(raw) !== pin) throw Error();
    const index = JSON.parse(raw);
    if (index.schema !== 'fms-authoring-catalog/1' || index.public_ready !== false ||
        index.development_only !== true || index.technique_review !== 'pending' ||
        Object.values(index.review).some(value => value !== false)) throw Error();
    render(index, pin);
    el('problem').hidden = true;
    el('workspace').hidden = false;
  } catch {
    el('problem').textContent = 'Catalog not verified. Rebuild it with Studio before choosing any settings or films.';
  }
}

function render(index, pin) {
  const rows = Object.values(index.variations);
  const detail = el('detail'), chosen = new Map();
  const movement = el('movement'), setup = el('setup');
  const s = index.summary;
  el('pin').textContent = pin;
  el('stats').textContent = s.variations + ' variations · ' + s.checked_settings + ' checked settings · ' +
    s.selectable_films + ' of ' + s.catalog_films + ' films available · ' + s.approved_pairs + ' approvals';
  for (const name of Object.keys(index.slots)) movement.add(new Option(name, name));
  for (const name of index.setups) setup.add(new Option(name, name));
  let revision = 0;

  async function updateBasket() {
    const serial = ++revision;
    const link = el('download');
    link.hidden = true;
    link.removeAttribute('href');
    el('basket').hidden = !chosen.size;
    el('review').hidden = !chosen.size;
    el('review').textContent = 'Review selection (' + chosen.size + ')';
    el('selected').replaceChildren();
    el('checksum').textContent = '';
    if (!chosen.size) return;
    try {
      const text = selectionText(index, pin, chosen);
      el('total').textContent = chosen.size + (chosen.size === 1 ? ' film selected' : ' films selected');
      for (const f of index.films.filter(f => chosen.has(f.film_id))) {
        el('selected').append(node('p', [f.binding.movementId, f.binding.equipment, filmLabel(f),
          chosen.get(f.film_id) ? 'MP4 + GLB' : 'MP4'].join(' · ')));
      }
      const checksum = await hash(text);
      if (serial !== revision) return;
      link.href = jsonLink(text);
      el('checksum').textContent = checksum;
      link.hidden = false;
    } catch {
      if (serial === revision) el('checksum').textContent = 'Selection unavailable. Clear it and try again.';
    }
  }

  function group(title) {
    const section = node('section', '', 'block');
    section.append(node('h3', title));
    detail.append(section);
    return section;
  }

  function filmChoices(pair) {
    const entries = filmsFor(index, pair);
    const section = group('Private recordings');
    if (!entries.length) {
      section.append(node('p', 'No film is available for this movement and equipment setup.'));
      return;
    }
    section.append(node('p', 'Select recordings for one batch. Each includes the poster and notices.'));
    const list = node('div', '', 'stack');
    section.append(list);
    for (const f of entries) {
      if (f.problem !== null) {
        list.append(node('p', filmLabel(f) + ' · Unavailable · ' + f.problem.replaceAll('-', ' '), 'warning'));
        continue;
      }
      const card = node('div', '', 'film');
      const pick = node('input'), model = node('input');
      pick.type = model.type = 'checkbox';
      const label = node('label'), extra = node('label');
      label.append(pick, filmLabel(f));
      extra.append(model, 'Include the GLB');
      card.append(label, extra);
      list.append(card);
      pick.checked = chosen.has(f.film_id);
      model.checked = chosen.get(f.film_id) === true;
      extra.hidden = !pick.checked;
      pick.onchange = model.onchange = () => {
        extra.hidden = !pick.checked;
        if (pick.checked) chosen.set(f.film_id, model.checked);
        else {
          chosen.delete(f.film_id);
          model.checked = false;
        }
        updateBasket();
      };
      const hashes = node('details');
      hashes.append(node('summary', 'Film and evidence IDs'));
      for (const key of ['film_id', 'motion_sha256', 'source_sha256', 'rights_sha256', 'timeline_sha256']) {
        hashes.append(node('small', readable(key)), node('code', f[key]));
      }
      card.append(hashes);
    }
  }

  function show(row, pair = null) {
    detail.replaceChildren();
    if (!row) {
      detail.append(node('h2', 'No results'), node('p', 'Change the search or filter to see more variations.'));
      return;
    }
    detail.append(node('span', readable(row.status) + ' · ' + row.mapping, 'label'),
      node('h2', row.name), node('code', row.variation_id));
    const p = row.profile, r = row.research;
    if (p) {
      detail.append(node('p', p.blocker, 'warning'));
      if (p.problem) detail.append(node('p', p.problem + ' · ' + (p.input_problem || p.scope)));
      if (pair) filmChoices(pair);
      else if (p.bindings.length) {
        const links = node('div', '', 'stack');
        group('Candidate workout setups').append(links);
        for (const key of p.bindings) {
          const button = node('button', key.movementId + ' · ' + key.equipment);
          button.onclick = () => {
            movement.value = key.movementId;
            setup.value = key.equipment;
            mode(true);
          };
          links.append(button);
        }
      }
      if (!pair && row.settings.length) {
        const settings = group('Studio settings');
        settings.append(node('p', 'Load a saved JSON file in Exercise Studio. Studio checks the inputs again before a local review.'));
        const list = node('div', '', 'stack');
        settings.append(list);
        for (const option of row.settings) {
          if (!option.request) {
            const reason = option.problem === 'prepare' ? 'Open Exercise Studio to prepare the missing model.'
              : 'Unavailable · ' + option.problem;
            list.append(node('p', settingsLabel(option.parameters) + ' · ' + reason));
            continue;
          }
          const link = node('a', 'Save ' + settingsLabel(option.parameters) + ' settings');
          link.download = [row.variation_id, ...Object.values(option.parameters)].join('-') + '.json';
          link.href = jsonLink(ascii(option.request));
          list.append(link);
        }
      }
      const evidence = group('Source and contact requirements');
      const tools = Object.entries(p.equipment).map(([name, count]) => count + ' × ' + name);
      const policy = p.requirements;
      evidence.append(node('p', [p.source?.name || p.source?.clip, p.scope].filter(Boolean).join(' · ')),
        node('p', 'Motion license · ' + (p.rights?.motion_license || 'Not established')),
        node('p', tools.join(', ') || 'No implements'));
      if (policy) evidence.append(node('p', policy.family + ' · ' + policy.contact_profile),
        node('p', 'Required surfaces · ' + policy.required_surfaces.join(', ')));
      else evidence.append(node('p', 'Contact requirements unavailable on this installation.'));
      if (p.rights_sha256) evidence.append(node('small', 'Rights record SHA-256'), node('code', p.rights_sha256));
      if (p.diagnostics.length) {
        const reports = group('Sealed diagnostic reviews');
        for (const review of p.diagnostics) {
          reports.append(node('p', 'Engineering ' + review.engineering + ' · Contact ' + review.contact +
            ' · Rights ' + review.rights), node('code', review.archive_sha256));
        }
      }
    } else {
      detail.append(node('p', 'Reference only. No registered motion, contact verifier or export.', 'warning'));
    }
    if (r) {
      const ref = group('Research evidence');
      ref.append(node('p', [r.family, ...r.equipment].join(' · ')),
        node('p', r.inspected + ' of ' + Object.keys(r.references_sha256).length + ' references visually inspected · ' +
          r.gaps + (r.gaps === 1 ? ' gap · ' : ' gaps · ') + r.conflicts + (r.conflicts === 1 ? ' conflict' : ' conflicts')),
        node('p', 'External rights retained. Reference media is excluded.'));
    }
  }

  function filter() {
    const found = matchingVariations(rows,el('search').value,el('scope').value);
    const list = el('matches');
    list.replaceChildren();
    el('count').textContent = found.length + ' of ' + rows.length + ' variations';
    for (const row of found) {
      const button = node('button', row.name);
      button.append(node('small', readable(row.status)));
      button.onclick = () => {
        list.querySelector('[aria-current]')?.removeAttribute('aria-current');
        button.setAttribute('aria-current', 'true');
        show(row);
      };
      list.append(button);
    }
    list.scrollTop = 0;
    if (found.length) list.firstElementChild.click();
    else show(null);
  }

  function lookup() {
    const pair = pairFor(index, movement.value, setup.value);
    detail.replaceChildren();
    el('pair').textContent = '';
    if (!pair) {
      detail.append(node('h2', 'Choose a movement and setup'),
        node('p', 'A display name alone cannot select a recording.'));
      return;
    }
    const uses = index.slots[pair.movementId];
    el('pair').textContent = pair.displayName + ' · ' + pair.mapping + ' · ' + uses.standard +
      ' plan slots, ' + uses.fourth_day + ' with the fourth day on';
    if (pair.variation_id) show(index.variations[pair.variation_id], pair);
    else detail.append(node('h2', pair.displayName), node('p', 'Unmapped. Keep the workout text. No film is available.'));
  }
  function mode(workout) {
    el('lookup').setAttribute('aria-pressed', String(workout));
    el('browse').setAttribute('aria-pressed', String(!workout));
    el('picker').hidden = !workout;
    el('filters').hidden = workout;
    if (workout) lookup();
    else filter();
  }
  el('browse').onclick = () => mode(false);
  el('lookup').onclick = () => mode(true);
  el('clear').onclick = () => {
    chosen.clear();
    updateBasket();
    if (!el('picker').hidden) lookup();
  };
  el('search').oninput = el('scope').onchange = filter;
  movement.onchange = setup.onchange = lookup;
  filter();
}

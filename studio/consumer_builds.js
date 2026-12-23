// This page produces inert choices. Only the local compiler has a worker and live policy.
function privateOptions(options) {
  const flags = ['anatomy','appearance','artwork','movement','redistribution','safety'];
  return options.schema === 'fms-review-options/1' && options.public_ready === false &&
    options.development_only === true && options.technique_review === 'pending' &&
    Object.keys(options.review).length === flags.length &&
    flags.every(k => options.review[k + '_approved'] === false);
}

export function choicesFor(options) {
  if (!privateOptions(options)) throw Error('Invalid review gates.');
  const choices = [];
  for (const group of options.groups) {
    for (const job of group.jobs) {
      if (job.request.variation_id !== group.variation_id || job.status !== group.status ||
          !['TECHNICAL_PREVIEW','DIAGNOSTIC'].includes(job.status) || !group.bindings.length ||
          !/^[a-f0-9]{64}$/.test(job.inputs_sha256) || !group.rights?.motion_license ||
          JSON.stringify(job.requirements) !== JSON.stringify(group.requirements) ||
          JSON.stringify(job.request.equipment) !== JSON.stringify(job.requirements.equipment))
        throw Error('Inconsistent profile.');
      for (const binding of group.bindings) {
        if (binding.mapping !== 'candidate' || binding.variation_id !== group.variation_id)
          throw Error('Unexpected mapping.');
        choices.push({binding, ...job});
      }
    }
  }
  return choices;
}

export function planText(options, pin, selected) {
  const choices = choicesFor(options).filter((_, i) => selected.has(i));
  if (!choices.length || choices.length > 100 || choices.length !== selected.size)
    throw Error('Choose 1 to 100 settings.');
  const value = {choices, development_only:true, options_sha256:pin, public_ready:false,
    review:options.review, schema:'fms-review-plan/1', technique_review:'pending'};
  // Nested objects have the original sorted key order from the Python compiler.
  return JSON.stringify(value).replace(/[^\x20-\x7e]/g, c => '\\u' + c.charCodeAt(0).toString(16).padStart(4,'0'));
}

const el = id => document.getElementById(id);
function add(parent, tag, text, cls) {
  const item = document.createElement(tag);
  if (text) item.textContent = text;
  if (cls) item.className = cls;
  parent.append(item);
  return item;
}
function label(params) {
  return [params.arm_path,params.duration_s + ' s'].filter(Boolean).join(' · ');
}
async function hash(text) {
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return Array.from(new Uint8Array(bytes), x => x.toString(16).padStart(2,'0')).join('');
}

export async function startPlanner(data, pin) {
  try {
    const raw = atob(data);
    if (await hash(raw) !== pin) throw Error();
    const options = JSON.parse(raw);
    render(options,pin);
    el('problem').hidden = true;
    el('workspace').hidden = false;
  } catch {
    el('problem').textContent = 'Options could not be verified. Prepare a new review catalog.';
  }
}

function render(options,pin) {
  const choices = choicesFor(options);
  const boxes = new Map();
  el('pin').textContent = pin;
  el('unmapped').textContent = options.summary.mappings.unmapped +
    ' unmapped workout pairs have no build action. Only exact candidates with checked inputs can be selected.';
  for (const group of options.groups) {
    const ready = group.jobs.length > 0;
    const section = add(ready ? el('choices') : el('blocked'),ready ? 'section' : 'div','',ready ? '' : 'pair');
    add(section,'span',group.status.toLowerCase().replaceAll('_',' '),'tag');
    add(section,'h2',group.name);
    add(section,'p',group.blocker,'warn');
    if (!group.bindings.length) add(section,'p','No workout mapping.');
    const info = add(section,'details');
    add(info,'summary','Source, equipment and contacts');
    add(info,'code',group.variation_id);
    add(info,'p',[group.source?.name || group.source?.clip,group.scope].filter(Boolean).join(' · '));
    add(info,'p','Motion license · ' + (group.rights?.motion_license || 'Not established'));
    const policy = group.requirements;
    if (policy) {
      const tools = Object.entries(policy.equipment).map(([name,count]) => count + ' × ' + name);
      add(info,'p',[policy.family,...tools,policy.contact_profile].join(' · '));
      add(info,'p','Required surfaces · ' + policy.required_surfaces.join(', '));
    }
    for (const item of group.unavailable)
      add(section,'p',label(item.parameters) + ' · Unavailable · ' + item.reason);
    for (const binding of group.bindings) {
      const pair = add(section,'div','','pair');
      add(pair,'h3',binding.displayName);
      add(pair,'p',binding.movementId + ' · ' + binding.equipment + ' · candidate');
      choices.forEach((choice,i) => {
        if (choice.binding !== binding) return;
        const row = add(pair,'label');
        const box = add(row,'input');
        box.type = 'checkbox';
        box.autocomplete = 'off';
        box.onchange = update;
        boxes.set(i,box);
        row.append(label(choice.request.parameters));
      });
    }
  }
  if (!boxes.size) add(el('choices'),'p','No settings are available on this installation.','warn');
  let revision = 0;
  async function update() {
    const serial = ++revision;
    const link = el('save');
    link.hidden = el('pinBox').hidden = true;
    link.removeAttribute('href');
    el('checksum').textContent = '';
    el('chosen').replaceChildren();
    const selected = new Set();
    const jobs = new Map();
    for (const [i,box] of boxes) {
      if (!box.checked) continue;
      selected.add(i);
      const choice = choices[i];
      const request = choice.request;
      if (!jobs.has(request)) {
        const part = add(el('chosen'),'div');
        add(part,'h3',choice.binding.displayName + ' · ' + label(request.parameters));
        if (choice.status === 'DIAGNOSTIC') add(part,'small','Diagnostic only · Engineering blocked');
        jobs.set(request,part);
      }
      add(jobs.get(request),'p',choice.binding.movementId + ' · ' + choice.binding.equipment);
    }
    el('clear').hidden = !selected.size;
    const summary = selected.size + ' choices · ' + jobs.size + (jobs.size === 1 ? ' build' : ' builds');
    el('jump').textContent = selected.size ? 'Review plan · ' + jobs.size : 'Review plan';
    el('total').textContent = selected.size ? summary : 'Choose a setting to include it here.';
    if (!selected.size) return;
    try {
      const text = planText(options,pin,selected);
      const checksum = await hash(text);
      if (serial !== revision) return;
      link.href = 'data:application/json;charset=utf-8,' + encodeURIComponent(text);
      el('checksum').textContent = checksum;
      link.hidden = el('pinBox').hidden = false;
    } catch (error) {
      if (serial === revision) el('total').textContent = error.message;
    }
  }
  el('clear').onclick = () => {
    for (const box of boxes.values()) box.checked = false;
    update();
  };
  update();
}

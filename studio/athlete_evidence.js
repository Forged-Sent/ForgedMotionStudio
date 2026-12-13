// Export provenance describes how the model was made. The separately pinned
// review binds it to the measured native, browser, print and coverage checks.
import {sha256} from './review/packet.js';

export const base = '../outputs/realistic-athlete/';
export const proof = base + 'apparel-v5-proof/';
const manifest = 'c929c0b9714cb2f8180cc391db7f68722276a5592374e82f0f696f160a1ea1bc';
const decode = bytes => JSON.parse(new TextDecoder().decode(bytes));

async function measuredSquat(checked, source, asset, record) {
  const review = decode(await checked(proof + 'manifest.json', manifest));
  const member = name => review.members[name].sha256;
  if (review.model !== asset.sha || review.variation !== record.variation ||
      review.duration_s !== 4 || review.frames !== 96 || review.fps !== 24 ||
      member(asset.file) !== asset.sha || member(asset.record) !== asset.pin ||
      review.human_review !== 'pending' || review.movement !== 'pending' ||
      review.public_ready !== false || review.appearance !== 'PARTIAL' ||
      review.artwork !== record.art_quality || review.rights !== record.rights ||
      record.notices.some(r => member(r.path) !== r.sha256))
    throw Error('Wrong clothed squat review.');
  const reports = ['v5-native.json','geometry.json','quality.json','screens.json','v5.glb.gltf.json'];
  const [native, geometry, quality, screens, validation] = await Promise.all(reports.map(async name =>
    decode(await checked(proof + name, member('checks/' + name)))));
  const {control, dressed} = geometry.coverage;
  if (native.glb_sha256 !== asset.sha || native.native !== 'PASS' || native.chromium_frames !== 97 ||
      native.panel_orientation !== 'PASS' || native.loop_error_m.some(v => v !== 0) ||
      !(native.min_waist_overlap_mm > 0 && native.min_above_knee_mm > 0) ||
      Object.values(native.max_pairs).some(v => v !== 0) || !native.depth_witnesses.every(w => w.covered) ||
      geometry.model !== asset.sha || geometry.graphite !== record.source.sha256 ||
      geometry.unchanged_from_wrist !== 489 || !control.torso || !control.hips || dressed.torso || dressed.hips ||
      quality.model !== asset.sha || screens.model !== asset.sha ||
      validation.glb_sha256 !== asset.sha || validation.issues.numErrors !== 0)
    throw Error('Incomplete clothed squat measurements.');
  await Promise.all([geometry.motion, geometry.source, geometry.wrist].map(source));
}

// A cache lasts for one discovery or switch only. In particular the model
// parsed by Three is the same buffer that passed its reference check.
export function athleteFiles(signal) {
  const files = new Map();
  async function fetchFile(url) {
    const response = await fetch(url, {signal, cache:'no-store', redirect:'error'});
    if (!response.ok) throw Error('Missing ' + url.split('/').at(-1) + '.');
    const bytes = await response.arrayBuffer();
    return {bytes, hash:await sha256(bytes)};
  }
  async function checked(url, expected) {
    if (!files.has(url)) files.set(url,fetchFile(url));
    const {bytes, hash} = await files.get(url);
    if (hash !== expected) throw Error('Changed ' + url.split('/').at(-1) + ' (SHA-256).');
    return bytes;
  }
  return async asset => {
    const folder = base + asset.folder;
    const record = decode(await checked(folder + asset.record, asset.pin));
    if (record.model.sha256 !== asset.sha || record.appearance !== 'pending' ||
        record.human_review !== 'pending' || record.public_ready !== false ||
        record.variation !== 'air-squat' || record.duration_s !== 4 || record.movement !== 'pending')
      throw Error('Wrong appearance review.');
    // Paths come only from exact pinned records. Never request private artwork
    // or anything under work/. Both garment textures are embedded in the GLB.
    const source = r => checked('../' + r.path, r.sha256);
    if (asset.id === 'before') {
      if (record.wrist_geometry !== 'PASS') throw Error('Missing wrist measurement.');
      await Promise.all(record.references.map(source));
    } else {
      await Promise.all([source(record.source), ...record.notices.map(r => checked(folder + r.path, r.sha256))]);
      if (asset.id === 'clothed') {
        await source(record.source_record);
        await measuredSquat(checked, source, asset, record);
      } else {
        // Graphite inherits the wrist measurements. Require the actual reports
        // for that skin even if the optional historical comparison is absent.
        const wrist = decode(await source(record.review));
        if (wrist.model.sha256 !== record.source.sha256 || wrist.wrist_geometry !== 'PASS')
          throw Error('Wrong graphite source.');
        const parent = record.review.path.slice(0,-'review.json'.length);
        await Promise.all(wrist.references.filter(r => r.path.startsWith(parent)).map(source));
      }
    }
    return checked(folder + asset.file, asset.sha);
  };
}

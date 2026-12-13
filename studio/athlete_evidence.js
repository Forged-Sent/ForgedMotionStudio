// Export provenance describes how the model was made. The separately pinned
// review binds it to the measured native, browser, print and coverage checks.
import {sha256} from './review/packet.js';

export const base = '../outputs/realistic-athlete/';
export const proof = base + 'apparel-v9-proof/';
const manifest = 'cec854f00a625af046feffbc96d48861d97eaa6b3dcfae71c2caab8cd400d6ca';
const decode = bytes => JSON.parse(new TextDecoder().decode(bytes));

// A matching model hash alone says nothing about the scope or outcome of
// the measurements. Check the complete video clock and both print cameras.
export function checkFabric(record, quality, screens) {
  const sha = record.model.sha256;
  if (quality.model !== sha || screens.model !== sha ||
      quality.garments.length !== 2 || record.garments.length !== 2)
    throw Error('Wrong garment measurements.');
  for (const [i, name] of ['Training tee','Gym shorts'].entries()) {
    const g = quality.garments[i], cut = record.garments[i];
    if (g.mesh !== name || cut.name !== name || g.welded !== cut.welded ||
        g.triangles !== cut.triangles || g.boundary_edges !== cut.rim_vertices ||
        g.uv_collapsed !== 0 || g.uv_reverse_winding !== 0 ||
        g.samples.length !== 97 || g.samples.some((r,k) => r.seconds !== k/24 ||
          !Number.isFinite(r.min_area_mm2) || r.min_area_mm2 <= 0))
      throw Error('Incomplete or damaged ' + name + ' surface.');
  }
  const seen = new Set();
  for (const r of screens.samples) {
    if (![r.upright,r.mirrored,r.flipped,r.min_right_px,r.min_down_px,r.min_border_px].every(Number.isFinite) ||
        Math.min(r.min_right_px,r.min_down_px,r.min_border_px) <= 0 ||
        r.upright <= Math.max(0,r.mirrored,r.flipped))
      throw Error('Clipped or reversed shirt print.');
    seen.add([r.view,r.width,r.time].join('/'));
  }
  for (const view of ['chest','back-print']) {
    for (let k=0;k<=96;k++) {
      if (!seen.has([view,960,k/24].join('/')) ||
          ([0,30,48,66,96].includes(k) && !seen.has([view,320,k/24].join('/'))))
        throw Error('Incomplete shirt print comparison.');
    }
  }
}

// Every exposed control must be positive in both bands, including the
// interleaved cameras that saw the inside of the original head.
export function checkCoverage(sha, coverage) {
  const seen = new Set(), counts = [0,0,0,0];
  for (const {seconds,width,angle,elevation,control,dressed} of coverage.samples) {
    const offset = angle%15 === 7.5;
    const group = elevation === undefined ? 0 : width===1920 ? 3 : offset ? 2 : 1;
    const angles = offset ? [-14,-6,23,38] : [-12,15,30,45];
    if (![seconds,width,angle].every(Number.isFinite) || seconds<0 || seconds>4 ||
        angle<0 || angle>=360 || ![320,960,1440,1920].includes(width) ||
        (group===3 && (![1.875,2,2.125].includes(seconds) || ![36,37,38,39,40].includes(elevation) ||
          ![0,3.75,7.5,11.25,15,345,348.75,352.5,356.25].includes(angle))) ||
        ((group===1 || group===2) && (width>960 || !angles.includes(elevation) || angle%15!==(offset ? 7.5 : 0))) ||
        ![control.torso,control.hips].every(n => Number.isInteger(n) && n>0) ||
        dressed.torso!==0 || dressed.hips!==0) throw Error('Failed athlete coverage view.');
    counts[group]++;
    seen.add([seconds,width,angle,elevation].join('/'));
  }
  if (coverage.model!==sha || coverage.near!==.05 || seen.size!==5175 ||
      counts[0]!==1584 || counts[1]!==1728 || counts[2]!==1728 || counts[3]!==135)
    throw Error('Incomplete athlete coverage sweep.');
}

export function checkNative(sha, native) {
  const pairs = ['tee_body','shorts_body','tee_shorts','tee_self','shorts_self',
    'eyes_body','eyes_self','eyes_tee','eyes_shorts'];
  const clear = row => pairs.every(key => row[key]===0);
  const close = v => Number.isFinite(v) && v>=0 && v<1e-5;
  const matches = errors => errors.length===4 && errors.every(close);
  const compared = native.samples.filter(r => r.chromium);
  const witnesses = [native.depth_witnesses,native.tilted_witnesses,native.socket_witnesses];
  if (native.glb_sha256!==sha || native.native!=='PASS' || native.fit==='PARTIAL' ||
      native.surface_order.join('/')!=='Human/Training tee/Gym shorts/Graphite eyes' ||
      native.panel_orientation!=='PASS' || !close(native.max_error_m) || !close(native.chromium_max_error_m) ||
      native.loop_error_m.length!==4 || native.loop_error_m.some(v => v!==0) ||
      !(native.min_waist_overlap_mm>0 && native.min_above_knee_mm>0) || !clear(native.max_pairs) ||
      witnesses.some((rows,i) => rows.length!==[2,7,12][i] || rows.some(w => w.covered!==true)) ||
      native.socket_witnesses.some(w => w.layer!==3 || !(w.insert_m>0 && w.insert_m<w.body_m)) ||
      new Set(native.samples.map(r => r.seconds.toFixed(10))).size!==433 ||
      native.samples.some(r => !clear(r.pairs) || !matches(r.surface_error_m)) ||
      native.chromium_frames!==97 || compared.length!==97 || compared.some(({seconds,chromium:c},i) =>
        seconds!==i/24 || c.frame!==i || !matches(c.blender_m) || !matches(c.decoded_m)))
    throw Error('Incomplete native athlete measurements.');
}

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
  const reports = ['v9-native.json','geometry.json','quality.json','screens.json','v9.glb.gltf.json','coverage.json'];
  const [native, geometry, quality, screens, validation, coverage] = await Promise.all(reports.map(async name =>
    decode(await checked(proof + name, member('checks/' + name)))));
  checkFabric(record, quality, screens);
  checkNative(asset.sha, native);
  checkCoverage(asset.sha, coverage);
  const {control, dressed} = geometry.coverage;
  if (geometry.parent !== record.parent.sha256 || geometry.v7_matching_buffers !== 291 ||
      geometry.model !== asset.sha || geometry.graphite !== record.source.sha256 ||
      geometry.unchanged_from_wrist !== 489 || !(control.torso > 0 && control.hips > 0) ||
      dressed.torso !== 0 || dressed.hips !== 0 ||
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
      if (record.inserts.name!=='Graphite eyes' || record.inserts.joint!==103 ||
          record.inserts.vertices!==2352 || record.inserts.triangles!==4552)
        throw Error('Wrong graphite presentation.');
      await Promise.all([source(record.source), source(record.parent), source(record.parent_record),
        ...record.notices.map(r => checked(folder + r.path, r.sha256))]);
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

// Export provenance describes how the model was made. The separately pinned
// review binds it to the measured native, browser, print and coverage checks.
import {sha256} from './review/packet.js';

export const base = '../outputs/realistic-athlete/';
export const proof = base + 'apparel-v11-proof/';
const manifest = 'a553ee4aef51444509fa6cd83ae238efb87ed1f1406ef72a5d68894f16e6ff9c';
const studies = {
  v13: {folder:base+'apparel-v13-proof/', bind:'bind-v13.json', validation:'v13.glb.gltf.json',
    pin:'9ca63c96d32e899a48bd97857f5041db3cd0eb046b33fc82557ea474502e0907'},
  v14: {folder:base+'apparel-v14-proof/', bind:'bind-v14.json', validation:'v14.glb.gltf.json', panel:'panel.json',
    pin:'331548be9710cb4488c66241ebe07e71a91b4d0a3b69b2b061b3231fcc873867'},
  v15: {folder:base+'apparel-v15-proof/', bind:'bind-v15.json', validation:'v15.glb.gltf.json', panel:'paired.json',
    pin:'d89e65ab4ceac7361b35ec6e0ba058fc36a4c6ab3ab097bd7d3bafdbabf47e4d'},
  v16: {folder:base+'apparel-v16-proof/', bind:'bind-v16.json', validation:'v16.glb.gltf.json', panel:'profile.json',
    pin:'ada5ab7fd52da3c3395fc4f547147debead1102a97d99c040c22a6dedc128d3f'}
};
export const proofFolder = asset => asset.id === 'fit' ? studies[asset.revision].folder : proof;
const decode = bytes => JSON.parse(new TextDecoder().decode(bytes));

// Check the measurements behind the swatches and the physical panel, not
// just the native summary or the orientation of a cropped screenshot.
export function checkPrints({print_readback:print}, native) {
  const positive = n => Number.isFinite(n) && n > 0;
  const measured = sample => Number.isInteger(sample.texels) && sample.texels > 0 &&
    sample.median_srgb.length === 3 && sample.median_srgb.every(n => Number.isFinite(n) && n>=0 && n<=255) &&
    positive(sample.median_linear_y) && sample.median_linear_y <= 1;
  if (!measured(print.fabric)) throw Error('Missing shirt albedo.');
  for (const [name,sign] of [['chest',1],['back',-1]]) {
    const panel = print.panels[name];
    const [x,y] = panel.standing_center_m;
    const {orange, cream} = panel.inks;
    const brighter = ink => measured(ink) && ink.median_linear_y > print.fabric.median_linear_y;
    if (!brighter(orange) || (sign<0 && !brighter(cream)) || !(sign>0 ? positive(x) : x===0) ||
        !positive(y) || !positive(panel.triangles) || panel.size_mm.length!==2 ||
        !panel.size_mm.every(positive) || !Number.isFinite(panel.max_xy_error_m) ||
        !(panel.max_xy_error_m>=0 && panel.max_xy_error_m<=1e-6))
      throw Error('Invalid shirt print measurement.');
    for (const {seconds,prints} of native.samples) {
      const {minima:m,center_m:center,dx_m,dy_m,normal_z,triangles} = prints[name];
      if (!(triangles >= panel.triangles) || !positive(sign*dx_m) || !positive(dy_m) ||
          !positive(sign*normal_z) || !positive(m.outward_z) || !positive(m.right_mm_per_texel) ||
          !positive(m.up_mm_per_texel) || (sign>0 && !positive(m.left_of_midline_mm)) ||
          (seconds===0 && !(Math.hypot(x-center[0],y-center[1]) < 1e-5)))
        throw Error('Misplaced or reversed shirt panel.');
    }
  }
}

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

// Both of these sweeps keep the eyes in the control. Low angles look
// through the sleeves and thigh openings where level views miss the fold.
export const openingViews = {
  oblique: {
    times:[.9375,1.5625,1.8125,1.96875,2.03125,2.1875,2.4375,3.0625],
    widths:[1440,320],
    elevations:[-16.5,-9.5,10.5,26.5,34.5,36.5,37.5,38.5,39.5,41.5,49.5],
    angles:[1.875,5.625,9.375,13.125,57,83.5,134,184,243,276.5,305,346.875,354.375]
  },
  extended: {
    times:[4/3,77/48,1.76,1.86,1.92,1.99,2],
    widths:[1440],
    elevations:[-18,-17,-16,-15,-13,-7,0,8,11,14,19,25,31,34,36,39,43,47,50],
    angles:[0,3,4.5,6,7,8,10,12,15,21,27,42,60,72,80,82,84,86,88,95,108,116,126,135,
      144,170,192,220,234,245,252,260,270,274,276,278,280,292,302,324,338,345,350,352,353,354,355.5,357]
  }
};

export function checkOpenings(sha, report) {
  if (report.model!==sha || report.near!==.05 || report.samples.length!==2288+6384)
    throw Error('Incomplete garment opening measurements.');
  const expected = new Set();
  for (const grid of Object.values(openingViews)) {
    for (const t of grid.times) for (const w of grid.widths)
      for (const e of grid.elevations) for (const a of grid.angles)
        expected.add([t,w,e,a].join('/'));
  }
  for (const {seconds,width,elevation,angle,control,dressed} of report.samples) {
    const view = [seconds,width,elevation,angle];
    if (!view.every(Number.isFinite) || !expected.delete(view.join('/')) ||
        ![control.torso,control.hips].every(n => Number.isInteger(n) && n>0) ||
        dressed.torso!==0 || dressed.hips!==0)
      throw Error('Failed garment opening view.');
  }
  if (expected.size) throw Error('Missing garment opening view.');
}

// Replay each previously exposed pixel against the original, unmasked
// triangle, then require the appropriate garment in front of it.
export function checkRays(sha, witness) {
  const remaining = new Map([['collar',92],['sleeves',56],['leg_hems',91],['waist',6]]);
  const poses = new Set(witness.poses.map(p => p.seconds));
  const seen = new Set();
  if (witness.model!==sha || witness.rays.length!==245 || poses.size!==11 ||
      witness.poses.length!==11 || witness.poses.some(p => !Number.isFinite(p.seconds) ||
        p.error_m.length!==4 || p.error_m.some(v => !(v>=0 && v<1e-5)) ||
        Object.values(p.pairs).length!==9 || Object.values(p.pairs).some(v => v!==0)))
    throw Error('Incomplete garment ray measurements.');
  for (const r of witness.rays) {
    const layer = r.region==='collar' || r.region==='sleeves' ? 1 : 2;
    if (!poses.has(r.seconds) || !Number.isInteger(r.index) || r.index<0 || r.index>=245 ||
        seen.has(r.index) || !remaining.get(r.region) || r.layer!==layer ||
        !Number.isInteger(r.body_face) || r.body_face<0 || r.body_face!==r.original_face ||
        !Number.isInteger(r.cloth_face) || r.cloth_face<0 ||
        ![r.cloth_m,r.body_m].every(Number.isFinite) || !(r.cloth_m>0 && r.cloth_m<r.body_m))
      throw Error('Failed garment ray replay.');
    seen.add(r.index);
    remaining.set(r.region,remaining.get(r.region)-1);
  }
}

const pairs = ['tee_body','shorts_body','tee_shorts','tee_self','shorts_self',
  'eyes_body','eyes_self','eyes_tee','eyes_shorts'];
const surfaceTriangles = [105776,21118,11597,4552];

export function checkBind(sha, bind) {
  if (bind.model !== sha || bind.source !== 'Chromium' || bind.public_ready !== false ||
      bind.human_review !== 'pending' || bind.joints.length !== 163 ||
      bind.joints.some((j,i) => j.slot!==i || !Number.isInteger(j.node) || j.node<0 || !j.name) ||
      new Set(bind.joints.map(j=>j.node)).size!==163 || new Set(bind.joints.map(j=>j.name)).size!==163 ||
      bind.joints[103].name!=='head' || bind.joints[54].name!=='wrist.L' || bind.joints[80].name!=='wrist.R' ||
      bind.meshes.length !== 4 || !bind.meshes.every((m,i) => m.skin===0 && m.mesh===i && m.triangles===surfaceTriangles[i]) ||
      bind.max_error_m.length !== 4 || !bind.max_error_m.every(x => Number.isFinite(x) && x>=0 && x<1e-5) ||
      !pairs.every(k => bind.results[k]?.nonadjacent_bvh===0 && bind.results[k].proper===0 &&
        bind.results[k].components.length===0 && bind.results[k].non_strict.length===0))
    throw Error('Incomplete or intersecting unanimated athlete.');
}

export function checkFitPrints(sha, prints) {
  if (prints.model !== sha || prints.samples.length !== 194 || prints.art_quality !== 'PARTIAL' ||
      prints.appearance !== 'pending' || prints.movement !== 'pending' ||
      prints.human_review !== 'pending' || prints.public_ready !== false)
    throw Error('Wrong fitted shirt review.');
  for (const [i,s] of prints.samples.entries()) {
    const back = i%2===1;
    const close = back ? 'back-print' : 'chest';
    const views = new Set([960,320].flatMap(w => [
      [w,back ? 'rear' : 'front','normal'], [w,close,'normal'], [w,close,'detail'], [w,close,'albedo']
    ].map(v => v.join('/'))));
    if (s.time !== Math.floor(i/2)/24 || s.panel !== (back ? 'back' : 'chest') ||
        s.views.length !== views.size || s.views.some(v =>
          !views.delete([v.width,v.camera,v.mode].join('/')) ||
          ![v.margin_px,v.upright,v.mirrored,v.flipped].every(Number.isFinite) ||
          !(v.margin_px>0 && v.upright>Math.max(0,v.mirrored,v.flipped))))
      throw Error('Incomplete fitted shirt print review.');
  }
}

// Replay the specific exposures in athlete_apparel_native.py. A second
// copy of a covered pixel cannot substitute for a missing ray. Columns are
// seconds, azimuth, elevation, x, y, original body triangle and nearer layer.
export function nativeWitnessSites() {
  const travel = t => [[t,7.5,38,499,384,62148,3],[t,352.5,38,459,384,9821,3],
    [t,352.5,38,460,384,9821,3]];
  return [
    [[2,0,0,476,655,48631,2],[2,45,0,502,626,48525,2]],
    [[1.625,22.5,-14,570,468,63191,1],[1.625,337.5,-14,389,468,10858,1],
     [2,15,-12,494,642,84092,2],[2,30,-12,502,625,31744,2],
     [2,0,-12,607,499,63097,1],[2,60,45,549,400,9779,1],[2,120,30,550,393,8314,1]],
    [...travel(1.875),[2,7.5,38,498,387,62149,3],[2,7.5,38,499,387,62149,3],
     [2,7.5,38,500,386,62148,3],[2,352.5,38,459,387,9839,3],
     [2,352.5,38,460,387,9820,3],[2,352.5,38,458,386,9821,3],...travel(2.125)]
  ];
}

function coveredWitnesses(native) {
  const groups = [native.depth_witnesses,native.tilted_witnesses,native.socket_witnesses];
  return nativeWitnessSites().every((sites,i) => {
    const expected = new Set(sites.map(row => JSON.stringify(row)));
    const label = ['shorts','cloth','insert'][i];
    if (groups[i].length!==expected.size) return false;
    for (const hit of groups[i]) {
      // The two original shorts probes have a fixed time, elevation and layer.
      if (!Array.isArray(hit.pixel) || hit.pixel.length!==2) return false;
      const layer = i ? hit.layer : 2;
      const key = [i ? hit.seconds : 2,hit.angle,i ? hit.elevation : 0,
        ...hit.pixel,hit.body_face,layer];
      const distance = hit[label+'_m'], face = hit[label+'_face'];
      if (!expected.delete(JSON.stringify(key)) || hit.covered!==true ||
          !Number.isInteger(face) || face<0 || face>=surfaceTriangles[layer] ||
          !Number.isFinite(hit.body_m) ||
          !Number.isFinite(distance) || distance<=0 || distance>=hit.body_m) return false;
    }
    return expected.size===0;
  });
}

export function checkNative(sha, native) {
  const clear = row => pairs.every(key => row[key]===0);
  const close = v => Number.isFinite(v) && v>=0 && v<1e-5;
  const matches = errors => errors.length===4 && errors.every(close);
  const compared = native.samples.filter(r => r.chromium);
  // The 24 fps rows below prove the browser clock. Check the independent
  // 90 Hz Blender grid too. A replacement time must not preserve the count
  // while dropping a between-frame test. The two clocks can differ by ulps.
  const times = new Set(native.samples.map(r => r.seconds.toFixed(12)));
  const grid = Array.from({length:361},(_,i) => (i/90).toFixed(12));
  if (native.glb_sha256!==sha || native.native!=='PASS' ||
      native.fit!=='No sampled BVH overlap and all 21 depth witnesses covered' ||
      native.human_review!=='pending' || native.public_ready!==false ||
      native.surface_order.join('/')!=='Human/Training tee/Gym shorts/Graphite eyes' ||
      native.panel_orientation!=='PASS' || !close(native.max_error_m) || !close(native.chromium_max_error_m) ||
      native.loop_error_m.length!==4 || native.loop_error_m.some(v => v!==0) ||
      !(native.min_waist_overlap_mm>0 && native.min_above_knee_mm>0) || !clear(native.max_pairs) ||
      !coveredWitnesses(native) ||
      times.size!==433 || grid.some(t => !times.has(t)) ||
      native.samples.some((r,i) => !clear(r.pairs) || !matches(r.surface_error_m) ||
        (i>0 && r.seconds<=native.samples[i-1].seconds)) ||
      native.chromium_frames!==97 || compared.length!==97 || compared.some(({seconds,chromium:c},i) =>
        seconds!==i/24 || c.frame!==i || !matches(c.blender_m) || !matches(c.decoded_m)))
    throw Error('Incomplete native athlete measurements.');
}

export function checkShorts(sha, panel, corners, native) {
  const {prior, current} = panel;
  const complete = row => [row.front_span_mm,row.witness_length_mm,row.witness_ring_median].every(
    a => a.length===97 && a.every(x=>Number.isFinite(x) && x>0) && a[0]===a[96]);
  if (panel.model!==sha || panel.control!=='a5a43da7988a58f65c3fcac4b4e63720671f2175797742acaefb60676322cfe7' ||
      panel.frames!==97 || panel.edges!==17583 || panel.unchanged_controls!==291 ||
      panel.unchanged_inner_rows!==1344 || panel.witness_faces.join('/')!=='5208/5211' ||
      !(panel.minimum_face_dot>0 && panel.max_displacement_mm>0 && panel.max_displacement_mm<=15) ||
      !complete(prior) || !complete(current) || panel.new_over_1_8!==0 ||
      !(current.peak>1 && current.peak<prior.peak && current.over_1_8<prior.over_1_8 &&
        current.below_half<prior.below_half && current.front_span_mm[0]===prior.front_span_mm[0] &&
        current.front_span_mm[48]<prior.front_span_mm[48]) ||
      corners.model!==sha || corners.samples.length!==native.samples.length ||
      corners.samples.some((s,k) => s.t!==native.samples[k].seconds ||
        ['Training tee','Gym shorts'].some(name=>s[name].negative!==0 || !(s[name].min_dot>0))))
    throw Error('Incomplete shorts comparison or reversed fabric normals.');
}

// From v15 onward, keep the v13 invariants and explicitly account for
// stitches that were better in v14. Edge lengths alone can miss diagonal shear.
export function checkCuffs(panel) {
  const {control, front_faces, previous, current, prior_regressions, new_vs_previous,
    recovered_vs_previous} = panel.cuffs;
  const track = a => a.length===97 && a.every(x=>Number.isFinite(x) && x>0) && a[0]===a[96];
  const complete = row => [row.perimeter_mm.left,row.perimeter_mm.right,row.panel.minimum_area_ratio,
    row.panel.minimum_stretch,row.panel.maximum_stretch].every(track) &&
    Number.isInteger(row.panel.faces_below_half) && row.panel.faces_below_half>=0 &&
    row.panel.faces_below_half<=front_faces && Number.isInteger(row.below_half) && row.below_half>=0 &&
    Number.isFinite(row.minimum_edge) && row.minimum_edge>0;
  const witness = row => row.minimum.length===3 && row.below_half.length===3 &&
    row.minimum.every((r,i)=>Number.isFinite(r) && r>0 && Number.isInteger(row.below_half[i]) &&
      row.below_half[i]>=0 && row.below_half[i]<=97 && (r<.5)===(row.below_half[i]>0));
  const changes = [...prior_regressions,...new_vs_previous];
  if (control!=='4abcdab00866dd04ccdf7a2dc617dbffcaf515ac61f56b8c1a6cda33512fada6' ||
      front_faces!==1036 || panel.new_below_half!==0 || !complete(previous) || !complete(current) ||
      previous.below_half!==371 || current.below_half!==panel.current.below_half ||
      current.minimum_edge!==panel.current.minimum || !(current.minimum_edge>previous.minimum_edge) ||
      !Number.isInteger(recovered_vs_previous) || recovered_vs_previous>previous.below_half ||
      previous.below_half-recovered_vs_previous+new_vs_previous.length!==current.below_half ||
      !(current.below_half<previous.below_half && current.panel.faces_below_half<previous.panel.faces_below_half) ||
      Math.min(...current.panel.minimum_area_ratio)<=Math.min(...previous.panel.minimum_area_ratio) ||
      Math.min(...current.panel.minimum_stretch)<=Math.min(...previous.panel.minimum_stretch) ||
      prior_regressions.length!==11 || !changes.every(witness) ||
      new Set(changes.map(w=>w.weld.join('/'))).size!==changes.length ||
      prior_regressions.some(({minimum:[a,b,c]})=>a<.5 || b>=.5 || c<.5) ||
      new_vs_previous.some(({minimum:[a,b,c]})=>a>=.5 || b<.5 || c>=.5))
    throw Error('Incomplete cuff strain comparison.');
}

// The v16 profile adds a direct comparison with v15. A nonpositive
// signed step means the sampled upper outline never turns downward.
export function checkProfile(panel) {
  const {control,front_vertices,rear_vertices,front_max_mm,rear_max_mm,prior_below_half,
    recovered,new_below_half,step_px} = panel.profile;
  const track = values => values.length===97 && values[0]===0 && values[96]===0 &&
    values.every(n=>Number.isFinite(n) && n>=0 && n<=15);
  const complete = ({weld,faces,minimum,frames_below_half:times}) =>
    weld.length===2 && weld.every(v=>Number.isInteger(v) && v>=0 && v<5985) && weld[0]<weld[1] &&
    faces.length===2 && faces.every(f=>Number.isInteger(f) && f>=0 && f<11597) && faces[0]<faces[1] &&
    minimum.length===2 && minimum.every(Number.isFinite) && minimum[0]>0 && minimum[0]<.5 && minimum[1]>=.5 &&
    times.length===2 && times[0].length>0 && !times[1].length &&
    times[0].every((f,i,a)=>Number.isInteger(f) && f>0 && f<96 && (!i || f>a[i-1]));
  const improved = row => row.length===2 && row.every(Number.isFinite) && row[0]>0 && row[1]<=0;
  if (control!=='e0fdd2e8ceb8bf8a253ecc8666507879169d71c8bce4d4acfe7f4945696242dd' ||
      front_vertices!==32 || rear_vertices!==84 || !track(front_max_mm) || !track(rear_max_mm) ||
      !(front_max_mm[48]>0) || rear_max_mm.some(value=>value!==0) ||
      prior_below_half!==336 || new_below_half.length!==0 || !recovered.length ||
      recovered.length+panel.current.below_half!==prior_below_half || !recovered.every(complete) ||
      new Set(recovered.map(row=>row.weld.join('/'))).size!==recovered.length ||
      !improved(step_px[960]) || !improved(step_px[320]) ||
      !(panel.cuffs.current.panel.faces_below_half<404))
    throw Error('Incomplete v15 cuff profile comparison.');
}

async function measuredSquat(checked, source, asset, record) {
  const fit = asset.id === 'fit' ? studies[asset.revision] : null;
  const folder = proofFolder(asset);
  const review = decode(await checked(folder + 'manifest.json', fit ? fit.pin : manifest));
  const member = name => review.members[name].sha256;
  if (review.model !== asset.sha || review.variation !== record.variation ||
      review.duration_s !== 4 || review.frames !== 96 || review.fps !== 24 ||
      member(asset.file) !== asset.sha || member(asset.record) !== asset.pin ||
      review.human_review !== 'pending' || review.movement !== 'pending' ||
      review.public_ready !== false || review.appearance !== 'PARTIAL' ||
      review.artwork !== record.art_quality || review.rights !== record.rights ||
      record.notices.some(r => member(r.path) !== r.sha256))
    throw Error('Wrong clothed squat review.');
  const reports = [fit ? 'native.json' : 'v11-native.json','geometry.json','quality.json','screens.json',
    fit ? fit.validation : 'v11.glb.gltf.json','coverage.json','openings.json','witness.json'];
  const read = async name => decode(await checked(folder + name, member('checks/' + name)));
  const [native, geometry, quality, screens, validation, coverage, openings, witness] =
    await Promise.all(reports.map(read));
  if (fit) {
    const [bind, prints] = await Promise.all([fit.bind,'prints.json'].map(read));
    checkBind(asset.sha, bind);
    checkFitPrints(asset.sha, prints);
    if (fit.panel) {
      const [panel, corners] = await Promise.all([fit.panel,'corners.json'].map(read));
      checkShorts(asset.sha, panel, corners, native);
      if (fit.panel!=='panel.json') checkCuffs(panel);
      if (fit.panel==='profile.json') checkProfile(panel);
    }
  }
  checkFabric(record, quality, screens);
  checkNative(asset.sha, native);
  checkPrints(record, native);
  checkCoverage(asset.sha, coverage);
  checkOpenings(asset.sha, openings);
  checkRays(asset.sha, witness);
  const {control, dressed} = geometry.coverage;
  if (geometry.parent !== record.parent.sha256 || geometry.graphite_matching_buffers !== 194 ||
      geometry.wrist_matching_buffers !== 97 || geometry.changed_garment_buffers !== 194 ||
      geometry.replayed_rays !== 245 || geometry.oblique.views !== 2288 || geometry.extended.views !== 6384 ||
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
      if (asset.id === 'clothed' || asset.id === 'fit') {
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
    return {bytes:await checked(folder + asset.file, asset.sha), prints:record.print_readback};
  };
}

import assert from 'node:assert/strict';
import {test} from 'node:test';
import {checkBind, checkCuffs, checkFabric, checkFitPrints, checkNative, checkCoverage, checkOpenings, checkPrints, checkProfile, checkRays, checkShorts, nativeWitnessSites, openingViews} from '../studio/athlete_evidence.js';
import {BufferGeometry, Float32BufferAttribute} from 'three';
import {locatePrint} from '../studio/athlete_shirt.js';

test('the sliding lip must clear the side step at both widths without moving the rear stitches', () => {
  const prior = 'e0fdd2e8ceb8bf8a253ecc8666507879169d71c8bce4d4acfe7f4945696242dd';
  const recovered = [1,3].map(v=>({weld:[v,v+1],faces:[v+10,v+11],minimum:[.48,.52],
    frames_below_half:[[46,47,48,49,50],[]]}));
  const panel = {current:{below_half:334},cuffs:{current:{panel:{faces_below_half:380}}},
    profile:{control:prior, front_vertices:32, rear_vertices:84, prior_below_half:336,
      front_max_mm:Array(97).fill(0),rear_max_mm:Array(97).fill(0),recovered,new_below_half:[],
      step_px:{320:[2.56,-.01],960:[7.81,-.01]}}};
  panel.profile.front_max_mm[48] = 11;
  assert.doesNotThrow(()=>checkProfile(panel));
  for (const damage of [
    p=>p.control='v14', p=>p.rear_max_mm[51]=.01, p=>p.front_max_mm[50]=Infinity,
    p=>p.front_max_mm.pop(), p=>p.step_px[320][1]=.1, p=>p.step_px[960].pop(),
    p=>p.recovered[0].minimum.reverse(), p=>p.recovered[0].frames_below_half[0].push(48),
    p=>p.recovered[1]=p.recovered[0], p=>p.new_below_half.push({}), p=>p.recovered.pop()
  ]) {
    const clone = structuredClone(panel);
    damage(clone.profile);
    assert.throws(()=>checkProfile(clone),/cuff profile/);
  }
});

test('the shorts study needs aligned outward normals and the same standing reference', () => {
  const track = () => Array(97).fill(1);
  const cut = () => ({front_span_mm:track(), witness_length_mm:track(), witness_ring_median:track(),
    peak:1.95,over_1_8:10,below_half:10});
  const panel = {model:'candidate', control:'a5a43da7988a58f65c3fcac4b4e63720671f2175797742acaefb60676322cfe7',
    frames:97,edges:17583,unchanged_controls:291,unchanged_inner_rows:1344,witness_faces:[5208,5211],
    minimum_face_dot:.6,max_displacement_mm:12,new_over_1_8:0,prior:cut(),
    current:{...cut(),peak:1.85,over_1_8:4,below_half:7}};
  panel.current.front_span_mm[48] = .75;
  const native = {samples:[{seconds:0},{seconds:.137}]};
  const pass = () => ({negative:0,min_dot:.1});
  const corners = {model:'candidate', samples:native.samples.map(({seconds:t}) =>
    ({t,'Training tee':pass(),'Gym shorts':pass()}))};
  assert.doesNotThrow(()=>checkShorts('candidate',panel,corners,native));
  for (const change of [
    p=>{p.control='wrong'}, p=>{p.unchanged_controls--}, p=>{p.new_over_1_8=1},
    p=>{p.minimum_face_dot=0}, p=>{p.max_displacement_mm=16}, p=>{p.current.peak=2},
    p=>{p.current.front_span_mm[0]=.7}, p=>{p.prior.witness_length_mm.pop()},
    (p,c)=>{c.samples.pop()}, (p,c)=>{c.samples[1].t=0},
    (p,c)=>{c.samples[1]['Gym shorts'].negative=1}, (p,c)=>{c.samples[0]['Training tee'].min_dot=0}
  ]) {
    const [p,c] = structuredClone([panel,corners]);
    change(p,c);
    assert.throws(()=>checkShorts('candidate',p,c,native),/shorts comparison/);
  }
});

test('the cuff comparison accounts for all three cuts and distinguishes diagonal compression', () => {
  const track = x => Array(97).fill(x);
  const sample = (n,r) => ({below_half:n,minimum_edge:r,perimeter_mm:{left:track(603),right:track(600)},
    panel:{minimum_area_ratio:track(r),minimum_stretch:track(r),maximum_stretch:track(2),faces_below_half:n}});
  const evidence = {new_below_half:0,current:{below_half:361,minimum:.3},cuffs:{
    control:'4abcdab00866dd04ccdf7a2dc617dbffcaf515ac61f56b8c1a6cda33512fada6',front_faces:1036,
    previous:sample(371,.18),current:sample(361,.3),recovered_vs_previous:11,
    prior_regressions:Array.from({length:11},(_,i)=>({weld:[i,i+1],minimum:[.51,.42,.6],below_half:[0,7,0]})),
    new_vs_previous:[{weld:[20,21],minimum:[.43,.51,.47],below_half:[13,0,7]}]
  }};
  assert.doesNotThrow(()=>checkCuffs(evidence));
  for (const corrupt of [
    c=>c.control='different', c=>c.current.perimeter_mm.right.pop(), c=>c.current.panel.minimum_area_ratio[48]=0,
    c=>c.current.panel.minimum_stretch[45]=.12, c=>c.prior_regressions.pop(), c=>c.new_vs_previous.pop(),
    c=>c.new_vs_previous[0].below_half[2]=0, c=>c.recovered_vs_previous=12,
    c=>c.prior_regressions[0].minimum[2]=.49, c=>c.prior_regressions[2].weld=[0,1]
  ]) {
    const copy = structuredClone(evidence);
    corrupt(copy.cuffs);
    assert.throws(()=>checkCuffs(copy),/cuff strain/);
  }
});

test('a clear moving clock cannot stand in for the unanimated garment check', () => {
  const pairs = ['tee_body','shorts_body','tee_shorts','tee_self','shorts_self',
    'eyes_body','eyes_self','eyes_tee','eyes_shorts'];
  const control = {model:'glb',source:'Chromium',public_ready:false,human_review:'pending',
    joints:Array.from({length:163},(_,slot)=>({slot,node:slot,
      name:({54:'wrist.L',80:'wrist.R',103:'head'})[slot] || 'joint'+slot})),
    meshes:[105776,21118,11597,4552].map((triangles,mesh)=>({mesh,skin:0,triangles})),max_error_m:[0,0,0,0],
    results:Object.fromEntries(pairs.map(k=>[k,{nonadjacent_bvh:0,proper:0,components:[],non_strict:[]}]))};
  assert.doesNotThrow(()=>checkBind('glb',control));
  for (const change of [
    d=>{d.model='wrong'}, d=>{d.source='standing'}, d=>{d.joints.pop()},
    d=>{d.meshes[1].skin=1}, d=>{d.meshes[0].triangles--}, d=>{d.joints[54].name='wrong'},
    d=>{d.joints[2].node=1}, d=>{d.max_error_m[3]=1e-5}, d=>{d.max_error_m[1]=NaN},
    d=>{delete d.results.tee_self}, d=>{d.results.shorts_body.nonadjacent_bvh=1},
    d=>{d.results.tee_body.proper=410}, d=>{d.results.tee_self.components.push({})},
    d=>{d.results.shorts_self.non_strict.push([3,4])}
  ]) {
    const damaged = structuredClone(control);
    change(damaged);
    assert.throws(()=>checkBind('glb',damaged),/unanimated/);
  }
});

test('the fitted shirt needs each camera, width and lighting mode once per panel and instant', () => {
  const samples = Array.from({length:194},(_,i) => {
    const back = i%2===1, panel = back ? 'back' : 'chest';
    const views = [960,320].flatMap(width => ['normal','normal','detail','albedo'].map((mode,k) => ({
      width,mode,camera:k ? (back ? 'back-print' : 'chest') : (back ? 'rear' : 'front'),
      margin_px:5,upright:.8,mirrored:.3,flipped:.4
    })));
    return {time:Math.floor(i/2)/24,panel,views};
  });
  const check = (changes={}) => checkFitPrints('model',{model:'model',samples,art_quality:'PARTIAL',
    appearance:'pending',movement:'pending',human_review:'pending',public_ready:false,...changes});
  assert.doesNotThrow(check);
  for (const changes of [{art_quality:'PASS'},{appearance:'approved'},{movement:'approved'},
    {human_review:undefined},{public_ready:true}]) assert.throws(()=>check(changes),/Wrong fitted/);
  const views = samples[193].views;
  views[7] = views[6];
  assert.throws(check,/Incomplete/);
});

test('print focus interpolates the indexed UV triangle and refuses ambiguous artwork', () => {
  const g = new BufferGeometry();
  g.setAttribute('uv',new Float32BufferAttribute([0,0, 2/2048,0, 0,2/1024],2));
  g.setIndex([2,1,0]);
  assert.deepEqual(locatePrint(g,0,0),[[2,.25],[1,.25],[0,.5]]);
  assert.throws(() => locatePrint(g,1,1),/Missing/);
  g.setIndex([2,1,0, 1,0,2]);
  assert.throws(() => locatePrint(g,0,0),/Overlapping/);
  g.setIndex([1,1,1]);
  assert.throws(() => locatePrint(g,0,0),/Missing/);
});

test('ink measurements and every native panel must agree with the physical placement', () => {
  const color = (median_srgb,median_linear_y) => ({texels:100,median_srgb,median_linear_y});
  const panel = x => ({standing_center_m:[x,1.3],size_mm:[100,60],max_xy_error_m:1e-7,
    triangles:25,inks:{orange:color([232,84,24],.23)}});
  const panels = {chest:panel(.09),back:panel(0)};
  panels.back.inks.cream = color([236,204,168],.64);
  const print_readback = {fabric:color([36,37,39],.018),panels};
  const posed = sign => ({triangles:26,center_m:[sign>0 ? .09 : 0,1.3,.08*sign],
    dx_m:sign*.03,dy_m:.04,normal_z:sign*.8,
    minima:{outward_z:.2,right_mm_per_texel:.6,up_mm_per_texel:.5,left_of_midline_mm:30}});
  const native = {samples:[0,1.25,2,2.75,4].map(seconds =>
    ({seconds,prints:{chest:posed(1),back:posed(-1)}}))};
  assert.doesNotThrow(() => checkPrints({print_readback},native));
  for (const change of [
    p => {p.fabric.median_srgb[2]=256}, p => {p.panels.back.inks.cream.texels=0},
    p => {p.panels.chest.inks.orange.median_linear_y=.01}, p => {p.panels.chest.standing_center_m[0]=-.09},
    p => {p.panels.back.max_xy_error_m=.001}, p => {p.panels.chest.size_mm[0]=0}
  ]) {
    const copy = structuredClone(print_readback);
    change(copy);
    assert.throws(() => checkPrints({print_readback:copy},native),/shirt/);
  }
  for (const change of [
    r => {r[0].prints.chest.center_m[0]=0}, r => {r[1].prints.chest.minima.left_of_midline_mm=0},
    r => {r[2].prints.back.minima.outward_z=-.1}, r => {r[2].prints.back.normal_z=.5},
    r => {r[3].prints.back.dx_m=.05}, r => {r[4].prints.chest.minima.up_mm_per_texel=NaN}
  ]) {
    const copy = structuredClone(native);
    change(copy.samples);
    assert.throws(() => checkPrints({print_readback},copy),/shirt/);
  }
});

// Synthetic measurements keep the negative cases independent of private art.
test('a closer cloth hit must cover the same body face for every prior ray', () => {
  const poses = Array.from({length:11},(_,k) => ({seconds:k/4,error_m:[0,0,0,0],pairs:Array(9).fill(0)}));
  const rays = [];
  for (const [region,n,layer] of [['collar',92,1],['sleeves',56,1],['leg_hems',91,2],['waist',6,2]]) {
    for (let k=0;k<n;k++) rays.push({region,layer,index:rays.length,seconds:k%11/4,
      body_face:k,original_face:k,cloth_face:k+10,body_m:2,cloth_m:1.98});
  }
  const control = {model:'glb',poses,rays};
  assert.doesNotThrow(()=>checkRays('glb',control));
  for (const damage of [
    d=>d.rays.pop(), d=>{d.rays[100].index=0}, d=>{d.rays[0].original_face++},
    d=>{d.rays[11].cloth_m=2}, d=>{d.rays[100].layer=2}, d=>{d.rays[242].region='collar'},
    d=>{d.poses[2].pairs[1]=1}, d=>{d.poses[3].error_m[2]=1e-5}, d=>{d.model='other'}
  ]) {
    const trial = structuredClone(control);
    damage(trial);
    assert.throws(()=>checkRays('glb',trial),/ray/);
  }
});

function reports() {
  const model = 'a'.repeat(64);
  const garments = ['Training tee','Gym shorts'].map((name,i) =>
    ({name, welded:50+i, triangles:75+i, rim_vertices:10+i}));
  const record = {model:{sha256:model}, garments};
  const quality = {model, garments:garments.map(g => ({
    mesh:g.name, welded:g.welded, triangles:g.triangles, boundary_edges:g.rim_vertices,
    uv_collapsed:0, uv_reverse_winding:0,
    samples:Array.from({length:97},(_,k) => ({seconds:k/24,min_area_mm2:.1}))
  }))};
  const screens = {model,samples:[]};
  for (const view of ['chest','back-print']) {
    for (const width of [960,320]) {
      for (let k=0;k<=96;k++) {
        if (width === 960 || [0,30,48,66,96].includes(k))
          screens.samples.push({view,width,time:k/24,min_right_px:10,min_down_px:10,
            min_border_px:2,upright:.9,mirrored:.4,flipped:.1});
      }
    }
  }
  return [record, quality, screens];
}

test('both prints and welded garments must belong to the same measured model', () => {
  assert.doesNotThrow(() => checkFabric(...reports()));
  for (const i of [1,2]) {
    const args = reports();
    args[i].model = 'b'.repeat(64);
    assert.throws(() => checkFabric(...args), /Wrong garment/);
  }
});

test('a correct model hash cannot excuse a collapsed, reversed or incomplete garment', () => {
  for (const damage of [
    g => g.uv_reverse_winding++, g => g.uv_collapsed++, g => g.boundary_edges--,
    g => g.welded--, g => g.triangles--, g => g.samples.pop(),
    g => {g.samples[32] = g.samples[31]}, g => {g.samples[1].min_area_mm2 = 0}
  ]) {
    const args = reports();
    damage(args[1].garments[1]);
    assert.throws(() => checkFabric(...args),/Gym shorts surface/);
  }
});

test('partial, clipped and mirrored shirt views fail at either resolution', () => {
  for (const view of ['chest','back-print']) for (const width of [960,320]) {
    for (const change of [{time:0},{min_border_px:-1},{min_right_px:0},{min_down_px:0},
      {flipped:.95},{mirrored:.9},{upright:null}]) {
      const args = reports();
      const rows = args[2].samples;
      Object.assign(rows.find(r => r.view === view && r.width === width && r.time === 2),change);
      assert.throws(() => checkFabric(...args), /shirt print/);
    }
  }
});

test('the native sweep includes every layer, frame, penetration check and socket ray', () => {
  const pairs = Object.fromEntries(['tee_body','shorts_body','tee_shorts','tee_self','shorts_self',
    'eyes_body','eyes_self','eyes_tee','eyes_shorts'].map(name => [name,0]));
  const zero = [0,0,0,0];
  const times = new Set([...Array.from({length:361},(_,i)=>i/90),...Array.from({length:97},(_,i)=>i/24)]);
  const rays = nativeWitnessSites().map((sites,i) => sites.map(([seconds,angle,elevation,x,y,body_face,layer]) => {
    const label = ['shorts','cloth','insert'][i];
    return {angle,pixel:[x,y],body_face,covered:true,body_m:3,[label+'_m']:2,[label+'_face']:0,
      ...(i ? {seconds,elevation,layer} : {})};
  }));
  assert.deepEqual(rays.map(rows=>rows.length),[2,7,12]);
  const native = {glb_sha256:'model',native:'PASS',human_review:'pending',public_ready:false,
    fit:'No sampled BVH overlap and all 21 depth witnesses covered',
    surface_order:['Human','Training tee','Gym shorts','Graphite eyes'],
    max_error_m:0,chromium_max_error_m:0,chromium_frames:97,panel_orientation:'PASS',
    loop_error_m:zero,min_waist_overlap_mm:4,min_above_knee_mm:100,max_pairs:pairs,
    depth_witnesses:rays[0],tilted_witnesses:rays[1],socket_witnesses:rays[2],
    samples:[...times].sort((a,b)=>a-b).map(seconds => ({
      seconds,pairs,surface_error_m:zero,chromium:Number.isInteger(seconds*24) ?
        {frame:seconds*24,blender_m:zero,decoded_m:zero} : null
    }))};
  assert.doesNotThrow(()=>checkNative('model',native));
  for (const damage of [
    d=>{delete d.fit}, d=>{d.fit='Measured'}, d=>{d.human_review='approved'}, d=>{delete d.public_ready},
    d=>{d.samples[1].seconds+=.001}, d=>{[d.samples[1],d.samples[2]]=[d.samples[2],d.samples[1]]},
    d=>d.samples.pop(), d=>d.socket_witnesses.pop(), d=>{d.socket_witnesses[1].insert_m=3},
    d=>{d.depth_witnesses[1]=d.depth_witnesses[0]}, d=>{d.tilted_witnesses[3]=d.tilted_witnesses[4]},
    d=>{d.socket_witnesses[0]=d.socket_witnesses[9]}, d=>{d.depth_witnesses[0].shorts_m=3},
    d=>{d.tilted_witnesses[1].cloth_m=NaN}, d=>{d.socket_witnesses[3].body_face++},
    d=>{d.tilted_witnesses[0].pixel[0]++}, d=>{delete d.tilted_witnesses[2].cloth_face},
    d=>{d.depth_witnesses[1].shorts_face=11597}, d=>{d.tilted_witnesses[0].cloth_face=21118},
    d=>{d.tilted_witnesses[2].cloth_face=11597}, d=>{d.socket_witnesses[0].insert_face=4552},
    d=>{d.samples[2].pairs={...pairs,eyes_body:1}},d=>{d.tilted_witnesses[3].covered=false},
    d=>{d.samples[0].chromium.decoded_m=[0,0,0,1e-5]},d=>{d.samples[0].chromium.frame=1},
    d=>{d.max_pairs={...pairs,shorts_body:1}},d=>{d.surface_order.pop()}
  ]) {
    const other = structuredClone(native);
    damage(other);
    assert.throws(()=>checkNative('model',other),/native athlete/);
  }
});

test('even one marked pixel in the 1920 holdout blocks the clothed preview', () => {
  const samples = [];
  const add = (seconds,width,angle,elevation) => samples.push({seconds,width,angle,elevation,
    control:{torso:200,hips:100},dressed:{torso:0,hips:0}});
  for (const seconds of [0,.5,.75,1,1.25,1.375,1.5,1.75,1.85,1.95,2,2.05,2.15,2.25,2.625,2.75,3,3.5,4])
    for (const width of ([1.5,1.75,2].includes(seconds) ? [960,320,1440,1920] : [960,320]))
      for (const angle of [...Array.from({length:24},(_,i)=>i*15),70,78,80,82,85,88,272,275,278,280,282,290])
        add(seconds,width,angle);
  for (const offset of [0,7.5])
    for (const seconds of (offset ? [.5,.875,1.375,1.625,1.875,2,2.125,2.375,3.5] : [0,.75,1.25,1.5,1.75,2,2.25,2.75,4]))
      for (const width of [320,960]) for (const elevation of (offset ? [-14,-6,23,38] : [-12,15,30,45]))
        for (let angle=offset;angle<360;angle+=15) add(seconds,width,angle,elevation);
  for (const seconds of [1.875,2,2.125]) for (const elevation of [36,37,38,39,40])
    for (const angle of [0,3.75,7.5,11.25,15,345,348.75,352.5,356.25]) add(seconds,1920,angle,elevation);
  const check = () => checkCoverage('model',{model:'model',near:.05,samples});
  assert.doesNotThrow(check);
  const witness = samples.find(s=>s.width===1920 && s.seconds===2 && s.angle===7.5 && s.elevation===38);
  witness.dressed.torso++;
  assert.throws(check,/coverage/);
  witness.dressed.torso--;
  witness.control.hips=0;
  assert.throws(check,/coverage/);
  witness.control.hips=1;
  samples[2]=samples[3];
  assert.throws(check,/coverage/);
});

test('both opening sweeps require exact angles, controls, times and zero exposed pixels', () => {
  const samples = [];
  for (const {times,widths,angles,elevations} of Object.values(openingViews)) {
    for (const seconds of times) for (const width of widths)
      for (const angle of angles) for (const elevation of elevations)
        samples.push({seconds,width,angle,elevation,control:{hips:123,torso:234},dressed:{hips:0,torso:0}});
  }
  const report = {model:'athlete',near:.05,samples};
  assert.doesNotThrow(() => checkOpenings('athlete', report));
  for (const [seconds,angle,elevation,band] of [[1.96875,5.625,-16.5,'hips'],[1.99,21,-17,'torso']]) {
    const r = samples.find(row => row.seconds===seconds && row.angle===angle &&
      row.elevation===elevation && row.width===1440);
    assert.ok(r);
    for (const [target,key,value] of [[r.dressed,band,1],[r.control,band,0],[r,'angle',angle+.1],
      [r,'seconds',String(seconds)],[r,'width',960]]) {
      const old = target[key];
      target[key] = value;
      assert.throws(() => checkOpenings('athlete',report),/opening/);
      target[key] = old;
    }
  }
  assert.throws(() => checkOpenings('different', report),/opening/);
  assert.throws(() => checkOpenings('athlete', {...report,near:.1}),/opening/);
  samples[0] = samples[1];
  assert.throws(() => checkOpenings('athlete',report),/opening/);
  samples.pop();
  assert.throws(() => checkOpenings('athlete',report),/opening/);
});

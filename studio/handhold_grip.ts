/** MPFB adapter to the pinned MIT solver. All positions are metres. */
import { Matrix4, Vector3 } from '../work/hand-research/handhold/node_modules/three/build/three.module.js';
import { buildHandModel } from '../work/hand-research/handhold/src/core/hand/build';
import { indexDofs, poseMatrices, type JointDof } from '../work/hand-research/handhold/src/core/hand/model';
import { GraspObject } from '../work/hand-research/handhold/src/core/grasp/object';
import { solveGrasp } from '../work/hand-research/handhold/src/core/grasp/solver';

type XYZ = [number, number, number];
type Axis = Omit<JointDof, 'axis'> & { axis: XYZ };
interface Digit {
  names: string[];
  joints: XYZ[];
  tip: XYZ;
  radii: number[];
  dofs: Axis[][];
}
interface Hand {
  wrist: string;
  side: 'L' | 'R';
  frame: {up: XYZ; normal: XYZ; across: XYZ};
  fingers: Record<string, Digit>;
  palm_center: XYZ;
  palm_spheres: {center: XYZ; radius: number}[];
}
interface Request {
  schema: string;
  equipment: {positions: number[]; indices: number[]};
  hands: Record<Hand['side'], Hand>;
  targets: {id: string; side: Hand['side']; equipment_from_wrist: number[][];
    grip_point: XYZ; grip_normal: XYZ; gravity: XYZ}[];
}

function vector(values: XYZ) {
  if (values.length !== 3 || !values.every(Number.isFinite)) throw Error('Expected three finite coordinates');
  return new Vector3(...values);
}

function handModel(hand: Hand) {
  const joints: Record<string, Digit> = hand.fingers;
  if (hand.wrist !== `wrist.${hand.side}` || Object.keys(joints).length !== 5) {
    throw Error('Missing named anatomical wrist or digits');
  }
  const fingers = Object.entries(joints).map(([name, f]) => ({
    name, isThumb:name === 'thumb', joints:f.joints.map(vector), tip:vector(f.tip), radii:f.radii,
  }));
  const model = buildHandModel({
    wrist:new Vector3(), fingers, up:vector(hand.frame.up), normal:vector(hand.frame.normal),
    side:vector(hand.frame.across), palmOrigin:vector(hand.palm_center),
    palmLength:fingers[2].joints[0].length(),
    palmWidth:fingers[1].joints[0].distanceTo(fingers[4].joints[0]),
    palmSpheres:hand.palm_spheres.map(sphere => ({...sphere, center:vector(sphere.center)})),
    handedness:hand.side === 'L' ? 'left' : 'right',
  });
  model.joints[0].name = hand.wrist;
  // Upstream builds collision spheres. The authoritative pivots and axes come
  // from the checked MPFB skin. Static metacarpals are implicit between wrist
  // and MCP in the solver. They keep their original local transforms in glTF.
  for (const [index, finger] of model.fingers.entries()) {
    const spec = joints[finger.name];
    finger.joints.forEach((joint, link) => {
      const name = `finger${index + 1}-${link + 1}.${hand.side}`;
      if (spec.names[link] !== name) throw Error(`Unexpected MPFB joint order: ${name}`);
      model.joints[joint].name = name;
      model.joints[joint].dofs = spec.dofs[link].map(dof => ({...dof, axis:vector(dof.axis)}));
    });
  }
  model.dofCount = indexDofs(model.joints);
  return model;
}

export async function solve(request: Request) {
  if (request.schema !== 'fms-handhold-targets/1') throw Error('Wrong Handhold request schema');
  const {positions, indices} = request.equipment;
  const object = new GraspObject({positions:new Float32Array(positions), indices:new Uint32Array(indices)});
  const models = {L:handModel(request.hands.L), R:handModel(request.hands.R)};
  const results = [];
  for (const target of request.targets) {
    const model = models[target.side];
    const m = target.equipment_from_wrist;
    if (m.length !== 4 || m.some(row => row.length !== 4 || !row.every(Number.isFinite))) {
      throw Error('Expected finite row-major wrist placement');
    }
    const wrist = new Matrix4().set(
      m[0][0], m[0][1], m[0][2], m[0][3], m[1][0], m[1][1], m[1][2], m[1][3],
      m[2][0], m[2][1], m[2][2], m[2][3], m[3][0], m[3][1], m[3][2], m[3][3],
    );
    if (Math.abs(wrist.determinant() - 1) > 1e-5) throw Error('Wrist placement must be a proper rotation');
    const candidates = await solveGrasp(model, object, {
      wrist, gripPoint:vector(target.grip_point), gripNormal:vector(target.grip_normal),
      gravity:vector(target.gravity), maxResults:1,
    });
    const grasp = candidates[0];
    if (!grasp) {
      results.push({id:target.id, side:target.side, status:'NO CANDIDATE'});
      continue;
    }
    if (!grasp.wrist.equals(wrist)) throw Error('Solver moved a fixed wrist');
    const transforms = poseMatrices(model, grasp.angles);
    const joints = Object.fromEntries(model.joints.map((joint, index) => [joint.name, {
      angles:Array.from(grasp.angles.slice(joint.dofStart, joint.dofStart + joint.dofs.length)),
      equipment_from_posed_bind:wrist.clone().multiply(transforms[index]).elements,
    }]));
    results.push({id:target.id, side:target.side, status:'CANDIDATE',
      wrist:model.joints[0].name, joints,
      proxy:{stable:grasp.stable, palm:grasp.palmTouching, thumb:grasp.thumbTouching,
        fingers:grasp.fingersTouching, segments:grasp.segmentsTouching}});
  }
  return results;
}

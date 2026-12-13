// The comparison uses the embedded, opaque v11 tee atlas. The owner's two
// source PNGs stay outside the server. No extra scene, texture or animation.
import * as THREE from 'three';
import {sha256} from './review/packet.js';

// SHA-256 of the decoded RGBA8 pixels, row zero first (not the PNG hash).
const rgba = '0b036aa0a844b99fff88477c5bd3e8270bb151854dc96f9751e3c32276a1af10';

// Resolve a texel centre to one indexed triangle. Cache the barycentric
// coordinates, never the position, which depends on both skin and morphs.
export function locatePrint(geometry, x, y) {
  const {index, attributes:{uv}} = geometry;
  const point = new THREE.Vector3((x+.5)/2048, (y+.5)/1024, 0);
  const corners = Array.from({length:3}, () => new THREE.Vector3());
  const weights = new THREE.Vector3();
  let hit;
  for (let i=0; i<index.count; i+=3) {
    for (let k=0; k<3; k++) {
      const id = index.getX(i+k);
      corners[k].set(uv.getX(id), uv.getY(id), 0);
    }
    if (!THREE.Triangle.getBarycoord(point, ...corners, weights) ||
        Math.min(weights.x,weights.y,weights.z) < 0) continue;
    if (hit) throw Error('Overlapping shirt print UVs.');
    hit = corners.map((_,k) => [index.getX(i+k), weights.getComponent(k)]);
  }
  if (!hit) throw Error('Missing shirt print UVs.');
  return hit;
}

export async function inspectShirt(mesh) {
  const lit = mesh?.material, map = lit?.map;
  if (map?.matrixAutoUpdate) map.updateMatrix();
  if (!mesh?.isSkinnedMesh || !lit.vertexColors || lit.transparent || lit.opacity !== 1 ||
      !lit.color.equals(new THREE.Color(0xffffff)) || map?.channel !== 0 ||
      map.flipY || map.colorSpace !== THREE.SRGBColorSpace ||
      !map.matrix.equals(new THREE.Matrix3()) || map.image.width !== 2048 || map.image.height !== 1024)
    throw Error('Wrong shirt texture binding.');
  // A decoder can resolve successfully with blank or substituted pixels.
  // Sample the same bitmap that is about to be uploaded to WebGL.
  const canvas = document.createElement('canvas');
  canvas.width = 2048;
  canvas.height = 1024;
  const ctx = canvas.getContext('2d', {willReadFrequently:true});
  ctx.drawImage(map.image,0,0);
  const pixels = ctx.getImageData(0,0,2048,1024).data;
  canvas.width = canvas.height = 0;
  if (await sha256(pixels) !== rgba) throw Error('Changed decoded shirt albedo.');

  const chest = locatePrint(mesh.geometry,628,351);
  const back = locatePrint(mesh.geometry,1536,435);
  const v = new THREE.Vector3();
  let flat;
  return {
    center(front, target) {
      target.set(0,0,0);
      for (const [i,w] of front ? chest : back)
        target.addScaledVector(mesh.getVertexPosition(i,v),w);
      return target.applyMatrix4(mesh.matrixWorld);
    },
    unlit(enabled) {
      if (enabled) flat ??= new THREE.MeshBasicMaterial({
        name:lit.name, map, vertexColors:true, side:lit.side, toneMapped:false, fog:false
      });
      mesh.material = enabled ? flat : lit;
    },
    // releaseModel handles the mounted material and their shared texture.
    // The inactive shader also owns GL bindings, including on context loss.
    retireInactive() {
      (mesh.material === lit ? flat : lit)?.dispose();
    }
  };
}

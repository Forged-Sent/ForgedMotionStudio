import * as THREE from 'three';

// Opt-in development reference, not the production glTF playback path.
// Evaluates reference8 DQS on the selected hand and ordinary runtime4 LBS
// elsewhere. A separate unskinned mesh displays the result in world space.
export class ExactHandReference{
 constructor(mesh,data){
  if(data.schema!=='hand-exact-reference/1'||data.indices.length!==data.weights.length||data.indices.length!==data.joints.length||new Set(data.indices).size!==data.indices.length)throw Error('Invalid reference data');
  if(data.indices.some(i=>!Number.isInteger(i)||i<0||i>=mesh.geometry.attributes.position.count)||data.joints.some(row=>row.length>8||row.some(j=>!Number.isInteger(j)||j<0||j>=mesh.skeleton.bones.length)))throw Error('Reference index outside geometry/skeleton');
  if(data.weights.some((row,i)=>row.length!==data.joints[i].length||row.some(w=>!Number.isFinite(w)||w<0)||Math.abs(row.reduce((a,b)=>a+b,0)-1)>1e-6))throw Error('Invalid reference weights');
  this.source=mesh;this.data=data;this.rest=mesh.geometry.attributes.position.array.slice();
  if(data.names.join('|')!==mesh.skeleton.bones.map(b=>b.userData.name||b.name).map(n=>n.replaceAll('.','')).join('|'))throw Error('Reference bone mapping mismatch');
  this.geometry=new THREE.BufferGeometry();this.geometry.setIndex(mesh.geometry.index.clone());for(const [name,attribute]of Object.entries(mesh.geometry.attributes))if(!['skinIndex','skinWeight'].includes(name))this.geometry.setAttribute(name,attribute.clone());
  this.material=mesh.material.clone();this.material.vertexColors=false;
  this.object=new THREE.Mesh(this.geometry,this.material);this.object.frustumCulled=false;this.object.visible=false;
  const map=new Map();this.weld=new Uint32Array(this.rest.length/3);let count=0;
  for(let i=0;i<this.weld.length;i++){const key=[0,1,2].map(k=>this.rest[i*3+k].toFixed(7)).join(',');if(!map.has(key))map.set(key,count++);this.weld[i]=map.get(key);}
  this.sums=new Float64Array(count*3);this.lookup=new Int32Array(this.weld.length).fill(-1);data.indices.forEach((v,k)=>this.lookup[v]=k);
 }
 update(){
  const start=performance.now(),mesh=this.source,g=mesh.geometry,rest=this.rest,output=this.geometry.attributes.position.array,normal=this.geometry.attributes.normal.array;
  mesh.updateWorldMatrix(true,false);mesh.skeleton.update();
  const prefix=new THREE.Matrix4().multiplyMatrices(mesh.matrixWorld,mesh.bindMatrixInverse);
  const ops=mesh.skeleton.bones.map((bone,k)=>new THREE.Matrix4().copy(prefix).multiply(bone.matrixWorld).multiply(mesh.skeleton.boneInverses[k]).multiply(mesh.bindMatrix));
  if(ops.some(m=>{const e=m.elements;if(e.some(v=>!Number.isFinite(v))||Math.abs(m.determinant()-1)>1e-4)return true;for(let i=0;i<3;i++)for(let j=0;j<3;j++){let dot=0;for(let k=0;k<3;k++)dot+=e[i*4+k]*e[j*4+k];if(Math.abs(dot-(i===j?1:0))>1e-4)return true;}return false;}))throw Error('Reference requires rigid transforms');
  const real=ops.map(m=>new THREE.Quaternion().setFromRotationMatrix(m).normalize().toArray());
  const dual=ops.map((m,k)=>{const t=m.elements,q=real[k],x=t[12],y=t[13],z=t[14];return [.5*(x*q[3]+y*q[2]-z*q[1]),.5*(-x*q[2]+y*q[3]+z*q[0]),.5*(x*q[1]-y*q[0]+z*q[3]),-.5*(x*q[0]+y*q[1]+z*q[2])];});
  const j=g.attributes.skinIndex.array,w=g.attributes.skinWeight.array,qr=[0,0,0,0],qd=[0,0,0,0];
  for(let i=0;i<rest.length/3;i++){
   const x=rest[i*3],y=rest[i*3+1],z=rest[i*3+2],row=this.lookup[i];let px=0,py=0,pz=0;
   if(row<0){for(let k=0;k<4;k++){const a=w[i*4+k],m=ops[j[i*4+k]].elements;px+=a*(m[0]*x+m[4]*y+m[8]*z+m[12]);py+=a*(m[1]*x+m[5]*y+m[9]*z+m[13]);pz+=a*(m[2]*x+m[6]*y+m[10]*z+m[14]);}}
   else{
    const weights=this.data.weights[row],indices=this.data.joints[row],reference=real[indices[weights.indexOf(Math.max(...weights))]];qr.fill(0);qd.fill(0);
    for(let k=0;k<weights.length;k++){const q=real[indices[k]],d=dual[indices[k]],sign=q.reduce((sum,v,a)=>sum+v*reference[a],0)<0?-1:1,weight=weights[k]*sign;for(let a=0;a<4;a++){qr[a]+=weight*q[a];qd[a]+=weight*d[a];}}
    const length=Math.hypot(...qr);if(length<1e-8)throw Error('Degenerate reference quaternion');for(let a=0;a<4;a++){qr[a]/=length;qd[a]/=length;}const dot=qr.reduce((sum,v,k)=>sum+v*qd[k],0);for(let a=0;a<4;a++)qd[a]-=dot*qr[a];
    const tx=2*(qr[1]*z-qr[2]*y),ty=2*(qr[2]*x-qr[0]*z),tz=2*(qr[0]*y-qr[1]*x);
    px=x+qr[3]*tx+qr[1]*tz-qr[2]*ty+2*(qr[3]*qd[0]-qd[3]*qr[0]-qd[1]*qr[2]+qd[2]*qr[1]);
    py=y+qr[3]*ty+qr[2]*tx-qr[0]*tz+2*(qr[3]*qd[1]-qd[3]*qr[1]-qd[2]*qr[0]+qd[0]*qr[2]);
    pz=z+qr[3]*tz+qr[0]*ty-qr[1]*tx+2*(qr[3]*qd[2]-qd[3]*qr[2]-qd[0]*qr[1]+qd[1]*qr[0]);
   }
   output.set([px,py,pz],i*3);
  }
  // Rest-coordinate seam welding; geometry is untouched, only display normals.
  this.sums.fill(0);const tri=this.geometry.index.array;
  for(let f=0;f<tri.length;f+=3){const a=tri[f]*3,b=tri[f+1]*3,c=tri[f+2]*3,ux=output[b]-output[a],uy=output[b+1]-output[a+1],uz=output[b+2]-output[a+2],vx=output[c]-output[a],vy=output[c+1]-output[a+1],vz=output[c+2]-output[a+2],nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx;for(let k=0;k<3;k++){const id=this.weld[tri[f+k]]*3;this.sums[id]+=nx;this.sums[id+1]+=ny;this.sums[id+2]+=nz;}}
  for(let i=0;i<this.weld.length;i++){const k=this.weld[i]*3,l=Math.hypot(this.sums[k],this.sums[k+1],this.sums[k+2])||1;normal.set([this.sums[k]/l,this.sums[k+1]/l,this.sums[k+2]/l],i*3);}
  this.geometry.attributes.position.needsUpdate=true;this.geometry.attributes.normal.needsUpdate=true;this.milliseconds=performance.now()-start;
 }
 dispose(){this.object.removeFromParent();this.geometry.dispose();this.material.dispose();}
}

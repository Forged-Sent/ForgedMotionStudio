// Development-only cubic pose-space evaluator. Exported playback uses standard
// glTF weights; the procedural rule is not claimed to live inside core glTF.
export function correctiveWeights(driver,pose){
 if(driver.schema!=='hand-pose-driver/1')throw Error('Invalid pose driver');
 const allowed=new Set(driver.models.flatMap(m=>m.joints??[1,2,3].map(s=>`finger${m.digit}-${s}.L`)));
 if(Object.keys(pose).some(k=>!allowed.has(k)))throw Error('Unsupported pose coordinate');
 const weights=[1];
 for(const model of driver.models){
  const names=model.joints??[1,2,3].map(s=>`finger${model.digit}-${s}.L`),scale=model.scale??driver.scale;
  const q=names.map(n=>pose[n]??0);
  if(q.some((v,i)=>!Number.isFinite(v)||v<0||v>scale[i]))throw Error('Pose outside construction bounds');
  const x=q.map((v,i)=>v/scale[i]),count=model.coefficients[0].length;
  if(q.every(v=>v===0)){weights.push(...new Array(count).fill(0));continue;}
  const kernel=(model.points??driver.points).map(p=>Math.hypot(...x.map((v,i)=>v-p[i]))**3).concat([1,...x]);
  for(let k=0;k<count;k++)weights.push(kernel.reduce((sum,v,i)=>sum+v*model.coefficients[i][k],0));
 }
 if(weights.some(v=>!Number.isFinite(v)))throw Error('Nonfinite corrective weight');
 return weights;
}

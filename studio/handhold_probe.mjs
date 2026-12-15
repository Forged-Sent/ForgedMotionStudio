/** Isolated upstream feasibility runner. Never loads external models or changes baselines. */
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
const root=resolve(fileURLToPath(import.meta.url),'../..');
const upstream=resolve(root,'work/hand-research/handhold');
const expected='270b74ee4d5c64f8e7d7ac19aea760115d3aba59';
if(execFileSync('git',['-C',upstream,'rev-parse','HEAD'],{encoding:'utf8'}).trim()!==expected) throw Error('Unreviewed upstream revision');
execFileSync('git',['-C',upstream,'diff','--exit-code','HEAD','--','src','scripts','package.json','package-lock.json'],{stdio:'pipe'});
const {runnerImport}=await import('../work/hand-research/handhold/node_modules/vite/dist/node/index.js');
const {module}=await runnerImport(resolve(root,'studio/handhold_probe.ts'),{root:upstream,configFile:false,logLevel:'error'});
await module.main(root,process.argv[2]||'handhold-01',expected);

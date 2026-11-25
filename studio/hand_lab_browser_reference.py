"""Create hash-bound numerical samples for the separate browser comparison."""
import argparse
import json
from pathlib import Path
import re
import numpy as np
from hand_lab_validate import LabClip
from hand_capabilities_validate import sha
from hand_capabilities_validate import masks


def build(run,extended=False):
    if not re.fullmatch(r'deform-[a-z0-9-]+',run):raise ValueError('Invalid lab run')
    root=Path(__file__).resolve().parents[1];folder=root/'outputs/hand-capabilities'/run;out=folder/'browser-reference.json'
    if out.exists():raise FileExistsError(out)
    manifest=json.loads((folder/'manifest.json').read_text());rows={}
    for row in manifest['cases']:
        if Path(row['glb']).name!=row['glb']:raise ValueError('Invalid GLB path')
        path=folder/row['glb']
        if sha(path)!=row['sha256']:raise ValueError('Changed GLB')
        c=LabClip(path);ids=np.unique(np.r_[np.linspace(0,len(c.data['attributes']['POSITION'])-1,2048,dtype=int),14660,56182])
        times=(0,.37,.95,1.5,2.37,3,3.63,4.5,5.05,5.63,6) if extended else (0,1.5,3,4.5,6)
        if extended:ids=np.unique(np.r_[ids,np.flatnonzero(masks(c.data,'L')['hand'])])
        rows[row['id']]=dict(glb_sha256=row['sha256'],indices=ids.tolist(),samples=[dict(time=t,positions=c.posed(t)[ids].tolist()) for t in times])
    out.write_text(json.dumps(dict(manifest_sha256=sha(folder/'manifest.json'),cases=rows),separators=(',',':')))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--extended',action='store_true');a=p.parse_args();build(a.run,a.extended)

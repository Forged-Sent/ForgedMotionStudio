"""Create hash-bound numerical samples for the separate browser comparison."""
import argparse
import json
from pathlib import Path
import re
import numpy as np
from hand_lab_validate import LabClip
from hand_capabilities_validate import sha


def build(run):
    if not re.fullmatch(r'deform-[a-z0-9-]+',run):raise ValueError('Invalid lab run')
    root=Path(__file__).resolve().parents[1];folder=root/'outputs/hand-capabilities'/run;out=folder/'browser-reference.json'
    if out.exists():raise FileExistsError(out)
    manifest=json.loads((folder/'manifest.json').read_text());rows={}
    for row in manifest['cases']:
        if Path(row['glb']).name!=row['glb']:raise ValueError('Invalid GLB path')
        path=folder/row['glb']
        if sha(path)!=row['sha256']:raise ValueError('Changed GLB')
        c=LabClip(path);ids=np.unique(np.r_[np.linspace(0,len(c.data['attributes']['POSITION'])-1,2048,dtype=int),14660,56182])
        rows[row['id']]=dict(glb_sha256=row['sha256'],indices=ids.tolist(),samples=[dict(time=t,positions=c.posed(t)[ids].tolist()) for t in (0,1.5,3,4.5,6)])
    out.write_text(json.dumps(dict(manifest_sha256=sha(folder/'manifest.json'),cases=rows),separators=(',',':')))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',required=True);build(p.parse_args().run)

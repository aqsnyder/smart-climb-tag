# usage: python3 export_stl.py <onshape version id>
# export printable parts of an Onshape version to print-ready STLs (shared transform for cap + mark)
import json, struct, subprocess, sys, urllib.parse
B='https://cad.onshape.com/api/v10'; D='d04091a63351f1b3ff3ee3be'; E='15bdec0e9a38072be9418483'; V=sys.argv[1]
import os
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','stl')+'/'
parts={x['name']:x['partId'] for x in json.loads(subprocess.run(['curl','-sf',f'{B}/parts/d/{D}/v/{V}/e/{E}'],capture_output=True,check=True).stdout)}
want={'Base':'base','Battery door':'battery_door','Bezel ring':'bezel_ring','Button cap (TPU) 1':'button_cap_tpu',
      'Button mark (TPU, contrast colour) 1':'button_mark_tpu','Start chip S':'start_chip_S','Start chip TOP':'start_chip_TOP',
      'Tag back shell':'tag_back_shell','Tag front shell':'tag_front_shell'}
def tris(pid):
    u=f"{B}/partstudios/d/{D}/v/{V}/e/{E}/tessellatedfaces?partId={urllib.parse.quote(pid,safe='')}&chordTolerance=0.02&angleTolerance=0.04363"
    d=json.loads(subprocess.run(['curl','-sf',u],capture_output=True,check=True).stdout)
    return [[(p['x']*1000,p['y']*1000,p['z']*1000) for p in t['vertices']] for b in d['bodies'] for f in b['faces'] for t in f['facets']]
mesh={f:tris(parts[n].strip()) for n,f in want.items()}
def xf(ref, flip):
    P=[v for t in mesh[ref] for v in t]
    cx=(min(p[0] for p in P)+max(p[0] for p in P))/2; cy=(min(p[1] for p in P)+max(p[1] for p in P))/2
    g=lambda v:(v[0]-cx,(-(v[1]-cy)) if flip else v[1]-cy,-v[2] if flip else v[2])
    z0=min(g(v)[2] for v in P)
    return lambda v:(g(v)[0],g(v)[1],g(v)[2]-z0)
T={f:xf(f, f in ('tag_front_shell','button_cap_tpu','battery_door')) for f in mesh}  # door prints lug face down
T['button_mark_tpu']=T['button_cap_tpu']
for f,ts in mesh.items():
    with open(OUT+f+'.stl','wb') as o:
        o.write(f'Onshape {V[:8]} smart-climb-tag'.encode().ljust(80)); o.write(struct.pack('<I',len(ts)))
        for t in ts:
            a,b,c=[T[f](v) for v in t]; u=[b[i]-a[i] for i in range(3)]; w=[c[i]-a[i] for i in range(3)]
            n=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]]; L=sum(x*x for x in n)**.5 or 1
            o.write(struct.pack('<12fH',*[x/L for x in n],*a,*b,*c,0))
    print(f,len(ts))

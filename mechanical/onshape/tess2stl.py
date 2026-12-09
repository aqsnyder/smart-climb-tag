# usage: tess2stl.py in.json out.stl  (Onshape tessellatedfaces -> binary STL, mm)
import json, struct, sys
d = json.load(open(sys.argv[1]))
tris = []
for b in d['bodies']:
    for f in b['faces']:
        for t in f['facets']:
            v = [(p['x']*1000, p['y']*1000, p['z']*1000) for p in t['vertices']]
            a, b_, c = v
            u = [b_[i]-a[i] for i in range(3)]; w = [c[i]-a[i] for i in range(3)]
            n = [u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0]]
            L = sum(x*x for x in n) ** 0.5 or 1
            tris.append(([x/L for x in n], a, b_, c))
with open(sys.argv[2], 'wb') as o:
    o.write(b'Onshape V3 smart-climb-tag'.ljust(80, b' ')); o.write(struct.pack('<I', len(tris)))
    for n, a, b_, c in tris:
        o.write(struct.pack('<12fH', *n, *a, *b_, *c, 0))
print(sys.argv[2], len(tris))

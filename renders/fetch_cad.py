"""Fetch every part of an Onshape version (Assembled layout) as binary STL in model coordinates, plus
parts.json with each part's name and colour, so render_cad.py renders exactly what the CAD holds.

Usage:  python3 renders/fetch_cad.py <version id> <out dir>
Needs the cloud environment's Onshape network secret (cad.onshape.com, Basic auth added by the proxy).
"""
import json, struct, subprocess, sys, urllib.parse
from pathlib import Path

B = "https://cad.onshape.com/api/v10"
D = "d04091a63351f1b3ff3ee3be"
E = "15bdec0e9a38072be9418483"
V, OUT = sys.argv[1], Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)


def get(url):
    return json.loads(subprocess.run(["curl", "-sf", url], capture_output=True, check=True).stdout)


parts = get(f"{B}/parts/d/{D}/v/{V}/e/{E}")
manifest = []
for p in parts:
    pid = p["partId"]
    u = (f"{B}/partstudios/d/{D}/v/{V}/e/{E}/tessellatedfaces?partId={urllib.parse.quote(pid, safe='')}"
         "&chordTolerance=0.01&angleTolerance=0.0349")
    d = get(u)
    tris = [[(q["x"], q["y"], q["z"]) for q in t["vertices"]] for b in d["bodies"] for f in b["faces"] for t in f["facets"]]
    fn = "".join(c if c.isalnum() else "_" for c in p["name"]).strip("_") + ".stl"
    with open(OUT / fn, "wb") as o:  # metres, model coordinates (Assembled layout)
        o.write(f"Onshape {V[:8]} {p['name']}".encode()[:80].ljust(80)); o.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            o.write(struct.pack("<12fH", 0, 0, 0, *a, *b, *c, 0))
    col = p.get("appearance", {}).get("color", {})
    manifest.append({"name": p["name"], "file": fn, "rgb": [col.get("red", 128), col.get("green", 128), col.get("blue", 128)]})
    print(p["name"], len(tris), flush=True)
(OUT / "parts.json").write_text(json.dumps({"version": V, "parts": manifest}, indent=1))

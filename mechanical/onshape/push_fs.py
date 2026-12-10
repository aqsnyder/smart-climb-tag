#!/usr/bin/env python3
"""Push sct_features.fs to Onshape, point the Part Studio feature at the new namespace,
report feature errors, and optionally make a version.

    python3 mechanical/onshape/push_fs.py ["V12 name" "description"]

Auth comes from the proxy (Basic auth injected for cad.onshape.com)."""
import json, sys, pathlib, requests

D, W = "d04091a63351f1b3ff3ee3be", "544c42834ff5139bca040221"
FS, PS, FID = "5960096f23379a80f13d9672", "15bdec0e9a38072be9418483", "F4Yko7XmfMAne8P_0"
API = "https://cad.onshape.com/api/v6"
H = {"Accept": "application/json", "Content-Type": "application/json", "Authorization": "Basic x"}
s = requests.Session(); s.headers.update(H)

def call(m, path, **kw):
    r = s.request(m, API + path, **kw)
    if r.status_code >= 300:
        sys.exit(f"{m} {path}: {r.status_code} {r.text[:800]}")
    return r.json() if r.text else {}

src = (pathlib.Path(__file__).parent / "sct_features.fs").read_text()
fs = f"/featurestudios/d/{D}/w/{W}/e/{FS}"
cur = call("GET", fs)
call("POST", fs, json={"contents": src, "serializationVersion": cur["serializationVersion"],
                       "sourceMicroversion": cur["sourceMicroversion"]})
specs = call("GET", fs + "/featurespecs")
ns = specs["featureSpecs"][0]["namespace"] if specs.get("featureSpecs") else None
ps = f"/partstudios/d/{D}/w/{W}/e/{PS}"
feats = call("GET", ps + "/features")
feat = next(f for f in feats["features"] if f["featureId"] == FID)
old = feat["namespace"]
feat["namespace"] = ns
for p in feat.get("parameters", []):
    if p.get("namespace") == old:
        p["namespace"] = ns
call("POST", ps + f"/features/featureid/{FID}", json={"feature": feat, "serializationVersion": feats["serializationVersion"],
                                                    "sourceMicroversion": feats["sourceMicroversion"]})
st = call("GET", ps + "/features")["featureStates"][FID]
print("namespace", ns, "state", st["featureStatus"])
if st["featureStatus"] != "OK":
    sys.exit("feature not OK; no version made")
if len(sys.argv) > 1:
    v = call("POST", f"/documents/d/{D}/versions", json={"documentId": D, "workspaceId": W, "name": sys.argv[1],
                                                         "description": sys.argv[2] if len(sys.argv) > 2 else ""})
    print("version", v["id"])

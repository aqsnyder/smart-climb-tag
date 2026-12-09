# Onshape model

**Status (12/08):** built. The Feature Studio "SCT features" in Aaron's document holds [`onshape/sct_features.fs`](onshape/sct_features.fs). Part Studio 1 has one feature, "Smart Climb Tag parts", that builds all 11 parts. Its dialog has: layout (Print / Assembled), tag diameter, base diameter, magnet diameter / thickness / pitch radius, and press-fit clearance. Bounding boxes match the CadQuery STLs. To change the code, edit the .fs here, paste it into the Feature Studio, then update the feature to the new version.

## Original handoff

Goal: rebuild the printable parts from `tag_parts.py` as a **parametric Part Studio** in Aaron's Onshape document, so he can edit it with a feature tree.

- Document: https://cad.onshape.com/documents/d04091a63351f1b3ff3ee3be/w/544c42834ff5139bca040221/e/15bdec0e9a38072be9418483 (did `d04091a63351f1b3ff3ee3be`, wid `544c42834ff5139bca040221`, eid `15bdec0e9a38072be9418483`)
- Auth: the cloud environment has a Network secret that adds `Authorization: Basic …` to every request to `cad.onshape.com`. Don't add your own auth header. First check: `GET /api/v10/documents/{did}` should return 200.
- Approach:
  1. Create Part Studio variables (`#TAG_D`, `#BACK_H`, `#MAG_D` …) that mirror the parameters at the top of `tag_parts.py`.
  2. Build each part with sketches + extrudes/revolves via `POST /api/v10/partstudios/d/{did}/w/{wid}/e/{eid}/features`, one feature at a time, checking each response for errors before the next.
  3. Order: base → back shell → battery door → front shell → bezel ring → button cap → start chips. One Part Studio per part keeps the trees short.
  4. If feature-by-feature gets too costly, fall back to importing `step/*.step` with `POST /api/v10/blobelements/d/{did}/w/{wid}` (translate on), then build variables later.
- Done when: every part in Onshape matches the STL bounding boxes printed by `tag_parts.py`, and changing `#TAG_D` updates the shells.

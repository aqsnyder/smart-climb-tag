# Smart Climb Tag

An e‑paper, BLE route tag for bouldering gyms. It shows **the setter's grade** and **the community's grade** side by side, takes climber votes with four buttons, and is programmed by setters from a phone app. It snaps magnetically onto a base that is screwed to the wall with one countersunk screw, and an accelerometer turns the screen upright.

![Concept render: the tag on its base on a plywood wall](docs/assets/renders/hero-wall-v3.jpg)

More views: [docs/renders.md](docs/renders.md)

**Status:** planning docs, concept renders and first printable parts ([`mechanical/`](mechanical/)). Tag board v0.2 in [`hw/tag-board/`](hw/tag-board/) (KiCad 10), boards made. First [firmware](firmware/README.md), not yet run on a board.

📄 **Pilot overview for gyms (PDF):** [pilot/smart-route-tags-pilot-overview.pdf](pilot/smart-route-tags-pilot-overview.pdf), a 6‑page idea overview with renders for getting gym feedback. No prices. Source: [`pilot/pilot-overview.html`](pilot/pilot-overview.html), printed with headless Chromium.

📖 **Docs site:** https://aqsnyder.github.io/smart-climb-tag/ (GitHub Pages from `/docs`)

| Doc | |
|---|---|
| [Overview](docs/index.md) | The idea in one page |
| [Concept & journeys](docs/concept.md) | Users, lifecycle, flows |
| [Requirements](docs/requirements.md) | Numbered, testable |
| [Mechanical & mounting](docs/mechanical.md) | Two‑piece base, magnets, start markers |
| [Electronics & power](docs/power.md) | Display, MCU, battery budget, charging |
| [Firmware & BLE protocol](docs/ble-protocol.md) | Adverts, GATT, security |
| [On‑tag UI](docs/tag-ui.md) / [Phone app UX](docs/app-ux.md) | Mockups |
| [Cost](docs/cost.md) · [Open questions](docs/open-questions.md) · [Decisions](docs/decisions.md) · [Roadmap](docs/roadmap.md) | |

**Author / maintainer:** Aaron Snyder ([@aqsnyder](https://github.com/aqsnyder)). Docs, renders and CAD drafted with help from Claude Code.

Working on this with Claude Code? Start with [`CLAUDE.md`](CLAUDE.md).

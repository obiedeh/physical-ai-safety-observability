<div align="center">

<h1>Physical AI Safety Observability</h1>

<p><strong>A runtime safety layer for robots and industrial workcells on one Jetson AGX Thor: a vision-language model reads camera frames, safety rules turn its answers into events, and an operator reviews every one.</strong></p>

<p>
<a href="results/cosmos3-edge-vs-reason2.md">Results</a> |
<a href="docs/benchmarks.md">Benchmarks</a> |
<a href="docs/architecture.md">Architecture</a> |
<a href="https://obiedeh.github.io/physical-ai-safety-observability/docs/showcase/">Showcase</a> |
<a href="https://obiedeh.github.io/physical-ai-safety-observability/reports/index.html">Evidence page</a>
</p>

</div>

> [!NOTE]
> **Status.** Runs end to end on Jetson AGX Thor against simulation footage, generated clips and a labeled set of construction-site images. Live-camera and real-site validation have not been done yet. Nothing here acts on its own: every event goes to an operator.

<p align="center">
  <img src="results/samples/ultralytics-ppe-nov2026-298.jpg" width="70%" alt="Two workers on a construction site, one without a hard hat">
</p>
<p align="center"><em>One of the 200 labeled construction-site images both models were scored on (<a href="results/cosmos3-edge-vs-reason2.md#attribution">Ultralytics Construction-PPE, CC BY 4.0</a>).</em></p>

## Quick start

```bash
git clone https://github.com/obiedeh/physical-ai-safety-observability.git
cd physical-ai-safety-observability
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cd web && pnpm install && pnpm build && cd ..
uvicorn api.main:app --port 8080
```

Open `http://localhost:8080`, add a camera in Cameras (the "Synthetic test feed" profile needs no hardware), choose the model in Model, and watch Live and Events. With no model server, the mock adapter returns fixed detections, labeled as such. Running on a Jetson with Cosmos Reason 2: [docs/deployment_jetson.md](docs/deployment_jetson.md).

## News

- **2026-12-06**: Cosmos 3 Edge (4B) against Cosmos Reason 2 (2B) on 200 labeled construction-site images, three runs per model on the Thor. [Results](results/cosmos3-edge-vs-reason2.md).
- **2026-11-14**: The same two models on 60 labeled Isaac Sim pictures, and the launch flag Cosmos 3 Edge needs for schema-constrained output. [Benchmarks](docs/benchmarks.md#cosmos-reason-2-2b-against-cosmos-3-edge-4b-2026-11-14).
- **2026-10-02**: The constrained-mode guard measured on the Thor: the server must prove it enforces the JSON schema before a worker uses it. [Benchmarks](docs/benchmarks.md#constrained-mode-guard-measured-2026-10-02).
- **2026-09-09**: First measured runs on Jetson AGX Thor: runtime overhead, and Cosmos Reason 2 at 2B and 8B served locally by vLLM. [Benchmarks](docs/benchmarks.md#measured-on-jetson-agx-thor-2026-09-09).

## Highlights

- **Cameras set up in the browser.** Profiles for Tapo, Hikvision, Dahua, Amcrest, Axis, Reolink and UniFi Protect, plus generic RTSP, HTTP MJPEG and a browser webcam; a one-frame connection test that names the error; restricted zones drawn on a snapshot, and passwords encrypted at rest.
- **Video never waits on the model.** Capture, inference and posting run as three independent loops; a model outage shows "inference unavailable" while video keeps playing.
- **Constrained decoding enforced in code.** A canary request proves the model server honours the JSON schema before constrained mode is used.
- **Every event carries its evidence.** The frame behind an event is hashed, kept and shown to the operator.
- **Every number has a record.** Runs write a report with device, date, inputs, hashes, per-frame timings and board power.

## Results

Two labeled tests of Cosmos 3 Edge (4B) and Cosmos Reason 2 (2B) on one Jetson AGX Thor, same request and JSON grammar, median of three runs. Neither test is live-site footage.

| Test | Measure | Reason 2 (2B) | Cosmos 3 Edge (4B) |
|---|---|---|---|
| 200 construction-site images | False "missing hard hat" calls | 17 | **0** |
| | False "missing vest" calls | 14 | **1** |
| | Images with no usable answer | **21** | 44 |
| | Workers found (of 481) | **334** | 272 |
| 60 Isaac Sim pictures | Person found (of 45) | 29 | **44** |
| | False "too close to the robot" alarms | 16 | **0** |
| | False protective-gear alarms | **0** | 3 |

Cosmos 3 Edge raises far fewer false alarms but, on busy images, sometimes lists objects until it hits the token cap and gives no answer. The construction dataset mixes photographs with generated images and does not mark which. Test 1's scorer and every run record are in this repository, so its numbers can be re-scored; Test 2 was scored with the full build's labeled scorer, which is not. Full tables, method and sample answers: [results page](results/cosmos3-edge-vs-reason2.md). Runtime cost on the Thor (Cosmos Reason 2 2B with the JSON grammar: 2.69 s median per frame at about 62 W): [benchmarks](docs/benchmarks.md).

## How it works

```mermaid
flowchart LR
    cam["Cameras"] --> cap["Capture loop"]
    cap --> vlm["Vision-language model"]
    vlm --> rules["Safety rules"]
    rules --> post["Async poster"]
    post --> api["API + SQLite"]
    api --> ui["Operator review"]
```

Rules cover missing hard hat or vest, restricted-zone entry, a person too close to a robot, a blocked emergency path and model-reported unsafe events. Models plug in through one adapter interface: mock, any OpenAI-compatible server, or Cosmos Reason 2 on vLLM. Design and components: [docs/architecture.md](docs/architecture.md).

## Documentation

| Document | Contents |
|---|---|
| [Architecture](docs/architecture.md) | Components, the three loops, rules, adapter contract, design decisions |
| [Benchmarks](docs/benchmarks.md) | Every Thor measurement with its method and record |
| [Results](results/cosmos3-edge-vs-reason2.md) | Cosmos 3 Edge against Cosmos Reason 2, two labeled tests |
| [Local deployment](docs/deployment_local.md), [Jetson deployment](docs/deployment_jetson.md) | Running it on a workstation or on the device |
| [Model integration](docs/real_vlm_integration.md) | Serving Cosmos Reason 2 with vLLM and connecting it |
| [Event schema](docs/event_schema.md), [Evidence chain](docs/evidence_chain.md) | What an event and its evidence contain |
| [Hazard analysis](docs/safety/hazard_analysis.md) | The rules in SOTIF and ISO 26262 vocabulary; method only, no conformance claim |

## Repository structure

```text
api/          FastAPI application, routes and the SQLite store
edge/         capture, inference service, async poster, model server and guard, adapters
rules/        safety rules (pure functions) and severity
events/       event and incident schemas, incident grouping
evidence/     frame hashing and evidence records
spatial/      restricted zones and polygon tests
telemetry/    metrics, latency, run reports
web/          operator console (Vite, React, TypeScript)
docs/         architecture, benchmarks, deployment, showcase
results/      the two-test comparison and its sample images
reports/      committed run records and the evidence page
tests/        unit and integration tests
```

Checks: `make install-dev && make verify` runs Ruff and the test suite, as CI does. Docker: `docker compose --profile demo up --build`.

## Not yet measured

- **Live cameras on the Thor.** Every real-model run used footage read from a file, so capture rate, dropped frames, packet-to-event latency and power with a camera attached are unknown.
- **Rules on real-site footage.** The scored results are on simulation pictures and on a public dataset that mixes photographs with generated images; the construction images score workers and protective gear only. Nothing has been scored on live-camera or real-site footage.
- **Calibration error.** Zones are drawn by hand and proximity uses a fixed pixel distance; neither comes from camera calibration.
- **Long-run stability.** Committed runs last 60 to 390 seconds.

## Planned upgrades

- A live-camera evidence run on the Thor, committed under `reports/thor/` in the same report format.
- Cosmos Reason 2 8B on live video.
- The labeled scorer and a labeled simulation set in this repository, so the results above can be rebuilt here.

## Editions

This repository is the open core: the edge worker and model adapters, the safety rules, the evidence chain, operator review and the runtime cost measured on the Thor. The full build, developed privately on this core, adds more video feed connectors, an access gate that checks a worker's protective gear, the labeled scorer and Cosmos 3 Edge as a second reasoner ([full build report](https://obiedeh.github.io/physical-ai-safety-observability-full-build.html); source available on request).

## Related

[Showcase](https://obiedeh.github.io/physical-ai-safety-observability/docs/showcase/) · [Case study](https://obiedeh.github.io/physical-ai-safety-observability.html) · [jetson-edge-ai-security](https://github.com/obiedeh/jetson-edge-ai-security) · [Physical AI case study](https://obiedeh.github.io/physical-ai-jetson-robotics.html)

## License

MIT. See [LICENSE](LICENSE). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

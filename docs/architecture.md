# Architecture

How the safety layer is built: what each part does, how a camera frame becomes a reviewed safety event, and the design decisions behind it. Measurements are in [benchmarks.md](benchmarks.md).

## Overview

```mermaid
flowchart LR
    cam["Cameras<br/>RTSP, MJPEG, webcam, file"] --> cap["Capture<br/>one thread per camera"]
    cap --> inf["Inference worker<br/>vision-language model"]
    inf --> rules["Safety rules<br/>pure functions"]
    rules --> post["Async poster<br/>queue, retries"]
    post --> api["FastAPI + SQLite<br/>events, incidents, evidence"]
    api --> ui["Operator console<br/>review every event"]
```

Three loops run independently, so none waits on another:

1. **Capture.** One thread per camera decodes at the camera's native rate with PyAV, keeps only the latest frame, and streams MJPEG to the Live page (`edge/capture.py`).
2. **Inference.** A worker samples the latest frame on its own interval, sends it to the model through an adapter, and runs the safety rules on the answer (`edge/service.py`).
3. **Posting.** Events go to a bounded queue drained by its own thread, with retries, a drop counter and latency measured from frame capture to the backend's acknowledgement (`edge/poster.py`).

A slow model never stalls the video, and a slow backend never stalls the model. When the model is down, the console shows "inference unavailable" while video keeps playing, and no event is invented.

## Components

| Path | Role |
|---|---|
| `edge/capture.py`, `edge/probe.py`, `edge/camera_profiles.py` | Camera sessions, one-frame connection test with classified errors, vendor profiles |
| `edge/service.py` | `EdgeService`: one worker per enabled camera, latest frame to model to rules to poster; run recorder |
| `edge/adapters/` | `VLMAdapter` contract with three implementations: mock, OpenAI-compatible chat completions, Cosmos Reason 2 |
| `edge/model_server.py`, `edge/model_guard.py` | Starts and stops the Cosmos vLLM container; proves the server enforces the JSON schema before constrained mode is used |
| `edge/poster.py` | Asynchronous event posting with packet-to-event latency |
| `edge/secrets.py`, `edge/redaction.py` | Camera passwords encrypted at rest with a key outside the repository; masked in logs, errors, events and reports |
| `rules/policies.py`, `rules/engine.py`, `rules/severity.py` | Pure rule functions, the engine that runs them, and the only place confidence is adjusted |
| `events/` | `SafetyEvent` and `Incident` schemas and incident grouping |
| `evidence/` | SHA-256 frame hashing and the evidence record attached to every event |
| `spatial/` | Restricted zones and polygon tests |
| `api/` | FastAPI routes for events, incidents, cameras, configuration, models, live streams, runs and metrics; `api/services/store.py` is the single store |
| `telemetry/` | Prometheus metrics, latency percentiles, `run-report-v1` artifacts with device provenance and tegrastats |
| `web/` | Operator console (Vite, React, TypeScript): Live, Cameras, Model, Runs, Events |

## Safety rules

| Rule | Fires when | Severity |
|---|---|---|
| `PPE_MISSING` | A person is detected without a hard hat or vest | High |
| `RESTRICTED_ZONE_ENTRY` | A person's box intersects a restricted zone drawn for that camera | Critical |
| `HUMAN_ROBOT_PROXIMITY` | A person's center is within 90 pixels of a robot's center | High |
| `BLOCKED_EMERGENCY_PATH` | A pallet, cart or box is marked as blocking an emergency path | Medium |
| `UNSAFE_EVENT_SUMMARY` | The model reports an unsafe event | Low |

Every event carries camera, time, rule, severity, confidence, the evidence record and a recommendation for human review ([event_schema.md](event_schema.md)). Nothing acts on its own: an operator reviews each event.

## Model adapter contract

A model plugs in by implementing `VLMAdapter.analyze_frame(frame_context)` and returning:

```json
{
  "adapter_name": "...",
  "model_version": "...",
  "detections": [{"label": "person", "confidence": 0.9, "bbox": [0, 0, 100, 200], "ppe": {"hard_hat": true, "vest": false}}]
}
```

The mock adapter is the default, so the rules, events and review flow can be tested without a GPU. The Cosmos Reason 2 adapter talks to a local vLLM server on the Jetson ([real_vlm_integration.md](real_vlm_integration.md)).

## Design decisions

- **Constrained decoding is enforced, not assumed.** vLLM 0.14 accepts a JSON schema but ignores it when the reasoning parser is on. Settings that combine the two are refused, and a canary request must prove the server honours the schema before any worker uses constrained mode ([measured](benchmarks.md#constrained-mode-guard-measured-2026-10-02)).
- **Rules are pure functions.** No I/O and no side effects in `rules/policies.py`, so every rule is unit-tested on plain detection lists.
- **One store.** SQLite through `api/services/store.py`, migrated with Alembic ([database_migrations.md](database_migrations.md)); no second database or cache. Designed for one edge device.
- **Evidence on every event.** The frame behind an event is hashed and kept, and shown in the Events page ([evidence_chain.md](evidence_chain.md)).
- **Measured, not claimed.** Every run writes a report with device, date, inputs, hashes, per-frame timings and power, in the same format from the UI or the command line.

## Deployment

- Local: [deployment_local.md](deployment_local.md). Jetson: [deployment_jetson.md](deployment_jetson.md). A systemd user unit runs the API and console on the device (`deploy/physical-ai-safety.service`).
- No authentication: the API is meant for an internal edge network.

## Limits

- Zones are drawn by hand on a snapshot, and proximity uses a fixed pixel distance; neither comes from camera calibration (`spatial/calibration.py` is not wired in yet).
- No live-camera run has been committed. See [Not yet measured](../README.md#not-yet-measured).

"""Compare two reasoner backends on labeled construction-site images.

The 60 labeled simulation frames test zones and proximity. This script asks a
different question on photographs: does the model find the people, and does it
say correctly when a hard hat or a high-visibility vest is missing? It uses the
validation split of the Ultralytics Construction-PPE dataset (CC BY 4.0), whose
boxes mark persons, worn helmets and vests, and missing helmets and vests. The
dataset mixes photographs and generated images and does not mark which is which.

Three commands:

``prepare``  copies the validation photos, scaled so the longer side is
             1280 pixels (the simulation frames are 1280 x 720), and writes a
             manifest with the ground truth boxes in the scaled pixels.
``run``      sends every photo to each backend through the production adapter
             (same prompt, schema and no-think setting as the simulation
             comparison; the token cap is an option, 512 in the recorded
             session), several runs in mixed order with a cool-down, and keeps
             each raw answer plus board power samples. It needs the full
             build's adapter and comparison module, which are not in this
             edition; ``prepare`` and ``score`` run here as they are.
``score``    reduces the raw answers to person, missing-hard-hat and
             missing-vest counts per run and writes JSON and a Markdown table.

The prompt is not changed for photographs. It still says "workcell camera",
so the result shows how the deployed request reads a building site.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import statistics
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

#: Construction-PPE class ids used here (data.yaml of the dataset).
PERSON, HELMET, VEST, NO_HELMET, NO_VEST = 5, 0, 2, 6, 11
LONG_SIDE = 1280
IOU_MATCH = 0.5
MANIFEST_SCHEMA = "construction-ppe-photo-manifest-v1"
RUN_SCHEMA = "construction-ppe-photo-run-v1"
SUMMARY_SCHEMA = "construction-ppe-photo-comparison-v1"
DATASET_NOTE = (
    "Ultralytics Construction-PPE dataset, Ultralytics team, November 2026, CC BY 4.0 "
    "(https://docs.ultralytics.com/datasets/detect/construction-ppe). Validation split, "
    "200 photos, scaled to a 1280-pixel long side."
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def yolo_boxes(label_file: Path, width: int, height: int) -> list[dict[str, Any]]:
    """Read YOLO rows (class, cx, cy, w, h normalized) as pixel corner boxes."""
    boxes = []
    for row in label_file.read_text().splitlines():
        parts = row.split()
        if len(parts) != 5:
            continue
        cls, cx, cy, w, h = int(parts[0]), *map(float, parts[1:])
        boxes.append({
            "class_id": cls,
            "bbox": [
                (cx - w / 2) * width,
                (cy - h / 2) * height,
                (cx + w / 2) * width,
                (cy + h / 2) * height,
            ],
        })
    return boxes


def prepare(dataset: Path, output: Path) -> Path:
    """Scale the validation photos and write the manifest with scaled ground truth."""
    from PIL import Image

    output.mkdir(parents=True, exist_ok=False)
    (output / "images").mkdir()
    photos = []
    for image_path in sorted((dataset / "images/val").glob("*.jpg")):
        source = image_path.read_bytes()
        image = Image.open(io.BytesIO(source)).convert("RGB")
        scale = LONG_SIDE / max(image.size)
        size = (round(image.width * scale), round(image.height * scale))
        scaled = image.resize(size, Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        scaled.save(buffer, format="JPEG", quality=92)
        data = buffer.getvalue()
        (output / "images" / image_path.name).write_bytes(data)
        label = dataset / "labels/val" / f"{image_path.stem}.txt"
        photos.append({
            "file": image_path.name,
            "source_sha256": sha256(source),
            "sha256": sha256(data),
            "width": size[0],
            "height": size[1],
            "boxes": yolo_boxes(label, *size),
        })
    manifest = {
        "schema": MANIFEST_SCHEMA,
        "dataset": DATASET_NOTE,
        "long_side": LONG_SIDE,
        "photos": photos,
    }
    path = output / "manifest.json"
    path.write_text(json.dumps(manifest, indent=1) + "\n")
    return path


def build_backend(backend: str, endpoint: str, model: str, max_tokens: int = 512):
    """Build the production adapter with the settings the simulation comparison used."""
    from edge.worker import build_adapter
    from runtime_settings import RuntimeSettings

    settings = RuntimeSettings()
    settings.worker.adapter = backend
    settings.worker.adapter_endpoint = endpoint
    settings.worker.model = model
    settings.worker.think = False
    settings.worker.json_schema = True
    settings.worker.max_tokens = max_tokens
    return build_adapter(settings)


def run_one(
    adapter: Any, manifest: dict[str, Any], images: Path, directory: Path, backend: str
) -> dict[str, Any]:
    """Send every photo once; keep each raw answer, error and wall time."""
    from edge.adapters.openai_compatible import CoordinateContractError, PPEContractError
    from telemetry.run_report import TegrastatsSampler

    directory.mkdir(parents=True, exist_ok=False)
    sampler = TegrastatsSampler()
    sampled = sampler.start()
    frames = []
    started_at = datetime.now(UTC).isoformat()
    for index, photo in enumerate(manifest["photos"]):
        data = (images / photo["file"]).read_bytes()
        context = {
            "frame_id": index,
            "camera_id": "construction-ppe-val",
            "source_kind": "uploaded_photo",
            "frame_bytes": data,
            "metadata": {"width": photo["width"], "height": photo["height"]},
        }
        record: dict[str, Any] = {"file": photo["file"], "sha256": sha256(data)}
        start = time.perf_counter()
        try:
            analysis = adapter.analyze_frame(context)
            record.update(status="complete", detections=analysis["detections"])
            raw = analysis.get("raw_response")
        except (CoordinateContractError, PPEContractError) as exc:
            record.update(status="failed_read", error={"type": type(exc).__name__, "message": str(exc)})
            raw = exc.analysis.get("raw_response")
        except Exception as exc:  # noqa: BLE001 - a transport failure is recorded, not hidden
            record.update(status="error", error={"type": type(exc).__name__, "message": str(exc)})
            raw = None
        record["wall_ms"] = (time.perf_counter() - start) * 1000
        if raw is not None:
            record["answer"] = ((raw.get("choices") or [{}])[0].get("message") or {}).get("content")
            record["usage"] = raw.get("usage")
        frames.append(record)
        (directory / f"{index:04d}.json").write_text(json.dumps(record, indent=1) + "\n")
    if sampled:
        sampler.stop()
    return {
        "schema": RUN_SCHEMA,
        "backend": backend,
        "adapter": adapter.adapter_name,
        "model_version": adapter.model_version,
        "started_at": started_at,
        "finished_at": datetime.now(UTC).isoformat(),
        "power": sampler.summary() if sampled else {"n_samples": 0},
        "frames": frames,
    }


def run_session(args: argparse.Namespace) -> Path:
    from scripts.compare_reasoner_backends import mixed_order, sample_idle

    manifest = json.loads(args.manifest.read_text())
    images = args.manifest.parent / "images"
    backends = {
        "cosmos-reason2": (args.cosmos_reason2_endpoint, args.cosmos_reason2_model),
        "cosmos3-edge": (args.cosmos3_edge_endpoint, args.cosmos3_edge_model),
    }
    order = mixed_order(list(backends), args.runs)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    session: dict[str, Any] = {
        "schema": "construction-ppe-photo-session-v1",
        "tag": args.tag,
        "dataset": manifest["dataset"],
        "order": order,
        "endpoints": {name: value[0] for name, value in backends.items()},
        "models": {name: value[1] for name, value in backends.items()},
        "cooldown_seconds": args.cooldown_seconds,
        "max_tokens": args.max_tokens,
        "started_at": datetime.now(UTC).isoformat(),
        "idle_before": sample_idle(args.idle_seconds),
        "runs": [],
    }
    counts = dict.fromkeys(backends, 0)
    for position, backend in enumerate(order):
        counts[backend] += 1
        name = f"construction_ppe_{args.tag}_{backend}_run{counts[backend]}"
        adapter = build_backend(backend, *backends[backend], args.max_tokens)
        report = run_one(adapter, manifest, images, args.output_dir / f"{name}.frames", backend)
        (args.output_dir / f"{name}.json").write_text(json.dumps(report, indent=1) + "\n")
        session["runs"].append({"backend": backend, "run": counts[backend], "report": f"{name}.json"})
        print(f"{position + 1}/{len(order)} {name} done", flush=True)
        if position + 1 < len(order):
            time.sleep(args.cooldown_seconds)
    session["idle_after"] = sample_idle(args.idle_seconds)
    session["finished_at"] = datetime.now(UTC).isoformat()
    path = args.output_dir / f"construction_ppe_{args.tag}_session.json"
    path.write_text(json.dumps(session, indent=1) + "\n")
    return path


def iou(a: list[float], b: list[float]) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def center_inside(box: list[float], outer: list[float]) -> bool:
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    return outer[0] <= cx <= outer[2] and outer[1] <= cy <= outer[3]


def gt_person_gear(person: list[float], boxes: list[dict[str, Any]], worn: int, missing: int) -> bool | None:
    """Return False if a missing-gear box sits on this person, True if only worn gear does.

    None when the labels on this person say neither or both, so the item is not
    scored rather than guessed.
    """
    has_worn = any(b["class_id"] == worn and center_inside(b["bbox"], person) for b in boxes)
    has_missing = any(b["class_id"] == missing and center_inside(b["bbox"], person) for b in boxes)
    if has_missing and not has_worn:
        return False
    if has_worn and not has_missing:
        return True
    return None


def match_people(predicted: list[list[float]], truth: list[list[float]]) -> list[tuple[int, int]]:
    """Greedy one-to-one matching by IoU at or above ``IOU_MATCH``, best pairs first."""
    pairs = sorted(
        ((iou(p, t), i, j) for i, p in enumerate(predicted) for j, t in enumerate(truth)),
        reverse=True,
    )
    used_p: set[int] = set()
    used_t: set[int] = set()
    matched = []
    for value, i, j in pairs:
        if value < IOU_MATCH:
            break
        if i in used_p or j in used_t:
            continue
        used_p.add(i)
        used_t.add(j)
        matched.append((i, j))
    return matched


def gear_value(detection: dict[str, Any], key: str) -> bool | None:
    ppe = detection.get("ppe")
    if isinstance(ppe, dict) and isinstance(ppe.get(key), bool):
        return ppe[key]
    return None


def score_run(
    report: dict[str, Any], manifest: dict[str, Any], only: set[str] | None = None
) -> dict[str, Any]:
    """Count persons, missing hard hats and missing vests for one run.

    Photo level: a photo is positive for missing hard hat when any labeled box
    says no_helmet; the model is positive when any person it reports has
    hard_hat false. Same for vests. Person level: model persons are matched to
    labeled persons by box overlap, and gear is compared on matched pairs whose
    labels are unambiguous.
    """
    photos = {p["file"]: p for p in manifest["photos"]}
    totals = {
        "photos": 0, "failed_reads": 0, "errors": 0,
        "gt_persons": 0, "pred_persons": 0, "matched_persons": 0,
    }
    photo_level = {key: {"tp": 0, "fp": 0, "fn": 0, "tn": 0} for key in ("hard_hat", "vest")}
    person_level = {key: {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "unread": 0} for key in ("hard_hat", "vest")}
    times = []
    per_photo = []
    for frame in report["frames"]:
        if only is not None and frame["file"] not in only:
            continue
        photo = photos[frame["file"]]
        boxes = photo["boxes"]
        truth = [b["bbox"] for b in boxes if b["class_id"] == PERSON]
        totals["photos"] += 1
        totals["gt_persons"] += len(truth)
        times.append(frame["wall_ms"])
        if frame["status"] != "complete":
            totals["failed_reads" if frame["status"] == "failed_read" else "errors"] += 1
            detections: list[dict[str, Any]] = []
        else:
            detections = frame["detections"]
        people = [d for d in detections if d.get("label") == "person"]
        totals["pred_persons"] += len(people)
        matched = match_people([d["bbox"] for d in people], truth)
        totals["matched_persons"] += len(matched)
        row = {"file": frame["file"], "status": frame["status"], "persons": len(people),
               "gt_persons": len(truth), "matched": len(matched)}
        for key, worn, missing in (("hard_hat", HELMET, NO_HELMET), ("vest", VEST, NO_VEST)):
            gt_missing = any(b["class_id"] == missing for b in boxes)
            pred_missing = any(gear_value(d, key) is False for d in people)
            cell = ("tp" if pred_missing else "fn") if gt_missing else ("fp" if pred_missing else "tn")
            photo_level[key][cell] += 1
            row[f"{key}_photo"] = cell
            for i, j in matched:
                expected = gt_person_gear(truth[j], boxes, worn, missing)
                if expected is None:
                    continue
                said = gear_value(people[i], key)
                if said is None:
                    person_level[key]["unread"] += 1
                elif expected is False:
                    person_level[key]["tp" if said is False else "fn"] += 1
                else:
                    person_level[key]["fp" if said is False else "tn"] += 1
        per_photo.append(row)
    def rates(c: dict[str, int]) -> dict[str, float | None]:
        tp, fp, fn = c["tp"], c["fp"], c["fn"]
        return {
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
        }
    ordered = sorted(times)
    power = report.get("power", {})
    vin = (power.get("rails_mw") or {}).get("VIN") or {}
    return {
        "backend": report["backend"],
        "totals": totals,
        "person_recall": totals["matched_persons"] / totals["gt_persons"] if totals["gt_persons"] else None,
        "person_precision": totals["matched_persons"] / totals["pred_persons"] if totals["pred_persons"] else None,
        "missing_photo": {k: {**v, **rates(v)} for k, v in photo_level.items()},
        "missing_person": {k: {**v, **rates(v)} for k, v in person_level.items()},
        "answer_ms": {
            "p50": statistics.median(times),
            "p95": ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))],
        },
        "board_power_mw_p50": vin.get("p50"),
        "board_power_mw_peak": vin.get("peak"),
        "per_photo": per_photo,
    }


def summarize(session_path: Path, manifest_path: Path) -> Path:
    session = json.loads(session_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    reports = [
        (entry, json.loads((session_path.parent / entry["report"]).read_text()))
        for entry in session["runs"]
    ]
    # Photos every run of every backend answered: accuracy on these is not
    # skewed by which photos a backend failed to read.
    read_by_all = set.intersection(*(
        {f["file"] for f in report["frames"] if f["status"] == "complete"} for _, report in reports
    ))
    runs: dict[str, list[dict[str, Any]]] = {}
    common: dict[str, list[dict[str, Any]]] = {}
    for entry, report in reports:
        scored = score_run(report, manifest)
        scored["run"] = entry["run"]
        runs.setdefault(entry["backend"], []).append(scored)
        subset = score_run(report, manifest, read_by_all)
        subset.pop("per_photo")
        subset["run"] = entry["run"]
        common.setdefault(entry["backend"], []).append(subset)
    summary = {
        "schema": SUMMARY_SCHEMA,
        "session": session_path.name,
        "dataset": manifest["dataset"],
        "idle_board_power_mw_p50": (
            (session.get("idle_before", {}).get("rails_mw") or {}).get("VIN", {}).get("p50")
        ),
        "runs": {b: [{k: v for k, v in r.items() if k != "per_photo"} for r in rs] for b, rs in runs.items()},
        "photos_read_by_all_runs": len(read_by_all),
        "runs_on_photos_read_by_all": common,
        "per_photo_run1": {b: rs[0]["per_photo"] for b, rs in runs.items()},
    }
    path = session_path.with_name(session_path.name.replace("_session", "_summary"))
    path.write_text(json.dumps(summary, indent=1) + "\n")
    both = {**summary, "runs": summary["runs_on_photos_read_by_all"]}
    path.with_suffix(".md").write_text(
        "All 200 photos (a failed read counts as nothing found):\n\n"
        + markdown(summary)
        + f"\n\nOnly the {len(read_by_all)} photos every run of both models read:\n\n"
        + markdown(both)
        + "\n"
    )
    return path


def markdown(summary: dict[str, Any]) -> str:
    def med(values: list[float | None]) -> float | None:
        clean = [v for v in values if v is not None]
        return statistics.median(clean) if clean else None

    def cell(runs: list[dict[str, Any]], getter, fmt: str) -> str:
        values = [getter(r) for r in runs]
        middle = med(values)
        listed = ", ".join("-" if v is None else format(v, fmt) for v in values)
        return f"{'-' if middle is None else format(middle, fmt)} ({listed})"

    rows = [
        ("Persons found (of labeled)", lambda r: r["totals"]["matched_persons"], ".0f"),
        ("Person recall", lambda r: r["person_recall"], ".2f"),
        ("Person precision", lambda r: r["person_precision"], ".2f"),
        ("Missing hard hat, photos caught", lambda r: r["missing_photo"]["hard_hat"]["tp"], ".0f"),
        ("Missing hard hat, false photo alarms", lambda r: r["missing_photo"]["hard_hat"]["fp"], ".0f"),
        ("Missing vest, photos caught", lambda r: r["missing_photo"]["vest"]["tp"], ".0f"),
        ("Missing vest, false photo alarms", lambda r: r["missing_photo"]["vest"]["fp"], ".0f"),
        ("Missing hard hat, person precision", lambda r: r["missing_person"]["hard_hat"]["precision"], ".2f"),
        ("Missing hard hat, person recall", lambda r: r["missing_person"]["hard_hat"]["recall"], ".2f"),
        ("Missing vest, person precision", lambda r: r["missing_person"]["vest"]["precision"], ".2f"),
        ("Missing vest, person recall", lambda r: r["missing_person"]["vest"]["recall"], ".2f"),
        ("Failed reads", lambda r: r["totals"]["failed_reads"] + r["totals"]["errors"], ".0f"),
        ("Answer time p50 (s)", lambda r: r["answer_ms"]["p50"] / 1000, ".2f"),
        ("Answer time, slowest 1 in 20 (s)", lambda r: r["answer_ms"]["p95"] / 1000, ".2f"),
        ("Board power p50 (W)", lambda r: (r["board_power_mw_p50"] or 0) / 1000 or None, ".1f"),
    ]
    backends = list(summary["runs"])
    lines = ["| Measure | " + " | ".join(backends) + " |", "|---" * (len(backends) + 1) + "|"]
    for title, getter, fmt in rows:
        lines.append(f"| {title} | " + " | ".join(cell(summary["runs"][b], getter, fmt) for b in backends) + " |")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare")
    prep.add_argument("dataset", type=Path)
    prep.add_argument("output", type=Path)
    run = commands.add_parser("run")
    run.add_argument("manifest", type=Path)
    run.add_argument("--cosmos-reason2-endpoint", default="http://127.0.0.1:8000/v1")
    run.add_argument("--cosmos-reason2-model", default="nvidia/cosmos-reason2-2b")
    run.add_argument("--cosmos3-edge-endpoint", default="http://127.0.0.1:8001/v1")
    run.add_argument("--cosmos3-edge-model", default="nvidia/Cosmos3-Edge")
    run.add_argument("--runs", type=int, default=3)
    run.add_argument("--max-tokens", type=int, default=512)
    run.add_argument("--cooldown-seconds", type=float, default=60)
    run.add_argument("--idle-seconds", type=float, default=60)
    run.add_argument("--output-dir", type=Path, required=True)
    run.add_argument("--tag", default=str(datetime.now(UTC).date()))
    score = commands.add_parser("score")
    score.add_argument("session", type=Path)
    score.add_argument("manifest", type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        print(prepare(args.dataset, args.output))
    elif args.command == "run":
        print(run_session(args))
    else:
        print(summarize(args.session, args.manifest))


if __name__ == "__main__":
    main()

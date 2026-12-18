"""Scoring rules of the construction-image comparison."""

from scripts.compare_reasoner_photos import (
    HELMET,
    NO_HELMET,
    PERSON,
    gt_person_gear,
    match_people,
    score_run,
)


def test_match_people_is_one_to_one_above_half_overlap():
    truth = [[0, 0, 10, 10], [20, 0, 30, 10]]
    predicted = [[0, 0, 10, 10], [1, 0, 11, 10], [50, 50, 60, 60]]
    assert match_people(predicted, truth) == [(0, 0)]


def test_gear_label_is_skipped_when_ambiguous():
    person = [0, 0, 10, 20]
    worn = {"class_id": HELMET, "bbox": [2, 0, 8, 4]}
    missing = {"class_id": NO_HELMET, "bbox": [2, 0, 8, 4]}
    assert gt_person_gear(person, [worn], HELMET, NO_HELMET) is True
    assert gt_person_gear(person, [missing], HELMET, NO_HELMET) is False
    assert gt_person_gear(person, [worn, missing], HELMET, NO_HELMET) is None
    assert gt_person_gear(person, [], HELMET, NO_HELMET) is None


def test_false_missing_hard_hat_and_failed_read_are_counted():
    boxes = [
        {"class_id": PERSON, "bbox": [0, 0, 10, 20]},
        {"class_id": HELMET, "bbox": [2, 0, 8, 4]},
    ]
    manifest = {"photos": [{"file": "a.jpg", "boxes": boxes}, {"file": "b.jpg", "boxes": boxes}]}
    report = {
        "backend": "test",
        "frames": [
            {
                "file": "a.jpg",
                "status": "complete",
                "wall_ms": 1000.0,
                "detections": [
                    {"label": "person", "bbox": [0, 0, 10, 20], "ppe": {"hard_hat": False, "vest": True}}
                ],
            },
            {"file": "b.jpg", "status": "failed_read", "wall_ms": 3000.0},
        ],
    }
    scored = score_run(report, manifest)
    assert scored["totals"]["failed_reads"] == 1
    assert scored["totals"]["matched_persons"] == 1
    assert scored["missing_person"]["hard_hat"]["fp"] == 1
    assert scored["missing_photo"]["hard_hat"]["fp"] == 1
    only_b = score_run(report, manifest, {"b.jpg"})
    assert only_b["totals"]["photos"] == 1

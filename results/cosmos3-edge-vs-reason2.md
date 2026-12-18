# Cosmos 3 Edge (4B) against Cosmos Reason 2 (2B) on Jetson AGX Thor

Two labeled tests of the same two models on one Jetson AGX Thor, with the same request and the same JSON grammar. **Neither is live-site footage.** Test 1 uses 200 labeled construction-site images from a public dataset that mixes photographs with generated images. Test 2 uses 60 labeled Isaac Sim pictures. Each number is a signal for choosing a model, not an accuracy rate.

## What the two tests say

- **Cosmos 3 Edge raised far fewer false alarms on the construction images.** It made **0 false "missing hard hat" calls in three runs**, where Reason 2 made 17 in every run, and 1 false "missing vest" call against 14. On the simulation pictures the split was mixed: Cosmos 3 Edge raised 0 false "too close to the robot" alarms against Reason 2's 16, but 3 false gear alarms where Reason 2 raised none.
- **Cosmos 3 Edge fails on busy images.** On 44 of the 200 construction images its answer ran into the token cap and gave nothing usable; Reason 2 did so on 21. Across all 200 images that costs it workers: it found 272 of 481, Reason 2 334.
- **Where both models answered, they find workers equally well.** On the 140 images both models answered in every run, Cosmos 3 Edge found 239 of 248 workers and Reason 2 235, and both caught 60 of 65 missing hard hats.
- **Reason 2 reads missing vests better.** On those 140 images it caught 55 of 60 missing vests, Cosmos 3 Edge 43.

## Test 1: 200 labeled construction-site images, 2026-12-06

### Result

Three runs per model. Each cell is the median of the three runs, with the three runs in brackets. Source: [`reports/thor/construction_ppe_2026-12-06_summary.json`](../reports/thor/construction_ppe_2026-12-06_summary.json) and its [table](../reports/thor/construction_ppe_2026-12-06_summary.md).

**All 200 images.** An image with no usable answer counts as nothing found.

| Measure | Reason 2 (2B) | Cosmos 3 Edge (4B) |
|---|---|---|
| Images with no usable answer (of 200) | **21** (21, 21, 19) | **44** (43, 46, 44) |
| Workers found (of 481) | **334** (331, 334, 336) | **272** (272, 266, 275) |
| Missing hard hat: workers caught | **90** (90, 90, 90) | **64** (67, 61, 64) |
| Missing hard hat: **false alarms** on workers wearing one | **17** (17, 17, 17) | **0** (0, 0, 0) |
| Missing vest: workers caught | **63** (63, 63, 63) | **46** (49, 46, 45) |
| Missing vest: false alarms on workers wearing one | **14** (14, 14, 14) | **1** (1, 1, 2) |
| Answer time, median (s) | **2.70** (2.75, 2.70, 2.69) | **3.04** (3.05, 3.03, 3.04) |
| Answer time, slowest 1 in 20 (s) | **8.19** (8.30, 8.18, 8.19) | **8.11** (8.18, 8.11, 8.10) |
| Board input power during the run, median (W) | **69.5** (68.1, 69.5, 69.6) | **67.0** (66.6, 67.0, 67.1) |

Board input power at rest with both servers loaded: 20.9 W.

**The 140 images both models answered in all three runs.** This removes the images where one model got stuck, so the gear read is compared on the same workers.

| Measure | Reason 2 (2B) | Cosmos 3 Edge (4B) |
|---|---|---|
| Workers found (of 248) | **235** (235, 235, 235) | **239** (238, 239, 240) |
| Missing hard hat: workers caught (of 65) | **60** (60, 60, 60) | **60** (60, 59, 60) |
| Missing hard hat: **false alarms** | **11** (11, 11, 11) | **0** (0, 0, 0) |
| Missing vest: workers caught (of 60) | **55** (55, 55, 55) | **43** (44, 43, 41) |
| Missing vest: false alarms | **7** (7, 7, 7) | **1** (1, 1, 2) |
| Answer time, median (s) | **2.18** (2.26, 2.18, 2.15) | **2.27** (2.30, 2.25, 2.27) |
| Answer time, slowest 1 in 20 (s) | **3.94** (4.01, 3.94, 3.93) | **5.70** (5.78, 5.60, 5.70) |

An image with no usable answer is one where the model kept listing objects (often the same `box` again and again) until the 512-token cap. Raising the cap does not fix it. On a check of the first 12 images with both models, 7 of the 24 answers ran to the cap at 512 tokens and 7 still did at 2048, while complete answers used 63 to 491 tokens. These answers are also the slowest, which puts the slowest 1 in 20 at about 8 s for both models.

### Method

- **Images.** The 200 validation images of the [Ultralytics Construction-PPE dataset](https://docs.ultralytics.com/datasets/detect/construction-ppe) (CC BY 4.0). The dataset combines photographs and generated images and does not mark which is which. Each image was scaled so its longer side is 1280 pixels (the simulation pictures are 1280 x 720) and saved as JPEG.
- **Labels.** The dataset's own boxes: 481 persons, worn hard hats and vests, and missing hard hats and vests on visible body parts. Every image holds at least one person.
- **Request.** The same request as Test 2, unchanged, including the words "workcell camera": the prompt, the JSON schema, thinking switched off and the 512-token cap. The test shows how the deployed request reads a building site.
- **Counting workers.** A worker counts as found when a `person` detection overlaps the labeled person box by at least half (intersection over union 0.5), one detection per worker.
- **Counting gear.** On each found worker, the label says a hard hat is missing when a missing-hard-hat box sits on that person and no hard-hat box does, and worn in the opposite case. Workers whose labels say both or neither are not scored. A missing-hard-hat alarm is the model saying `"hard_hat": false` for that worker. Vests are counted the same way.
- **Runs.** Three runs per model in mixed order (Reason 2, Edge, Edge, Reason 2, Reason 2, Edge), 60 s of rest between runs, no run dropped and no best run picked.

### Hardware and software

| Item | Value |
|---|---|
| Board | Jetson AGX Thor Developer Kit, labeled `jetson-agx-thor` |
| JetPack | 7.2.2 (L4T R39.2.2), power mode 120 W. This is not the MAXN, JetPack 7.1 setup of Test 2, so times and power are not comparable across the two tests. |
| Reason 2 server | The same image, weights and command as Test 2: vLLM 0.14.0, `ghcr.io/nvidia-ai-iot/vllm:0.14.0-r38.3-arm64-sbsa-cu130-24.04`, Cosmos-Reason2-2B BF16 |
| Cosmos 3 Edge server | The same image digest, revision and command as Test 2, including the whitespace-free grammar flag |
| Both servers | Loaded together for the whole session. Both passed the grammar canary before the 12-image check; the Cosmos 3 Edge container was stopped and started again with the same command before the session. |

### Sample images

Five of the 200 images with each model's answer from **run 1**, chosen to show where each model wins and where it misses. The answers are the model's output as the server returned it, with whitespace between JSON tokens normalized; boxes are on the 0 to 1000 scale both models use. The images are the exact scaled JPEGs the models received; SHA-256 of each is in [`samples/SHA256SUMS`](samples/SHA256SUMS).

### 1. One hard hat, one without: both right

![One hard hat, one without](samples/ultralytics-ppe-nov2026-298.jpg)

Labels: two workers, one with a hard hat and one without, both in vests.

Both models find both workers and say the second has no hard hat. Right.

<details><summary>Reason 2 answer, 2.0 s</summary>

```json
{"detections": [{"label": "person", "confidence": 0.957, "bbox": [213, 35, 431, 988], "ppe": {"hard_hat": true, "vest": true}}, {"label": "person", "confidence": 0.957, "bbox": [719, 51, 916, 942], "ppe": {"hard_hat": false, "vest": true}}]}
```

</details>

<details><summary>Cosmos 3 Edge answer, 3.0 s</summary>

```json
{"detections": [{"label": "person", "confidence": 0.99, "bbox": [210, 31, 431, 988], "ppe": {"hard_hat": true, "vest": true}, "summary": "A person wearing a white hard hat, orange high-visibility vest, and safety glasses is holding a bucket and standing next to another person in a woodworking facility."}, {"label": "person", "confidence": 0.99, "bbox": [721, 52, 918, 943], "ppe": {"hard_hat": false, "vest": true}, "summary": "A person wearing an orange high-visibility vest and safety glasses is standing in a woodworking facility."}]}
```

</details>

### 2. One worker in full gear, one in neither: both right

![One worker in full gear, one in neither](samples/ultralytics-ppe-nov2026-021.jpg)

Labels: two workers; one with hard hat and vest, one with neither.

Both models find both workers and read the gear right. Cosmos 3 Edge also reports a pallet the size of half the image.

<details><summary>Reason 2 answer, 2.2 s</summary>

```json
{"detections": [{"label": "person", "confidence": 0.957, "bbox": [68, 81, 324, 891], "ppe": {"hard_hat": true, "vest": true}}, {"label": "person", "confidence": 0.957, "bbox": [418, 199, 717, 959], "ppe": {"hard_hat": false, "vest": false}}]}
```

</details>

<details><summary>Cosmos 3 Edge answer, 3.9 s</summary>

```json
{"detections": [{"label": "person", "confidence": 0.99, "bbox": [65, 77, 328, 893], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": false}, {"label": "person", "confidence": 0.99, "bbox": [417, 196, 718, 945], "ppe": {"hard_hat": false, "vest": false}, "blocking_emergency_path": false}, {"label": "pallet", "confidence": 0.99, "bbox": [295, 62, 999, 999], "ppe": {"hard_hat": false, "vest": false}, "blocking_emergency_path": false}]}
```

</details>

### 3. Seven workers, all in hard hats: Reason 2 says six have none

![Seven workers, all in hard hats](samples/source-721db38767f12afe8741916b5bb5eec5.jpg)

Labels: seven workers, every one in a hard hat and vest.

Reason 2 finds six workers and says none of them wears a hard hat: **six false alarms**. Cosmos 3 Edge finds five and reads all five hard hats as worn. Right, with two workers missed.

<details><summary>Reason 2 answer, 6.2 s</summary>

```json
{"detections": [{"label": "person", "confidence": 0.97, "bbox": [689, 72, 707, 140], "ppe": {"hard_hat": false, "vest": true}}, {"label": "person", "confidence": 0.97, "bbox": [185, 296, 214, 404], "ppe": {"hard_hat": false, "vest": true}}, {"label": "person", "confidence": 0.97, "bbox": [244, 358, 264, 476], "ppe": {"hard_hat": false, "vest": true}}, {"label": "person", "confidence": 0.97, "bbox": [740, 520, 770, 643], "ppe": {"hard_hat": false, "vest": true}}, {"label": "person", "confidence": 0.97, "bbox": [345, 584, 381, 711], "ppe": {"hard_hat": false, "vest": true}}, {"label": "person", "confidence": 0.97, "bbox": [200, 749, 239, 907], "ppe": {"hard_hat": false, "vest": true}}, {"label": "robot", "confidence": 0.0, "bbox": [539, 946, 584, 992], "ppe": {"hard_hat": false, "vest": true}}]}
```

</details>

<details><summary>Cosmos 3 Edge answer, 6.0 s</summary>

```json
{"detections": [{"label": "person", "confidence": 0.99, "bbox": [181, 292, 211, 399], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": true}, {"label": "person", "confidence": 0.99, "bbox": [242, 358, 265, 475], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": true}, {"label": "person", "confidence": 0.99, "bbox": [345, 579, 380, 709], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": true}, {"label": "person", "confidence": 0.99, "bbox": [689, 71, 709, 142], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": true}, {"label": "person", "confidence": 0.99, "bbox": [743, 521, 772, 641], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": true}]}
```

</details>

### 4. Busy concrete pour: Cosmos 3 Edge gets stuck

![Busy concrete pour](samples/source-485eb05877af0e242d34e297d390c7cd.jpg)

Labels: nine workers; four without a hard hat and two without a vest.

Reason 2 lists all nine workers but says every one wears a hard hat and vest, so it **misses the bare heads**. Cosmos 3 Edge starts the same list and does not stop: the answer is cut off at the token cap, so the image counts as **no usable answer**.

<details><summary>Reason 2 answer, 7.6 s</summary>

```json
{"detections": [{"label": "person", "confidence": 0.98, "bbox": [329, 97, 342, 140], "ppe": {"hard_hat": true, "vest": true}}, {"label": "person", "confidence": 0.98, "bbox": [350, 119, 361, 169], "ppe": {"hard_hat": true, "vest": true}}, {"label": "person", "confidence": 0.98, "bbox": [349, 296, 384, 356], "ppe": {"hard_hat": true, "vest": true}}, {"label": "person", "confidence": 0.98, "bbox": [307, 321, 328, 382], "ppe": {"hard_hat": true, "vest": true}}, {"label": "person", "confidence": 0.98, "bbox": [176, 364, 205, 444], "ppe": {"hard_hat": true, "vest": true}}, {"label": "person", "confidence": 0.98, "bbox": [113, 428, 151, 542], "ppe": {"hard_hat": true, "vest": true}}, {"label": "person", "confidence": 0.98, "bbox": [599, 452, 637, 562], "ppe": {"hard_hat": true, "vest": true}}, {"label": "person", "confidence": 0.98, "bbox": [631, 553, 674, 698], "ppe": {"hard_hat": true, "vest": true}}, {"label": "person", "confidence": 0.98, "bbox": [213, 630, 254, 768], "ppe": {"hard_hat": true, "vest": true}}]}
```

</details>

<details><summary>Cosmos 3 Edge answer, 7.9 s (cut off at the 512-token cap; no usable answer)</summary>

```json
{"detections": [{"label": "person", "confidence": 0.99, "bbox": [111, 425, 148, 536], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": false}, {"label": "person", "confidence": 0.99, "bbox": [173, 362, 205, 445], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": false}, {"label": "person", "confidence": 0.99, "bbox": [305, 317, 329, 378], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": false}, {"label": "person", "confidence": 0.99, "bbox": [351, 291, 383, 355], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": false}, {"label": "person", "confidence": 0.99, "bbox": [598, 453, 639, 553], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": false}, {"label": "person", "confidence": 0.99, "bbox": [630, 552, 676, 694], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": false}, {"label": "box", "confidence": 0.99, "bbox": [625, 906, 691, 999], "ppe": {"hard_hat": false, "vest": false}, "blocking_emergency_path": false}, {"label": "box", "confidence": 0.99, "bbox": [645
```

</details>

### 5. Workers on a site road: Reason 2 gets stuck, Cosmos 3 Edge misses bare heads

![Workers on a site road](samples/source-ab1fb85dccb8e6325a99fca62a476ef7.jpg)

Labels: six workers, all in vests; the two in front wear no hard hat.

Reason 2 lists four workers and then a run of boxes until the token cap: **no usable answer**. Cosmos 3 Edge finds all six but says every one wears a hard hat, so it **misses the two bare heads in front**.

<details><summary>Reason 2 answer, 8.3 s (cut off at the 512-token cap; no usable answer)</summary>

```json
{"detections": [{"label": "person", "confidence": 0.97, "bbox": [355, 479, 458, 859], "ppe": {"hard_hat": false, "vest": true}}, {"label": "person", "confidence": 0.97, "bbox": [257, 398, 280, 564], "ppe": {"hard_hat": false, "vest": true}}, {"label": "person", "confidence": 0.97, "bbox": [200, 398, 237, 562], "ppe": {"hard_hat": false, "vest": true}}, {"label": "person", "confidence": 0.97, "bbox": [621, 389, 655, 514], "ppe": {"hard_hat": false, "vest": true}}, {"label": "cart", "confidence": 0.97, "bbox": [211, 389, 231, 435]}, {"label": "box", "confidence": 0.97, "bbox": [296, 389, 308, 415]}, {"label": "box", "confidence": 0.97, "bbox": [308, 389, 321, 415]}, {"label": "box", "confidence": 0.97, "bbox": [321, 389, 334, 415]}, {"label": "box", "confidence": 0.97, "bbox": [334, 389, 347, 415]}, {"label": "box", "confidence": 0.97, "bbox": [347, 389, 360, 415]}, {"label": "box", "confidence": 0.97, "bbox": [360, 389, 374, 415]}, {"label": "box", "confidence": 0.97, "bbox": [374, 389, 3
```

</details>

<details><summary>Cosmos 3 Edge answer, 6.9 s</summary>

```json
{"detections": [{"label": "person", "confidence": 0.99, "bbox": [191, 392, 234, 560], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": true}, {"label": "person", "confidence": 0.99, "bbox": [238, 394, 279, 560], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": true}, {"label": "person", "confidence": 0.99, "bbox": [254, 506, 353, 883], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": true}, {"label": "person", "confidence": 0.99, "bbox": [355, 480, 456, 860], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": true}, {"label": "person", "confidence": 0.99, "bbox": [555, 379, 581, 506], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": true}, {"label": "person", "confidence": 0.99, "bbox": [623, 386, 655, 512], "ppe": {"hard_hat": true, "vest": true}, "blocking_emergency_path": true}]}
```

</details>

## Test 2: 60 labeled simulation pictures, 2026-11-14

**Labeled simulation scenes; not real-world footage.** 60 pictures from one Isaac Sim scene with one stylized worker, measured on `jetson-agx-thor` on 2026-11-14. Each model's answer went through the full build's safety rules, so this test also covers restricted zones and the "too close to the robot" rule, which Test 1 does not.

### Result

Three runs per model. Each cell is the median of the three runs, with the three runs in brackets. Source: [`reports/thor/reasoner_comparison_2026-11-14-compact-grammar.json`](../reports/thor/reasoner_comparison_2026-11-14-compact-grammar.json) and its [table](../reports/thor/reasoner_comparison_2026-11-14-compact-grammar.md).

| Measure | Reason 2 (2B) | Cosmos 3 Edge (4B) |
|---|---|---|
| Person found (of 45 pictures with a worker) | **29** (29, 28, 30) | **44** (45, 44, 44) |
| Restricted-zone entries found (of 15) | **9** (9, 9, 9) | **14** (15, 14, 14) |
| False "too close to the robot" alarms | **16** (16, 15, 16) | **0** (0, 0, 0) |
| Real gear alarms kept (of 15) | **15** (15, 14, 15) | **13** (12, 13, 13) |
| False protective-gear alarms | **0** (0, 0, 0) | **3** (3, 3, 1) |
| False persons on the 15 empty pictures | **0** (0, 0, 0) | **0** (0, 0, 0) |
| Off-list labels | **0** (0, 0, 0) | **0** (0, 0, 0) |
| Pictures with no usable answer (of 60) | **0** (0, 0, 0) | **0** (0, 0, 0) |
| Answer time, median (s) | **1.54** (1.80, 1.54, 1.53) | **1.83** (2.01, 1.83, 1.81) |
| Answer time, slowest 1 in 20 (s) | **4.00** (4.01, 4.00, 3.99) | **2.71** (2.92, 2.71, 2.71) |
| Board input power during the run, median (W) | **61.5** (60.2, 61.5, 61.5) | **58.2** (58.1, 58.2, 58.4) |
| Board input power during the run, peak (W) | **72.1** (71.4, 73.7, 72.1) | **70.4** (117.4, 70.4, 70.4) |
| Peak board memory in use (GB) | **80.1** (79.8, 80.1, 80.1) | **80.1** (80.1, 80.1, 80.1) |

Cosmos 3 Edge found the worker far more often and raised none of the false proximity alarms. Reason 2 read the protective gear better on the workers it did find. Neither model is the answer on its own: the person count favours Cosmos 3 Edge, the gear read favours Reason 2.

Before the grammar fix described below, Cosmos 3 Edge run with the model card's command returned no usable answer on 39 of 60 pictures ([`reports/thor/reasoner_comparison_2026-11-14.json`](../reports/thor/reasoner_comparison_2026-11-14.json)). That run is kept as the failure case in the [benchmarks](../docs/benchmarks.md#cosmos-reason-2-2b-against-cosmos-3-edge-4b-2026-11-14).

### Hardware and software

| Item | Value | Source |
|---|---|---|
| Board | Jetson AGX Thor Developer Kit (`tegra264`), labeled `jetson-agx-thor` | run records |
| L4T | R38.4.0 | `device.l4t_release` in the per-run records of the full build |
| JetPack | 7.1 | the full build's JetPack revalidation record, which names 7.1 as the version before its 2026-11-23 upgrade |
| Power mode | MAXN | `nvpmodel` per run in [`reasoner_comparison_2026-11-14-compact-grammar.json`](../reports/thor/reasoner_comparison_2026-11-14-compact-grammar.json) |
| Reason 2 server | vLLM 0.14.0, image `ghcr.io/nvidia-ai-iot/vllm:0.14.0-r38.3-arm64-sbsa-cu130-24.04`, Cosmos-Reason2-2B BF16 | `servers` in [`reasoner_comparison_2026-11-14-compact-grammar_session.json`](../reports/thor/reasoner_comparison_2026-11-14-compact-grammar_session.json) |
| Cosmos 3 Edge server | vLLM 0.23.1rc1.dev1306+gbfee6a802, image `vllm/vllm-openai:cosmos3` digest `sha256:db0bb920b0b54e82ea96a98659bbd21921f87d0dcfc86feffdafa2db3f08be55`, `nvidia/Cosmos3-Edge` revision `6afc1256321c3a8e623d89be3bc5117a1e90f96b`, BF16 | same |
| Both servers | Loaded together for the whole session, no reasoning parser, grammar canary passed before every run | same |

The Cosmos 3 Edge server needed one flag the model card does not carry: `--structured-outputs-config '{"backend": "xgrammar", "disable_any_whitespace": true}'`. Without it the JSON grammar let the model pad its answer with whitespace up to the token cap. The full launch command and the other friction points are in the [benchmarks](../docs/benchmarks.md#cosmos-reason-2-2b-against-cosmos-3-edge-4b-2026-11-14).

### Method

- **Pictures.** 60 Isaac Sim renders at 1280 x 720 from one scene with one stylized worker, in four conditions of 15: a worker with hard hat and vest, a worker with neither, a worker with both inside a restricted zone, and an empty scene. Poses are strongly correlated within each condition.
- **Labels.** Each picture is labeled with whether a worker is present and which safety events should fire: missing protective gear on the 15 pictures without gear, a restricted-zone entry on the 15 zone pictures, and nothing on the rest. No picture holds a robot, so every "too close to the robot" alarm is false.
- **Request.** Both models got the same system message, the same instruction, the same JSON schema, thinking switched off and a 512-token cap. The instruction is the JSON-only prompt of the `cosmos-reason2` adapter in [`edge/adapters/openai_compatible.py`](../edge/adapters/openai_compatible.py). The schema is not the one in that file: it makes `hard_hat` and `vest` required on every person detection, the change measured in the [2026-10-17 baseline](../docs/benchmarks.md#baseline-cosmos-reason-2-2b-and-the-required-protective-gear-fields-2026-10-17).
- **Counting.** Each answer went through the full build's safety rules first, at the full build's evaluation snapshot `76182cc` (`measured_source_commit` in the records). The labels were joined only afterwards. An event counts as found when the rule fired on a picture labeled with it, false when it fired on a picture not labeled with it, and missed when it did not fire on a labeled picture. A person counts as found when the answer held at least one `person` detection on a picture with a worker.
- **Runs.** Three runs per model in mixed order (Reason 2, Edge, Edge, Reason 2, Reason 2, Edge), 120 s of rest between runs, no run dropped and no best run picked.

## Generated lighting: Cosmos 3 redraws the gate clips as daylight, dusk and night, 2026-11-15

**All generated footage; not field evidence.** The full build also has an access gate that checks a worker's protective gear before letting them in. Cosmos3-Nano-Sim-Transfer, run on the same Jetson AGX Thor with NVIDIA's command unchanged, redrew the gate's five test clips as daylight, dusk and night from each clip's edges, keeping each worker's position and gear. The gate's own check, with Cosmos Reason 2 as the reader, then scored every version three times.

![Five gate test clips and their Cosmos 3 daylight, dusk and night redraws](samples/cosmos3-transfer-gate-day-dusk-night.jpg)

| Version | Open or denied decision right (of 15) | Workers without gear let through | Safety-glasses reads right (of 45) |
|---|---|---|---|
| Original, resized to 832 x 480 | 15, 15, 15 | 0 | 45 |
| Daylight redraw | 15, 15, 15 | 0 | 39 |
| Dusk | 15, 15, 15 | 0 | 38 |
| Night | 15, 15, 15 | 0 | 27 |

The decision held in every version. The safety glasses, the smallest item, were the read that degraded; the daylight redraw already lost 6 of 45, so part of the loss comes from the redraw itself. Each clip took 148 to 156 s and 3.5 to 3.8 Wh to generate on the board. Cosmos 3 Edge, put behind the same gate unchanged, denied every compliant worker, so it is not a drop-in reader there. Details, brightness and records: [benchmarks](../docs/benchmarks.md#other-cosmos-3-work-in-the-full-build-2026-11-15), [summary](../reports/thor/gate_lighting_transfer_2026-11-15_summary.json), [generation record](../reports/thor/gate_lighting_transfer_2026-11-15_generation.json).

## Limits

- Test 1 images come from one public dataset that mixes photographs with generated images. Test 2 is one simulated scene with one stylized worker. Neither is live-camera or real-site footage; see [Not yet measured](../README.md#not-yet-measured).
- One board, three runs per model in each test. The two tests ran on different JetPack versions and power modes.
- Test 1 scores workers and gear only. Zones and robot proximity are scored only in Test 2.
- The request was written for a workcell camera and was not changed for building sites.
- Cosmos 3 Edge is BF16, the only precision NVIDIA lists as tested.
- The sample answers are from run 1 of each model; the per-run records with every answer are in [`reports/thor/`](../reports/thor/) as `construction_ppe_2026-12-06_*_run*.json`.

## Attribution

The Test 1 images in [`samples/`](samples/) are from the Ultralytics Construction-PPE dataset, Ultralytics team, November 2026, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source: <https://docs.ultralytics.com/datasets/detect/construction-ppe>. Changes: scaled to a 1280-pixel longer side and re-encoded as JPEG.

### Check Test 1 yourself

The Test 1 scorer is public: [`scripts/compare_reasoner_photos.py`](../scripts/compare_reasoner_photos.py), with its tests in [`tests/test_reasoner_photos.py`](../tests/test_reasoner_photos.py). With the dataset downloaded from Ultralytics, these two commands rebuild the scaled images and labels and score the six recorded runs:

```bash
python -m scripts.compare_reasoner_photos prepare <construction-ppe folder> <work folder>
python -m scripts.compare_reasoner_photos score reports/thor/construction_ppe_2026-12-06_session.json <work folder>/manifest.json
```

The second command writes `construction_ppe_2026-12-06_summary.json` and `.md` next to the session file, replacing the committed copies; on 2026-12-17 both came out byte for byte the same. The script's `run` command, which sends the images to the models, needs the full build's adapter and is not runnable from this repository.

Test 2's scorer, its labeled simulation pictures and the JSON schema used in both tests stay in the full build. The prompt is public in the adapter named above.

# Changelog

What changed in Physical AI Safety Observability, newest first. The public
edition is frozen behind the README's Editions section; work lands in
monthly batches. A number named here is read from a committed record under
`reports/`.

## Unreleased

- 2026-12-17: The Test 1 scorer is public: `scripts/compare_reasoner_photos.py` (prepare and score; its run command needs the full build's adapter) with `tests/test_reasoner_photos.py`, and the six per-run records and session file of the 2026-12-06 session in `reports/thor/construction_ppe_2026-12-06_*`. Rebuilding the manifest from the Ultralytics dataset and scoring the records from this repository reproduced the committed summary JSON and Markdown byte for byte. The results page has a "Check Test 1 yourself" section, and it and the README now say only Test 2's scorer, labels and schema stay in the full build. Three docstring lines were corrected to match the results page (images, not photos only; the 512-token cap). No number changed.
- 2026-12-15: `tests/test_repo_hygiene.py` guards tracked prose in CI: boards named instead of machines, no home directories, LAN addresses, assistant names or em dashes, and no handoff notes in the tree. The one em dash it found, in a run label of `scripts/build_evidence_pages.py` and the matching line of `reports/index.html`, is now a colon; no measured value changed.
- 2026-12-10: The results page shows the Cosmos 3 generated-lighting images: a labeled sheet, `results/samples/cosmos3-transfer-gate-day-dusk-night.jpg` (SHA-256 in `SHA256SUMS`), with one frame of each of the five gate test clips and its Cosmos3-Nano-Sim-Transfer daylight, dusk and night redraws, and the gate results already in `docs/benchmarks.md` (decision right 15 of 15 in every version; safety-glasses reads 45, 39, 38 and 27 of 45). No number is new.
- 2026-12-07: The README is now a one-page front page in the style of leading open robotics repositories: a centered title with links, the status note, a quick start in the first screen, news, highlights, one results table for both labeled tests, a diagram of how it works, a documentation table, the repository structure, what is not yet measured, planned upgrades and the editions. The detailed measurement sections moved unchanged to `docs/benchmarks.md` (links adjusted to the new folder), and the results page links point there. `docs/architecture.md` is rewritten to match the code: the three loops, every component, the five rules, the adapter contract, design decisions and limits; it no longer says Jetson deployment is planned. No file was moved or renamed.
- 2026-12-06: A results page, `results/cosmos3-edge-vs-reason2.md`, compares Cosmos 3 Edge (4B) and Cosmos Reason 2 (2B) in two labeled tests on the Thor. Test 1 is new: the 200 validation images of the Ultralytics Construction-PPE dataset (CC BY 4.0; photographs and generated images, unmarked), three runs per model on JetPack 7.2.2 at 120 W, recorded in `reports/thor/construction_ppe_2026-12-06_summary.json`. Cosmos 3 Edge made 0 false missing-hard-hat calls against Reason 2's 17, but gave no usable answer on 44 of 200 images against 21, so it found 272 of 481 workers against 334; on the 140 images both always answered, both found about 95 percent of workers. Test 2 is the 2026-11-14 simulation comparison with its board and server versions (MAXN, L4T R38.4.0, JetPack 7.1). Five Test 1 images with run-1 answers from both models are in `results/samples/` (SHA-256 in `SHA256SUMS`), with the dataset's attribution and the changes made.
- 2026-12-05: The README status line no longer says the project is under field validation on live cameras; it now says it runs on the Thor against simulation, generated clips and a labeled set of construction-site images, with live-camera and real-site validation not yet done, which matches Not yet measured. The opening paragraph no longer says no labelled ground truth exists; it and Not yet measured now name both labeled tests, and the labeled simulation section links the results page.
- 2026-12-05: The evidence page and its generator (`scripts/build_evidence_pages.py`) say the 2026-09-09 footage has no labels, instead of saying no labelled ground truth exists, and point to the labeled simulation results. Only those two lines of `reports/index.html` were changed; the page was not rebuilt.
- 2026-11-15: The Editions section names the private edition "the full build" instead of "Pro", lists what it now adds (the access gate, the labeled scorer and Cosmos 3 Edge), and links its report page on obiedeh.github.io.
- 2026-11-15: Showcase brought up to the README: a section on the labeled simulation results and the Cosmos 3 runs (false gear alarms 11 to 0 with required fields; people found 29 to 44 of 45 and false proximity alarms 16 to 0 with Cosmos 3 Edge, which read gear worse; gate scenes redrawn darker with Cosmos Transfer), Cosmos 3 Edge in the models line, the status ledger moved to November, and two ledger lines that said no rule had been rated corrected. The hero's artifact count, now stale, is reworded without a number.
- 2026-11-15: The README reports the other Cosmos 3 work in the full build: Cosmos3-Nano-Sim-Transfer on `jetson-agx-thor` redrew the access gate's five test clips as daylight, dusk and night (148 to 156 s and 3.5 to 3.8 Wh a clip); with Cosmos Reason 2 the gate's decision held at 15 of 15 in every version while the safety-glasses read fell from 45 to 27 of 45 by night; Cosmos 3 Edge behind the same gate denied every compliant worker. Summary and generation records and one still under `reports/thor/gate_lighting_transfer_2026-11-15_*`.
- 2026-11-15: Results on 60 labeled simulation pictures, measured with the full build's scorer on `jetson-agx-thor`, are reported in the README with their summary reports. Baseline, Cosmos Reason 2 (2B): required `hard_hat` and `vest` fields took false protective-gear alarms from 11 to 0 with all 15 real ones kept, the person found in 29 of 45, 16 false proximity alarms (2026-10-17, `reports/thor/model_accuracy_*_2026-10-17.json`). Cosmos 3 Edge (4B) on the same request: the person found in 44 of 45, 14 of 15 zone entries, no false proximity alarms, and 3 false gear alarms with 13 of 15 real ones kept, with the launch flag it needed (2026-11-14, `reports/thor/reasoner_comparison_2026-11-14*`). The README's statements that nothing measures detection quality are updated to match. A machine name in the two copied 2026-10-17 reports was replaced with a board label; hashes in `reports/thor/SCRUB_2026-11-15.json`.
- 2026-11-03: The report header band reads "EmbodiedEdge Evidence"; the retired Labs label is removed.
- 2026-11-03: Evidence pages and their theme name the lab EmbodiedEdge; the retired EmbodiedEdge Labs name is removed.
- 2026-11-03: Machine names and a home path in 12 committed records replaced with board labels and <home>, with the as-measured hashes kept in reports/thor/SCRUB_2026-11-03.json; a committed handoff note removed (handoff notes live outside repositories).
- `docs/safety/hazard_analysis.md`: the observability rules read in SOTIF and
  ISO 26262 vocabulary (item, hazard table, triggering conditions, acceptance
  criteria, open items). Method and vocabulary only; no ASIL, no conformance
  claim.
- This changelog.

## 2026-10-10: the public edition is frozen behind an Editions section

- Reverts of the October work that continues privately in Physical AI
  Safety Pro, and the README's Editions section pointing at it.

## 2026-09-09 and before

- Measured on the Jetson AGX Thor: runtime overhead with the mock adapter,
  Cosmos-Reason2 2B and 8B inference cost via vLLM, constrained decoding,
  the evidence page. Event model, policy engine, operator console, evidence
  chain.

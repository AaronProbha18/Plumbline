## 1. Summary fields (#150)

- [ ] 1.1 `per_question` in each connector entry of the summary. Tests in `test_runner.py`: every scored question appears once, in golden-set order, with exactly `id`, `correct`, `faithful`, `abstained`; an unanswerable question has `correct: null`; an abstained question has `faithful: null` and, if answerable, `correct: false`; the summary has no `"answer"`; `questions` is still the count.
- [ ] 1.2 `report` is `report_path.name`. Test: a run with an absolute `--report` under `tmp_path` writes `report` equal to the bare file name, with no `/` or `\`.
- [ ] 1.3 `GET /quality` unchanged: add `tests/fixtures/quality/with_per_question.json` (a copy of `with_counts.json` plus `per_question`) and a byte case asserting its body equals the `with_counts` body. Update `docs/architecture/overview.md` if its "Evaluate" flow lists the summary's fields; `python scripts/check_links.py` passes.

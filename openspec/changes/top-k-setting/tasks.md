## 1. Setting

- [ ] 1.1 `core/settings.py`: `PLUMBLINE_TOP_K`, integer 1-20, default 5 (design D1, D2); `DEFAULT_TOP_K` moves here from `answering/retrieval.py`. Tests: unset -> 5, `3` -> 3, `0`, `-1`, `21`, `abc` and `2.5` -> `InvalidSettingError` naming the variable and range, value not echoed. Before starting, read #112's task 1.2 record of the context length sent to Ollama: if it is below 8,192, lower the upper bound here and in task 4.1's docs together.

## 2. Callers

- [ ] 2.1 `build_graph` requires `top_k`; chat and the Unanswered re-check pass `settings.top_k` through their composition roots. Tests: with `top_k=3` a fake retriever is asked for 3 and the prompt holds at most 3 chunks, for chat and re-check.
- [ ] 2.2 Starter-question job (`api/app.py`) and the eval runner use `settings.top_k`; the summary's `top_k` is the setting. Tests: the job passes the setting; a runner run with `top_k=3` records `"top_k": 3`; the app and runner refuse to start on an invalid value.

## 3. Quality view

- [ ] 3.1 `features/quality`: `top_k` joins the comparison (D4); missing counts as 5, present but invalid -> not measured (D3). Tests: differing `top_k` -> `"top_k"` in `config_differences`; missing -> not listed; `0` or `"5"` -> not measured.
- [ ] 3.2 Frontend: `config_differences` type and the "retrieved chunks" label in `ConnectorCard.tsx`. Test: the card shows "different retrieved chunks".

## 4. Docs

- [ ] 4.1 `docs/run/configuration.md` (variable, range and why 20) and `docs/run/eval-results.md` ("retrieved chunks" in the not-current line). `mkdocs build --strict`, `check_links.py`.

## 5. Eval and default (waits for #113; not on #112's or #200's eval day)

- [ ] 5.1 Run the four evals in `eval-plan.md`; record quality and tokens for both settings, the noise per metric and the rule's result in `verification.md`. If all three conditions hold, set `DEFAULT_TOP_K = 3`, update the spec, docs and tests that name 5, and commit the `top_k=3` summary as the baseline; otherwise keep 5 and commit the `top_k=5` summary.

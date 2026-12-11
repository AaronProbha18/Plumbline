Starts after #204 (#112) merges: merge `main` in once, then begin.

## 1. Price lookup

- [ ] 1.1 `infra/models.py`: `token_prices(model_id)` per design D4, from LiteLLM's bundled map; `None` when absent or both prices 0. Record in `design.md` the map key and entry found for `ollama:llama3.1:8b` on `litellm-core==1.112.0` (replacing the UNVERIFIED note). Also a helper giving the installed LiteLLM version, written into the summary as `price_map` (bundled prices go stale). Unit tests: the version string, a priced hosted id, an Ollama id -> `None`, an unknown id -> `None`, no network.

## 2. Runner metering

- [ ] 2.1 `evals/runner.py`: `_Metered` wrapper (design D1) around the chat model and the judge; per-question `chat_tokens` and `judge_tokens` in the full report (D2, D3). Tests with fake models: usage present, a retry's two calls summed, a refused question at 0, missing usage -> null. Confirm against the real adapter that Ollama returns usage and update D3's UNVERIFIED note.
- [ ] 2.2 Summary `tokens` block per connector (D5): mean and p95 per model, `cost_per_100` or `"not priced"`, `unreported`. Tests: aggregates over a fixed set, an unpriced model never 0, nulls left out, the summary holds no prompt, answer text or key.

## 3. Back-compat

- [ ] 3.1 Quality loader test (D6): a pre-change summary loads as today, and the same summary with a `tokens` block gives an identical `GET /quality` response. No change to `features/quality`.

## 4. Docs and evidence

- [ ] 4.1 `docs/run/eval-results.md`: the `tokens` block, `"not priced"`, `unreported`, and that judge tokens are separate from the answer's. `mkdocs build --strict`, `check_links.py`.
- [ ] 4.2 One full `uv run plumbline-eval` with the baseline models; quote each connector's `tokens` block in `verification.md`.

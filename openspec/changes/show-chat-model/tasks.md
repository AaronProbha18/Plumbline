## 1. Backend

- [x] 1.1 `/health` returns `chat_model` (the `PLUMBLINE_LLM` value, or `null` when unset or empty); update `test_health.py` and the `/health` assertion in `test_ui_mount.py`; document the field wherever the docs list `/health`.

## 2. Frontend

- [x] 2.1 Add a `/health` fetch helper that returns the model id, or `null` on a null value or any failure, with a unit test for each case.
- [x] 2.2 Add a footer line under the Docs link in `Sidebar.tsx` (no footer exists today; hidden when the sidebar is collapsed) that shows the model id when the helper returns one and nothing otherwise, with tests for both scenarios (model present; no model / request failed).
- [x] 2.3 Restyle `Sidebar.tsx` to the "Plumbline — App Shell with Sidebar" design's Sidebar component (logo size, filled New chat, uppercase group labels, 36px rows, footer divider, model card showing the id only); no new items, routes or backend fields.

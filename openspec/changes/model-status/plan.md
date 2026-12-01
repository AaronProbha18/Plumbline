## Task
1.2 GET /models/chat/status with 30 s cache, lock, refresh=true.

## Plan
- model_status.chat_status(refresh) with module cache + lock; route in api/app.py.
- backend/tests/test_model_status_api.py: cache, refresh, expiry, no internals, /health untouched.
## Checks
ruff, pytest

## Task
1.1 model_status.py check (Ollama /api/tags + generation fallback) with tests.

## Plan
- New backend/src/plumbline/model_status.py: check_chat_model() -> (status, reason).
- New backend/tests/test_model_status.py, httpx.get mocked.
- Verified live: /api/tags -> {"models":[{"name":"llama3.1:8b",...}]}; untagged name resolves to :latest
  (/api/show llama3.1 -> "llama3.1:latest not found"); Ollama answered on localhost:11434.
## Checks
ruff check, ruff format --check, pytest

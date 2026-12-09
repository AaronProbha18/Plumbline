# Verification: litellm-model-calls

## 1.1 Embedding parity

LangChain `OllamaEmbeddings` (`ollama:nomic-embed-text:latest`) vs `litellm.embedding` (`ollama/nomic-embed-text:latest`, litellm-core 1.112.0), every chunk of the sample corpus (pdf and docx, default chunker): 41 chunks.

| Statistic | Cosine |
| --- | --- |
| min | 1.0 |
| mean | 1.0 |

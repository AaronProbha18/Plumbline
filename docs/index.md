# Plumbline

Plumbline answers questions about your own documents, and shows where each
answer came from. If your documents don't contain the answer, it says so
instead of guessing.

**New here? [Install Plumbline](get-started/install.md).**

## Who it's for

People who want to ask questions of their own PDF and Word (DOCX)
documents and check the answers, on a machine they control. Plumbline is
pre-alpha: it works, but expect rough edges.

## How trust works

- **Every answer cites its sources.** Each citation gives the document
  title and a page number or heading, and you can open it to read the
  passage.
- **No support, no answer.** When the passages found don't support an
  answer, Plumbline says it can't answer.
- **Quality is measured.** Each kind of document must score at least 0.80
  (80%) on a fixed question set for correctness, faithfulness to the
  sources, and refusing questions the documents can't answer. The scoring
  is done by a language model whose own marking is first checked against
  human labels.

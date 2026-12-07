---
hide:
  - navigation
  - toc
---

<div class="pl-hero" markdown>

# Plumbline

Ask questions about your own documents and see where every answer comes from.

[Install](get-started/install.md){ .md-button .md-button--primary }
[How it works](#how-trust-works){ .md-button }

</div>

<div class="grid cards" markdown>

- **Get started**

    Install Plumbline and ask your first question.

    [Install](get-started/install.md)

- **Use Plumbline**

    Ask questions, read citations and manage your documents.

    [Use Plumbline](use/index.md)

- **Run it**

    Settings, models, upgrades, backups and fixes.

    [Run it](run/index.md)

- **Develop**

    Guides, architecture and decisions for people who change the code.

    [Develop](develop/index.md)

</div>

![A cited answer in Plumbline's chat, with the source under the answer.](assets/screens/answer-light.png#only-light){ .pl-screen }
![A cited answer in Plumbline's chat, with the source under the answer.](assets/screens/answer-dark.png#only-dark){ .pl-screen }

## Who it's for

People and small teams who want answers from their own documents, on a
machine they control, using models that run locally, and who need to
trust those answers. It reads PDF and Word (DOCX) files. Plumbline is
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

![How an answer is made and how quality is measured: a question finds passages from your documents; if they support an answer the answer cites its sources, otherwise Plumbline says it can't answer; separately, a scoring model, checked against human labels, marks answers to a fixed question set, and each kind of document must score at least 0.80.](assets/diagrams/how-trust-works.svg){ .pl-diagram }

# Showing eval results

Plumbline measures how good its answers are, and can show the latest
result in the app. This page explains the result and how to see it when
Plumbline runs in Docker.

## The 0.80 bar

An evaluation asks a fixed set of questions about sample documents and
scores the answers. A kind of document counts as supported only when it
scores at least 0.80 (80%) on each of three measures:

- **Correctness:** the answer is right.
- **Faithfulness:** the answer sticks to what the sources say.
- **Abstention:** when the documents don't hold the answer, Plumbline says
  so instead of guessing.

A language model does the scoring, and its marking is first checked against
human labels.

## Run an evaluation

Running one needs the source code and extra tools, so the steps live in the
repository: see
[evals/README.md](https://github.com/AaronProbha18/Plumbline/blob/main/evals/README.md).
A full run writes a summary file, `evals/reports/latest.summary.json`.
A partial run, or one that stops because the scoring model hasn't been
checked, doesn't count: the app shows "Not measured" for it.

## Show the result in Docker

The Docker image doesn't contain the `evals/` folder, so the app can't find
the summary file and shows "Not measured". To fix that, save this as
`docker-compose.override.yml` next to `docker-compose.yml`. Docker Compose
reads it automatically.

```yaml
services:
  app:
    environment:
      PLUMBLINE_EVAL_SUMMARY: /app/eval-summary.json
    volumes:
      - ./evals/reports/latest.summary.json:/app/eval-summary.json:ro
```

!!! warning

    Create the summary file before you start Plumbline. If it doesn't
    exist, Docker creates a folder at that path instead, and the app keeps
    showing "Not measured".

Then restart Plumbline with `docker compose up`. The result appears on the
**Connectors and quality** page.

## When the result says it isn't current

The page compares the models and the answer threshold used in the
evaluation with the ones the running app uses. If the chat model, the
embedding model or the threshold differs, it shows "This result is not
current" and names what differs. This is expected when the app runs a
different model from the one the evaluation used: the result describes the
other setup, not yours. Run an evaluation with your own settings to get a
result that applies to them.

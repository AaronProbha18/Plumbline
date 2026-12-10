# Privacy

This page covers what Plumbline stores, where your text goes, and what it
writes to its logs. While Plumbline is pre-alpha, we recommend using test or public
documents.

## What is stored

Plumbline stores this in its own database, on the machine that runs it:

- the title, file name and passages of each document you add;
- every question you ask and every answer, with its citations and the
  passages quoted in them;
- your ratings of answers and the comments you wrote;
- the notes you wrote when dismissing an unanswered question.

Plumbline keeps this until you delete it; nothing expires. To remove your
history, open **Settings** and use **Delete everything** in the Your data
section: it deletes your chats and answers (with the passages quoted in them),
your ratings and comments, unanswered questions and re-check history, and
optionally your documents too. Deleting a single document removes its
passages, including the ones quoted in saved answers, but keeps the answers
already given about it. The list of finished background jobs is also trimmed
automatically to the 20 most recent per kind. See
[Your data](your-data.md) for exactly what is deleted and kept, where the
database lives, and how to back it up or delete it.

## Where your text goes

The models read your text, so where they run decides who sees it.

| Model | Runs on your machine (such as Ollama) | Hosted by a provider |
| --- | --- | --- |
| Chat model | Your question and the passages used to answer it stay on your machine. | They are sent to that provider. |
| Embedding model | Document text and questions stay on your machine. | Document text is sent when you add a document, and each question when you ask it. |

Only Ollama is included today; see [Model providers](model-providers.md).

## What the logs hold

Plumbline's logs don't contain your questions, answers or document text.
Error logs can, however, include the text of an error raised by a library
Plumbline uses, and that text may contain a fragment of a file being read
or of a request to a model. Treat the logs as sensitive if your documents
are.

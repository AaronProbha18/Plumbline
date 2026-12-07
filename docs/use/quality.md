# The quality page

Choose **Connectors and quality** in the sidebar to see how well Plumbline
answers. The page calls each kind of file Plumbline can read a
*connector*: PDF and Word are the ones that come with it.

![The Connectors and quality page with a card for Word and one for PDF. Both pass, with a score for correctness, faithfulness and abstention, and the date of the last check.](../assets/screens/connectors-light.png#only-light){ .pl-screen }
![The Connectors and quality page with a card for Word and one for PDF. Both pass, with a score for correctness, faithfulness and abstention, and the date of the last check.](../assets/screens/connectors-dark.png#only-dark){ .pl-screen }

## The 0.80 bar

Plumbline is tested with a fixed set of questions about sample documents.
Each kind of file gets three scores from 0 to 1:

- **Correctness**: the answer is right.
- **Faithfulness**: the answer sticks to what the sources say.
- **Abstention**: when the documents don't hold the answer, Plumbline says
  so.

A kind of file counts as supported when all three are at least 0.80. The
page marks 0.80 on each bar. A card says **Passes**, or **Below bar** with
the failed scores in red. A file type below the bar still works, but its
answers are less reliable.

How a result gets onto this page is described in
[Showing eval results](../run/eval-results.md).

## Read a card

Each card shows the file type, how many of your documents use it, the
three scores, and a line such as "Last checked", the date, how many
answerable and unanswerable questions were asked, and the models and
answer threshold used.

## "Not measured" and "not current"

- **Not measured**: no evaluation result is available for that kind of
  file, so there are no scores. [Showing eval results](../run/eval-results.md)
  explains how to show one.
- **This result is not current**: the evaluation used a different chat
  model, embedding model or threshold than Plumbline is using now. The
  scores describe the other setup. See
  [Choosing a model](../get-started/choosing-a-model.md).

The scores come from the questions in the test set, not from your own
documents or questions.

"""Prompt text and fixed replies of the answer graph (changing any is answer-quality)."""

ABSTAIN_MESSAGE = "I can't answer that from the indexed documents."
NOT_IN_SOURCES = "NOT_IN_SOURCES"

PROMPT = """Answer the question using ONLY the sources below.
Write the answer sentence first, then cite every claim with its source id in
square brackets after it. Never reply with citations alone.

Example:
Sources: [c1] The office opens at 9am.
Question: When does the office open?
Answer: The office opens at 9am [c1].

If the sources do not contain the answer, reply with exactly {sentinel} and nothing else.

Sources:
{sources}

Question: {question}"""

RETRY_NO_TEXT = (
    "Your reply had no answer text. Write the answer sentence first, "
    "then its source ids in square brackets, e.g. The office opens at 9am [c1]."
)
RETRY_NO_CITATION = (
    "Your reply cited no source. Answer using ONLY the sources and end each claim "
    "with its source id in square brackets, e.g. [c1]."
)

# cited-answering Specification

## Purpose

A question in, a streamed answer with citations or an abstention out. Introduced by the `rag-foundation` change.

## Requirements

### Requirement: Grounded answer with citations

The system SHALL answer a question using only retrieved chunks and SHALL
return, with every answer, citations identifying the document title and
locator of each chunk the answer relies on.

#### Scenario: Answerable question

- **GIVEN** an indexed document states the refund window is 30 days
- **WHEN** the user asks "What is the refund window?"
- **THEN** the streamed answer states 30 days
- **AND** the citations include that document's title and the locator of the supporting chunk

### Requirement: Abstain when the sources do not answer

The system SHALL abstain - stating the answer is not in the indexed
sources - when retrieval finds no chunk above the relevance threshold, or
when the retrieved chunks do not support an answer. An abstention SHALL
carry no citations.

#### Scenario: Question outside the corpus

- **GIVEN** no indexed document mentions shipping times
- **WHEN** the user asks "How long does shipping take?"
- **THEN** the answer says this is not covered by the indexed documents and includes no citations

#### Scenario: Empty index

- **GIVEN** no documents are indexed
- **WHEN** the user asks any question
- **THEN** the system abstains without calling the LLM for generation

### Requirement: Streamed response

The system SHALL stream the answer incrementally and SHALL deliver
citations and an end-of-response marker in the same stream.

#### Scenario: Stream completes

- **WHEN** a question is sent to the chat endpoint
- **THEN** the client receives text deltas, then the citations, then an end marker

### Requirement: No self-reported confidence

The system SHALL NOT display or return an LLM-generated confidence
percentage for an answer.

#### Scenario: Answer payload

- **WHEN** any answer is returned
- **THEN** it contains no confidence score field

### Requirement: Answer format

The generate prompt SHALL ask for the answer sentence first, followed by
its `[cN]` citations, SHALL include one short worked example of that
format, and SHALL instruct the model never to reply with citations alone.

#### Scenario: Prompt carries the format and an example

- **GIVEN** retrieved chunks above the threshold
- **WHEN** the model is called to answer
- **THEN** the prompt it receives asks for the answer sentence first, then its `[cN]` citations, contains one worked example of that format, and tells the model never to reply with citations alone

### Requirement: Corrective retry before abstaining

When a reply is citation-only, or has answer text but no valid citation,
the system SHALL regenerate once with a corrective instruction naming the
failure; if the second reply still fails, it SHALL abstain. A reply
containing `NOT_IN_SOURCES` SHALL abstain without a retry. The system
SHALL never show a citation-only answer.

#### Scenario: Citation-only reply is retried

- **GIVEN** a retrieved chunk that contains the answer
- **WHEN** the model replies with citation markers only (e.g. `"[c1]"` or `"[40] [c1]"`)
- **THEN** the model is called once more with a corrective instruction, and a valid second reply is returned as the answer with its citations

#### Scenario: Citation-only twice abstains

- **GIVEN** the model replies with citation markers only, twice
- **WHEN** the question is answered
- **THEN** the system abstains with no citations, after exactly two model calls

#### Scenario: Answer without a valid citation is retried

- **GIVEN** a reply with answer text but no `[cN]` within the retrieved range
- **WHEN** the question is answered
- **THEN** the model is called once more with a corrective instruction; a second reply with a valid citation is returned, and otherwise the system abstains

#### Scenario: NOT_IN_SOURCES is not retried

- **GIVEN** the model replies `NOT_IN_SOURCES`
- **WHEN** the question is answered
- **THEN** the system abstains after exactly one model call

### Requirement: Deterministic generation

The chat model used for answers SHALL run with temperature 0.

#### Scenario: Chat model sampling

- **WHEN** the chat model is built from `PLUMBLINE_LLM`
- **THEN** its temperature is 0

### Requirement: Baseline models meet the trust gate

With the 7.4 baseline models on the reference M1, generation SHALL reach
correctness of at least 0.80 on `docx` and `pdf`, while faithfulness and
abstention stay at or above 0.80, with the abstain threshold, golden sets
and judge unchanged.

#### Scenario: Gate met

- **GIVEN** `ollama:llama3.1:8b` (chat), `ollama:nomic-embed-text` (embeddings), `ollama:qwen2.5:7b` (judge), threshold 0.3
- **WHEN** `plumbline-eval --connectors pdf,docx` runs, twice
- **THEN** both runs report correctness >= 0.80, faithfulness >= 0.80 and abstention >= 0.80 on each connector, compared with the 7.4 baseline in the eval plan

# Asking questions and reading citations

## Ask a question

Type your question in the box at the bottom of the chat and send it. Write
it the way you'd ask a colleague. Plumbline answers each question on its
own, without the earlier ones in the chat, so write a follow-up as a whole
question: "What is the footwear return window?", not "And for boots?".

## Start from a suggested question

In an empty chat, Plumbline can show up to three questions written from
your documents, under "Questions from your documents". Each one names the
document it came from. Choose one to ask it.

![An empty chat with the question box and three suggested questions, each naming the document it came from.](../assets/screens/chat-light.png#only-light){ .pl-screen }
![An empty chat with the question box and three suggested questions, each naming the document it came from.](../assets/screens/chat-dark.png#only-dark){ .pl-screen }

- They are written by the chat model a little while after you add
  documents, so they may not be there right away. If none are ready,
  you see only the question box. They disappear when you start typing or
  once the chat has a message.
- If you narrow the chat to some collections, the heading becomes
  "Questions from" and the collection names, and the questions come only
  from those collections. Choosing one asks it in the same collections.
- If Plumbline was stopped before every document had its questions, it
  writes the missing ones the next time it starts.

## Read the answer

Plumbline builds the whole answer before it shows anything, so on a slow
machine you wait, and then the answer appears at once. If an answer ends in
a red error box, see [Troubleshooting](../run/troubleshooting.md).

![A cited answer in Plumbline's chat. Under the answer is the source, the returns policy, and the copy, regenerate, thumbs-up and thumbs-down buttons. The sidebar lists saved chats.](../assets/screens/answer-light.png#only-light){ .pl-screen }
![A cited answer in Plumbline's chat. Under the answer is the source, the returns policy, and the copy, regenerate, thumbs-up and thumbs-down buttons. The sidebar lists saved chats.](../assets/screens/answer-dark.png#only-dark){ .pl-screen }

Under each answer, **Copy** copies the answer. The icon changes to a tick once
it has copied.

## Read the citations

In the answer, each claim carries a small numbered chip. Under it is a list
of sources with the same numbers. Each gives the document title and where the
passage sits in it: a page number for a PDF, a heading for a Word file.

- Choose a chip to jump to its source and open the passage Plumbline used.
  Choose a source to open or close it. Read the passage next to the answer to
  check the answer.
- A chat saved before Plumbline kept passages has no chips: its sources show
  the title and place but don't open. If you have deleted the document since,
  the source also says "Source no longer indexed". See
  [Saved conversations](saved-conversations.md).

## When Plumbline can't answer

If the passages it found don't support an answer, Plumbline says so
instead of guessing: "I can't answer that from the indexed documents." A
refusal means the documents don't cover the question.

When you searched all documents, a refusal also gets an **Added to
Unanswered** link. Follow it to see the question in
[Unanswered questions](unanswered.md).

## Choose what the chat searches

The chat searches all your documents unless you narrow it. Above the chat,
the header says what it searches, for example "Searching all 4 documents".
To narrow it, open the menu at its right, which shows the current choice
("All documents" at first). On a narrow screen the menu shows only its
icon, and it opens the same choices:

- **All documents** searches everything.
- **Selected collections** searches only the collections you tick. A
  [collection](documents.md#collections) is a group of documents you made.

Documents that are in no collection (Unsorted) are searched only when the
chat searches all documents. The choice applies to this chat only. While
you narrow the search, the box shows "Searching:" and the collection
names, and each answer says "Searched:" with the same names.

### Refusals inside a collection

If a question can't be answered from the collections you chose, Plumbline
says "I can't answer that from" and the names of those collections. Under
it, **Search all documents instead** asks the same question again across
everything, once. The chat's own choice stays as it was. A refusal inside
a collection isn't added to Unanswered, because it says nothing about
which documents are missing.

If the collections you chose hold no documents, the chat says "The
selected collections have no documents." with the same button.

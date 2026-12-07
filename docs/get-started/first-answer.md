# Your first answer

By the end of this page you have asked Plumbline a question about a
document and opened the source of its answer. It assumes Plumbline is
running: if not, start with [Install](install.md).

## 1. Open Plumbline

Go to <http://localhost:8000>. With no documents yet, you see a welcome
screen with two buttons, **Upload documents** and **Try the sample
documents**.

## 2. Add documents

Pick one:

=== "Try the samples"

    Choose **Try the sample documents**. Plumbline adds four short PDFs
    from a fictional outdoor-gear shop: a returns policy, an e-bike owner
    manual, an employee handbook and meeting notes. They are made-up
    text, so nothing about you or your work is in them.

=== "Upload your own"

    Choose **Upload documents**. On the Documents page, choose **Browse
    files** (or **Upload**) and pick a PDF or Word (DOCX) file. When it is
    ready, Plumbline shows "Indexed" with the title and the number of
    sections it found. If you add the same file again, it says the file
    is already indexed. Then choose **New chat** in the sidebar to go
    back to the chat.

    Plumbline reads PDF and Word files only. It answers only from
    documents it has indexed.

## 3. Ask a question

Type a question in your own words and send it. Under the box Plumbline may
also offer a few questions written from your documents, each naming its
document. Choose one to ask it. They can take a little while to appear
after you add documents.

![An empty chat with the question box and three suggested questions, each naming the document it came from.](../assets/screens/chat-light.png#only-light){ .pl-screen }
![An empty chat with the question box and three suggested questions, each naming the document it came from.](../assets/screens/chat-dark.png#only-dark){ .pl-screen }

 With the samples, try:

> What is the general return window?

Plumbline builds the whole answer, with its citations, before it shows
anything, so the answer appears all at once. On a slow machine that can
take a while.

With the samples, the returns policy says most items can be returned
within 14 days of delivery, so the answer should say the same.

![A cited answer in Plumbline's chat. Under the answer is the source, the returns policy, and the copy, regenerate, thumbs-up and thumbs-down buttons. The sidebar lists saved chats.](../assets/screens/answer-light.png#only-light){ .pl-screen }
![A cited answer in Plumbline's chat. Under the answer is the source, the returns policy, and the copy, regenerate, thumbs-up and thumbs-down buttons. The sidebar lists saved chats.](../assets/screens/answer-dark.png#only-dark){ .pl-screen }

## 4. Open a source

Under the answer is a numbered list of sources. Each line gives the document
title and where in it the passage sits: a page number for a PDF, a
heading for a Word file. Choose a line to open the passage Plumbline
used, and read it next to the answer.

If the answer says something the passage doesn't, trust the passage and
[tell Plumbline the answer was wrong](../use/feedback.md).

## If Plumbline says it can't answer

When the documents don't hold the answer, Plumbline says "I can't answer
that from the indexed documents." instead of guessing. Try a question the
documents don't cover. The samples don't name a company CEO, so "What is the
name of the company's CEO?" should show this. It comes from the question
set Plumbline is tested with, where it was refused correctly every time
it was run, which is why it is the example here.

## Next

- [Asking questions and reading citations](../use/asking-questions.md)
- [Documents and collections](../use/documents.md)
- [Choosing a model](choosing-a-model.md), if answers are slow or poor
- [Troubleshooting](../run/troubleshooting.md)

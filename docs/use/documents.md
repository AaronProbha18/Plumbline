# Documents and collections

Open **Documents** in the sidebar. Plumbline answers only from the
documents listed here. It reads PDF and Word (DOCX) files.

![The Documents page with four sample documents, a collection called Policies, a search box and the upload box.](../assets/screens/documents-light.png#only-light){ .pl-screen }
![The Documents page with four sample documents, a collection called Policies, a search box and the upload box.](../assets/screens/documents-dark.png#only-dark){ .pl-screen }

## Add a document

Choose **Upload** and pick a file, or drop a file on the strip under the
title. Plumbline shows one of these messages under the strip:

- "Indexed" with the title and the number of sections: the document is
  ready to ask about.
- "is already indexed": you added that file before. Nothing changes.
- A message that the file can't be added or read: it isn't a PDF or Word
  file, or Plumbline couldn't read it.
- A message that your documents were indexed with a different embedding
  model: Plumbline refuses new uploads until you fix it. See
  [Embedding model mismatch](../run/troubleshooting.md#embedding-model-mismatch).

Add one file at a time. If a collection is open on the page when you
upload, the document joins that collection.

## Find a document

Type in **Search documents** to find documents whose title contains your text. The buttons **All**,
**PDF** and **Word**, each with a count, show one kind of file. Each row
shows the title, the type, its collections ("Unsorted" if it has none) and
the date added.

## Collections

A collection is a named group of documents, for example one per project. A
document can be in several collections. You can limit a chat to some
collections, as described in
[Asking questions](asking-questions.md#choose-what-the-chat-searches).

The panel on the left lists **All documents**, each collection with its
count, and **Unsorted** for documents in none. Choose one to show only its
documents.

- **New collection** asks for a name of 1 to 100 characters. Two
  collections can't share a name.
- With a collection selected, **Rename** changes its name and **Delete**
  removes it after you confirm. A message offers **Undo** for 10 seconds.
  Its documents stay; any left in no collection show as Unsorted.
- On a document's row, the menu with the three dots lists your
  collections as tick boxes under "Add to collections". Tick or untick to
  add the document to a collection or remove it. **New collection** there
  creates a collection and adds the document to it.

## Delete a document

Choose the trash icon on a document's row, then **Delete** to confirm. The
document is no longer used in answers. Old chats that cited it show
"Source no longer indexed".

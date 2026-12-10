Execution starts after #215 (#209) merges and `main` is merged into this branch once. No tooltips (#213) and no toasts (#212) here.

Split point: if the finished diff exceeds about 400 changed lines outside tests, split before review: Documents (2.1, 2.2) and Connectors (4.1) move to a second PR.

## 1. Shell and chat

- [x] 1.1 Sidebar group labels and the Chats heading use #209's type scale, with no `text-[Npx]` below its minimum; test that no sub-minimum size remains in `Sidebar.tsx` and `ChatList.tsx`
- [x] 1.2 Chat-row actions visible on hover, focus and touch, and a roomier inline delete confirmation (layout only); tests for the visibility classes and the confirmation. If the visibility already exists (`ChatList.tsx:108`), the test pinning it is that part of the task, and `verification.md` says the behaviour pre-existed
- [x] 1.3 Copy, regenerate and feedback on every completed answer (drop `autohide="not-last"`), visible on hover, focus and touch; test with two answers
- [x] 1.4 Mobile: below `md` the menu button shares a bar with the app name, so no bar holds only the button; test at a narrow viewport

## 2. Documents

- [x] 2.1 One upload entry (header button plus compact drop strip) replaces the two uploaders; keyboard-only upload still works; tests
- [x] 2.2 Collection Rename and Delete as proper buttons, Delete in the danger style; collection chips in each table row; tests

## 3. Unanswered

- [x] 3.1 Remove the empty space above the list, and the date range uses the app's own select (same four options, default Last 30 days); tests
- [x] 3.2 Success colour is reserved for a now-answered result; a row's inline "Still not answered" stays neutral (no inline now-answered state exists; #212 makes it a toast); test that it is not success-coloured and a failure stays danger

## 4. Connectors

- [x] 4.1 A measured card shows each metric against the 0.80 mark, an unmeasured card shows one next step (the eval command), and callouts have no left border; tests

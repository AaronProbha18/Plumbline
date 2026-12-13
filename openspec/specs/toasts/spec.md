# toasts Specification

## Purpose

One toast region for the results and errors of actions, app-wide: a single `useToast` hook, variants with fixed timing and roles, and deletes of chats and collections held for 10 s with Undo. Introduced by the `toasts` change (issue #212).

## Requirements

### Requirement: One toast region

The app SHALL show action results in one region named "Notifications": bottom-right on desktop, above the composer and full width on phones. A single hook SHALL be the only way to show a toast. A toast SHALL have a variant icon, a title, an optional one-line detail, an optional monospace line, up to two actions, and a button named "Dismiss". Titles SHALL be past tense and name the thing, and SHALL never be raw server text.

#### Scenario: Variants

- **GIVEN** each variant (success, info, warning, error)
- **WHEN** it is shown
- **THEN** it renders with the matching icon and theme tokens, announced exactly once: an error through a `role="alert"` (Base UI `priority: high`, the toast itself an `alertdialog` hidden from assistive tech until the region has focus), every other variant through the Notifications region's polite live region

#### Scenario: Focus and keyboard

- **GIVEN** a toast appears
- **WHEN** the person presses F6
- **THEN** focus did not move when the toast appeared, F6 reaches the "Notifications" region, and × is a button named "Dismiss"

### Requirement: Toast timing and limits

Success and info toasts SHALL hide after 3 s, or 10 s when they are an undo window (`hold`), pausing while hovered or focused. A toast that hides by itself SHALL show a thin line that fills as its time runs out, pausing with its timer, and SHALL slide out when it is full (fade only under reduced motion; no line). Warning and error toasts SHALL stay until dismissed. At most 3 toasts SHALL be visible. A toast with the same key SHALL update the existing one instead of adding another, and several failures of one kind SHALL become one toast with a count.

#### Scenario: Auto-hide

- **GIVEN** a success or info toast
- **WHEN** 3 s pass (10 s when held)
- **THEN** it hides

#### Scenario: Pause

- **GIVEN** a toast with a timer
- **WHEN** it is hovered or focused
- **THEN** the timer pauses, and resumes afterwards

#### Scenario: Sticky warnings and errors

- **GIVEN** a warning or error toast
- **WHEN** time passes
- **THEN** it stays until dismissed

#### Scenario: Limit

- **GIVEN** 4 toasts
- **WHEN** they are shown
- **THEN** at most 3 are visible

#### Scenario: Same message twice

- **GIVEN** a toast shown with a key
- **WHEN** the same key is shown again
- **THEN** the existing toast updates and none is added

#### Scenario: Counted failures

- **GIVEN** 3 uploads that fail
- **WHEN** their results arrive
- **THEN** one toast reads "3 files weren't added"

### Requirement: Messages that become toasts

These results SHALL show as toasts with the variant and actions listed in #212: upload finished or failed; chat, collection or document deleted; collection created or renamed; chat renamed; question dismissed; re-check and Re-check all finished (info, "View"); feedback sent; copied to clipboard; sample documents indexed; starter questions ready; a network or server failure on any action (error, "Try again"); and the embedding-model mismatch (warning). Form validation, per-row Unanswered state, empty and loading states, a page or list that cannot load its data (an empty state: "Couldn't load X." with a Try again button, never a toast), a failed answer in the chat, delete confirmations and the sidebar model status SHALL stay inline.

#### Scenario: Each listed result

- **GIVEN** an action from the list
- **WHEN** it completes or fails
- **THEN** a toast shows with that variant and those actions

#### Scenario: Document delete

- **GIVEN** a document
- **WHEN** the person confirms its delete
- **THEN** the document is deleted, and a plain success toast shows with no Undo

#### Scenario: No hand-made status messages

- **GIVEN** the frontend test suite
- **WHEN** a hand-made `role="status"` message exists outside the allowed inline list
- **THEN** a test fails

### Requirement: Held deletes with Undo

A chat or collection delete SHALL hide the item at once, show a success toast with Undo, and send the request after 10 s. Undo before then SHALL cancel the request and show the item again where it was. Each held delete SHALL have its own timer, toast and Undo. A held delete SHALL be sent at once when the person navigates within the app (except the move a delete itself causes), when its toast is closed or pushed out of the stack, and on `pagehide` as a `keepalive` request. A failed send SHALL show the item again with one error toast per item offering "Try again"; a 404 SHALL count as done.

#### Scenario: Undo in time

- **GIVEN** a chat or collection just deleted
- **WHEN** the person presses Undo within 10 s
- **THEN** no request is sent and the item is back where it was

#### Scenario: Navigation sends it

- **GIVEN** a held delete
- **WHEN** the person goes to another page in the app
- **THEN** the request is sent at once, and the toast stays without Undo

#### Scenario: Toast closed or pushed out

- **GIVEN** four deletes inside 10 s
- **WHEN** the fourth toast pushes the oldest out of the stack, or a toast is closed with ×, a swipe or Escape
- **THEN** that toast's delete is sent at once, and the others keep their Undo

#### Scenario: Leaving the app

- **GIVEN** a held delete
- **WHEN** the tab closes or reloads
- **THEN** the request is sent with `keepalive`

#### Scenario: Send fails twice

- **GIVEN** a held delete whose request fails
- **WHEN** it fails, and then fails again on "Try again"
- **THEN** the item shows again, and there is one error toast for it, not two

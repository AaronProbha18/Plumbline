## Task
2.2 Replace `outline-ring/50` and `ring-ring/50` with solid `outline-ring` and `ring-ring` everywhere in `src/` (including the vendored kit). Run `npm test`, lint and build.

## Scope
- sed the 6 files (index.css, ChatList, FeedbackControls, Sidebar, button, thread.aui). Guide: frontend-development-guide.md.
## Not in scope
- ring-destructive/20 and other tints.

## Files
| File | Change |
| --- | --- |
| the 6 files above | drop /50 on ring token |

## Tests
- translucent-ring test passes; full suite green.

## Checks to run
- npm test; npm run lint; npm run build (from frontend/)

## Risks / Questions
- none

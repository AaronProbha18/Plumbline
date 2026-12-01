## Task
2.3 refresh=true re-check when a chat answer ends in an error event.

## Plan
- adapter.ts: ConversationRef.onError called on the error event; ChatPane/AppShell/App thread it to useModelStatus().recheck.
- Test in adapter.test.ts.
## Checks
npm run lint, build, test

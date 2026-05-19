---
description: Save a dated journal entry distilled from the current chat.
---

Read the current conversation and distill what we just worked on into:
- `summary` (required) — one short line, what was done.
- `context` (optional) — what we were working on / where this fits.
- `next` (optional) — pending thread, only if there is one.

Then call the `journal_save` MCP tool with those arguments. Extra user input: $ARGUMENTS

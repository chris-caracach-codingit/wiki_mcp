---
description: Append a timeline entry to a debug journal.
---

Identify which debug journal this relates to (`title` — case-insensitive substring). Then distill the latest finding into:
- `note` (required) — what was tried or discovered.
- `result` (optional) — what happened.
- `next` (optional) — next step or hypothesis.

Call the `debug_save_to_journal` MCP tool with those arguments. Extra user input: $ARGUMENTS

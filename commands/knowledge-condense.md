---
description: Distill the current chat into a knowledge note and file it.
---

Read the chat and produce:
- `title` (required) — short, canonical name for this knowledge.
- `summary` (required) — one-paragraph TL;DR.
- `body` (required) — the actual content: how it works, key facts, gotchas. Free-form markdown.
- `tags` (optional, list).
- `related` (optional, list of slugs of related knowledge).

Call the `knowledge_condense` MCP tool with those arguments. Extra user input: $ARGUMENTS

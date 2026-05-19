# Wiki MCP

## Why

Because I want a way to deal with my daily dev tasks in the way I want.
I don't want an external tool with useless commands.
I want something built by me.
Because that's the "Arch" way of how things should be.

## Concepts

Two things in this system are called "project" and that's confusing, so:

- **Wiki** — a top-level knowledge base for one real-world thing (a job, a side project, a domain). Each wiki is a self-contained folder under `~/wikis/`. Switch with `/wiki-switch`.
- **Project** (inside a wiki) — a smaller initiative/feature living under that wiki's `projects/` folder. Created with `/project-start`.

Commands always operate on the **currently active wiki** (tracked in config).

## Save vs retrieve semantics

- **save** — Claude reads the current chat, distills it per the tool's **template**, and passes structured fields to the server. The server fills the template, dates it, writes the file. Templates are the contract that makes saved content predictable to retrieve later.
- **retrieve** — Loads content into Claude's context. Returns raw markdown with frontmatter and a tiny load header. No human-pretty formatting; no summarization; no truncation (a future `--human` variant can render for human reading).

Tool args follow a **hybrid shape**: structured args for metadata and key fields (`title`, `summary`, `status`, `tags`, `next`, …), free-form strings for long bodies (`body`, `problem`). The template fills the structure and embeds the body verbatim.

## Architecture

- **Server:** Python MCP server using the official `mcp` SDK over stdio.
- **Wiki root:** `~/wikis/`. Each wiki is `~/wikis/<wiki-name>/`.
- **Config:** `~/.config/wiki-mcp/config.json` — registered wikis + the active one.
- **Templates:** per-wiki, under `<wiki>/templates/`. Copied from bundled defaults on `/wiki-init`. Rendered with Jinja2 on each save.
- **Slash commands:** thin wrappers in `~/.claude/commands/wiki/*.md` so commands work from any Claude Code session.

## Config schema

`~/.config/wiki-mcp/config.json`:

```json
{
  "wikis": {
    "tiny-health": "/home/chris-cit/wikis/tiny-health",
    "personal":    "/home/chris-cit/wikis/personal"
  },
  "active": "tiny-health"
}
```

## Wiki folder structure

```
~/wikis/<wiki-name>/
├── journal/
│   └── <YYYY-MM>-journal.md
├── knowledge/
│   ├── index.md
│   └── <slug>.md
├── debug-journal/
│   ├── index.md
│   └── <YYYY-MM-DD>-<slug>.md
├── projects/
│   ├── index.md
│   └── <project-slug>/
│       ├── main.md
│       └── journal.md
└── templates/
    ├── journal-entry.md.j2
    ├── debug-journal.md.j2
    ├── debug-timeline-entry.md.j2
    ├── debug-resolution.md.j2
    ├── project-main.md.j2
    └── knowledge.md.j2
```

## Templates

Each save tool renders one template. Templates live per-wiki so each wiki can drift in style; the server falls back to bundled defaults if a wiki's template is missing.

Variables are simple: tool args go straight in. Optional fields use `{% if %}` blocks so omitted args don't leave empty sections.

### `journal-entry.md.j2`
Used by `/journal-save` and `/project-add-to-journal`. Appended to its target file.
```jinja
- {{ datetime }} — {{ summary }}
{%- if context %}
  - context: {{ context }}
{%- endif %}
{%- if next %}
  - next: {{ next }}
{%- endif %}
```

### `debug-journal.md.j2`
Used by `/debug-start-journal`. Body of the new file.
```jinja
---
title: {{ title }}
date: {{ date }}
status: open
---

# {{ title }}

## Problem
{{ problem }}

## Timeline
- {{ datetime }} — opened
```

### `debug-timeline-entry.md.j2`
Used by `/debug-save-to-journal`. Appended under `## Timeline`.
```jinja
- {{ datetime }} — {{ note }}
{%- if result %}
  - result: {{ result }}
{%- endif %}
{%- if next %}
  - next: {{ next }}
{%- endif %}
```

### `debug-resolution.md.j2`
Used by `/debug-close-journal`. Appended at end of file; frontmatter `status` flipped to `closed`.
```jinja
## Resolution
- root cause: {{ root_cause }}
- fix: {{ fix }}
{%- if lessons %}
- lessons: {{ lessons }}
{%- endif %}
```

### `project-main.md.j2`
Used by `/project-start`. Body of new `main.md`.
```jinja
---
title: {{ name }}
status: active
created: {{ date }}
tags: {{ tags | default([]) | tojson }}
---

# {{ name }}

## Goal
{{ goal }}

{%- if scope %}

## Scope
{{ scope }}
{%- endif %}

## Status
just started

## Notes
```

### `knowledge.md.j2`
Used by `/knowledge-condense`. Body of new knowledge file.
```jinja
---
title: {{ title }}
date: {{ date }}
tags: {{ tags | default([]) | tojson }}
related: {{ related | default([]) | tojson }}
---

# {{ title }}

## Summary
{{ summary }}

## Details
{{ body }}
```

## Commands

Every command maps 1:1 to an MCP tool of the same name (minus the `/`). All paths are relative to the active wiki.

### Wiki management

- **`/wiki-init <name>`** — Register and scaffold a wiki at `~/wikis/<name>`. Creates the folder structure, empty `index.md` files, and copies bundled templates into `<wiki>/templates/`. Does not switch.
- **`/wiki-list`** — Returns all registered wikis with their paths and marks the active one.
- **`/wiki-switch <name>`** — Sets `active` in config. Errors if `name` isn't registered.
- **`/wiki-status`** — Active wiki name and path.

### Journal

- **`/journal-save`** — Args: `summary` (required), `context?`, `next?`.
  Renders `journal-entry.md.j2` and appends to `journal/<YYYY-MM>-journal.md` (created if missing). No frontmatter on monthly journal files — they're append logs.
- **`/journal-retrieve`** — Args: `range?`.
  Returns raw markdown of the matching monthly file. `range` accepts:
  - omitted or `this-month` → current calendar month
  - `last-month` → previous calendar month
  - `YYYY-MM` → that month's file

### Debug

- **`/debug-start-journal`** — Args: `title`, `problem`.
  Renders `debug-journal.md.j2` to `debug-journal/<YYYY-MM-DD>-<slug>.md`. Updates `debug-journal/index.md`.
- **`/debug-save-to-journal`** — Args: `title` (locator), `note`, `result?`, `next?`.
  Finds the journal by case-insensitive substring match against frontmatter title and filename slug (errors if ambiguous). Renders `debug-timeline-entry.md.j2` and appends under `## Timeline`.
- **`/debug-close-journal`** — Args: `title` (locator), `root_cause`, `fix`, `lessons?`.
  Flips frontmatter `status` to `closed`, appends rendered `debug-resolution.md.j2` to the file.
- **`/debug-retrieve-from-journal`** — Args: `title` (locator).
  Returns full file content (frontmatter included) of the matched debug journal.

### Planning

- **`/project-start`** — Args: `name`, `goal`, `scope?`, `tags?`.
  Creates `projects/<slug>/` with `main.md` (from `project-main.md.j2`) and an empty `journal.md`. Updates `projects/index.md`.
- **`/project-add-to-journal`** — Args: `name` (locator), `summary`, `context?`, `next?`.
  Same render path as `/journal-save` (reuses `journal-entry.md.j2`), but appends to `projects/<slug>/journal.md`.
- **`/project-update-main`** — Args: `name` (locator), `section` (one of `Goal`, `Scope`, `Status`, `Notes`), `content`.
  Replaces the section's content in `projects/<slug>/main.md`.

### Knowledge

- **`/knowledge-condense`** — Args: `title`, `summary`, `body`, `tags?`, `related?` (list of slugs).
  Renders `knowledge.md.j2` to `knowledge/<slug>.md`. Errors if the slug exists (overwrites are a future `/knowledge-update`). Updates `knowledge/index.md`.
- **`/knowledge-gather`** — Args: `query`, `limit?` (default 5).
  Matches `query` against title + tags first; falls back to full-text grep. Returns matching files concatenated with a per-file header.

## Retrieve output shape

All retrieve tools return raw markdown prefixed by a one-line load header so Claude knows what got pulled. No truncation.

```
# Loaded from wiki 'tiny-health': 3 knowledge files matching 'auth'

--- knowledge/auth-sessions.md ---
<full file content including frontmatter>

--- knowledge/auth-tokens.md ---
<full file content>
```

## Index file maintenance

`knowledge/index.md`, `debug-journal/index.md`, and `projects/index.md` are auto-rebuilt by the server on every write that affects them. Flat list:

```markdown
# <Section> Index

- [<title>](<relative-path>) — <one-line description from frontmatter or first paragraph>
```

The journal folder has no index (files are dated and self-organizing).

## Slash command wrappers

Each command gets a Markdown file in `~/.claude/commands/wiki/`. Example `journal-save.md`:

```markdown
Read the current conversation, distill what we did into a one-line `summary` plus optional `context`, `next`, and `tags`. Call the `journal-save` MCP tool with those structured arguments. Extra user input: $ARGUMENTS
```

The wrapper's job is to remind Claude what to extract; the MCP tool is what enforces the shape.

## MCP server layout (proposed)

```
wiki-mcp/
├── pyproject.toml
├── README.md
├── src/wiki_mcp/
│   ├── __init__.py
│   ├── server.py          # MCP entry, tool registration
│   ├── config.py          # ~/.config/wiki-mcp/config.json
│   ├── wiki.py            # WikiContext: resolve active wiki, paths
│   ├── templates.py       # Jinja2 env, per-wiki template loading w/ bundled fallback
│   ├── tools/
│   │   ├── wiki_mgmt.py
│   │   ├── journal.py
│   │   ├── debug.py
│   │   ├── project.py
│   │   └── knowledge.py
│   ├── indexer.py         # rebuild index.md files
│   ├── notes.py           # frontmatter read/write helpers
│   └── default_templates/ # bundled .md.j2 files, copied on /wiki-init
├── commands/              # slash command wrappers, installed to ~/.claude/commands/wiki/
│   └── *.md
└── tests/
```


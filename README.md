# wiki-mcp

A personal-wiki MCP server. See `spec.md` for the design.

## Install

```fish
uv sync
# or:  pip install -e .
```

## Register with Claude Code

Add to `~/.claude.json` (or via `claude mcp add`):

```json
{
  "mcpServers": {
    "wiki": {
      "command": "uv",
      "args": ["--directory", "/home/chris-cit/prog/wiki-mcp", "run", "wiki-mcp"]
    }
  }
}
```

(Or, after `pip install -e .`, just `"command": "wiki-mcp"`.)

## Install slash commands

```fish
mkdir -p ~/.claude/commands/wiki
cp commands/*.md ~/.claude/commands/wiki/
```

## First run

```
/wiki-init tiny-health
/wiki-switch tiny-health
/wiki-status
```

## Layout

- `src/wiki_mcp/server.py` — FastMCP entry + all 15 tools.
- `src/wiki_mcp/default_templates/` — bundled Jinja2 templates, copied per-wiki on `wiki-init`.
- `commands/` — slash-command wrappers, installed globally to `~/.claude/commands/wiki/`.

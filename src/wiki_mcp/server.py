from datetime import date, datetime, timedelta
from pathlib import Path
import re

import frontmatter
from mcp.server.fastmcp import FastMCP

from . import config, indexer, notes, templates, wiki

mcp = FastMCP("wiki-mcp")


def _now_dt() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _today() -> str:
    return date.today().strftime("%Y-%m-%d")


def _this_month() -> str:
    return date.today().strftime("%Y-%m")


def _last_month() -> str:
    first = date.today().replace(day=1)
    return (first - timedelta(days=1)).strftime("%Y-%m")


def _find_debug_journal(wpath: Path, title: str) -> Path:
    q = title.lower()
    matches = []
    for f in sorted((wpath / "debug-journal").glob("*.md")):
        if f.name == "index.md":
            continue
        post = frontmatter.load(str(f))
        if q in f.stem.lower() or q in str(post.metadata.get("title", "")).lower():
            matches.append(f)
    if not matches:
        raise ValueError(f"No debug journal matches '{title}'.")
    if len(matches) > 1:
        names = ", ".join(m.name for m in matches)
        raise ValueError(f"Ambiguous '{title}'. Matches: {names}")
    return matches[0]


def _find_project(wpath: Path, name: str) -> Path:
    folder = wpath / "projects"
    slug = wiki.slugify(name)
    direct = folder / slug
    if direct.is_dir():
        return direct
    q = name.lower()
    matches = [d for d in folder.iterdir() if d.is_dir() and q in d.name.lower()]
    if not matches:
        raise ValueError(f"No project matches '{name}'.")
    if len(matches) > 1:
        names = ", ".join(m.name for m in matches)
        raise ValueError(f"Ambiguous '{name}'. Matches: {names}")
    return matches[0]


def _replace_section(body: str, section: str, content: str) -> str:
    heading = f"## {section}"
    lines = body.splitlines()
    out: list[str] = []
    i, found = 0, False
    while i < len(lines):
        if lines[i].strip() == heading:
            found = True
            out.append(lines[i])
            out.append(content)
            i += 1
            while i < len(lines) and not lines[i].startswith("## "):
                i += 1
            if i < len(lines):
                out.append("")
            continue
        out.append(lines[i])
        i += 1
    if not found:
        raise ValueError(f"Section '## {section}' not found.")
    return "\n".join(out).rstrip() + "\n"


@mcp.tool()
def wiki_init(name: str) -> str:
    """Register a new wiki at ~/wikis/<name> and scaffold its folders."""
    cfg = config.load()
    path = Path.home() / "wikis" / name
    wiki.scaffold(path)
    cfg["wikis"][name] = str(path)
    config.save(cfg)
    return f"Created wiki '{name}' at {path}"


@mcp.tool()
def wiki_list() -> str:
    """List all registered wikis. The active one is marked with *."""
    cfg = config.load()
    active = cfg.get("active")
    if not cfg["wikis"]:
        return "No wikis registered."
    lines = []
    for n, p in cfg["wikis"].items():
        prefix = "* " if n == active else "  "
        lines.append(f"{prefix}{n} -> {p}")
    return "\n".join(lines)


@mcp.tool()
def wiki_switch(name: str) -> str:
    """Set the active wiki."""
    cfg = config.load()
    if name not in cfg["wikis"]:
        raise ValueError(f"Wiki '{name}' is not registered.")
    cfg["active"] = name
    config.save(cfg)
    return f"Active wiki: {name}"


@mcp.tool()
def wiki_status() -> str:
    """Show the active wiki name and path."""
    cfg = config.load()
    name = cfg.get("active")
    if not name:
        return "No active wiki."
    return f"{name} -> {cfg['wikis'][name]}"


@mcp.tool()
def journal_save(summary: str, context: str = "", next: str = "") -> str:
    """Append a dated entry to the current month's journal."""
    wpath = config.active_wiki_path()
    entry = templates.render(
        wpath, "journal-entry.md.j2",
        datetime=_now_dt(), summary=summary, context=context, next=next,
    )
    f = wpath / "journal" / f"{_this_month()}-journal.md"
    with f.open("a") as fp:
        fp.write(entry.rstrip() + "\n")
    return f"Appended to journal/{f.name}"


@mcp.tool()
def journal_retrieve(range: str = "") -> str:
    """Return raw markdown of a monthly journal. Range: this-month (default), last-month, or YYYY-MM."""
    wpath = config.active_wiki_path()
    if not range or range == "this-month":
        month = _this_month()
    elif range == "last-month":
        month = _last_month()
    elif re.match(r"^\d{4}-\d{2}$", range):
        month = range
    else:
        raise ValueError(f"Unknown range '{range}'.")
    f = wpath / "journal" / f"{month}-journal.md"
    if not f.exists():
        return f"# No journal for {month}\n"
    return f"# Loaded journal/{f.name}\n\n{f.read_text()}"


@mcp.tool()
def debug_start_journal(title: str, problem: str) -> str:
    """Open a new debug journal under debug-journal/."""
    wpath = config.active_wiki_path()
    slug = wiki.slugify(title)
    fname = f"{_today()}-{slug}.md"
    f = wpath / "debug-journal" / fname
    if f.exists():
        raise ValueError(f"Debug journal {fname} already exists.")
    body = templates.render(
        wpath, "debug-journal.md.j2",
        title=title, date=_today(), datetime=_now_dt(), problem=problem,
    )
    f.write_text(body)
    indexer.rebuild_flat(wpath / "debug-journal", "Debug Journal Index")
    return f"Created debug-journal/{fname}"


@mcp.tool()
def debug_save_to_journal(title: str, note: str, result: str = "", next: str = "") -> str:
    """Append a timeline entry to the matching debug journal."""
    wpath = config.active_wiki_path()
    f = _find_debug_journal(wpath, title)
    entry = templates.render(
        wpath, "debug-timeline-entry.md.j2",
        datetime=_now_dt(), note=note, result=result, next=next,
    )
    with f.open("a") as fp:
        fp.write(entry.rstrip() + "\n")
    return f"Appended to debug-journal/{f.name}"


@mcp.tool()
def debug_close_journal(title: str, root_cause: str, fix: str, lessons: str = "") -> str:
    """Close a debug journal (status: closed) and append a Resolution section."""
    wpath = config.active_wiki_path()
    f = _find_debug_journal(wpath, title)
    meta, content = notes.read(f)
    meta["status"] = "closed"
    resolution = templates.render(
        wpath, "debug-resolution.md.j2",
        root_cause=root_cause, fix=fix, lessons=lessons,
    )
    new_content = content.rstrip() + "\n\n" + resolution.rstrip() + "\n"
    notes.write(f, meta, new_content)
    indexer.rebuild_flat(wpath / "debug-journal", "Debug Journal Index")
    return f"Closed debug-journal/{f.name}"


@mcp.tool()
def debug_retrieve_from_journal(title: str) -> str:
    """Return the full content of the matching debug journal."""
    wpath = config.active_wiki_path()
    f = _find_debug_journal(wpath, title)
    return f"# Loaded debug-journal/{f.name}\n\n{f.read_text()}"


@mcp.tool()
def project_start(name: str, goal: str, scope: str = "", tags: list[str] | None = None) -> str:
    """Create a new project folder with main.md and an empty journal.md."""
    wpath = config.active_wiki_path()
    slug = wiki.slugify(name)
    d = wpath / "projects" / slug
    if d.exists():
        raise ValueError(f"Project '{slug}' already exists.")
    d.mkdir(parents=True)
    main = templates.render(
        wpath, "project-main.md.j2",
        name=name, goal=goal, scope=scope, date=_today(), tags=tags,
    )
    (d / "main.md").write_text(main)
    (d / "journal.md").touch()
    indexer.rebuild_projects(wpath / "projects")
    return f"Created projects/{slug}/"


@mcp.tool()
def project_add_to_journal(name: str, summary: str, context: str = "", next: str = "") -> str:
    """Append a dated entry to the project's journal.md."""
    wpath = config.active_wiki_path()
    d = _find_project(wpath, name)
    entry = templates.render(
        wpath, "journal-entry.md.j2",
        datetime=_now_dt(), summary=summary, context=context, next=next,
    )
    with (d / "journal.md").open("a") as fp:
        fp.write(entry.rstrip() + "\n")
    return f"Appended to projects/{d.name}/journal.md"


@mcp.tool()
def project_update_main(name: str, section: str, content: str) -> str:
    """Replace a section of a project's main.md. Section is one of: Goal, Scope, Status, Notes."""
    if section not in {"Goal", "Scope", "Status", "Notes"}:
        raise ValueError("Section must be one of: Goal, Scope, Status, Notes.")
    wpath = config.active_wiki_path()
    d = _find_project(wpath, name)
    f = d / "main.md"
    meta, body = notes.read(f)
    body = _replace_section(body, section, content)
    notes.write(f, meta, body)
    indexer.rebuild_projects(wpath / "projects")
    return f"Updated {section} in projects/{d.name}/main.md"


@mcp.tool()
def knowledge_condense(
    title: str,
    summary: str,
    body: str,
    tags: list[str] | None = None,
    related: list[str] | None = None,
) -> str:
    """Create a new knowledge note from a distilled summary + body."""
    wpath = config.active_wiki_path()
    slug = wiki.slugify(title)
    f = wpath / "knowledge" / f"{slug}.md"
    if f.exists():
        raise ValueError(f"Knowledge '{slug}' already exists.")
    rendered = templates.render(
        wpath, "knowledge.md.j2",
        title=title, summary=summary, body=body, date=_today(),
        tags=tags, related=related,
    )
    f.write_text(rendered)
    indexer.rebuild_flat(wpath / "knowledge", "Knowledge Index")
    return f"Created knowledge/{f.name}"


@mcp.tool()
def knowledge_gather(query: str, limit: int = 5) -> str:
    """Search knowledge by title + tags first, fall back to full-text. Returns concatenated files."""
    wpath = config.active_wiki_path()
    folder = wpath / "knowledge"
    q = query.lower()
    primary: list[Path] = []
    fallback: list[Path] = []
    for f in sorted(folder.glob("*.md")):
        if f.name == "index.md":
            continue
        post = frontmatter.load(str(f))
        t = str(post.metadata.get("title", ""))
        tags = post.metadata.get("tags") or []
        if q in t.lower() or any(q in str(x).lower() for x in tags):
            primary.append(f)
        elif q in post.content.lower():
            fallback.append(f)
    results = (primary + fallback)[:limit]
    if not results:
        return f"# No knowledge matches '{query}'\n"
    parts = [f"# Loaded {len(results)} knowledge files matching '{query}'\n"]
    for f in results:
        parts.append(f"\n--- knowledge/{f.name} ---\n{f.read_text()}")
    return "\n".join(parts)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()

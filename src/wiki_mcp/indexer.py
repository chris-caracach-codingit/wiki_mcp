from pathlib import Path
import frontmatter


def _first_para(content: str) -> str:
    for line in content.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and not line.startswith("-"):
            return line[:120]
    return ""


def rebuild_flat(folder: Path, title: str) -> None:
    """Index a folder of .md notes (knowledge, debug-journal)."""
    lines = [f"# {title}", ""]
    files = sorted(
        f for f in folder.iterdir()
        if f.is_file() and f.suffix == ".md" and f.name != "index.md"
    )
    for f in files:
        post = frontmatter.load(str(f))
        t = post.metadata.get("title", f.stem)
        desc = _first_para(post.content)
        lines.append(f"- [{t}]({f.name}) — {desc}")
    (folder / "index.md").write_text("\n".join(lines) + "\n")


def rebuild_projects(folder: Path) -> None:
    """Index a folder of project subfolders (each with main.md)."""
    lines = ["# Projects Index", ""]
    for d in sorted(d for d in folder.iterdir() if d.is_dir()):
        main = d / "main.md"
        if not main.exists():
            continue
        post = frontmatter.load(str(main))
        t = post.metadata.get("title", d.name)
        status = post.metadata.get("status", "")
        lines.append(f"- [{t}]({d.name}/main.md) — {status}")
    (folder / "index.md").write_text("\n".join(lines) + "\n")

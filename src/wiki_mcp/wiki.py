import re
import shutil
from pathlib import Path

DEFAULT_TEMPLATES = Path(__file__).parent / "default_templates"


def slugify(text: str) -> str:
    s = re.sub(r"[^\w\s-]", "", text.lower())
    s = re.sub(r"[\s_-]+", "-", s).strip("-")
    return s or "untitled"


def scaffold(path: Path) -> None:
    for sub in ["journal", "knowledge", "debug-journal", "projects"]:
        (path / sub).mkdir(parents=True, exist_ok=True)
    titles = {
        "knowledge": "Knowledge Index",
        "debug-journal": "Debug Journal Index",
        "projects": "Projects Index",
    }
    for sub, title in titles.items():
        idx = path / sub / "index.md"
        if not idx.exists():
            idx.write_text(f"# {title}\n")
    tpl_dir = path / "templates"
    tpl_dir.mkdir(exist_ok=True)
    for src in DEFAULT_TEMPLATES.iterdir():
        dest = tpl_dir / src.name
        if not dest.exists():
            shutil.copy(src, dest)

from pathlib import Path
import frontmatter


def read(path: Path) -> tuple[dict, str]:
    post = frontmatter.load(str(path))
    return dict(post.metadata), post.content


def write(path: Path, metadata: dict, content: str) -> None:
    post = frontmatter.Post(content, **metadata)
    path.write_text(frontmatter.dumps(post) + "\n")

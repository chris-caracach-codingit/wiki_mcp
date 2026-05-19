from pathlib import Path
from jinja2 import Environment, FileSystemLoader, ChoiceLoader

from .wiki import DEFAULT_TEMPLATES


def render(wiki_path: Path, template_name: str, **values) -> str:
    env = Environment(
        loader=ChoiceLoader([
            FileSystemLoader(str(wiki_path / "templates")),
            FileSystemLoader(str(DEFAULT_TEMPLATES)),
        ]),
        keep_trailing_newline=True,
    )
    return env.get_template(template_name).render(**values)

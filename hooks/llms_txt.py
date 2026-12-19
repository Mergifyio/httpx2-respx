"""Publish the documentation for language models, as https://llmstxt.org proposes.

Each page of the nav is served as Markdown beside its HTML, at its path under docs/:
guide.md for /guide/, index.md for the home page. The links between pages are relative
to docs/, so they lead from one Markdown file to the next. llms.txt indexes those files,
in the nav's order, under the site's name and description, each with the description
its front matter gives.
"""

from __future__ import annotations

import os
import urllib.parse

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.structure.files import Files
from mkdocs.structure.nav import Navigation
from mkdocs.utils import write_file

# MkDocs passes the nav to on_nav, not to on_post_build.
navigation: Navigation | None = None


def on_nav(nav: Navigation, config: MkDocsConfig, files: Files) -> None:
    global navigation
    navigation = nav


def on_post_build(config: MkDocsConfig) -> None:
    assert navigation is not None
    assert config.site_url is not None
    index = [f"# {config.site_name}", f"> {config.site_description}", "## Docs"]
    links = []
    for page in navigation.pages:
        assert page.markdown is not None
        markdown_path = os.path.join(config.site_dir, page.file.src_path)
        write_file(page.markdown.encode(), markdown_path)
        url = urllib.parse.urljoin(config.site_url, page.file.src_uri)
        link = f"- [{page.title}]({url})"
        description = page.meta.get("description")
        links.append(f"{link}: {description}" if description else link)
    llms_txt = "\n\n".join([*index, "\n".join(links)]) + "\n"
    write_file(llms_txt.encode(), os.path.join(config.site_dir, "llms.txt"))

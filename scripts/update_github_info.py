#!/usr/bin/env python3
"""Build Mona's GitHub Info page from public GitHub source feeds."""

from __future__ import annotations

import argparse
import email.utils
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from datetime import datetime
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


BLOG_FEED = "https://github.blog/feed/"
CHANGELOG_FEED = "https://github.blog/changelog/feed/"
AWESOME_COPILOT_API = (
    "https://api.github.com/repos/github/awesome-copilot/contents/workflows"
)
USER_AGENT = "mona-github-info-updater/1.0"
ITEM_LIMIT = 5


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _plain_text(value: str) -> str:
    extractor = _TextExtractor()
    extractor.feed(value)
    text = " ".join(" ".join(extractor.parts).split())
    return re.sub(r"\s+", " ", text).strip()


def _markdown_text(value: str) -> str:
    value = _plain_text(value)
    return re.sub(r"([\\`*_{}\[\]<>])", r"\\\1", value)


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _node_text(node: ET.Element, *names: str) -> str:
    wanted = {name.lower() for name in names}
    for child in node.iter():
        if _local_name(child.tag) in wanted:
            value = "".join(child.itertext()).strip()
            if value:
                return value
    return ""


def _node_link(node: ET.Element) -> str:
    for child in node.iter():
        if _local_name(child.tag) != "link":
            continue
        href = child.attrib.get("href", "").strip()
        value = href or (child.text or "").strip()
        if value:
            return value
    return ""


def _validated_url(url: str, *, hosts: set[str], path_prefix: str = "") -> str:
    parsed = urllib.parse.urlsplit(url)
    host = (parsed.hostname or "").lower()
    if (
        parsed.scheme != "https"
        or host not in hosts
        or parsed.username
        or parsed.password
        or (path_prefix and not parsed.path.startswith(path_prefix))
    ):
        raise ValueError(f"Unexpected source URL: {url!r}")
    return urllib.parse.urlunsplit(parsed)


def _published_date(value: str) -> str:
    if not value:
        return "Date unavailable"
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return "Date unavailable"
    return parsed.strftime("%B %d, %Y").replace(" 0", " ")


def _request(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/atom+xml, application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read()
    except (urllib.error.URLError, TimeoutError) as error:
        raise RuntimeError(f"Could not fetch required source {url}: {error}") from error


def _feed_items(payload: bytes, *, source: str) -> list[dict[str, str]]:
    root = ET.fromstring(payload)
    entries = [
        node for node in root.iter()
        if _local_name(node.tag) in {"item", "entry"}
    ]
    items = []
    for entry in entries[:ITEM_LIMIT]:
        title = _node_text(entry, "title")
        link = _validated_url(
            _node_link(entry),
            hosts={"github.blog"},
        )
        summary = _node_text(entry, "description", "summary", "encoded", "content")
        published = _node_text(entry, "pubdate", "published", "updated", "date")
        if not title:
            raise ValueError(f"{source} feed contains an item without a title")
        items.append(
            {
                "title": _markdown_text(title),
                "url": link,
                "summary": _markdown_text(summary) or "Open the source for details.",
                "date": _published_date(published),
            }
        )
    if not items:
        raise ValueError(f"{source} feed did not contain any entries")
    return items


def _awesome_workflows(payload: bytes) -> list[dict[str, str]]:
    files = json.loads(payload)
    if not isinstance(files, list):
        raise ValueError("Awesome Copilot workflows response was not a file list")
    workflows = []
    for item in sorted(files, key=lambda entry: entry.get("name", "").lower()):
        name = item.get("name", "")
        if item.get("type") != "file" or not name.endswith(".md"):
            continue
        link = _validated_url(
            item.get("html_url", ""),
            hosts={"github.com"},
            path_prefix="/github/awesome-copilot/blob/",
        )
        title = re.sub(r"\.md$", "", name)
        workflows.append(
            {
                "title": _markdown_text(title.replace("-", " ").replace("_", " ").title()),
                "url": link,
            }
        )
    if not workflows:
        raise ValueError("Awesome Copilot did not list any workflow examples")
    return workflows


def build_page(fetch=_request) -> str:
    blog = _feed_items(fetch(BLOG_FEED), source="GitHub Blog")
    changelog = _feed_items(fetch(CHANGELOG_FEED), source="GitHub Changelog")
    awesome_url = f"{AWESOME_COPILOT_API}?ref=main"
    workflows = _awesome_workflows(fetch(awesome_url))

    lines = [
        "# GitHub Info",
        "",
        "## Mona's editorial angle",
        "",
        "Practical GitHub guidance backed by official references from GitHub Docs,",
        "the GitHub Blog, and the GitHub Changelog.",
        "",
        "## Current homepage themes",
        "",
        "- GitHub collaboration basics: repositories, branches, pull requests, and merges.",
        "- GitHub Copilot as an AI coding assistant across the IDE, CLI, and GitHub.",
        "- GitHub Actions as the automation layer behind repository workflows.",
        "- Recent GitHub Blog and Changelog stories worth watching.",
        "",
        "## Latest GitHub Updates",
        "",
    ]

    for source, items in (("GitHub Blog", blog), ("GitHub Changelog", changelog)):
        for item in items:
            lines.extend(
                [
                    f"### {item['title']}",
                    "",
                    item["summary"],
                    "",
                    f"Source: [{source}]({item['url']}) — {item['date']}",
                    "",
                ]
            )

    lines.extend(["## Awesome Copilot Workflows", ""])
    for workflow in workflows:
        lines.extend(
            [
                f"### {workflow['title']}",
                "",
                "A community-contributed GitHub Copilot workflow example.",
                "",
                f"Source: [Awesome Copilot]({workflow['url']})",
                "",
            ]
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("site/content/github-info.md"),
        help="Markdown file to write",
    )
    args = parser.parse_args()
    content = build_page()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(content, encoding="utf-8")
    print(f"Updated {args.output}")


if __name__ == "__main__":
    main()

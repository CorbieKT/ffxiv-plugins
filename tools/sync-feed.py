#!/usr/bin/env python3
"""Build the stable Dalamud plugin feed from per-plugin repositories.

Each entry in plugins.json points at one plugin repository. That repository
owns its source, releases, and single-entry pluginmaster.json. This catalog
only fetches, validates, de-duplicates, sorts, and publishes the combined
feed. No plugin source code lives here.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "plugins.json"
DEFAULT_OUTPUT = ROOT / "pluginmaster.json"
RAW_BASE = "https://raw.githubusercontent.com"
USER_AGENT = "corbiekt-ffxiv-plugins-catalog/1.0"

REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
VERSION_RE = re.compile(r"^\d+(?:\.\d+){1,3}$")

REQUIRED_STRINGS = (
    "Author",
    "Name",
    "InternalName",
    "AssemblyVersion",
    "RepoUrl",
    "DownloadLinkInstall",
    "DownloadLinkUpdate",
)


class CatalogError(Exception):
    """A readable validation or fetch failure."""


def load_config(path: Path) -> list[dict[str, str]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CatalogError(f"Cannot read {path}: {exc}") from exc
    if not isinstance(data, list):
        raise CatalogError(f"{path} must contain a JSON array")

    sources: list[dict[str, str]] = []
    seen_repos: set[str] = set()
    for index, item in enumerate(data):
        where = f"{path.name}[{index}]"
        if not isinstance(item, dict):
            raise CatalogError(f"{where} must be an object")
        repository = item.get("repository")
        branch = item.get("branch", "main")
        feed_path = item.get("feed_path", "pluginmaster.json")
        if not isinstance(repository, str) or not REPO_RE.fullmatch(repository):
            raise CatalogError(f"{where}.repository must look like 'Owner/Repo'")
        if not isinstance(branch, str) or not branch.strip():
            raise CatalogError(f"{where}.branch must be a non-empty string")
        if (
            not isinstance(feed_path, str)
            or not feed_path.strip()
            or feed_path.startswith("/")
            or "\\" in feed_path
            or any(part in ("", ".", "..") for part in feed_path.split("/"))
        ):
            raise CatalogError(f"{where}.feed_path must be a safe relative path")
        key = repository.casefold()
        if key in seen_repos:
            raise CatalogError(f"{where}: repository {repository} is listed twice")
        seen_repos.add(key)
        sources.append(
            {"repository": repository, "branch": branch.strip(), "feed_path": feed_path}
        )
    return sources


def source_url(source: dict[str, str], *, cache_bust: bool = True) -> str:
    branch = quote(source["branch"], safe="/")
    feed_path = quote(source["feed_path"], safe="/")
    url = f"{RAW_BASE}/{source['repository']}/{branch}/{feed_path}"
    if cache_bust:
        url += f"?t={int(time.time())}"
    return url


def fetch_json(url: str, *, attempts: int = 3, timeout: float = 25.0) -> Any:
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            request = Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "application/json",
                    "Cache-Control": "no-cache",
                },
            )
            with urlopen(request, timeout=timeout) as response:
                raw = response.read()
            return json.loads(raw.decode("utf-8-sig"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc
            if attempt < attempts:
                time.sleep(attempt)
    raise CatalogError(f"Cannot fetch {url}: {last_error}")


def _github_repo_url(repository: str) -> str:
    return f"https://github.com/{repository}".rstrip("/").casefold()


def validate_entry(entry: Any, source_repo: str) -> dict[str, Any]:
    where = f"{source_repo} pluginmaster entry"
    if not isinstance(entry, dict):
        raise CatalogError(f"{where} must be an object")
    for field in REQUIRED_STRINGS:
        value = entry.get(field)
        if not isinstance(value, str) or not value.strip():
            raise CatalogError(f"{where}: {field} must be a non-empty string")
    if not VERSION_RE.fullmatch(entry["AssemblyVersion"]):
        raise CatalogError(
            f"{where}: AssemblyVersion {entry['AssemblyVersion']!r} is not a dotted version"
        )
    if not isinstance(entry.get("DalamudApiLevel"), int) or entry["DalamudApiLevel"] <= 0:
        raise CatalogError(f"{where}: DalamudApiLevel must be a positive integer")

    expected_repo_url = _github_repo_url(source_repo)
    repo_url = entry["RepoUrl"].rstrip("/").casefold()
    if repo_url != expected_repo_url:
        raise CatalogError(
            f"{where}: RepoUrl must be {expected_repo_url}, got {entry['RepoUrl']}; "
            "each plugin must keep its own repository as RepoUrl"
        )

    expected_download_prefix = (
        f"https://github.com/{source_repo}/releases/download/".casefold()
    )
    for field in ("DownloadLinkInstall", "DownloadLinkUpdate"):
        link = entry[field]
        if not link.casefold().startswith(expected_download_prefix):
            raise CatalogError(
                f"{where}: {field} must point at a GitHub Release asset in {source_repo}"
            )
        if not link.casefold().endswith(".zip"):
            raise CatalogError(f"{where}: {field} must point at a .zip asset")
    return entry


def build_feed(
    sources: list[dict[str, str]],
    fetch: Callable[[dict[str, str]], Any],
) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    seen_internal_names: dict[str, str] = {}
    for source in sources:
        repository = source["repository"]
        data = fetch(source)
        if not isinstance(data, list):
            raise CatalogError(
                f"{repository}/{source['feed_path']} must be a JSON array of entries"
            )
        if not data:
            raise CatalogError(
                f"{repository}/{source['feed_path']} is empty; expected one plugin entry"
            )
        for raw_entry in data:
            entry = validate_entry(raw_entry, repository)
            internal_name = entry["InternalName"].casefold()
            previous = seen_internal_names.get(internal_name)
            if previous is not None:
                raise CatalogError(
                    f"InternalName {entry['InternalName']!r} appears in both "
                    f"{previous} and {repository}"
                )
            seen_internal_names[internal_name] = repository
            entries.append(entry)
    entries.sort(key=lambda item: (item["Name"].casefold(), item["InternalName"].casefold()))
    return entries


def render_feed(entries: list[dict[str, Any]]) -> str:
    return json.dumps(entries, ensure_ascii=False, indent=2) + "\n"


def fetch_source(source: dict[str, str]) -> Any:
    return fetch_json(source_url(source))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="do not write; exit 1 when the aggregate feed is out of date",
    )
    args = parser.parse_args(argv)

    try:
        sources = load_config(args.config)
        entries = build_feed(sources, fetch_source)
        rendered = render_feed(entries)
    except CatalogError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.check:
        try:
            current = args.output.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"ERROR: cannot read {args.output}: {exc}", file=sys.stderr)
            return 1
        if current != rendered:
            print(f"OUTDATED: {args.output} differs from the synced feed", file=sys.stderr)
            return 1
        print(f"OK: {args.output} is up to date ({len(entries)} plugin(s))")
        return 0

    changed = True
    try:
        changed = args.output.read_text(encoding="utf-8") != rendered
    except OSError:
        pass
    if changed:
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
    names = ", ".join(entry["InternalName"] for entry in entries) or "(none)"
    state = "updated" if changed else "already current"
    print(f"{args.output} {state}: {len(entries)} plugin(s): {names}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

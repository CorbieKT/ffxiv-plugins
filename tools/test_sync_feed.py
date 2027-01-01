"""Offline tests for the catalog feed builder (no network needed)."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).with_name("sync-feed.py")
SPEC = importlib.util.spec_from_file_location("sync_feed", MODULE_PATH)
assert SPEC and SPEC.loader
sync_feed = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync_feed)


def make_entry(internal_name: str = "ExamplePlugin", repo: str = "Owner/ExamplePlugin") -> dict:
    return {
        "Author": "Owner",
        "Name": f"{internal_name} 中文名",
        "InternalName": internal_name,
        "AssemblyVersion": "1.2.3.4",
        "RepoUrl": f"https://github.com/{repo}",
        "DalamudApiLevel": 15,
        "DownloadLinkInstall": f"https://github.com/{repo}/releases/download/v1.2.3.4/Example.zip",
        "DownloadLinkUpdate": f"https://github.com/{repo}/releases/download/v1.2.3.4/Example.zip",
    }


class FeedBuilderTests(unittest.TestCase):
    def test_merges_multiple_plugin_repositories_and_sorts(self) -> None:
        sources = [
            {"repository": "Owner/Zeta", "branch": "main", "feed_path": "pluginmaster.json"},
            {"repository": "Owner/Alpha", "branch": "main", "feed_path": "pluginmaster.json"},
        ]
        by_repo = {
            "Owner/Zeta": [make_entry("ZetaPlugin", "Owner/Zeta")],
            "Owner/Alpha": [make_entry("AlphaPlugin", "Owner/Alpha")],
        }
        entries = sync_feed.build_feed(sources, lambda source: by_repo[source["repository"]])
        self.assertEqual([entry["InternalName"] for entry in entries], ["AlphaPlugin", "ZetaPlugin"])
        rendered = sync_feed.render_feed(entries)
        self.assertIn("AlphaPlugin 中文名", rendered)
        self.assertTrue(rendered.endswith("\n"))
        self.assertEqual(json.loads(rendered), entries)

    def test_duplicate_internal_name_is_rejected(self) -> None:
        sources = [
            {"repository": "Owner/One", "branch": "main", "feed_path": "pluginmaster.json"},
            {"repository": "Owner/Two", "branch": "main", "feed_path": "pluginmaster.json"},
        ]
        by_repo = {
            "Owner/One": [make_entry("SameName", "Owner/One")],
            "Owner/Two": [make_entry("SameName", "Owner/Two")],
        }
        with self.assertRaisesRegex(sync_feed.CatalogError, "appears in both"):
            sync_feed.build_feed(sources, lambda source: by_repo[source["repository"]])

    def test_foreign_repo_url_is_rejected(self) -> None:
        entry = make_entry("ExamplePlugin", "Owner/ExamplePlugin")
        entry["RepoUrl"] = "https://github.com/Other/ExamplePlugin"
        with self.assertRaisesRegex(sync_feed.CatalogError, "RepoUrl must be"):
            sync_feed.validate_entry(entry, "Owner/ExamplePlugin")

    def test_foreign_release_asset_is_rejected(self) -> None:
        entry = make_entry("ExamplePlugin", "Owner/ExamplePlugin")
        entry["DownloadLinkUpdate"] = "https://github.com/Other/ExamplePlugin/releases/download/v1/Example.zip"
        with self.assertRaisesRegex(sync_feed.CatalogError, "DownloadLinkUpdate must point"):
            sync_feed.validate_entry(entry, "Owner/ExamplePlugin")

    def test_invalid_version_and_api_level_are_rejected(self) -> None:
        entry = make_entry()
        entry["AssemblyVersion"] = "latest"
        with self.assertRaisesRegex(sync_feed.CatalogError, "not a dotted version"):
            sync_feed.validate_entry(entry, "Owner/ExamplePlugin")
        entry = make_entry()
        entry["DalamudApiLevel"] = 0
        with self.assertRaisesRegex(sync_feed.CatalogError, "DalamudApiLevel"):
            sync_feed.validate_entry(entry, "Owner/ExamplePlugin")

    def test_config_rejects_duplicate_repository_and_unsafe_path(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "plugins.json"
            config.write_text(
                json.dumps([
                    {"repository": "Owner/One"},
                    {"repository": "Owner/One"},
                ]),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(sync_feed.CatalogError, "listed twice"):
                sync_feed.load_config(config)
            config.write_text(
                json.dumps([{"repository": "Owner/One", "feed_path": "../feed.json"}]),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(sync_feed.CatalogError, "safe relative path"):
                sync_feed.load_config(config)


if __name__ == "__main__":
    unittest.main()

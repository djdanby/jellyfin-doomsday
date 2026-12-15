#!/usr/bin/env python3
"""Adds a release to the Jellyfin plugin repository manifest (manifest.json).

Jellyfin admins add the manifest's URL under Dashboard > Plugins > Repositories, and Jellyfin
installs the zip listed for the newest version whose targetAbi the server supports.

usage: update_manifest.py MANIFEST VERSION TARGET_ABI ZIP_URL ZIP_PATH CHANGELOG

Run it once per build (Jellyfin 10.10, 10.11, 12.x), oldest first, so the newest lands on top.
"""
import datetime
import hashlib
import html
import json
import pathlib
import re
import sys

GUID = "81b22e4d-41fe-45f9-a86b-3600b32c8bd4"
# Jellyfin downloads this when installing and shows it on the plugin's card in the dashboard.
IMAGE_URL = "https://raw.githubusercontent.com/tjklint/jellyfin-doomsday/main/docs/media/plugin-card.jpg"
DESCRIPTION = "Franchise watch orders as road maps: the MCU, Star Wars, Star Trek, Middle-earth and more, with native playlists."
OVERVIEW = "Walk your franchises as a map. Owned titles unlock, watched ones light up, and any route becomes a playlist."

MARKDOWN_IMAGE = re.compile(r"!\[([^\]]*)\]\((\S+?)\)")
# An image the release workflow's length limit cut in half, at the very end.
CUT_IMAGE = re.compile(r"\s*!\[[^\]]*(\](\([^)\s]*)?)?\Z")


def fit_images(changelog: str) -> str:
    """Keeps screenshots inside Jellyfin's version history.

    Jellyfin shows markdown images at full size, so a wide screenshot runs out of the panel. It does
    allow HTML, so each one becomes an <img> that can't outgrow the column.
    """
    return MARKDOWN_IMAGE.sub(
        lambda m: f'<img src="{html.escape(m[2])}" alt="{html.escape(m[1])}" style="max-width:100%;max-height:320px">',
        CUT_IMAGE.sub("", changelog),
    )


def main() -> None:
    manifest_path, version, target_abi, zip_url, zip_path, changelog = sys.argv[1:7]
    path = pathlib.Path(manifest_path)
    manifest = json.loads(path.read_text()) if path.exists() else []

    plugin = next((p for p in manifest if p["guid"] == GUID), None)
    if plugin is None:
        plugin = {
            "guid": GUID,
            "name": "Doomsday",
            "owner": "tjklint",
            "category": "General",
            "versions": [],
        }
        manifest.append(plugin)

    plugin.update(description=DESCRIPTION, overview=OVERVIEW, imageUrl=IMAGE_URL)

    plugin["versions"] = [v for v in plugin["versions"] if v["version"] != version]
    plugin["versions"].insert(0, {
        "version": version,
        "changelog": changelog,
        "targetAbi": target_abi,  # The Jellyfin.Controller version this build is built against.
        "sourceUrl": zip_url,
        "checksum": hashlib.md5(pathlib.Path(zip_path).read_bytes()).hexdigest(),
        "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    })

    # Every version, so the ones already in the manifest are fixed too.
    for v in plugin["versions"]:
        v["changelog"] = fit_images(v["changelog"])

    path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"manifest now lists {len(plugin['versions'])} version(s); newest {version}")


if __name__ == "__main__":
    main()

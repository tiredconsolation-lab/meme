"""Fetch popular meme templates from Imgflip's free public API (no account needed)."""
import requests

IMGFLIP_URL = "https://api.imgflip.com/get_memes"


def fetch_templates(pool_size=100):
    """Return popular two-caption templates: [{id, name, url, width, height}]."""
    r = requests.get(IMGFLIP_URL, timeout=30)
    r.raise_for_status()
    data = r.json()
    if not data.get("success"):
        raise RuntimeError("Imgflip get_memes failed: %s" % data)
    memes = data["data"]["memes"][:pool_size]
    return [
        {
            "id": m["id"],
            "name": m["name"],
            "url": m["url"],
            "width": m["width"],
            "height": m["height"],
        }
        for m in memes
        if m.get("box_count") == 2
    ]

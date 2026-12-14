"""Publish a JPEG to Instagram through the official Graph API.

Needs an Instagram Business/Creator account linked to a Facebook Page, plus:
  IG_USER_ID       the Instagram account id
  IG_ACCESS_TOKEN  a (long-lived) access token with instagram_content_publish
The image must be reachable at a public URL; in this project that is the
raw.githubusercontent.com URL of the committed image (repo must be public).
"""
import os
import time

import requests

GRAPH = "https://graph.facebook.com/v21.0"


def public_url(image_path):
    repo = os.environ["GITHUB_REPOSITORY"]
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    return "https://raw.githubusercontent.com/%s/%s/%s" % (
        repo,
        branch,
        image_path.replace(os.sep, "/"),
    )


def _check(resp):
    data = resp.json()
    if resp.status_code != 200 or "error" in data:
        raise RuntimeError("Instagram API error: %s" % data)
    return data


def publish_image(image_url, caption):
    user_id = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]

    # 1) create the media container (retry: raw.githubusercontent can lag a bit)
    last = None
    for attempt in range(6):
        try:
            r = requests.post(
                "%s/%s/media" % (GRAPH, user_id),
                data={"image_url": image_url, "caption": caption, "access_token": token},
                timeout=60,
            )
            creation_id = _check(r)["id"]
            break
        except RuntimeError as e:
            last = e
            time.sleep(10 * (attempt + 1))
    else:
        raise last

    # 2) wait until the container is ready
    for _ in range(12):
        r = requests.get(
            "%s/%s" % (GRAPH, creation_id),
            params={"fields": "status_code", "access_token": token},
            timeout=30,
        )
        status = _check(r).get("status_code")
        if status == "FINISHED":
            break
        if status == "ERROR":
            raise RuntimeError("Container processing failed")
        time.sleep(5)

    # 3) publish
    r = requests.post(
        "%s/%s/media_publish" % (GRAPH, user_id),
        data={"creation_id": creation_id, "access_token": token},
        timeout=60,
    )
    return _check(r)["id"]

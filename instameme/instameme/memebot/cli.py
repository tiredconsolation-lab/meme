"""Command line entry point:  python -m memebot <generate|post|run>"""
import argparse
import os
import sys

import yaml

from . import publish, queue
from .render import render_from_url
from .templates import fetch_templates
from .writer import write_meme


def load_config():
    with open("config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def generate(cfg, count):
    items = queue.load()
    templates = fetch_templates(cfg["template_pool"])
    recent_ids = [i["template_id"] for i in items][-cfg["avoid_recent_templates"]:]
    recent_jokes = ["%s / %s" % (i["top"], i["bottom"]) for i in items]

    made = 0
    for _ in range(count):
        try:
            meme = write_meme(templates, cfg, recent_ids, recent_jokes)
            item_id = queue.new_id() + "-%d" % made
            path = os.path.join("media", item_id + ".jpg")
            render_from_url(meme["template"]["url"], meme["top"], meme["bottom"], path)
        except Exception as e:  # keep going, one bad meme should not stop the run
            print("  ! skipped a meme: %s" % e)
            continue
        items.append(
            {
                "id": item_id,
                "template_id": meme["template"]["id"],
                "template_name": meme["template"]["name"],
                "top": meme["top"],
                "bottom": meme["bottom"],
                "caption": meme["caption"],
                "image": path.replace(os.sep, "/"),
                "status": "pending",
                "approved": not cfg["require_approval"],
            }
        )
        recent_ids.append(meme["template"]["id"])
        recent_jokes.append("%s / %s" % (meme["top"], meme["bottom"]))
        made += 1
        print("  + %s  [%s]  %s | %s" % (item_id, meme["template"]["name"], meme["top"], meme["bottom"]))
    queue.save(items)
    return made


def post(cfg, force_dry=False):
    items = queue.load()
    ready = queue.pending(items, cfg["require_approval"])
    dry = cfg["dry_run"] or force_dry
    if not ready:
        print("Nothing ready to post.")
        return
    for item in ready[: cfg["posts_per_run"]]:
        url = publish.public_url(item["image"]) if os.environ.get("GITHUB_REPOSITORY") else item["image"]
        if dry:
            print("[dry run] would post %s\n  image: %s\n  caption: %s" % (item["id"], url, item["caption"].replace("\n", " ")))
            continue
        media_id = publish.publish_image(url, item["caption"])
        item["status"] = "posted"
        item["media_id"] = media_id
        queue.save(items)
        print("Posted %s -> Instagram media %s" % (item["id"], media_id))


def main():
    p = argparse.ArgumentParser(prog="memebot")
    p.add_argument("command", choices=["generate", "post", "run"])
    p.add_argument("--count", type=int, default=None, help="memes to generate")
    p.add_argument("--dry-run", action="store_true", help="never post, even if config says so")
    args = p.parse_args()
    cfg = load_config()

    if args.command == "generate":
        generate(cfg, args.count or cfg["min_queue"])
    elif args.command == "post":
        post(cfg, args.dry_run)
    else:  # run = top up the queue, then post
        ready = len(queue.pending(queue.load(), False))
        need = cfg["min_queue"] - ready
        if need > 0:
            print("Queue has %d, generating %d..." % (ready, need))
            generate(cfg, need)
        post(cfg, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())

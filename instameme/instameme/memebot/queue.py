"""A tiny JSON-file queue stored in the repo (queue/items.json)."""
import json
import os
import time

QUEUE_PATH = os.path.join("queue", "items.json")


def load():
    if not os.path.exists(QUEUE_PATH):
        return []
    with open(QUEUE_PATH, encoding="utf-8") as f:
        return json.load(f)


def save(items):
    os.makedirs(os.path.dirname(QUEUE_PATH), exist_ok=True)
    with open(QUEUE_PATH, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)


def new_id():
    return time.strftime("%Y%m%d-%H%M%S")


def pending(items, require_approval):
    out = [i for i in items if i["status"] == "pending"]
    if require_approval:
        out = [i for i in out if i.get("approved")]
    return out

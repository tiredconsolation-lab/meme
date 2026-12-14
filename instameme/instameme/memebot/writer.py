"""Use Claude to pick a template and write the top/bottom text plus the post caption."""
import json
import random
import re

import anthropic

PROMPT = """You run an Instagram meme page.

Niche: {niche}
Tone: {tone}
Language: {language}

Pick ONE template from the list below and write a meme for it. The meme has two
text boxes (top and bottom). Only pick a template whose classic usage you
actually know, and write text that fits how that template is normally used.

Rules:
- Top and bottom text must each be short (max ~10 words), punchy, and funny.
- Original joke, relatable to the niche. No real people, no politics, no
  slurs, nothing hateful or sexual.
- Do not repeat these recent jokes: {recent_jokes}
- Also write an Instagram caption (one short line, can include an emoji) and
  exactly {hashtags} relevant hashtags.

Templates (id: name):
{templates}

Reply with ONLY a JSON object, no markdown:
{{"template_id": "...", "top": "...", "bottom": "...", "caption": "...", "hashtags": ["#tag", ...]}}"""


def _extract_json(text):
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("No JSON in model reply: %r" % text[:200])
    return json.loads(match.group(0))


def write_meme(templates, cfg, recent_template_ids, recent_jokes):
    eligible = [t for t in templates if t["id"] not in recent_template_ids]
    if len(eligible) < 5:
        eligible = templates
    candidates = random.sample(eligible, min(40, len(eligible)))
    by_id = {t["id"]: t for t in candidates}

    prompt = PROMPT.format(
        niche=cfg["niche"],
        tone=cfg["tone"],
        language=cfg["language"],
        hashtags=cfg["hashtags"],
        recent_jokes="; ".join(recent_jokes[-10:]) or "none yet",
        templates="\n".join("%s: %s" % (t["id"], t["name"]) for t in candidates),
    )

    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=cfg["model"],
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )
    out = _extract_json(msg.content[0].text)

    template = by_id.get(str(out["template_id"]))
    if template is None:
        raise ValueError("Model picked an unknown template: %s" % out["template_id"])

    tags = [("#" + h.lstrip("#")).replace(" ", "") for h in out.get("hashtags", [])]
    caption = out["caption"].strip() + "\n\n" + " ".join(tags[: cfg["hashtags"]])
    return {
        "template": template,
        "top": out["top"].strip(),
        "bottom": out["bottom"].strip(),
        "caption": caption.strip(),
    }

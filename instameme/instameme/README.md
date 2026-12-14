# Automated Instagram meme page

Generates original memes (popular templates + AI-written captions), keeps a queue,
and posts to Instagram twice a day through the **official** Instagram Graph API.
It runs for free on GitHub Actions, so nothing has to stay on your computer.

It starts in **dry-run mode**: it generates memes and logs what it would post,
but never touches Instagram until you switch `dry_run: false` in `config.yaml`.

## How it works

1. `memebot/templates.py` pulls popular two-caption templates from Imgflip's free API.
2. `memebot/writer.py` asks Claude to pick a template and write the top/bottom text, a caption and hashtags in your niche and tone.
3. `memebot/render.py` draws the text onto the template (Pillow) and saves a JPEG in `media/`.
4. `queue/items.json` is the queue. The workflow commits new memes so each image has a public URL.
5. `memebot/publish.py` posts the next meme via the Graph API.

## Setup (about 30-45 minutes, one time)

### 1. Put the project on GitHub
Create a **public** repository (Instagram needs a public image URL, and this uses the repo's raw file URLs), upload everything in this folder, and make sure the hidden `.github` folder is included. Rename `_gitignore` to `.gitignore` if it came through with the underscore.

### 2. Turn the Instagram account into a professional account
In the Instagram app: Settings, Account type and tools, Switch to professional account (Creator or Business). Then link it to a Facebook Page (create a free empty Page if you don't have one).

### 3. Create a Meta developer app
1. Go to developers.facebook.com, create an app (type "Business"), and add the **Instagram Graph API** product.
2. In Graph API Explorer, generate a user token with the permissions `instagram_basic`, `instagram_content_publish`, `pages_show_list` and `pages_read_engagement`.
3. Exchange it for a long-lived token, then call `GET /me/accounts` with it. The **Page access token** you get back does not expire, and that is the one to use.
4. Find your Instagram account id with `GET /{page-id}?fields=instagram_business_account`.

Meta changes these screens regularly, so if a step looks different, follow the current "Content Publishing" guide in Meta's Instagram Platform docs.

### 4. Add three repository secrets
GitHub repo, Settings, Secrets and variables, Actions, New repository secret:

| Secret | Value |
| --- | --- |
| `ANTHROPIC_API_KEY` | from console.anthropic.com (each meme costs a fraction of a cent) |
| `IG_USER_ID` | the Instagram account id from step 3 |
| `IG_ACCESS_TOKEN` | the Page access token from step 3 |

### 5. Test it, then go live
1. Actions tab, "Meme bot", **Run workflow**. With `dry_run: true` it generates memes into `media/` and logs what it would post. Look at the images and captions.
2. Happy with them? Edit `config.yaml`, set `dry_run: false`, and the next run publishes for real.

## Settings you will want to change (`config.yaml`)

- `niche`, `tone`, `language`: what the page is about and how it sounds.
- `require_approval: true`: nothing posts until you set `"approved": true` on that item in `queue/items.json` (edit it right on GitHub). Recommended for the first weeks.
- `posts_per_run`, plus the cron times in `.github/workflows/memebot.yml`: how often it posts.

## Run it on your own computer

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...
python -m memebot generate --count 3   # make memes into media/
python -m memebot post --dry-run       # preview what would be posted
```

## Good to know

- **Quality control.** AI-written memes are hit and miss. Keep `require_approval: true` for a while and curate the queue.
- **Originality.** Templates are shared meme formats, but every joke is freshly written. Don't feed it other people's posts.
- **Instagram rules.** This uses only the official API. Avoid tools that log in with your password, since that is what gets accounts banned.
- **Fonts.** The classic Impact look needs the Impact font. On GitHub's runners it falls back to DejaVu Sans Bold. To use Impact, add `impact.ttf` to the repo and put its path first in `FONT_CANDIDATES` in `memebot/render.py`.
- **Cron time.** GitHub Actions cron runs in UTC and can start a few minutes late.

# AGENTS.md

Guidance for coding agents working in this repository.

## Current status

The blog at https://sathyabh.at runs on **Ghost**. It was migrated from Hugo in February 2026. **All new posts are written in Ghost**, not as Markdown in this repo.

This repo now holds:

- the **Wayfinder** Ghost theme (`wayfinder/`), which is live on the site
- the Ghost migration tooling and redirects (`ghost-migration/`)
- a weekly export of published Ghost posts (`scripts/ghost_export.py`, `.github/workflows/ghost-export.yaml`)
- the archived Hugo site (`content/`, `config/`, `layouts/`, `themes/congo/`). It is no longer deployed or updated.

Don't create new posts under `content/`. To draft, edit, or proofread a post, use the Ghost Admin API (see below).

## Ghost

- Site: `$GHOST_SITE` (https://sathyabh.at). Admin API key: `$GHOST_ADMIN_KEY` (`id:secret`). Both are set in `~/.secrets`. Never print the secret or commit it.
- Hosted on PikaPods, with Cloudflare in front. Ghost config is set through pod environment variables, and there is no `config.production.json`.
- Send `User-Agent: proofreader` on Admin API requests. Without it, Cloudflare can return `403 error code: 1010`.
- Ghost stores post content as `lexical` JSON. The `html` field is read-only, so edit `lexical`. Always send the `updated_at` from your last GET with a PUT.
- When editing a draft, keep `status: "draft"`. Never publish a post or change its status unless the user asks.

### Content in Ghost (as of 2026-12-31)

- 413 published posts and 9 drafts. 350 posts came from the Hugo import, and the rest were written in Ghost.
- **Weekly notes:** tag `weekly-notes`, slug `weekly-notes-WW-YYYY` (e.g. `weekly-notes-52-2026`), title `Weekly Notes WW/YYYY`. Combined weeks use `WW-WW` (e.g. `Weekly Notes 38-39/2026`). Usual tags: `weekly-notes`, `sydney`, `life`, `gaming`. The draft "Weekly Notes x/2026 Template" (tag `template`) is the starting point for new notes. Don't publish it.
- **Travelogues:** tag `travelogue`, plus place tags (e.g. `fiji`, `nadi`, `nsw`, `blue-mountains`). Multi-part trips get one post per day or group of days, e.g. `fiji-travelogue-day-1`. Each part has an intro paragraph that links to the trip's tag page (`/tag/fiji/`).
- **Workout logs:** tags `workout` and `crossfit`, titled `Workout log - <date>`.
- **Other recurring tags:** `anavrin` with `solar`, `renewables`, `clean-energy` (home energy posts), and `year-in-review` with `throwback` (yearly wrap-ups).
- Media: images are hosted on `i.sathyabh.at`. Posts use Ghost gallery, image, and video cards, and gallery captions are stored as HTML inside the card.

### Theme: Wayfinder (`wayfinder/`)

- A Casper fork. Custom templates: `index.hbs` (home sections), `custom-archives.hbs`, and `everything-else.hbs`, plus partials in `wayfinder/partials/`.
- `wayfinder/routes.yaml` defines `/everything-else/`, which lists every post that isn't tagged weekly-notes, travelogue, or workout. Upload it in Ghost Admin under Settings → Labs → Routes.
- To deploy, zip the theme and upload it in Ghost Admin under Settings → Design → Change theme. `dist/`, `*.zip`, and `node_modules/` are git-ignored.

### Redirects

`ghost-migration/redirects.yaml` maps the old Hugo URLs to Ghost URLs: `/YYYY/MM/DD/slug` → `/slug`, `/tags|series|categories/x` → `/tag/x`, and `/index.xml` → `/rss`. Patterns are anchored with `^` so they don't catch `/tag/` URLs. Upload it in Ghost Admin under Settings → Labs → Redirects.

### Weekly export

`.github/workflows/ghost-export.yaml` runs every Sunday at 18:00 UTC, which is Monday morning in Sydney. It can also be run manually. It runs `scripts/ghost_export.py ghost-export/posts`, which writes one JSON file per published post and removes files for posts that are no longer published, then commits the result. It needs the `GHOST_SITE` and `GHOST_ADMIN_KEY` repo secrets. To run it locally:

```bash
python3 scripts/ghost_export.py ghost-export/posts
```

## Agent skills for this blog

The skills live in `~/code/agent-skills/` and are symlinked into `~/.agents/skills/`. Load the matching skill before starting the task.

| Skill | Use for |
| --- | --- |
| `ghost-proofread` | Proofreading a Ghost draft: listing drafts, fetching `lexical`, presenting fixes as a numbered table, applying approved fixes, then offering a `custom_excerpt`. The interactive workflow is the `/ghost-proofread` command (`~/code/agent-skills/commands/ghost-proofread.md`). |
| `swarm-travelogue` | Writing a travelogue draft in Ghost from Foursquare Swarm check-ins and OwnTracks location history |
| `ghost-docs` | Ghost config, hosting, upgrades, the theme, and Admin/Content API questions. It points to `https://docs.ghost.org/llms.txt`. |
| `browser-shot` | Screenshots of the live site or theme changes (headless Chromium in Docker) |

OpenCode reaches the same skills through `.opencode/skills/` (see `.opencode/README.md` and `scripts/sync-claude-skills.py`).

Proofreading rules:

- Ask which draft to work on, and show the proposed fixes before changing anything.
- Leave the author's voice and slang alone (e.g. "birbs").
- Flag captions that are cut off instead of guessing how they end.

## Archived Hugo site

Use this only when you need to look at or rebuild the old site.

- Hugo 0.91.2 (`netlify.toml`) with the Congo theme (git submodule, `themes/congo`).
- `hugo server` starts a local preview at http://localhost:1313/, and `hugo` builds to `public/`.
- `content/` holds the original posts and weekly notes (`content/weekly-notes/weekly-notes-WW-YYYY/index.md`). The custom shortcodes `fancybox` and `fbgallery` are in `layouts/shortcodes/`. The migration converted them to HTML.
- To regenerate the Ghost import: `pip install -r ghost-migration/requirements.txt && python ghost-migration/hugo_to_ghost.py`. This writes `ghost_import.json`, and `split_ghost_import.py` splits it into `ghost_import_batches/`.
- `.github/workflows/optimze-images.yaml` compresses PNG/WebP images in pull requests.

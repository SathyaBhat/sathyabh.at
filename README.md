# sathyabh.at (archived Hugo version)

> **This is the old blog.** It has been migrated to [Ghost](https://ghost.org) and this repository is kept as an archive and as the source for the migration tooling. New posts are written in Ghost, not here.

The site was a Hugo static site (Congo theme), originally imported from WordPress.

## Migration to Ghost

Migrated in February 2026.

- **Content:** 350 published posts converted to Ghost's JSON import format (15 drafts skipped), with 288 tags. Hugo tags, categories, series and places all became Ghost tags. Weekly notes were imported as regular posts, tagged with the "Weekly notes" series.
- **Preserved:** titles, publish and update dates, slugs (taken from each post's Hugo `url`), featured images, descriptions (as custom excerpts), and shortcodes (`fancybox`, `fbgallery`, `youtube`, `tweet`), which were converted to HTML.
- **Images:** still hosted on `i.sathyabh.at`. They were not moved to Ghost's storage.
- **Theme:** the site now runs **Wayfinder** (`wayfinder/`), a custom fork of Ghost's Casper theme. The first theme, ported from the Hugo design (Avocado colours, dark mode, blogroll carousel, Fancybox galleries), survives only as `sathyabh-ghost-theme*.tar.gz`.
- **Redirects:** Hugo's old URLs map to the Ghost ones using `ghost-migration/redirects.yaml`. It covers date-based post URLs (`/YYYY/MM/DD/slug` to `/slug`), `/tags/`, `/series/` and `/categories/` (all to `/tag/`), `/index.xml` to `/rss`, and a few one-off pages.

### Where things are

| Path | Purpose |
| --- | --- |
| `ghost-migration/hugo_to_ghost.py` | Converts Hugo content to a Ghost import file |
| `ghost-migration/split_ghost_import.py` | Splits the import into smaller batches |
| `ghost-migration/redirects.yaml` | Redirects from old Hugo URLs |
| `ghost-migration/*.md` | Migration notes and import troubleshooting |
| `ghost_import.json`, `ghost_import_batches/` | Generated import files (full, and 7 batches) |
| `wayfinder/` | Wayfinder Ghost theme, live on the site (see its README) |
| `content/` | Original Hugo content |

### Re-running the conversion

```bash
pip install -r ghost-migration/requirements.txt
python ghost-migration/hugo_to_ghost.py
```

Then upload the JSON in Ghost Admin under Settings → Labs → Import content.

## Building the old Hugo site

Hugo 0.91.2 (see `netlify.toml`):

```bash
hugo server   # local preview at http://localhost:1313/
hugo          # build to public/
```

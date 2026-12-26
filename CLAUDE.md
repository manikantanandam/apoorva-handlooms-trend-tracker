# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Daily scanner of handloom Mangalagiri saree and dress-material (cotton and pattu) design trends on Instagram, YouTube and Facebook, modelled on `../ai-stock-market` (Python + uv, CSV journal committed by CI, static dashboard on GitHub Pages at manikantanandam.github.io/apoorva-handlooms-trend-tracker).

## Commands

- Setup: `uv sync`; tests: `uv run pytest` (offline, synthetic posts); single test: `uv run pytest tests/test_analysis.py::test_tag_finds_weave_and_colour`
- `uv run handloom scan [--platform youtube] [--pulse]`: collects posts, writes `journal/days/<date>.csv`; `--pulse` is the light 3-hourly scan (new posts of the last 3h from `config.PULSE_YOUTUBE_QUERIES` and Instagram, plus fresh counts for the week's YouTube videos and the 20 most-engaged Instagram posts)
- `uv run handloom report` / `alert [--dry-run] [--png card.png]`: 7-day summary card (alert sends it to Telegram as an image rendered by headless Chrome in `card.py`, as text if Chrome is missing)
- `uv run handloom site [--out site]`: builds the dashboard from the journal; serve with `python -m http.server -d site`
- Secrets (env): `YOUTUBE_API_KEY`, `IG_USER_ID`, `IG_ACCESS_TOKEN`, `FB_ACCESS_TOKEN`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`. A platform without its secret is skipped.

## Architecture (`src/handloomtrends/`)

- `collectors/`: one module per platform returning `models.Post` rows. API limits shape the design: Instagram uses Business Discovery on `config.INSTAGRAM_WATCHLIST` (public Business/Creator accounts only) plus hashtag search on `config.INSTAGRAM_HASHTAGS` (works in development mode through the app's Instagram Public Content Access feature; `recent_media` reaches back only 24h so the daily journal builds the 7-day window; 30 unique hashtags per 7 days); likes and comment counts only, no comment text, views or reshares; needs `IG_USER_ID` and a 60-day `IG_ACCESS_TOKEN`); YouTube has no shares; Facebook has no public search (only listed Pages in `config.FACEBOOK_PAGES`, needs Page Public Content Access).
- `journal.py`: `snapshot` appends every scan's counts per post to `journal/snapshots/<date>.csv` (append-only history, read with `history()`); one CSV per scan day; `load(days)` keeps each post's latest snapshot posted within the window.
- `analysis.py`: keeps only posts mentioning Mangalagiri and handloom, and not power loom/machine made (`config.RELEVANCE_KEYWORDS`, `HANDLOOM_KEYWORDS`, `EXCLUDE_KEYWORDS`; applied at collection and again when summarising), tags them from text using `config.ATTRIBUTES` (product, fabric, colour, body, border, pallu, motif, plus the colour of each part from phrases like "maroon border"), computes engagement (likes + 3 comments + 5 shares + 0.02 views), scores within platform (percentile), and compares this week with the previous week per attribute.
- Text is matched in English and Telugu (`config` Telugu keywords, zero-width joiners stripped). Trends skip a post for a category when it names more than 3 values (catalogue/live-sale videos) and name the seller behind most of each value's engagement (`lead`, `lead_share`; shown at 50%+).
- `photo.py`: main colour of each thumbnail (centre crop, skin ignored, neutrals only when dominant), stored as `photo_colour` and tagged as its own "photo colour" category; read once per post, reused from the journal. Each post also stores `format` (YouTube Video/Short/Live by length and live details; Instagram Photo/Carousel/Reel), summarised by `analysis.formats`.
- Demand signals: `analysis.price` takes the lowest amount quoted in a title/caption (`config.PRICE_RANGE`), tagged as a "price" band (`PRICE_BANDS`) and summarised per fabric × product (`prices`); `intent_comments` finds buyer questions in YouTube comments (`config.INTENT_KEYWORDS`, English/Telugu/Tenglish, comments with a phone number skipped), counted per trend row (`intent`) and listed by `buyers`. Instagram gives no comment text.
- `analysis.combos` / `phrases` / `coverage`: popular style pairs (`config.COMBOS`), the wording found before "border"/"pallu"/"body" (finds styles the dictionary lacks), and how many posts describe each category. Only a minority of posts describe border or pallu, so reports show coverage.
- `site/`: `build` writes `data/summary.json` next to `static/index.html` (Chart.js from cdnjs, no build step).
- Workflows: `daily-scan.yml` (scan, alert, PR with journal), `pulse-scan.yml` (every 3h, Instagram only on every other run to stay under Meta's request limit, no alert, same journal PR flow; both share a concurrency group), `pages.yml` (deploy on push to main), `tests.yml`.

## Git workflow

Work on a branch and open PRs; the user merges on GitHub. Don't commit local `journal/` scans (CI owns it).

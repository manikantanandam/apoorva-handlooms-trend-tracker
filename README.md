# Mangalagiri Trend Tracker

Daily scanner of **handloom Mangalagiri sarees and dress materials** (Mangalagiri cotton and Mangalagiri pattu) on
YouTube and Instagram, with Google search interest. It publishes a dashboard to GitHub Pages:
<https://manikantanandam.github.io/apoorva-handlooms-trend-tracker>

## What it does

- **Collects** posts from the last 7 days and logs a snapshot to `journal/days/<date>.csv`.
- **Keeps only relevant posts:** the title, caption or comments must mention Mangalagiri and handloom (or hand-woven),
  and must not mention power loom or machine made (`config.py`).
- **Tags** each post: product (saree, dress material), fabric (cotton, pattu), colour, motif.
- **Scores** posts by engagement (likes + 3 x comments + 5 x shares + 0.02 x views), ranked within each platform
  because platforms expose different metrics.
- **Compares** this week with the previous week for every tag and search term.
- **Publishes** the dashboard and sends a Telegram summary every day.

## Data sources and their limits

| Source | What it gives | Limits |
|---|---|---|
| YouTube Data API | views, likes, comments, comment text | no shares; free quota 10,000 units a day |
| Instagram hashtag search | caption, likes, comment count | `recent_media` covers only 24 hours, so the daily journal builds the 7-day window; 30 unique hashtags per 7 days |
| Instagram Business Discovery | the same, for a watch-list of public Business/Creator accounts | personal accounts cannot be read |
| Google Trends (pytrends) | search interest in India | unofficial; narrow terms (pattu, dress material) are too rare to register |

Instagram has no comment text, views or reshares through the API. Hashtag search works only while the Meta app is in
development mode and your account keeps its role; publishing the app would need Meta's review. Facebook is not used.

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest                 # offline tests
uv run handloom scan          # collect (needs the secrets below), writes journal/days/<date>.csv
uv run handloom report        # print the 7-day summary
uv run handloom alert --dry-run
uv run handloom site          # build the dashboard into site/
python -m http.server -d site # view it at localhost:8000
```

### Secrets (GitHub repo secrets, or environment variables locally)

| Secret | Used for |
|---|---|
| `YOUTUBE_API_KEY` | YouTube search |
| `IG_ACCESS_TOKEN`, `IG_USER_ID` | Instagram (a 60-day token and the ID of the connected Instagram account) |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | the daily alert |

A platform without its secret is skipped.

### Renewing the Instagram token (every 60 days)

The daily Telegram card warns 14 days before the token expires. To renew: open Graph API Explorer for the Meta app,
generate a token with `instagram_basic`, `instagram_manage_insights` and `pages_show_list`, open it in the Access Token
Tool and click **Extend Access Token**, then update the `IG_ACCESS_TOKEN` secret.

## How it runs

- `daily-scan.yml`: scan, Telegram alert, then a journal PR that the workflow merges itself and a Pages redeploy.
- `pages.yml`: builds and deploys the dashboard on every push to `main`.
- `tests.yml`: runs `pytest` on pull requests.

Change what is tracked in `src/handloomtrends/config.py`: YouTube queries, Instagram hashtags and watch-list,
relevance keywords, tag dictionary and Google Trends terms. Code changes go through pull requests.

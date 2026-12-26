# Telegram /snapshot trigger

Sends `/snapshot` from your chat to GitHub, which runs `snapshot.yml` (7-day card from the journal, no scans).

1. GitHub: create a fine-grained token for this repo with **Contents: read and write** (needed for `repository_dispatch`).
2. `cd worker && npx wrangler deploy`
3. Set secrets, each with `npx wrangler secret put <NAME>`: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `WEBHOOK_SECRET` (any random string), `GITHUB_TOKEN`.
4. Point the bot at the Worker:
   `curl "https://api.telegram.org/bot<TOKEN>/setWebhook" -d url=https://handloom-snapshot.<subdomain>.workers.dev -d secret_token=<WEBHOOK_SECRET>`
5. Send `/snapshot` to the bot. Messages from other chats are ignored.

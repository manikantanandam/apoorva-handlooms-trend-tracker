// Cloudflare Worker: Telegram webhook -> GitHub repository_dispatch "snapshot".
// Secrets: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, WEBHOOK_SECRET, GITHUB_TOKEN. Var: GITHUB_REPO.
export default {
  async fetch(request, env) {
    if (request.method !== "POST") return new Response("ok");
    if (request.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.WEBHOOK_SECRET) {
      return new Response("forbidden", { status: 403 });
    }
    const message = (await request.json()).message;
    if (!message || String(message.chat.id) !== env.TELEGRAM_CHAT_ID) return new Response("ok");
    if (!/^\/snapshot(@\w+)?$/.test((message.text || "").trim())) return new Response("ok");

    const dispatch = await fetch(`https://api.github.com/repos/${env.GITHUB_REPO}/dispatches`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: "application/vnd.github+json",
        "User-Agent": "handloom-snapshot-worker",
      },
      body: JSON.stringify({ event_type: "snapshot" }),
    });
    const reply = dispatch.ok ? "Snapshot requested, the card arrives in about a minute." : `GitHub error ${dispatch.status}`;
    await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: message.chat.id, text: reply }),
    });
    return new Response("ok");
  },
};

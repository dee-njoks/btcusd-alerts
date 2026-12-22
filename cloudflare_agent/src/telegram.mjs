export async function verifyBot(env, fetcher = fetch) {
  if (!/^\d+:[A-Za-z0-9_-]+$/.test(env.TELEGRAM_BOT_TOKEN ?? '') || !/^-?\d+$/.test(env.TELEGRAM_CHAT_ID ?? '')) throw new Error('Telegram settings missing');
  let r, data;
  try {
    r = await fetcher(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/getMe`, {signal: AbortSignal.timeout(7000)});
    data = await r.json();
  } catch { throw new Error('Telegram bot check failed'); }
  if (!r.ok || !data.ok || data.result?.username?.toLowerCase() !== 'brucefx_bot') throw new Error('Saved token is not the expected @Brucefx_bot');
}

export async function send(text, env, fetcher = fetch) {
  try {
    const r = await fetcher(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({chat_id: env.TELEGRAM_CHAT_ID, text, disable_web_page_preview: true}), signal: AbortSignal.timeout(7000)
    });
    if (!r.ok || !(await r.json()).ok) throw new Error('Rejected');
  } catch { throw new Error('Telegram delivery failed or uncertain; not retried'); }
}

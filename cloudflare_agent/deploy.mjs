// Deployment helper. Credentials come only from environment; never echo API responses.
import {readFileSync, writeFileSync, appendFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {randomBytes} from 'node:crypto';
const account = process.env.CLOUDFLARE_ACCOUNT_ID, token = process.env.CLOUDFLARE_API_TOKEN;
const name = 'brucefx-btcusd-agent', database = 'brucefx-btcusd-state';
const mode = process.argv[2];
if (!/^[a-f0-9]{32}$/.test(account ?? '') || !token) throw new Error('Cloudflare deployment connection missing');
const base = `https://api.cloudflare.com/client/v4/accounts/${account}`;

async function api(path, method = 'GET', body) {
  let response, result;
  try {
    response = await fetch(base + path, {method, headers: {Authorization: 'Bearer ' + token, 'Content-Type': 'application/json'},
      ...(body === undefined ? {} : {body: JSON.stringify(body)}), signal: AbortSignal.timeout(20000)});
    result = await response.json();
  } catch { throw new Error('Cloudflare API connection failed'); }
  if (!response.ok || !result.success) throw new Error(`Cloudflare API rejected ${method} ${path.split('?')[0]}: HTTP ${response.status}; codes ${(result.errors ?? []).map(e => e.code).join(',')}`);
  return result.result;
}

function output(key, value) {
  if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `${key}=${value}\n`);
}

async function prepare() {
  const list = await api('/d1/database');
  let db = list.find(x => x.name === database);
  if (!db) db = await api('/d1/database', 'POST', {name: database});
  const config = JSON.parse(readFileSync('wrangler.example.json'));
  config.d1_databases[0].database_id = db.uuid;
  writeFileSync('wrangler.generated.json', JSON.stringify(config, null, 2));
  // Bounded idempotent schema only; never reset live state on redeploy.
  const sql = readFileSync('schema.sql', 'utf8');
  await api(`/d1/database/${db.uuid}/query`, 'POST', {sql});
  let sub;
  try { sub = await api('/workers/subdomain'); } catch { sub = null; }
  if (!sub?.subdomain) sub = await api('/workers/subdomain', 'PUT', {subdomain: 'brucefx-' + account.slice(0, 10)});
  if (!/^[a-z0-9-]+$/.test(sub.subdomain ?? '')) throw new Error('Register a workers.dev subdomain in Cloudflare Workers & Pages');
  const worker = `https://${name}.${sub.subdomain}.workers.dev`;
  output('url', worker);
  let existingEnabled = false;
  try { const r = await fetch(worker + '/health', {signal: AbortSignal.timeout(5000)}); existingEnabled = Boolean((await r.json()).enabled); } catch { /* new address may not resolve yet */ }
  output('previously_enabled', String(existingEnabled));
  console.log('Prepared free-tier Worker/D1; endpoint: ' + worker);
}

function secrets() {
  const {TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID} = process.env;
  if (!TELEGRAM_BOT_TOKEN || !TELEGRAM_CHAT_ID || !process.env.GITHUB_ENV) throw new Error('Telegram secrets and GitHub runner environment required');
  const ADMIN_TOKEN = randomBytes(32).toString('hex');
  console.log('::add-mask::' + ADMIN_TOKEN);
  const result = spawnSync(process.execPath, ['node_modules/wrangler/bin/wrangler.js', 'secret', 'bulk', '--config', 'wrangler.generated.json'],
    {input: JSON.stringify({TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, ADMIN_TOKEN}), encoding: 'utf8', env: process.env});
  // Output from credential tooling is intentionally not forwarded.
  if (result.status !== 0) throw new Error('Worker secret upload failed; inspect deployment permissions');
  appendFileSync(process.env.GITHUB_ENV, `ADMIN_TOKEN=${ADMIN_TOKEN}\n`);
  console.log('Encrypted Worker secrets configured without files or displayed values');
}

async function endpoint(path, body = {}) {
  const url = process.env.WORKER_URL;
  if (!/^https:\/\/brucefx-btcusd-agent\.[a-z0-9-]+\.workers\.dev$/.test(url ?? '') || !process.env.ADMIN_TOKEN) throw new Error('Worker administration connection missing');
  let r, result;
  try {
    r = await fetch(url + path, {method: 'POST', headers: {Authorization: 'Bearer ' + process.env.ADMIN_TOKEN, 'Content-Type': 'application/json'}, body: JSON.stringify(body), signal: AbortSignal.timeout(29000)});
    result = await r.json();
  } catch (error) {
    const code = error.cause?.code ?? error.name;
    throw new Error('Worker connection failure: ' + (/^[A-Za-z_0-9]+$/.test(code) ? code : 'unavailable'));
  }
  if (!r.ok) throw new Error(`Worker verification returned HTTP ${r.status}: ${result.error ?? 'failed'}; stage ${result.stage ?? 'unknown'}`);
  return result;
}

async function ready() {
  for (let i = 0; i < 24; i++) {
    try {
      const r = await fetch(process.env.WORKER_URL + '/health', {signal: AbortSignal.timeout(5000)});
      if (r.ok && (await r.json()).service === 'Brucefx BTCUSD signals only') {
        const auth = await endpoint('/admin/status');
        if (auth.authorized === true) { console.log('Public Worker endpoint and new administration credential ready'); return; }
      }
    } catch { /* DNS/TLS propagation: GET is safe to retry */ }
    await new Promise(resolve => setTimeout(resolve, 5000));
  }
  throw new Error('Worker public endpoint not ready; activation not attempted');
}

async function pause() {
  for (let i = 0; i < 24; i++) {
    try { await endpoint('/admin/pause'); console.log('Cloudflare monitoring paused'); return; }
    catch (error) { if (i === 23) throw error; }
    await new Promise(resolve => setTimeout(resolve, 5000));
  }
}

async function activate() {
  const old = JSON.parse(readFileSync('../state.json', 'utf8')).delivery ?? {};
  const result = await endpoint('/admin/activate', {old_day: old.day ?? '', old_count: old.reserved_count ?? 0});
  if (result.telegram !== 'accepted' || result.bot !== '@Brucefx_bot') throw new Error('Brucefx connection not confirmed');
  output('accepted', 'true');
  console.log('Brucefx accepted the TEST ONLY alert; Worker monitoring enabled');
}

async function verifySchedule() {
  // Cloudflare documents up to 15 minutes for new trigger propagation.
  // Require two distinct successful scheduled minute checks before migration.
  const started = Date.now();
  let previous, hits = 0;
  for (let i = 0; i < 38; i++) {
    await new Promise(resolve => setTimeout(resolve, 25000));
    let health;
    try { const r = await fetch(process.env.WORKER_URL + '/health', {signal: AbortSignal.timeout(5000)}); health = await r.json(); } catch { continue; }
    if (health.enabled && !health.last_error && health.last_success && Date.parse(health.last_success) >= started && health.last_success !== previous && Date.now() - Date.parse(health.last_success) < 120000) {
      previous = health.last_success; hits++;
      console.log('Successful scheduled check: ' + previous);
      if (hits >= 2) { output('verified', 'true'); console.log('Two scheduled checks verified; cloud migration ready'); return; }
    }
  }
  throw new Error('Cloudflare schedule not verified in time; keep previous GitHub workflow enabled');
}

try {
  if (mode === 'prepare') await prepare();
  else if (mode === 'secrets') secrets();
  else if (mode === 'ready') await ready();
  else if (mode === 'activate') await activate();
  else if (mode === 'pause') await pause();
  else if (mode === 'verify') await verifySchedule();
  else throw new Error('Unknown deployment helper action');
} catch (e) {
  // Only helper-owned messages may be printed; errors from fetch/CLI stay private.
  console.error(/^(Cloudflare API rejected|Worker verification returned|Worker connection failure|Worker public endpoint|Cloudflare schedule)/.test(e.message ?? '') ? e.message : 'Deployment step failed: ' + mode + '. Check connection, permissions and worker health.');
  process.exitCode = 1;
}

import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {getPlatformProxy} from 'wrangler';
import {acquire, save, release, read} from '../src/store.mjs';
import worker from '../src/worker.mjs';

test('real emulated D1 lease, reservation persistence, CAS and private Worker endpoints', async () => {
  const proxy = await getPlatformProxy({configPath: new URL('../wrangler.example.json', import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1'), persist: false});
  try {
    const db = proxy.env.DB;
    for (const sql of readFileSync(new URL('../schema.sql', import.meta.url), 'utf8').split(';').filter(x => x.trim())) await db.prepare(sql).run();
    const a = await acquire(db, 1000), b = await acquire(db, 1000);
    assert.ok(a); assert.equal(b, null);
    a.state.enabled = true; a.state.budget = {day: '2026-12-22', count: 10}; a.state.attempts = {reserved: '2026-12-22'};
    await save(db, a);
    assert.equal((await read(db)).budget.count, 10);
    await assert.rejects(save(db, {...a, revision: a.revision - 1}));
    await release(db, a);
    const next = await acquire(db, 1001); assert.ok(next); assert.equal(next.state.attempts.reserved, '2026-12-22');
    await release(db, next);
    const health = await worker.fetch(new Request('https://example.test/health'), {DB: db});
    assert.equal(health.status, 200); assert.equal((await health.json()).budget.count, 10);
    const unauthorized = await worker.fetch(new Request('https://example.test/admin/pause', {method: 'POST'}), {DB: db, ADMIN_TOKEN: 'private'});
    assert.equal(unauthorized.status, 401); assert.equal((await read(db)).enabled, true);
    const readiness = await worker.fetch(new Request('https://example.test/admin/status', {method: 'POST', headers: {Authorization: 'Bearer private'}}), {DB: db, ADMIN_TOKEN: 'private'});
    assert.equal(readiness.status, 200); assert.equal((await readiness.json()).authorized, true);
    assert.equal((await read(db)).budget.count, 10); // readiness never reserves/sends
    const paused = await worker.fetch(new Request('https://example.test/admin/pause', {method: 'POST', headers: {Authorization: 'Bearer private'}}), {DB: db, ADMIN_TOKEN: 'private'});
    assert.equal(paused.status, 200); assert.equal((await read(db)).enabled, false);
    const logs = [];
    const scheduledEnv = {DB: db, ADMIN_TOKEN: 'private'};
    scheduledEnv.SELF = {fetch: (url, options) => worker.fetch(new Request(url, options), scheduledEnv)};
    worker.scheduled({}, scheduledEnv, {waitUntil: p => logs.push(p)});
    await Promise.all(logs); assert.equal((await read(db)).enabled, false);
  } finally { await proxy.dispose(); }
});

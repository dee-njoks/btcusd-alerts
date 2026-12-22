// A database lease serializes cron and administrative calls. State is saved BEFORE sending.
export async function acquire(db, now) {
  const owner = crypto.randomUUID();
  const r = await db.prepare('UPDATE agent_runtime SET owner=?,lease_until=? WHERE id=1 AND lease_until<=?').bind(owner, now + 120, now).run();
  if (r.meta.changes !== 1) return null;
  const row = await db.prepare('SELECT payload,revision FROM agent_runtime WHERE id=1 AND owner=?').bind(owner).first();
  if (!row) throw new Error('State lease unavailable');
  return {owner, revision: row.revision, state: JSON.parse(row.payload)};
}
export async function save(db, lease) {
  const r = await db.prepare('UPDATE agent_runtime SET payload=?,revision=revision+1 WHERE id=1 AND owner=? AND revision=?').bind(JSON.stringify(lease.state), lease.owner, lease.revision).run();
  if (r.meta.changes !== 1) throw new Error('State changed; no delivery permitted');
  lease.revision++;
}
export async function release(db, lease) {
  await db.prepare('UPDATE agent_runtime SET lease_until=0,owner=? WHERE id=1 AND owner=?').bind('', lease.owner).run();
}
export async function read(db) {
  const row = await db.prepare('SELECT payload FROM agent_runtime WHERE id=1').first();
  return JSON.parse(row?.payload ?? '{"enabled":false}');
}

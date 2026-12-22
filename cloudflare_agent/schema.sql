CREATE TABLE IF NOT EXISTS agent_runtime (
  id INTEGER PRIMARY KEY CHECK (id=1),
  payload TEXT NOT NULL DEFAULT '{"enabled":false}',
  revision INTEGER NOT NULL DEFAULT 0,
  lease_until INTEGER NOT NULL DEFAULT 0,
  owner TEXT NOT NULL DEFAULT ''
);
INSERT OR IGNORE INTO agent_runtime(id) VALUES (1);

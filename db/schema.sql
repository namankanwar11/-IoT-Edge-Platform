CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    status TEXT,
    mode TEXT,
    created_at TEXT,
    completed_at TEXT,
    task_text TEXT,
    result_json TEXT
);

CREATE TABLE IF NOT EXISTS tools (
    name TEXT PRIMARY KEY,
    description TEXT,
    code TEXT,
    manifest_json TEXT,
    created_at TEXT,
    last_run TEXT,
    run_count INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS agent_memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent TEXT,
    key TEXT,
    value TEXT,
    created_at TEXT,
    expires_at TEXT
);

CREATE TABLE IF NOT EXISTS search_cache (
    query_hash TEXT PRIMARY KEY,
    query TEXT,
    results_json TEXT,
    cached_at TEXT,
    expires_at TEXT
);

CREATE TABLE IF NOT EXISTS evolution_lineage (
    task_id TEXT,
    generation INTEGER,
    specimen_id TEXT,
    fitness REAL,
    code TEXT,
    parent_ids TEXT,
    PRIMARY KEY (task_id, specimen_id)
);

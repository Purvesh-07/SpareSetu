CREATE TABLE IF NOT EXISTS store_bins (
    id TEXT PRIMARY KEY, revision INTEGER NOT NULL, identity_key TEXT NOT NULL UNIQUE,
    code TEXT NOT NULL, description TEXT NOT NULL, room TEXT NOT NULL, rack TEXT NOT NULL,
    shelf TEXT NOT NULL, bin TEXT NOT NULL, qty INTEGER NOT NULL CHECK(qty>=0),
    verified INTEGER NOT NULL CHECK(verified IN (0,1)), operator TEXT NOT NULL,
    updated DOUBLE PRECISION NOT NULL
);
CREATE INDEX IF NOT EXISTS store_code ON store_bins(code,verified);
CREATE TABLE IF NOT EXISTS store_changes (
    entry_id TEXT NOT NULL REFERENCES store_bins(id), revision INTEGER NOT NULL,
    action TEXT NOT NULL, snapshot TEXT NOT NULL, PRIMARY KEY(entry_id,revision)
);

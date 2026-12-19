"""One transaction per operation. SQLite uses a write lock, PostgreSQL locks request rows."""
import json, sqlite3, time, uuid
from contextlib import contextmanager
from app import config

def uid():
    return uuid.uuid4().hex[:16]

class Tx:
    def __init__(self, conn, pg):
        self.conn, self.pg = conn, pg

    def run(self, sql, args=()):
        return self.conn.execute(sql.replace("?", "%s") if self.pg else sql, tuple(args))

    def all(self, sql, args=()):
        return [dict(x) for x in self.run(sql,args).fetchall()]

    def one(self, sql, args=(), lock=False):
        if lock and self.pg:
            sql += " FOR UPDATE"
        row = self.run(sql,args).fetchone()
        return dict(row) if row is not None else None

    def event(self, rid, text):
        self.run("INSERT INTO events VALUES(?,?,?,?)",(uid(),rid,time.time(),text))

    def send(self, channel, address, text, buttons=None, rid=None, did=None):
        if channel != "demo":
            self.run("INSERT INTO outbox VALUES(?,?,?,?,?,?,?,?,?)",
                (uid(),channel,address,text,json.dumps(buttons or []),"queued",time.time(),rid,did))

@contextmanager
def tx(write=False):
    url = str(config.DB)
    pg = url.startswith(("postgresql://","postgres://"))
    if pg:
        import psycopg
        from psycopg.rows import dict_row
        conn = psycopg.connect(url, row_factory=dict_row, connect_timeout=6)
    else:
        conn = sqlite3.connect(url,timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
    try:
        if not pg:
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield Tx(conn,pg)
        conn.commit()
    finally:
        conn.close()

def setup():
    from app.db.seed.bootstrap import seed
    with tx(True) as t:
        for file in sorted((config.ROOT/"app/db/migrations").glob("*.sql")):
            for sql in file.read_text(encoding="utf-8").split(";"):
                if sql.strip():
                    t.run(sql)
        key = config.MODE + ":" + config.CHANNEL
        t.run("INSERT INTO settings VALUES('mode',?) ON CONFLICT DO NOTHING",(key,))
        if t.one("SELECT v FROM settings WHERE k='mode'")["v"] != key:
            raise ValueError("Use a separate database when changing mode or channel.")
        if not t.one("SELECT v FROM settings WHERE k='seeded'"):
            seed(t)
            t.run("INSERT INTO settings VALUES('seeded','1')")

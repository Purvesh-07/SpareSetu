"""Optional PostgreSQL suggestions. Similarity never authorizes a substitution."""
from functools import lru_cache
from app import config
from app.db.models import tx

@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.env("EMBED_MODEL") or "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

def vector(s):
    values=encoder().encode(s,normalize_embeddings=True).tolist()
    if len(values)!=384: raise ValueError("Use a 384-dimensional encoder")
    return "["+",".join(str(float(v)) for v in values)+"]"

def index():
    with tx(True) as t:
        if not t.pg: raise ValueError("Requires a PostgreSQL database with PostGIS and pgvector installed")
        for sql in (config.ROOT/"app/db/optional/geosearch.sql").read_text().split(";"):
            if sql.strip(): t.run(sql)
        for p in t.all("SELECT * FROM parts"):
            text=p["code"]+" "+p["category"]+" "+p["description"]
            t.run("""INSERT INTO embeddings VALUES(?,?::vector)
                ON CONFLICT(code) DO UPDATE SET embedding=excluded.embedding""",(p["code"],vector(text)))

def hints(text):
    with tx() as t:
        if not t.pg: return []
        return t.all("SELECT code FROM embeddings ORDER BY embedding <=> ?::vector LIMIT 3",(vector(text),))

if __name__=="__main__":
    from app.db.models import setup
    setup()
    index()
    print("PostGIS index and catalogue embeddings ready.")

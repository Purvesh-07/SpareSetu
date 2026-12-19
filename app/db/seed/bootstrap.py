from app import config
from app.knowledge.catalogue import CATALOGUE
def seed(t):
    for p in CATALOGUE.values():
        t.run("INSERT INTO parts VALUES(?,?,?) ON CONFLICT DO NOTHING",
              (p["code"],p["category"],p["description"]))
    t.run("INSERT INTO machines VALUES('motor-01','6205-2RS',NULL) ON CONFLICT DO NOTHING")
    if config.DEMO:
        from app.registry.importer import parse_file, save
        sample=config.ROOT/"data/demo_stock/stock.csv"
        save(t,parse_file(sample.name,sample.read_bytes()),"simulated")

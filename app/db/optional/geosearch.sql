CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE INDEX IF NOT EXISTS business_geo ON businesses USING gist ((ST_SetSRID(ST_MakePoint(lon,lat),4326)::geography));
CREATE TABLE IF NOT EXISTS embeddings(code TEXT PRIMARY KEY REFERENCES parts(code), embedding vector(384) NOT NULL);

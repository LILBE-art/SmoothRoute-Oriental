# PostgreSQL + PostGIS (optionnel)

1. Installez PostgreSQL et PostGIS (Stack Builder sous Windows), créez une base `smoothroad`.
2. `backend\.venv\Scripts\python -m pip install psycopg2-binary`
3. Dans `.env` : `DATABASE_URL=postgresql+psycopg2://utilisateur:motdepasse@localhost:5432/smoothroad`
4. `start.bat` applique les migrations, puis exécutez une fois dans la base :

```sql
CREATE EXTENSION IF NOT EXISTS postgis;
ALTER TABLE reports ADD COLUMN geom geometry(Point, 4326)
  GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)) STORED;
CREATE INDEX ix_reports_geom ON reports USING GIST (geom);
```
`geom` se calcule seul à partir de latitude/longitude : l'API n'a pas à changer. Exemple, signalements à moins de 5 km de Taourirt :
`SELECT id FROM reports WHERE ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(-2.8933, 34.4056), 4326)::geography, 5000);`
Ce chemin PostgreSQL/PostGIS n'a pas été testé dans la version livrée (SQLite par défaut).

# Données routières (OpenStreetMap)

Source principale : Geofabrik, https://download.geofabrik.de/africa/morocco.html (`morocco-latest.osm.pbf`, à placer dans `data/raw/`, non versionné).

## Petite zone : script fourni (API Overpass)

```
backend\.venv\Scripts\python scripts\fetch_osm_roads.py
```
Écrit un GeoJSON des routes autour de Taourirt avec sa provenance. Pour toute la région de l'Oriental, préférez l'extraction depuis Geofabrik :

```
osmium extract --bbox -3.30,34.10,-2.50,34.70 data/raw/morocco-latest.osm.pbf -o data/processed/taourirt.osm.pbf
```
(boîte ouest,sud,est,nord à ajuster ; osmium-tool n'est pas inclus.)

## Limites et licence

- Les routes OpenStreetMap décrivent le **réseau**, pas l'**état** de la chaussée : ne les présentez jamais comme dégradées.
- Licence **ODbL** : attribution « © contributeurs OpenStreetMap » dans l'application (écran d'accueil) et la documentation.

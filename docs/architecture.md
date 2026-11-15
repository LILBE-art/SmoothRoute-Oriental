# Architecture

```
Flutter (photo + GPS) --HTTP/JSON--> Flask API --SQLAlchemy--> SQLite (défaut) / PostgreSQL + PostGIS
                                        |
                                        +-- ai_service --> ai/smoothroad_ai (YOLOv8, chargé à la demande)
```

## Choix

- **Module IA isolé** : `ai/` est un paquet Python indépendant, avec ses propres tests et dépendances (PyTorch est lourd). `backend/app/ai_service.py` ne l'utilise qu'à la première détection. Sans poids : `503 model_unavailable`, le reste de l'API fonctionne.
- **SQLite par défaut** : aucune installation. `DATABASE_URL` bascule sur PostgreSQL ; `docs/postgis.md` ajoute la colonne géométrique PostGIS.
- **Photos sur disque** (`backend/uploads/`, ignoré par Git), seule la référence est en base.
- **Détection ≠ gravité** : `ai_confidence` (certitude du modèle) et `severity` (gravité estimée par une personne) sont deux colonnes distinctes ; une détection IA n'a jamais de gravité automatique.
- **Données réelles / démo / validées** : `is_demo` marque les exemples (`scripts/seed_demo.py`, exclus par défaut) ; `status` distingue `unverified` / `verified` / `rejected`.

## Table `reports`

| Champ | Type | Remarque |
|---|---|---|
| id | int | clé primaire |
| latitude, longitude | float | WGS84 |
| damage_type | texte | voir docs/api.md |
| severity | texte, nul | low / medium / high, estimée |
| status | texte | unverified (défaut) / verified / rejected |
| source | texte | user / ai |
| ai_confidence | float, nul | 0..1, détections IA uniquement |
| detection_box | JSON, nul | boîte x1,y1,x2,y2 en pixels de la photo stockée |
| description, photo_filename | | facultatifs |
| is_demo | bool | exemple de démonstration |
| created_at | datetime UTC | |

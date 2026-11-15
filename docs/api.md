# API REST

Toutes les réponses sont en JSON. Format d'erreur unique :
`{"error": {"code": "validation_error", "message": "...", "details": {"champ": "message"}}}`

| Méthode | Route | Rôle | Codes |
|---|---|---|---|
| GET | /api/health | état du serveur, de la base et de l'IA | 200 |
| GET | /api/reports | liste filtrable et paginée | 200, 400 |
| GET | /api/reports/<id> | détail d'un signalement | 200, 404 `report_not_found` |
| POST | /api/reports | création (JSON, ou multipart avec `photo`) | 201, 400, 415 |
| POST | /api/detections | analyse IA d'une image (multipart `image`) | 200, 400, 415, 503 `model_unavailable` |
| GET | /api/statistics | compteurs par type, gravité, statut, source | 200, 400 |
| GET | /api/uploads/<fichier> | photo enregistrée | 200, 404 |

## GET /api/reports

Paramètres : `damage_type`, `severity` (`low`, `medium`, `high`, ou `unknown` = non évaluée), `status`, `source`,
`bbox=sud,ouest,nord,est`, `include_demo=true`, `limit` (1..500, défaut 100), `offset`.
Les **exemples de démonstration sont exclus par défaut**. Réponse : `{"total", "limit", "offset", "items": [...]}`.

## POST /api/reports

Champs : `latitude`, `longitude`, `damage_type` (obligatoires) ; `severity`, `description` (≤ 1000 car.) ; `photo` (JPEG/PNG/WebP).
La virgule décimale est acceptée dans les formulaires. Si `REGION_BBOX` est défini, les points hors zone sont refusés.
`source`, `status`, `ai_confidence` et `is_demo` sont **décidés par le serveur** (toujours `user`, `unverified`, null, false) : ils sont ignorés s'ils sont envoyés.
Les photos sont décodées, orientées selon EXIF puis ré-encodées en JPEG : les métadonnées EXIF (dont un éventuel GPS caché) sont supprimées.

```
curl -X POST http://localhost:5000/api/reports -H "Content-Type: application/json" ^
  -d "{\"latitude\":34.407,\"longitude\":-2.897,\"damage_type\":\"pothole\"}"
```

## POST /api/detections

Multipart : `image` (obligatoire), `conf` (0..1, facultatif). Avec `save=true` + `latitude` + `longitude`, chaque détection est enregistrée
comme signalement `source=ai`, `status=unverified`, `ai_confidence=<score>`, **sans gravité**, avec `detection_box`.
Réponse : `image`, `model`, `detections[]` (`class_name`, `damage_type`, `confidence`, `box{x1,y1,x2,y2}`), `saved_reports[]`, `notice`.
Les coordonnées des boîtes se rapportent à l'image stockée (redimensionnée à 1920 px maximum). Sans poids ou sans dépendances IA : `503 model_unavailable`.

## Valeurs autorisées

- `damage_type` : `pothole`, `longitudinal_crack`, `transverse_crack`, `alligator_crack`, `other`
- `severity` : `low`, `medium`, `high` (gravité **estimée** par une personne)
- `status` : `unverified`, `verified`, `rejected` — changement via `flask --app run set-status <id> <statut>` (pas d'API d'administration pour l'instant)
- `source` : `user`, `ai`

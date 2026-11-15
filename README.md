<img width="615" height="409" alt="image" src="https://github.com/user-attachments/assets/3f95e6a4-634b-42bd-9929-8f46e9043ba1" />


# SmoothRoad Oriental

**Signalement, détection et cartographie des dégradations routières dans la région de l'Oriental (Maroc).**

Un utilisateur photographie une dégradation (nid-de-poule, fissure, faïençage), l'application récupère sa position GPS et envoie le signalement à un serveur. Les signalements s'affichent sur une carte Google Maps, avec leur type, leur gravité estimée et leur statut de vérification. Un module d'intelligence artificielle (YOLOv8) peut analyser les photos pour suggérer le type de dégradation.

La zone de départ est **Taourirt** et ses environs, avec une extension prévue vers Oujda, Guercif et les douars.

> **Projet reconstruit.** SmoothRoad Oriental est une **nouvelle implémentation** d'un projet réalisé lors d'un stage (juillet–septembre 2025, Ministère de l'Équipement, du Transport, de la Logistique et de l'Eau) dont le code a été perdu. Rien de l'ancien projet n'a été récupéré.

---

## Sommaire

1. [Technologies utilisées](#technologies-utilisées)
2. [Fonctionnalités](#fonctionnalités)
3. [Architecture](#architecture)
4. [Structure du dépôt](#structure-du-dépôt)
5. [Installation sous Linux](#installation-sous-linux)
6. [Démarrage](#démarrage)
7. [Application mobile](#application-mobile)
8. [Configuration (.env)](#configuration-env)
9. [API REST](#api-rest)
10. [Module IA](#module-ia)
11. [Tests](#tests)
12. [Données réelles, démo et validées](#données-réelles-démo-et-validées)
13. [Sources de données et licences](#sources-de-données-et-licences)
14. [Dépannage](#dépannage)
15. [Limites connues](#limites-connues)

---

## Technologies utilisées

| Domaine | Technologies |
|---|---|
| **Application mobile** | Flutter, Dart, `google_maps_flutter`, `geolocator` (GPS), `image_picker` (appareil photo), `http`, `intl` (interface en français) |
| **Backend** | Python 3.10+, Flask, Flask-SQLAlchemy / SQLAlchemy 2, Flask-Migrate (Alembic), Pillow (traitement des photos), python-dotenv |
| **Base de données** | SQLite par défaut ; PostgreSQL + PostGIS en option ([docs/postgis.md](docs/postgis.md)) |
| **Intelligence artificielle** | PyTorch, YOLOv8 (Ultralytics), OpenCV, NumPy |
| **Tests** | pytest (backend et module IA) |
| **Cartographie** | Google Maps SDK for Android ; routes OpenStreetMap (ODbL) |
| **Outillage** | Bash (`install.sh`, `start.sh`), scripts Windows équivalents (`install.bat`, `start.bat`) |

## Fonctionnalités

**Application mobile (Flutter, en français)**
- Écran d'accueil, état de la connexion au serveur.
- Carte Google Maps centrée sur Taourirt, marqueurs colorés selon la gravité estimée.
- Formulaire de signalement : photo (appareil ou galerie), position GPS **avec consentement explicite**, type, gravité estimée, description.
- Analyse IA optionnelle de la photo (suggestion de type, à vérifier par l'utilisateur).
- Écran de détail : photo, coordonnées, date, statut, source.
- Filtres par type, gravité, statut, et affichage optionnel des exemples de démonstration.

**Backend (Flask)**
- API REST JSON documentée, validation stricte des entrées, erreurs au format uniforme.
- Photos contrôlées (contenu réel de l'image vérifié), orientées, ré-encodées en JPEG : **les métadonnées EXIF, dont un GPS caché, sont supprimées**.
- Migrations de base de données, configuration par variables d'environnement.
- Commande pour changer le statut de vérification d'un signalement.

**Module IA**
- Paquet Python **isolé** du backend (PyTorch est lourd) : le backend fonctionne sans lui.
- Détecteur YOLOv8 configurable (poids de votre choix), boîtes, classes et scores de confiance.
- Conversion du jeu de données RDD2022 (Pascal VOC → YOLO), entraînement, évaluation, test sur une image.

## Architecture

```
┌────────────────────┐  HTTP / JSON   ┌───────────────────┐   SQLAlchemy   ┌───────────────────────┐
│ Application Flutter│ ─────────────▶ │  API Flask (/api) │ ─────────────▶ │ SQLite / PostgreSQL   │
│ photo + GPS + carte│ ◀───────────── │                   │                │ (+ PostGIS en option) │
└────────────────────┘                └─────────┬─────────┘                └───────────────────────┘
                                                │ chargé à la demande
                                                ▼
                                   ┌──────────────────────────┐
                                   │ ai/ smoothroad_ai        │
                                   │ YOLOv8 · PyTorch · OpenCV│
                                   └──────────────────────────┘
```

Choix principaux (détails dans [docs/architecture.md](docs/architecture.md)) :
- La **confiance du modèle** (`ai_confidence`) et la **gravité** (`severity`) sont deux champs distincts : une détection IA n'a jamais de gravité automatique.
- Le statut d'un signalement est toujours `unverified` à la création ; seul un humain le passe à `verified`.
- Les clés et secrets restent dans `.env` ou dans des fichiers locaux ignorés par Git.

## Structure du dépôt

```
smoothroad-oriental/
├── install.sh / start.sh        Installation et démarrage (Linux)
├── install.bat / start.bat      Équivalents Windows
├── .env.example                 Modèle de configuration
├── backend/                     API Flask
│   ├── app/                     routes, modèles, validation, images, service IA
│   ├── migrations/              migrations Alembic
│   └── tests/                   tests pytest
├── ai/                          module IA isolé
│   ├── smoothroad_ai/           détecteur, conversion RDD2022, entraînement, évaluation
│   ├── weights/                 poids du modèle (non versionnés)
│   └── tests/
├── mobile/                      application Flutter (lib/ + pubspec.yaml)
├── data/                        raw/ processed/ annotations/ (non versionnés)
├── docs/                        architecture, API, entraînement IA, données, Google Maps, PostGIS
└── scripts/                     seed_demo.py, fetch_osm_roads.py, configure_android.py
```

## Installation sous Linux

Testé sur Debian 12. Prérequis pour le serveur :

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip unzip
```

Puis, depuis le dossier du projet :

```bash
unzip smoothroad-oriental.zip
cd smoothroad-oriental
./install.sh
```

`install.sh` :
1. vérifie Python 3.10+ et l'espace disque ;
2. crée `.env` à partir de `.env.example` ;
3. crée l'environnement virtuel `backend/.venv` et installe les dépendances ;
4. propose d'installer le module IA (PyTorch, ~2 Go) — options `--ia` ou `--sans-ia` pour éviter la question ;
5. crée la base de données (migrations) ;
6. lance les tests du backend et du module IA ;
7. si Flutter est installé, prépare le projet Android.

## Démarrage

```bash
./start.sh               # serveur backend (http://localhost:5000)
```

Dans un deuxième terminal, vérifiez que le serveur répond :

```bash
curl http://localhost:5000/api/health
```

Créer et lister des signalements :

```bash
curl -X POST http://localhost:5000/api/reports -H "Content-Type: application/json" \
  -d '{"latitude":34.407,"longitude":-2.897,"damage_type":"pothole","severity":"medium"}'
curl http://localhost:5000/api/reports
curl http://localhost:5000/api/statistics
```

Ajouter des **exemples de démonstration** (positions générées, marqués `is_demo`) :

```bash
backend/.venv/bin/python scripts/seed_demo.py            # ajoute
backend/.venv/bin/python scripts/seed_demo.py --clear    # supprime uniquement les exemples
curl "http://localhost:5000/api/reports?include_demo=true"
```

Marquer un signalement comme vérifié (pas encore d'API d'administration) :

```bash
cd backend && FLASK_APP=run.py .venv/bin/python -m flask set-status 1 verified
```

## Application mobile

L'application s'exécute sur un **émulateur Android** ou un **téléphone branché en USB**. Le plugin Google Maps ne fonctionne pas sur le bureau Linux.

### 1. Installer Flutter et le SDK Android
- Flutter : https://docs.flutter.dev/get-started/install/linux (vérifiez avec `flutter doctor`).
- SDK Android : Android Studio, ou seulement les *command-line tools* (plus léger) puis `sdkmanager --licenses` et `sdkmanager "platform-tools" "platforms;android-36" "build-tools;36.0.0"`.
- Prévoyez **15 à 20 Go libres** (Flutter, SDK, caches Gradle, émulateur éventuel). Voir [Dépannage](#dépannage) si votre disque est petit.

### 2. Clé Google Maps
Sans clé valide, la carte reste grise. Procédure complète dans [docs/google-maps.md](docs/google-maps.md) : activer *Maps SDK for Android*, créer et **restreindre** la clé, puis la mettre dans `.env` :

```
GOOGLE_MAPS_API_KEY=votre_cle
```

### 3. Préparer et lancer
```bash
./install.sh             # prépare mobile/android et injecte la clé (fichier local, non versionné)
./start.sh               # terminal 1 : serveur
./start.sh mobile        # terminal 2 : application
```

Vérifiez que l'appareil est vu : `flutter devices`.

| Cas | `API_BASE_URL` dans `.env` |
|---|---|
| Émulateur Android | `http://10.0.2.2:5000` (défaut) |
| Téléphone réel (même Wi-Fi que le PC) | `http://<IP-du-PC>:5000`, par exemple `http://192.168.1.20:5000` |

Pour un téléphone réel : activez le mode développeur et le débogage USB, puis `sudo apt install android-sdk-platform-tools-common` si `adb devices` ne le voit pas.

Après tout changement de clé : `backend/.venv/bin/python scripts/configure_android.py`.

## Configuration (.env)

| Variable | Rôle | Défaut |
|---|---|---|
| `PORT` | port du serveur | `5000` |
| `DATABASE_URL` | base de données (SQLite si vide) | SQLite locale |
| `MAX_UPLOAD_MB` | taille maximale d'une photo | `10` |
| `REGION_BBOX` | refuse les signalements hors zone : `sud,ouest,nord,est` | désactivé |
| `AI_MODEL_PATH` | poids YOLOv8 (`.pt`) | `ai/weights/best.pt` (absent) |
| `AI_CONFIDENCE` | seuil de confiance des détections | `0.25` |
| `GOOGLE_MAPS_API_KEY` | clé Google Maps (jamais commitée) | vide |
| `API_BASE_URL` | adresse du serveur vue par l'application | `http://10.0.2.2:5000` |

## API REST

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/api/health` | état du serveur, de la base, de l'IA |
| GET | `/api/reports` | liste filtrable (`damage_type`, `severity`, `status`, `source`, `bbox`, `include_demo`, `limit`, `offset`) |
| GET | `/api/reports/<id>` | détail d'un signalement |
| POST | `/api/reports` | création (JSON ou multipart avec `photo`) |
| POST | `/api/detections` | analyse IA d'une image ; avec `save=true`, enregistre les détections comme signalements non vérifiés |
| GET | `/api/statistics` | compteurs par type, gravité, statut, source |
| GET | `/api/uploads/<fichier>` | photo enregistrée |

Format d'erreur unique : `{"error": {"code": "...", "message": "...", "details": {...}}}`. Schémas, codes HTTP et exemples : [docs/api.md](docs/api.md).

## Module IA

**Aucun poids de modèle n'est fourni.** Un modèle YOLOv8 préentraîné générique ne détecte pas correctement les dégradations routières. Sans `ai/weights/best.pt`, `POST /api/detections` répond `503 model_unavailable`, et le reste de l'application fonctionne normalement.

Classes (jeu RDD2022) : D00 fissure longitudinale, D10 fissure transversale, D20 faïençage, D40 nid-de-poule. RDD2022 couvre le Japon, l'Inde, la Tchéquie, la Norvège, les États-Unis et la Chine, **pas le Maroc** : pour de bons résultats sur les routes de l'Oriental, affinez le modèle avec des images locales prises avec autorisation et annotées.

```bash
./install.sh --ia
cd ai
../backend/.venv/bin/python -m smoothroad_ai.convert_rdd2022 --src ../data/raw/RDD2022 --out ../data/processed/rdd2022_yolo
../backend/.venv/bin/python -m smoothroad_ai.train --data ../data/processed/rdd2022_yolo/data.yaml --epochs 50   # GPU conseillé (Colab)
../backend/.venv/bin/python -m smoothroad_ai.evaluate --weights weights/best.pt --data ../data/processed/rdd2022_yolo/data.yaml
../backend/.venv/bin/python -m smoothroad_ai.cli photo.jpg --weights weights/best.pt --out resultat.jpg
```

Processus complet : [docs/ai-training.md](docs/ai-training.md). N'annoncez que les métriques que vous avez réellement obtenues.

## Tests

```bash
cd backend && .venv/bin/python -m pytest -q       # API, validation, photos, détections, migrations
cd ../ai   && ../backend/.venv/bin/python -m pytest -q   # classes, détecteur, conversion RDD2022
```

Résultat attendu à la livraison : 31 tests backend et 11 tests IA réussis (vérifié sur une installation Debian 12). L'application Flutter n'a pas de tests automatisés.

## Données réelles, démo et validées

Le projet distingue trois niveaux, visibles dans la base et dans l'application :

| Niveau | Marqueur | Traitement |
|---|---|---|
| **Signalement réel** | `is_demo = false`, `status = unverified` | affiché, en attente de vérification |
| **Signalement vérifié** | `status = verified` | confirmé par une personne |
| **Exemple de démonstration** | `is_demo = true` | exclu par défaut de l'API, étiqueté « Exemple » dans l'application ; positions générées, **aucune dégradation réelle** |

Une détection IA enregistrée est toujours `source = ai`, `status = unverified`, sans gravité.

## Sources de données et licences

- **Routes** : OpenStreetMap via Geofabrik, licence **ODbL** — © contributeurs OpenStreetMap. Les routes OSM décrivent le réseau, **pas l'état de la chaussée** : ne jamais les présenter comme dégradées. Voir [docs/data-sources.md](docs/data-sources.md).
- **Images de dégradations** : RDD2022 (https://figshare.com/articles/dataset/RDD2022/21431547), selon ses conditions d'utilisation. Les images marocaines doivent être collectées avec autorisation.
- **Google Maps** : ne pas extraire d'images de Google Maps pour constituer un jeu de données.
- **Code** : ajoutez un fichier `LICENSE` selon votre choix avant publication.

## Dépannage

| Symptôme | Cause et solution |
|---|---|
| `No space left on device` pendant l'installation de Flutter ou d'Android | Disque système trop petit. Libérez de la place (`sudo apt clean`, `rm -rf ~/.cache/*`) ou installez Flutter, le SDK et les caches sur une autre partition ext4 (`export TMPDIR`, `PUB_CACHE`, `GRADLE_USER_HOME`, `ANDROID_HOME` vers ce disque). Sur une partition NTFS, créez un fichier-disque ext4 monté en loop. |
| `flutter : commande introuvable` | Ajoutez Flutter au `PATH` (`export PATH="$PATH:$HOME/flutter/bin"` dans `~/.bashrc`). Ne lancez pas deux installations (snap et clone) en même temps. |
| `flutter` s'arrête (`Stoppé`) | Un Ctrl+Z a suspendu le téléchargement initial. Tapez `kill %1` puis relancez et laissez finir. |
| `intl ^0.20.3 is required` | `sed -i 's/intl: \^0.19.0/intl: ^0.20.3/' mobile/pubspec.yaml` (déjà corrigé dans cette version). |
| `Android sdkmanager not found` | Les *cmdline-tools* ne sont pas installés : voir [Application mobile](#application-mobile). |
| `GET / 404` dans le journal du serveur | Normal : l'API n'a pas de page d'accueil. Utilisez `/api/health`. |
| Carte grise | Clé Google Maps absente, mal restreinte, *Maps SDK for Android* non activé, ou facturation manquante. |
| « Serveur injoignable » dans l'application | Mauvais `API_BASE_URL`, serveur arrêté, téléphone sur un autre réseau, ou pare-feu bloquant le port 5000. |
| `503 model_unavailable` | Aucun poids dans `ai/weights/best.pt` : comportement normal tant que vous n'avez pas entraîné de modèle. |
| Le disque monté en loop a disparu après redémarrage | `sudo mount -o loop <chemin>/devdisk.img /mnt/dev` (le volume NTFS doit être monté d'abord). |

## Limites connues

- Application Flutter écrite et alignée sur l'API, mais **non testée automatiquement** ; des ajustements peuvent être nécessaires selon la version de Flutter et d'Android.
- Pas d'authentification ni d'interface d'administration : la vérification d'un signalement se fait en ligne de commande.
- Pas de modèle IA fourni ; la qualité de la détection dépend entièrement de l'entraînement que vous réalisez.
- PostgreSQL/PostGIS : procédure documentée, non testée dans cette version.
- Android uniquement (le projet iOS n'est pas généré).

# Module IA : données, entraînement, évaluation

Aucun poids n'est fourni. Un modèle YOLOv8 préentraîné générique (COCO) **ne détecte pas** les dégradations routières : il faut entraîner ou affiner un modèle, puis évaluer ses résultats.

## 1. Données

- **RDD2022** (https://figshare.com/articles/dataset/RDD2022/21431547) : Japon, Inde, Tchéquie, Norvège, États-Unis, Chine — **pas le Maroc**. Classes retenues : D00 fissure longitudinale, D10 fissure transversale, D20 faïençage, D40 nid-de-poule.
- **Images marocaines** : à collecter avec autorisation et à annoter vous-même (CVAT, Roboflow) dans `data/annotations/`. Ne téléchargez pas massivement d'images Google Maps.

## 2. Conversion VOC → YOLO

```
cd ai
..\backend\.venv\Scripts\python -m smoothroad_ai.convert_rdd2022 --src ..\data\raw\RDD2022 --out ..\data\processed\rdd2022_yolo
```
Écrit `images/`, `labels/`, `data.yaml` et `conversion_summary.json` (classes ignorées, boîtes invalides). L'ordre des classes (`classes.py`) est l'indice YOLO : ne le changez pas après entraînement.

## 3. Entraînement (GPU conseillé, par exemple Google Colab)

```
python -m smoothroad_ai.train --data ..\data\processed\rdd2022_yolo\data.yaml --epochs 50
```
Copiez `runs/smoothroad/exp/weights/best.pt` vers `ai/weights/best.pt` (ignoré par Git).

## 4. Évaluation

```
python -m smoothroad_ai.evaluate --weights weights\best.pt --data ..\data\processed\rdd2022_yolo\data.yaml
```
Écrit `metrics.json` (précision, rappel, mAP50, mAP50-95 par classe). N'annoncez que les chiffres que vous avez obtenus, avec le jeu d'évaluation utilisé. Un modèle entraîné sur d'autres pays sera moins fiable au Maroc : affinez-le avec des images locales annotées.

## 5. Tester sur une image avant le mobile

```
python -m smoothroad_ai.cli photo.jpg --weights weights\best.pt --out resultat.jpg
```
Puis avec `AI_MODEL_PATH` dans `.env`, relancez `start.bat` : `POST /api/detections` fonctionne et l'application propose « Analyser avec l'IA ».

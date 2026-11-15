"""Télécharge le réseau routier OpenStreetMap d'une zone (API Overpass) en GeoJSON.

    python scripts/fetch_osm_roads.py                      # zone de Taourirt par défaut
    python scripts/fetch_osm_roads.py --bbox 34.30,-3.05,34.50,-2.75 --out data/processed/roads.geojson

Pour de grandes zones (toute la région de l'Oriental), préférez l'extraction depuis
Geofabrik (voir docs/data-sources.md) : l'API Overpass est faite pour de petites requêtes.

IMPORTANT : ces routes viennent d'OpenStreetMap, ce sont des LIGNES de réseau. Elles ne
contiennent aucune information sur l'état de dégradation de la chaussée.
Licence ODbL : © contributeurs OpenStreetMap — https://www.openstreetmap.org/copyright
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
DEFAULT_BBOX = (34.30, -3.05, 34.50, -2.75)  # sud, ouest, nord, est (autour de Taourirt)
HIGHWAYS = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|track"
ATTRIBUTION = "© contributeurs OpenStreetMap, licence ODbL (https://www.openstreetmap.org/copyright)"


def build_query(bbox) -> str:
    south, west, north, east = bbox
    return (
        "[out:json][timeout:90];"
        f'way["highway"~"^({HIGHWAYS})$"]({south},{west},{north},{east});'
        "out geom tags;"
    )


def overpass_to_geojson(data: dict, bbox, fetched_at: str | None = None) -> dict:
    """Convertit la réponse Overpass (`out geom`) en FeatureCollection GeoJSON de LineString."""
    features = []
    for element in data.get("elements", []):
        if element.get("type") != "way" or not element.get("geometry"):
            continue
        coords = [[pt["lon"], pt["lat"]] for pt in element["geometry"]]
        if len(coords) < 2:
            continue
        tags = element.get("tags", {})
        features.append(
            {
                "type": "Feature",
                "id": f"way/{element['id']}",
                "geometry": {"type": "LineString", "coordinates": coords},
                "properties": {
                    "osm_id": element["id"],
                    "highway": tags.get("highway"),
                    "name": tags.get("name"),
                    "ref": tags.get("ref"),
                    "surface": tags.get("surface"),
                },
            }
        )
    return {
        "type": "FeatureCollection",
        "metadata": {
            "source": "OpenStreetMap via Overpass API",
            "attribution": ATTRIBUTION,
            "bbox_south_west_north_east": list(bbox),
            "fetched_at": fetched_at or datetime.now(timezone.utc).isoformat(),
            "note": "Réseau routier uniquement : aucune information sur l'état de la chaussée.",
        },
        "features": features,
    }


def fetch(bbox) -> dict:
    body = urllib.parse.urlencode({"data": build_query(bbox)}).encode()
    request = urllib.request.Request(OVERPASS_URL, data=body, headers={"User-Agent": "smoothroad-oriental/0.1"})
    with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310 - URL fixe https
        return json.load(response)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--bbox", default=",".join(map(str, DEFAULT_BBOX)), help="sud,ouest,nord,est")
    parser.add_argument("--out", type=Path, default=Path("data/processed/roads_taourirt.geojson"))
    args = parser.parse_args()
    try:
        bbox = tuple(float(v) for v in args.bbox.split(","))
        if len(bbox) != 4:
            raise ValueError
    except ValueError:
        print("--bbox invalide : attendu sud,ouest,nord,est", file=sys.stderr)
        return 2
    geojson = overpass_to_geojson(fetch(bbox), bbox)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(geojson, ensure_ascii=False))
    print(f"{len(geojson['features'])} tronçons écrits dans {args.out}")
    print(ATTRIBUTION)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

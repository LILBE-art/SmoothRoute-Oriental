"""Test de la conversion Overpass -> GeoJSON (données d'exemple au format Overpass, sans réseau)."""
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "fetch_osm_roads.py"


def _load():
    spec = importlib.util.spec_from_file_location("fetch_osm_roads", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_overpass_to_geojson():
    module = _load()
    overpass = {
        "elements": [
            {
                "type": "way",
                "id": 42,
                "tags": {"highway": "primary", "name": "Route de test", "ref": "N6"},
                "geometry": [{"lat": 34.40, "lon": -2.90}, {"lat": 34.41, "lon": -2.89}],
            },
            {"type": "way", "id": 43, "tags": {"highway": "track"}, "geometry": [{"lat": 34.4, "lon": -2.9}]},
            {"type": "node", "id": 1},
        ]
    }
    geojson = module.overpass_to_geojson(overpass, (34.3, -3.05, 34.5, -2.75), fetched_at="2026-01-01T00:00:00Z")
    assert len(geojson["features"]) == 1  # way à un seul point et node ignorés
    feature = geojson["features"][0]
    assert feature["geometry"]["coordinates"] == [[-2.9, 34.4], [-2.89, 34.41]]  # lon, lat
    assert feature["properties"]["highway"] == "primary"
    assert "ODbL" in geojson["metadata"]["attribution"]
    assert "état de la chaussée" in geojson["metadata"]["note"]

"""Prépare mobile/android après `flutter create` : permissions + clé Google Maps.

La clé est lue dans .env (GOOGLE_MAPS_API_KEY) et écrite UNIQUEMENT dans
mobile/android/app/src/main/AndroidManifest.xml, dossier ignoré par Git.
Relancer le script après avoir changé la clé.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "mobile" / "android" / "app" / "src" / "main" / "AndroidManifest.xml"

PERMISSIONS = [
    "android.permission.INTERNET",
    "android.permission.ACCESS_FINE_LOCATION",
    "android.permission.ACCESS_COARSE_LOCATION",
    "android.permission.CAMERA",
]


def read_env_key(name: str) -> str:
    env = ROOT / ".env"
    if not env.is_file():
        return ""
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith(f"{name}="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def main() -> int:
    if not MANIFEST.is_file():
        print(f"AndroidManifest introuvable ({MANIFEST}). Lancez d'abord `flutter create` dans mobile/.")
        return 1

    text = MANIFEST.read_text(encoding="utf-8")

    for perm in PERMISSIONS:
        if perm not in text:
            text = text.replace("<application", f'<uses-permission android:name="{perm}"/>\n    <application', 1)

    # HTTP en clair autorisé pour le développement (backend local en http://)
    if "usesCleartextTraffic" not in text:
        text = text.replace("<application", '<application android:usesCleartextTraffic="true"', 1)

    key = read_env_key("GOOGLE_MAPS_API_KEY")
    text = re.sub(r'\s*<meta-data android:name="com\.google\.android\.geo\.API_KEY"[^>]*/>', "", text)
    if key:
        meta = f'<meta-data android:name="com.google.android.geo.API_KEY" android:value="{key}"/>'
        text = text.replace("</application>", f"    {meta}\n    </application>", 1)
        print("Clé Google Maps injectée dans AndroidManifest.xml (fichier local, non versionné).")
    else:
        print("ATTENTION : GOOGLE_MAPS_API_KEY est vide dans .env -> la carte restera grise.")
        print("Voir docs/google-maps.md, puis relancez : python scripts\\configure_android.py")

    MANIFEST.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

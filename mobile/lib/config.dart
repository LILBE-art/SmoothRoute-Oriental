import 'package:google_maps_flutter/google_maps_flutter.dart';

class AppConfig {
  /// Adresse du backend. 10.0.2.2 = le PC hôte vu depuis l'émulateur Android.
  /// Téléphone réel : lancer avec --dart-define=API_BASE_URL=http://<IP-du-PC>:5000
  /// (start.bat mobile le fait à partir du fichier .env).
  static const String apiBaseUrl =
      String.fromEnvironment('API_BASE_URL', defaultValue: 'http://10.0.2.2:5000');

  /// Centre initial de la carte : Taourirt (coordonnées approximatives).
  static const LatLng initialCenter = LatLng(34.4056, -2.8933);
  static const double initialZoom = 11.5;
}

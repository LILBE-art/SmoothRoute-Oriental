import 'package:flutter/material.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';

ThemeData buildTheme() {
  return ThemeData(
    useMaterial3: true,
    colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF1F6F5C)),
    appBarTheme: const AppBarTheme(centerTitle: false),
  );
}

/// Couleur associée à la gravité estimée (pas au score de l'IA).
Color severityColor(String? severity) {
  switch (severity) {
    case 'high':
      return Colors.red.shade700;
    case 'medium':
      return Colors.orange.shade700;
    case 'low':
      return Colors.green.shade600;
    default:
      return Colors.blueGrey;
  }
}

/// Teinte du marqueur Google Maps. Les exemples de démonstration sont violets.
double markerHue({required String? severity, required bool isDemo}) {
  if (isDemo) return BitmapDescriptor.hueViolet;
  switch (severity) {
    case 'high':
      return BitmapDescriptor.hueRed;
    case 'medium':
      return BitmapDescriptor.hueOrange;
    case 'low':
      return BitmapDescriptor.hueGreen;
    default:
      return BitmapDescriptor.hueAzure;
  }
}

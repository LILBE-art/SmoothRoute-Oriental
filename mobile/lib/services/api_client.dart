import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../models/report.dart';

class ApiException implements Exception {
  ApiException(this.message);
  final String message;

  @override
  String toString() => message;
}

class ApiClient {
  ApiClient(this.baseUrl, {http.Client? client}) : _http = client ?? http.Client();

  final String baseUrl;
  final http.Client _http;

  static const _timeout = Duration(seconds: 20);

  Uri _uri(String path, [Map<String, String>? query]) =>
      Uri.parse('$baseUrl$path').replace(queryParameters: query == null || query.isEmpty ? null : query);

  Future<bool> health() async {
    try {
      final res = await _http.get(_uri('/api/health')).timeout(const Duration(seconds: 6));
      return res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  Future<List<Report>> fetchReports([ReportFilters filters = const ReportFilters()]) async {
    final res = await _send(() => _http.get(_uri('/api/reports', {...filters.toQuery(), 'limit': '1000'})));
    final body = jsonDecode(res.body) as Map<String, dynamic>;
    return (body['items'] as List).map((e) => Report.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<Report> createReport({
    required double latitude,
    required double longitude,
    required String damageType,
    String? severity,
    String? description,
    File? photo,
  }) async {
    final request = http.MultipartRequest('POST', _uri('/api/reports'))
      ..fields['latitude'] = latitude.toString()
      ..fields['longitude'] = longitude.toString()
      ..fields['damage_type'] = damageType
      ..fields['source'] = 'user';
    if (severity != null) request.fields['severity'] = severity;
    if (description != null && description.trim().isNotEmpty) request.fields['description'] = description.trim();
    if (photo != null) request.files.add(await http.MultipartFile.fromPath('photo', photo.path));

    final res = await _send(() async => http.Response.fromStream(await _http.send(request)));
    return Report.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
  }

  /// Analyse IA d'une photo. Ne crée aucun signalement : c'est une suggestion.
  Future<List<Detection>> detect(File image) async {
    final request = http.MultipartRequest('POST', _uri('/api/detections'))
      ..files.add(await http.MultipartFile.fromPath('image', image.path));
    final res = await _send(() async => http.Response.fromStream(await _http.send(request)));
    final body = jsonDecode(res.body) as Map<String, dynamic>;
    return (body['detections'] as List).map((e) => Detection.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<http.Response> _send(Future<http.Response> Function() call) async {
    try {
      final res = await call().timeout(_timeout);
      if (res.statusCode >= 200 && res.statusCode < 300) return res;
      throw ApiException(_errorMessage(res));
    } on ApiException {
      rethrow;
    } on TimeoutException {
      throw ApiException('Le serveur ne répond pas (délai dépassé). Vérifiez $baseUrl.');
    } on SocketException {
      throw ApiException('Impossible de joindre le serveur ($baseUrl). Le backend est-il démarré ?');
    } on http.ClientException {
      throw ApiException('Impossible de joindre le serveur ($baseUrl). Le backend est-il démarré ?');
    } on FormatException {
      throw ApiException('Réponse inattendue du serveur.');
    }
  }

  String _errorMessage(http.Response res) {
    try {
      final error = (jsonDecode(res.body) as Map<String, dynamic>)['error'] as Map<String, dynamic>;
      final details = error['details'];
      final extra = details is Map ? ' ${details.values.join(' ')}' : '';
      return '${error['message']}$extra';
    } catch (_) {
      return 'Erreur serveur (${res.statusCode}).';
    }
  }
}

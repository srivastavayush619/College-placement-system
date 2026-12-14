import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'config.dart';

class ApiException implements Exception {
  final int statusCode;
  final String message;

  ApiException(this.statusCode, this.message);

  @override
  String toString() => message;
}

class ApiClient {
  static const _accessKey = 'fhire_access_token';
  static const _refreshKey = 'fhire_refresh_token';

  Future<String?> get accessToken async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_accessKey);
  }

  Future<String?> get refreshToken async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_refreshKey);
  }

  Future<void> saveTokens(String access, String refresh) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_accessKey, access);
    await prefs.setString(_refreshKey, refresh);
  }

  Future<void> clearTokens() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_accessKey);
    await prefs.remove(_refreshKey);
  }

  Uri _buildUri(String path, [Map<String, String>? query]) {
    final base = AppConfig.currentBaseUrl;
    final uri = Uri.parse('$base$path');
    if (query != null && query.isNotEmpty) {
      final filtered = Map<String, String>.fromEntries(
        query.entries.where((e) => e.value.trim().isNotEmpty),
      );
      return uri.replace(queryParameters: filtered.isEmpty ? null : filtered);
    }
    return uri;
  }

  Future<Map<String, String>> _headers({bool auth = true, bool jsonBody = true}) async {
    final headers = <String, String>{};
    if (jsonBody) {
      headers['Content-Type'] = 'application/json';
    }
    if (auth) {
      final token = await accessToken;
      if (token != null && token.isNotEmpty) {
        headers['Authorization'] = 'Bearer $token';
      }
    }
    return headers;
  }

  Future<bool> _tryRefreshToken() async {
    final refresh = await refreshToken;
    if (refresh == null || refresh.isEmpty) return false;
    final res = await http.post(
      _buildUri('/api/v1/auth/refresh/'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'refresh': refresh}),
    );
    if (res.statusCode == 200) {
      final data = jsonDecode(res.body) as Map<String, dynamic>;
      await saveTokens(
        data['access'] as String,
        (data['refresh'] as String?) ?? refresh,
      );
      return true;
    }
    await clearTokens();
    return false;
  }

  String _extractError(http.Response res) {
    try {
      final decoded = jsonDecode(res.body);
      if (decoded is Map<String, dynamic>) {
        if (decoded.containsKey('detail')) return decoded['detail'].toString();
        return decoded.entries
            .map((e) => '${e.key}: ${e.value is List ? (e.value as List).join(", ") : e.value}')
            .join('\n');
      }
    } catch (_) {}
    return 'Request failed (${res.statusCode})';
  }

  dynamic _decodeResponse(http.Response res) {
    if (res.statusCode >= 200 && res.statusCode < 300) {
      if (res.body.isEmpty) return null;
      return jsonDecode(res.body);
    }
    throw ApiException(res.statusCode, _extractError(res));
  }

  Future<dynamic> get(String path, {Map<String, String>? query, bool auth = true}) async {
    var res = await http.get(_buildUri(path, query), headers: await _headers(auth: auth, jsonBody: false));
    if (auth && res.statusCode == 401 && await _tryRefreshToken()) {
      res = await http.get(_buildUri(path, query), headers: await _headers(auth: true, jsonBody: false));
    }
    return _decodeResponse(res);
  }

  Future<dynamic> post(String path, {Map<String, dynamic>? body, bool auth = true}) async {
    var res = await http.post(
      _buildUri(path),
      headers: await _headers(auth: auth),
      body: body != null ? jsonEncode(body) : null,
    );
    if (auth && res.statusCode == 401 && await _tryRefreshToken()) {
      res = await http.post(
        _buildUri(path),
        headers: await _headers(auth: true),
        body: body != null ? jsonEncode(body) : null,
      );
    }
    return _decodeResponse(res);
  }

  Future<dynamic> patch(String path, {Map<String, dynamic>? body}) async {
    var res = await http.patch(
      _buildUri(path),
      headers: await _headers(auth: true),
      body: body != null ? jsonEncode(body) : null,
    );
    if (res.statusCode == 401 && await _tryRefreshToken()) {
      res = await http.patch(
        _buildUri(path),
        headers: await _headers(auth: true),
        body: body != null ? jsonEncode(body) : null,
      );
    }
    return _decodeResponse(res);
  }

  Future<void> delete(String path) async {
    var res = await http.delete(_buildUri(path), headers: await _headers(auth: true, jsonBody: false));
    if (res.statusCode == 401 && await _tryRefreshToken()) {
      res = await http.delete(_buildUri(path), headers: await _headers(auth: true, jsonBody: false));
    }
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw ApiException(res.statusCode, _extractError(res));
    }
  }

  Future<dynamic> multipart(
    String method,
    String path, {
    required Map<String, String> fields,
    File? file,
    String fileField = 'offer_letter',
    bool auth = true,
  }) async {
    Future<http.StreamedResponse> send() async {
      final req = http.MultipartRequest(method, _buildUri(path));
      if (auth) {
        final token = await accessToken;
        if (token != null && token.isNotEmpty) {
          req.headers['Authorization'] = 'Bearer $token';
        }
      }
      req.fields.addAll(fields);
      if (file != null) {
        req.files.add(await http.MultipartFile.fromPath(fileField, file.path));
      }
      return req.send();
    }

    var streamed = await send();
    if (auth && streamed.statusCode == 401 && await _tryRefreshToken()) {
      streamed = await send();
    }
    final res = await http.Response.fromStream(streamed);
    return _decodeResponse(res);
  }

  Future<File> downloadAuthenticatedFile(String urlOrPath, String fallbackName) async {
    final uri = urlOrPath.startsWith('http') ? Uri.parse(urlOrPath) : _buildUri(urlOrPath);
    var res = await http.get(uri, headers: await _headers(auth: true, jsonBody: false));
    if (res.statusCode == 401 && await _tryRefreshToken()) {
      res = await http.get(uri, headers: await _headers(auth: true, jsonBody: false));
    }
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw ApiException(res.statusCode, _extractError(res));
    }
    final dir = await getTemporaryDirectory();
    final safeName = fallbackName.replaceAll(RegExp(r'[^a-zA-Z0-9._-]'), '_');
    final outFile = File('${dir.path}/$safeName');
    await outFile.writeAsBytes(res.bodyBytes);
    return outFile;
  }
}

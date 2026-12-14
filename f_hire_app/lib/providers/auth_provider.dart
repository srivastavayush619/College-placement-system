import 'dart:io';
import 'package:flutter/material.dart';
import '../core/api_client.dart';

class AuthProvider extends ChangeNotifier {
  final ApiClient api = ApiClient();

  bool _initializing = true;
  bool _loading = false;
  Map<String, dynamic>? _user;
  Map<String, dynamic>? _studentProfile;
  Map<String, dynamic>? _choices;

  bool get initializing => _initializing;
  bool get loading => _loading;
  bool get isAuthenticated => _user != null;
  Map<String, dynamic>? get user => _user;
  Map<String, dynamic>? get studentProfile => _studentProfile;
  Map<String, dynamic>? get choices => _choices;

  String get role => (_user?['role'] as String?) ?? '';
  bool get isStudent => role == 'STUDENT';
  bool get isPlacementAdmin => role == 'PLACEMENT_ADMIN';
  bool get isManagement => role == 'MANAGEMENT';

  Future<void> bootstrap() async {
    _initializing = true;
    notifyListeners();
    try {
      await fetchChoices();
      final token = await api.accessToken;
      if (token != null && token.isNotEmpty) {
        await refreshCurrentUser();
      }
    } catch (_) {
      await api.clearTokens();
      _user = null;
      _studentProfile = null;
    } finally {
      _initializing = false;
      notifyListeners();
    }
  }

  Future<void> fetchChoices() async {
    try {
      final res = await api.get('/api/v1/meta/choices/', auth: false);
      if (res is Map<String, dynamic>) {
        _choices = res;
      }
    } catch (_) {}
  }

  Future<void> refreshCurrentUser() async {
    final data = await api.get('/api/v1/auth/me/');
    if (data is Map<String, dynamic>) {
      _user = data['user'] as Map<String, dynamic>?;
      _studentProfile = data['student_profile'] as Map<String, dynamic>?;
      notifyListeners();
    }
  }

  Future<void> login(String username, String password) async {
    _loading = true;
    notifyListeners();
    try {
      final data = await api.post(
        '/api/v1/auth/login/',
        body: {'username': username.trim(), 'password': password},
        auth: false,
      ) as Map<String, dynamic>;
      await api.saveTokens(data['access'] as String, data['refresh'] as String);
      _user = data['user'] as Map<String, dynamic>?;
      _studentProfile = data['student_profile'] as Map<String, dynamic>?;
      await fetchChoices();
    } finally {
      _loading = false;
      notifyListeners();
    }
  }

  Future<void> registerStudent({
    required Map<String, String> fields,
    File? resumeFile,
  }) async {
    _loading = true;
    notifyListeners();
    try {
      final data = await api.multipart(
        'POST',
        '/api/v1/auth/register/',
        fields: fields,
        file: resumeFile,
        fileField: 'resume',
        auth: false,
      ) as Map<String, dynamic>;
      await api.saveTokens(data['access'] as String, data['refresh'] as String);
      _user = data['user'] as Map<String, dynamic>?;
      _studentProfile = data['student_profile'] as Map<String, dynamic>?;
      await fetchChoices();
    } finally {
      _loading = false;
      notifyListeners();
    }
  }

  Future<void> changePassword(String oldPassword, String newPassword) async {
    await api.post(
      '/api/v1/auth/password-change/',
      body: {'old_password': oldPassword, 'new_password': newPassword},
    );
  }

  Future<void> logout() async {
    await api.clearTokens();
    _user = null;
    _studentProfile = null;
    notifyListeners();
  }
}

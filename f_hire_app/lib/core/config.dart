import 'package:shared_preferences/shared_preferences.dart';

class AppConfig {
  // Default points to Android Emulator localhost alias; configurable in-app on Login screen.
  static const String defaultBaseUrl = 'http://10.0.2.2:8000';
  static const String _baseUrlKey = 'fhire_api_base_url';

  static String currentBaseUrl = defaultBaseUrl;

  static Future<void> load() async {
    final prefs = await SharedPreferences.getInstance();
    currentBaseUrl = prefs.getString(_baseUrlKey) ?? defaultBaseUrl;
  }

  static Future<void> setBaseUrl(String url) async {
    final cleaned = url.trim().replaceAll(RegExp(r'/+$'), '');
    currentBaseUrl = cleaned.isEmpty ? defaultBaseUrl : cleaned;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_baseUrlKey, currentBaseUrl);
  }
}

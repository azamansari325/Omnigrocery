import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Central place for the backend's base URL.
///
/// - Android emulator -> host machine's localhost is reached via 10.0.2.2
/// - iOS simulator     -> localhost works directly
/// - Real device        -> use your computer's LAN IP (e.g. 192.168.x.x)
///   and make sure both devices are on the same network.
class ApiConfig {
  static const String baseUrl = 'http://192.168.100.107:8000';
}

class ApiException implements Exception {
  final String message;
  ApiException(this.message);
  @override
  String toString() => message;
}

/// Thrown specifically on 401 responses (missing/invalid/expired token),
/// so the UI can distinguish "please log in again" from a generic error.
class AuthException implements Exception {
  final String message;
  AuthException(this.message);
  @override
  String toString() => message;
}

class ApiService {
  static const _tokenKey = 'access_token';

  Future<String?> getToken() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_tokenKey);
  }

  Future<void> _saveToken(String token) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, token);
  }

  Future<void> clearToken() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
  }

  Map<String, String> get _jsonHeaders => {'Content-Type': 'application/json'};

  Future<Map<String, String>> _authHeaders() async {
    final token = await getToken();
    return {
      'Content-Type': 'application/json',
      if (token != null) 'Authorization': 'Bearer $token',
    };
  }

  // ---------------------------------------------------------------------
  // AUTH
  // ---------------------------------------------------------------------

  Future<void> register({
    required String name,
    required String email,
    required String password,
  }) async {
    final response = await http.post(
      Uri.parse('${ApiConfig.baseUrl}/auth/register'),
      headers: _jsonHeaders,
      body: jsonEncode({'name': name, 'email': email, 'password': password}),
    );

    if (response.statusCode != 201) {
      throw ApiException(_extractError(response));
    }
  }

  Future<void> login({required String email, required String password}) async {
    // /auth/login uses OAuth2PasswordRequestForm -> form-encoded, not JSON
    final response = await http.post(
      Uri.parse('${ApiConfig.baseUrl}/auth/login'),
      headers: {'Content-Type': 'application/x-www-form-urlencoded'},
      body: {'username': email, 'password': password},
    );

    if (response.statusCode != 200) {
      throw ApiException(_extractError(response));
    }

    final data = jsonDecode(response.body);
    await _saveToken(data['access_token']);
  }

  // ---------------------------------------------------------------------
  // INVENTORY
  // ---------------------------------------------------------------------

  Future<List<dynamic>> getInventory({
    String? storageStatus,
    bool? isConsumed,
    int? expiringWithinDays,
  }) async {
    final query = <String, String>{};
    if (storageStatus != null) query['storage_status'] = storageStatus;
    if (isConsumed != null) query['is_consumed'] = isConsumed.toString();
    if (expiringWithinDays != null) {
      query['expiring_within_days'] = expiringWithinDays.toString();
    }

    final uri = Uri.parse(
      '${ApiConfig.baseUrl}/inventory',
    ).replace(queryParameters: query.isEmpty ? null : query);

    final response = await http.get(uri, headers: await _authHeaders());

    if (response.statusCode != 200) {
      throw ApiException(_extractError(response));
    }
    return jsonDecode(response.body);
  }

  Future<void> patchInventoryItem(
    int itemId,
    Map<String, dynamic> updates,
  ) async {
    final response = await http.patch(
      Uri.parse('${ApiConfig.baseUrl}/inventory/$itemId'),
      headers: await _authHeaders(),
      body: jsonEncode(updates),
    );

    if (response.statusCode != 200) {
      throw ApiException(_extractError(response));
    }
  }

  // ---------------------------------------------------------------------
  // RECEIPTS
  // ---------------------------------------------------------------------

  Future<Map<String, dynamic>> uploadReceipt(File imageFile) async {
    final token = await getToken();
    final uri = Uri.parse('${ApiConfig.baseUrl}/receipts/upload');

    final extension = imageFile.path.split('.').last.toLowerCase();
    final mimeSubtype = switch (extension) {
      'jpg' || 'jpeg' => 'jpeg',
      'png' => 'png',
      'webp' => 'webp',
      _ =>
        'jpeg', // safe fallback -- backend also checks file extension directly
    };

    final request = http.MultipartRequest('POST', uri)
      ..headers['Authorization'] = 'Bearer $token'
      ..files.add(
        await http.MultipartFile.fromPath(
          'file',
          imageFile.path,
          contentType: MediaType('image', mimeSubtype),
        ),
      );

    final streamedResponse = await request.send();
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode != 201) {
      throw ApiException(_extractError(response));
    }
    return jsonDecode(response.body);
  }

  // ---------------------------------------------------------------------

  String _extractError(http.Response response) {
    try {
      final data = jsonDecode(response.body);
      if (data is Map && data['detail'] != null) {
        return data['detail'].toString();
      }
    } catch (_) {}
    return 'Something went wrong (${response.statusCode}). Please try again.';
  }
}

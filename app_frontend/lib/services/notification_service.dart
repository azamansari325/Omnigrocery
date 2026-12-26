import 'package:firebase_messaging/firebase_messaging.dart';
import 'api_service.dart';

class NotificationService {
  final ApiService _apiService = ApiService();

  Future<void> initAndRegister() async {
    final messaging = FirebaseMessaging.instance;
    await messaging.requestPermission(alert: true, badge: true, sound: true);

    final token = await messaging.getToken();
    if (token != null) {
      try {
        await _apiService.registerDeviceToken(token);
      } catch (_) {
        // Non-critical -- app still works, just no push this session
      }
    }

    messaging.onTokenRefresh.listen((newToken) async {
      try {
        await _apiService.registerDeviceToken(newToken);
      } catch (_) {}
    });
  }
}

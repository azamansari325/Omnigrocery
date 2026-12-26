import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/auth_provider.dart';
import '../screens/login_screen.dart';

/// Call this whenever an API call throws AuthException (401 - expired/invalid
/// token). Clears the saved token and sends the user back to Login, wiping
/// the navigation stack so they can't "go back" into a broken authenticated
/// screen.
Future<void> handleSessionExpired(BuildContext context) async {
  await context.read<AuthProvider>().logout();

  if (!context.mounted) return;

  ScaffoldMessenger.of(context).showSnackBar(
    const SnackBar(content: Text('Your session expired. Please log in again.')),
  );

  Navigator.of(context).pushAndRemoveUntil(
    MaterialPageRoute(builder: (_) => const LoginScreen()),
    (route) => false,
  );
}

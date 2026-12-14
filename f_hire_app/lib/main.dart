import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'core/config.dart';
import 'core/theme.dart';
import 'providers/auth_provider.dart';
import 'providers/theme_provider.dart';
import 'screens/admin/admin_shell.dart';
import 'screens/auth/login_screen.dart';
import 'screens/management/management_shell.dart';
import 'screens/student/student_shell.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await AppConfig.load();

  final themeProvider = ThemeProvider();
  await themeProvider.load();

  final authProvider = AuthProvider();
  await authProvider.bootstrap();

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider.value(value: themeProvider),
        ChangeNotifierProvider.value(value: authProvider),
      ],
      child: const FHireApp(),
    ),
  );
}

class FHireApp extends StatelessWidget {
  const FHireApp({super.key});

  @override
  Widget build(BuildContext context) {
    final themeProv = context.watch<ThemeProvider>();
    final auth = context.watch<AuthProvider>();

    Widget home;
    if (auth.initializing) {
      home = const Scaffold(body: Center(child: CircularProgressIndicator()));
    } else if (!auth.isAuthenticated) {
      home = const LoginScreen();
    } else if (auth.isPlacementAdmin) {
      home = const AdminShell();
    } else if (auth.isManagement) {
      home = const ManagementShell();
    } else {
      home = const StudentShell();
    }

    return MaterialApp(
      title: 'F-HIRE',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      darkTheme: AppTheme.darkTheme,
      themeMode: themeProv.mode,
      home: home,
    );
  }
}

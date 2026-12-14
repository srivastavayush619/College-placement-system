import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/glass_widgets.dart';
import '../auth/password_change_screen.dart';
import '../shared/policy_screen.dart';
import 'admin_applications_screen.dart';
import 'admin_dashboard_screen.dart';
import 'admin_drives_screen.dart';
import 'admin_offcampus_screen.dart';
import 'admin_students_screen.dart';

class AdminShell extends StatefulWidget {
  const AdminShell({super.key});

  @override
  State<AdminShell> createState() => _AdminShellState();
}

class _AdminShellState extends State<AdminShell> {
  int _index = 0;

  static const _titles = [
    'F-HIRE • Admin Analytics',
    'Company Drives (CRUD)',
    'Students & CSV Export',
    'On-Campus Applications',
    'Off-Campus Records',
    'Placement Policy',
  ];

  final _pages = const [
    AdminDashboardScreen(),
    AdminDrivesScreen(),
    AdminStudentsScreen(),
    AdminApplicationsScreen(),
    AdminOffCampusScreen(),
    PolicyScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final user = auth.user ?? {};
    return Scaffold(
      appBar: AppBar(
        title: Text(_titles[_index], style: const TextStyle(fontWeight: FontWeight.w700)),
        actions: [
          const DarkLightToggleButton(),
          PopupMenuButton<String>(
            onSelected: (v) {
              if (v == 'policy') setState(() => _index = 5);
              if (v == 'password') {
                Navigator.push(context, MaterialPageRoute(builder: (_) => const PasswordChangeScreen()));
              }
              if (v == 'logout') auth.logout();
            },
            itemBuilder: (_) => [
              PopupMenuItem(enabled: false, child: Text('${user['full_name']} (Admin)')),
              const PopupMenuDivider(),
              const PopupMenuItem(value: 'policy', child: Text('Placement Policy')),
              const PopupMenuItem(value: 'password', child: Text('Change Password')),
              const PopupMenuItem(value: 'logout', child: Text('Logout')),
            ],
          ),
        ],
      ),
      body: GlassBackground(child: _pages[_index]),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index > 4 ? 0 : _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.analytics_outlined), label: 'Analytics'),
          NavigationDestination(icon: Icon(Icons.business_outlined), label: 'Drives'),
          NavigationDestination(icon: Icon(Icons.people_outline), label: 'Students'),
          NavigationDestination(icon: Icon(Icons.fact_check_outlined), label: 'Apps'),
          NavigationDestination(icon: Icon(Icons.public), label: 'Off-Camp'),
        ],
      ),
    );
  }
}
